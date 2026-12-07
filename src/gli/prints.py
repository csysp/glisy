"""Prints computed from a store snapshot, with their D-02 link, and recomputed from it (RS-1, D-02).

A print is a function of three things: the methodology, a snapshot of the observation store
defined by ``(obs_hwm, policy, as-of date, known_at cutoff)``, and the kind and reference month.
:func:`compute` reads the snapshot with ``reader.snapshot`` and hands it to the ported formula
(``gli.core.modes.compute_print`` with ``availability="snapshot"``: the store has already limited
the observations to what was known, so no publication filter is applied again). :func:`store`
writes the print with its link and one digest row per consumed series (16 for an official print,
22 for flash and nowcast), and :func:`recompute` rebuilds the same snapshot from the stored link, so
a later revision above the stored high-water mark cannot change it.

What is stored in ``result_json``: everything ``compute_print`` returns except the canonical input
text (0.5 to 0.9 MB; it is regenerated from the store on verify), with NaN mapped to null, plus
``fallback_sources``, ``service_kind`` and the standing disclaimer line. The idempotency key is
``(kind, ref_period, revision, methodology hash, inputs hash)`` and is enforced by the store.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from gli import disclaimer, methodology_io
from gli.connectors.base import utc_text
from gli.core import compare, manifest, modes
from gli.store import reader, writer

SERVICE_KINDS = ("nowcast", "flash", "preliminary", "final")
CORE_KIND = {
    "nowcast": "nowcast",
    "flash": "flash",
    "preliminary": "official",
    "final": "official",
}
# Series the ``us_pit`` policy reads only from point-in-time (ALFRED) rows: the FRED-sourced US
# inputs and the six H.10 exchange rates of the synthetic dollar index.
PIT_SERIES = (
    "DEXCAUS",
    "DEXJPUS",
    "DEXSDUS",
    "DEXSZUS",
    "DEXUSEU",
    "DEXUSUK",
    "us_fed_total_assets",
    "us_m2",
    "us_tga",
)

_FLOAT_FIELDS = ("score", "Z", "fresh_weight_share")
_FLOAT_LISTS = ("x", "z", "sub")
_EXACT_FIELDS = ("band", "degraded", "carried", "partial", "stale", "weight_sensitive", "inputs_hash")
# Descriptive fields a reader is shown (and the yardstick the print was scored against): compared whenever
# the stored result carries them, so a damaged value cannot pass `gli verify` unnoticed.
_DESCRIPTIVE_FIELDS = ("yardstick_month", "yardstick", "ages", "carry_detail", "fresh_units", "label", "asof_date")


@dataclass(frozen=True)
class SnapshotSpec:
    """The link that defines a snapshot (D-02): high-water mark, policy, as-of date and cutoff."""

    hwm: int
    policy: str
    asof_date: str
    cutoff: str | None = None
    pit_series: tuple[str, ...] = ()

    def pit(self) -> tuple[str, ...]:
        """The point-in-time series of the policy: none unless ``us_pit`` (then the default set)."""
        if self.policy != "us_pit":
            return ()
        return tuple(self.pit_series) or PIT_SERIES


@dataclass(frozen=True)
class PrintResult:
    """A computed print: the formula's result, its per-series digest rows and its snapshot link."""

    kind: str  # service kind: nowcast, flash, preliminary or final
    ref_period: str
    core: dict = field(repr=False)  # the compute_print result, inputs_canonical included
    digests: tuple[dict, ...] = field(repr=False)
    fallback_sources: tuple[str, ...]
    spec: SnapshotSpec
    methodology_sha256: str

    @property
    def inputs_hash(self) -> str:
        return self.core["inputs_hash"]

    @property
    def score(self) -> float:
        return self.core["score"]

    @property
    def band(self) -> str:
        return self.core["band"]

    @property
    def degraded(self) -> bool:
        return self.core["degraded"]


def load_params(conn: sqlite3.Connection, methodology_sha256: str) -> dict:
    """The methodology parameters rebuilt from the bytes stored under ``methodology_sha256``."""
    row = conn.execute("SELECT body FROM methodology WHERE sha256 = ?", (methodology_sha256,)).fetchone()
    if row is None:
        raise LookupError(f"methodology {methodology_sha256[:12]} is not in the store")
    return methodology_io.params_from_body(bytes(row[0]), methodology_sha256)


# ---------------------------------------------------------------------------
# compute
# ---------------------------------------------------------------------------


def _digest_rows(core: dict, frame) -> tuple[list[dict], list[str]]:
    """Digest rows enriched from the snapshot rows inside each series' canonical window.

    Returns ``(rows, fallback_sources)``. The window is exactly the set of dates the canonical text
    holds for the series, so the digest, the row count and the store link describe the same rows.
    """
    series = json.loads(core["inputs_canonical"])["series"]
    by_series = {sid: sub for sid, sub in frame.groupby("series_id", sort=False)}
    rows: list[dict] = []
    fallback: set[str] = set()
    for base in manifest.series_digests(core["inputs_canonical"]):
        sid = base["series_id"]
        dates = {pair[0] for pair in series[sid]}
        sub = by_series.get(sid)
        used = sub[sub["obs_date"].isin(dates)] if sub is not None and dates else None
        if used is not None and len(used):
            max_known_at = str(used["known_at"].max())
            max_obs = int(used["obs_id"].max())
            keys = sorted({str(k) for k in used["source_key"]})
            fallback.update(str(k) for k in used.loc[used["role"] == "fallback", "source_key"])
        else:
            max_known_at, max_obs, keys = None, None, []
        rows.append(
            {
                "series_id": sid,
                "n_rows": base["n_rows"],
                "first_obs": base["first_obs"],
                "last_obs": base["last_obs"],
                "max_known_at": max_known_at,
                "max_obs_id": max_obs,
                "series_digest": base["digest"],
                "source_keys": keys,
            }
        )
    return rows, sorted(fallback)


def compute(
    conn: sqlite3.Connection,
    params: dict,
    methodology_sha256: str,
    *,
    kind: str,
    ref_period: str,
    spec: SnapshotSpec,
) -> PrintResult:
    """Compute a print of service ``kind`` for ``ref_period`` from the snapshot named by ``spec``.

    Raises ``ValueError`` (from the formula) when the print is not computable at that snapshot.
    """
    if kind not in SERVICE_KINDS:
        raise ValueError(f"unknown print kind {kind!r}")
    frame = reader.snapshot(
        conn,
        hwm=spec.hwm,
        policy=spec.policy,
        asof_date=spec.asof_date,
        cutoff=spec.cutoff,
        pit_series=spec.pit(),
    )
    core = modes.compute_print(
        frame,
        params,
        kind=CORE_KIND[kind],
        ref_period=ref_period,
        asof=spec.asof_date,
        methodology_sha256=methodology_sha256,
        availability="snapshot",
    )
    digests, fallback = _digest_rows(core, frame)
    return PrintResult(
        kind=kind,
        ref_period=core["ref_period"],
        core=core,
        digests=tuple(digests),
        fallback_sources=tuple(fallback),
        spec=spec,
        methodology_sha256=methodology_sha256,
    )


# ---------------------------------------------------------------------------
# store
# ---------------------------------------------------------------------------


def _plain(value: Any) -> Any:
    """JSON-safe copy: numpy scalars become Python numbers, NaN and infinity become null."""
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return number if math.isfinite(number) else None
    return value


def result_json(result: PrintResult, extra: Mapping[str, Any] | None = None) -> str:
    """The stored JSON text of a print (sorted keys, no canonical input text, no NaN)."""
    body = {k: v for k, v in result.core.items() if k != "inputs_canonical"}
    body["fallback_sources"] = list(result.fallback_sources)
    body["service_kind"] = result.kind
    body["disclaimer"] = disclaimer.STANDING_LINE
    for key, value in (extra or {}).items():
        if key in body:
            raise ValueError(f"extra key {key!r} would overwrite a computed field")
        body[key] = value
    return json.dumps(_plain(body), sort_keys=True, separators=(",", ":"), allow_nan=False)


def store(
    conn: sqlite3.Connection,
    result: PrintResult,
    *,
    kind: str | None = None,
    origin: str,
    vintage_basis: str,
    revision: int,
    run_id: int | None,
    code_version: str,
    now: Any,
    extra: Mapping[str, Any] | None = None,
) -> int | None:
    """Store the print and its digest rows; returns the print id, or None if it already exists.

    ``kind`` is optional and must equal the kind the print was computed for. The store refuses a
    backfill print of any kind but ``final`` (a CHECK constraint), which this function does not
    work around. ``extra`` is a small mapping merged into ``result_json`` (for example the
    planner's late flag); it may not overwrite a computed field.
    """
    if kind is not None and kind != result.kind:
        raise ValueError(f"print was computed as {result.kind!r}, not {kind!r}")
    core, spec = result.core, result.spec
    row = {
        "kind": result.kind,
        "ref_period": result.ref_period,
        "revision": int(revision),
        "origin": origin,
        "vintage_basis": vintage_basis,
        "asof_date": spec.asof_date,
        "obs_hwm": int(spec.hwm),
        "known_at_cutoff": spec.cutoff,
        "vintage_policy": spec.policy,
        "methodology_hash": result.methodology_sha256,
        "inputs_hash": core["inputs_hash"],
        "score": core["score"],
        "band": core["band"],
        "degraded": bool(core["degraded"]),
        "fresh_weight_share": _plain(core["fresh_weight_share"]),
        "result_json": result_json(result, extra),
        "run_id": run_id,
        "code_version": code_version,
        "created_at": utc_text(now),
    }
    return writer.insert_print(conn, row, [dict(d) for d in result.digests])


# ---------------------------------------------------------------------------
# recompute and compare
# ---------------------------------------------------------------------------


def spec_of(print_row: Mapping[str, Any]) -> SnapshotSpec:
    """The snapshot link stored on a print row."""
    policy = print_row["vintage_policy"]
    return SnapshotSpec(
        hwm=int(print_row["obs_hwm"]),
        policy=policy,
        asof_date=print_row["asof_date"],
        cutoff=print_row["known_at_cutoff"],
        pit_series=PIT_SERIES if policy == "us_pit" else (),
    )


def recompute(conn: sqlite3.Connection, params: dict, print_row: Mapping[str, Any]) -> PrintResult:
    """Recompute a stored print from the link on its row (same snapshot, same methodology)."""
    return compute(
        conn,
        params,
        print_row["methodology_hash"],
        kind=print_row["kind"],
        ref_period=print_row["ref_period"],
        spec=spec_of(print_row),
    )


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value.core if isinstance(value, PrintResult) else value


def _finding(field_name: str, expected: Any, got: Any) -> dict:
    return {"field": field_name, "expected": expected, "got": got}


def _same_value(stored: Any, got: Any) -> bool:
    """Exact equality, with floats (and floats inside lists or dicts) compared within the manifest tolerance."""
    if isinstance(stored, bool) or isinstance(got, bool) or isinstance(stored, str) or isinstance(got, str):
        return stored == got
    if isinstance(stored, (int, float)) and isinstance(got, (int, float)):
        return compare.close(got, stored)
    if isinstance(stored, Mapping) and isinstance(got, Mapping):
        return set(stored) == set(got) and all(_same_value(stored[k], got[k]) for k in stored)
    if isinstance(stored, (list, tuple)) and isinstance(got, (list, tuple)):
        return len(stored) == len(got) and all(_same_value(a, b) for a, b in zip(stored, got, strict=True))
    return bool(stored == got)


def compare_results(stored_result: Mapping[str, Any], recomputed: Any) -> list[dict]:
    """Differences between a stored ``result_json`` and a recomputed print; ``[]`` when they agree.

    Floats (score, Z, x, z, sub, fresh_weight_share and each variant's score and Z) agree within
    the manifest tolerance (``core.compare.close``); bands, flags, lists, the inputs hash and the
    display text agree exactly (the display accepts the other side of a rounding boundary).
    """
    got = _as_mapping(recomputed)
    findings: list[dict] = []
    for name in _FLOAT_FIELDS:
        if not compare.close(got.get(name), stored_result.get(name)):
            findings.append(_finding(name, stored_result.get(name), got.get(name)))
    for name in _FLOAT_LISTS:
        want, have = list(stored_result.get(name) or []), list(got.get(name) or [])
        if len(want) != len(have):
            findings.append(_finding(name, want, have))
            continue
        for i, (a, b) in enumerate(zip(want, have, strict=True)):
            if not compare.close(b, a):
                findings.append(_finding(f"{name}[{i}]", a, b))
    for name in _EXACT_FIELDS:
        if stored_result.get(name) != got.get(name):
            findings.append(_finding(name, stored_result.get(name), got.get(name)))
    for name in _DESCRIPTIVE_FIELDS:
        if name in stored_result and name in got and not _same_value(stored_result[name], got[name]):
            findings.append(_finding(name, stored_result[name], got[name]))
    if not compare.display_equal(stored_result.get("display"), got.get("score")):
        findings.append(_finding("display", stored_result.get("display"), got.get("display")))
    want_variants, have_variants = stored_result.get("variants") or {}, got.get("variants") or {}
    for name in sorted(set(want_variants) | set(have_variants)):
        if name not in want_variants or name not in have_variants:
            findings.append(_finding(f"variants.{name}", want_variants.get(name), have_variants.get(name)))
            continue
        a, b = want_variants[name], have_variants[name]
        for key in ("score", "Z"):
            if not compare.close(b.get(key), a.get(key)):
                findings.append(_finding(f"variants.{name}.{key}", a.get(key), b.get(key)))
        if a.get("band") != b.get("band"):
            findings.append(_finding(f"variants.{name}.band", a.get("band"), b.get("band")))
    return findings


__all__ = [
    "CORE_KIND",
    "PIT_SERIES",
    "PrintResult",
    "SERVICE_KINDS",
    "SnapshotSpec",
    "compare_results",
    "compute",
    "load_params",
    "recompute",
    "result_json",
    "spec_of",
    "store",
]
