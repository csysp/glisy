"""Replay of the committed golden tiers from ``gli.core`` (D-06, RS-1; used by tests and ``gli verify --goldens``).

The golden tiers (``tests/golden/gli-v1.0``) are recomputed with the one formula in ``gli.core``
and compared with the committed expected files under the one comparator, ``gli.core.compare``
(floats within relative 1e-9 and absolute 1e-12; bands, flags and display text exact). This
module is the IO side: it reads the CSV and JSON files; the formula and the comparison stay in
the pure core.

Formats are those of ``research/phase1/goldens.py`` (language-neutral, ARCHITECTURE "Golden file
format"): ``inputs.csv`` is ``series_id,obs_date,value``; ``expected_monthly.csv`` is ``period``
followed by the formula's output columns, a missing value an empty field, flags ``true`` /
``false``. Ported from that module, not rewritten: ``column_kind``, ``comparison_keys``,
``frame_to_records``, ``read_expected_monthly``, ``read_inputs`` and the hand replay.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

from . import methodology_io
from .core import compare, pipeline

HAND_END = "2020-09"
SYNTHETIC_END = "2016-12"

_FLAG_COLUMNS = ("mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC", "official", "weight_sensitive")


# -- column kinds -----------------------------------------------------------------------


def column_kind(name: str) -> str:
    """``"bool"`` for the flags, ``"text"`` for bands and the display, else ``"float"``."""
    if name in _FLAG_COLUMNS:
        return "bool"
    if name in ("band", "display") or name.startswith("band_"):
        return "text"
    return "float"


def comparison_keys(columns):
    """``(exact_keys, float_keys)`` for ``compare.compare_rows`` over ``columns``."""
    exact = [c for c in columns if column_kind(c) != "float"]
    floats = [c for c in columns if column_kind(c) == "float"]
    return exact, floats


# -- frame <-> records ------------------------------------------------------------------


def frame_to_records(frame):
    """``[(period text, {column: float | bool | str | None})]`` from a ``compute_monthly`` frame.

    NaN is None; a flag of a month whose window is not complete (``score`` missing) is None
    because it is undefined there; every other value keeps its type.
    """
    records = []
    columns = list(frame.columns)
    for period, row in zip(frame.index, frame.itertuples(index=False, name=None), strict=False):
        raw = dict(zip(columns, row, strict=False))
        has_window = not pd.isna(raw["score"])
        typed: dict[str, Any] = {}
        for name in columns:
            value = raw[name]
            kind = column_kind(name)
            if kind == "bool":
                typed[name] = bool(value) if has_window else None
            elif pd.isna(value):
                typed[name] = None
            elif kind == "float":
                typed[name] = float(value)
            else:
                typed[name] = str(value)
        records.append((str(period), typed))
    return records


def read_expected_monthly(path):
    """Read ``expected_monthly.csv`` as a list of dicts (``period`` plus typed values).

    Floats are ``float``, flags ``bool``, bands and the display ``str``; an empty field is None.
    """
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        for fields in reader:
            if len(fields) != len(header):
                raise ValueError(f"{path}: row has {len(fields)} fields, header has {len(header)}")
            record: dict[str, Any] = {"period": fields[0]}
            for name, text in zip(header[1:], fields[1:], strict=False):
                kind = column_kind(name)
                if text == "":
                    record[name] = None
                elif kind == "bool":
                    if text not in ("true", "false"):
                        raise ValueError(f"{path}: {name} holds {text!r}, expected true or false")
                    record[name] = text == "true"
                elif kind == "float":
                    record[name] = float(text)
                else:
                    record[name] = text
            rows.append(record)
    return rows


def read_inputs(path) -> pd.DataFrame:
    """Long-format observations of an ``inputs.csv`` as ``series_id, obs_date, value`` (float via ``float()``)."""
    records = []
    with open(path, encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh):
            records.append((rec["series_id"], rec["obs_date"], float(rec["value"])))
    return pd.DataFrame.from_records(records, columns=["series_id", "obs_date", "value"])


# -- replay -----------------------------------------------------------------------------


def replay_tier(tier_dir, params, *, end) -> list[str]:
    """Recompute a monthly tier from its ``inputs.csv`` and compare every row with ``expected_monthly.csv``.

    Returns the problems as ``"<period> <message>"`` strings (``[]`` when every row is reproduced
    within the comparator's tolerances, bands and flags exactly).
    """
    tier_dir = Path(tier_dir)
    problems: list[str] = []
    inputs_path, expected_path = tier_dir / "inputs.csv", tier_dir / "expected_monthly.csv"
    for path in (inputs_path, expected_path):
        if not path.is_file():
            return [f"{path.name}: committed file is missing"]
    want = read_expected_monthly(expected_path)
    frame = pipeline.compute_monthly(read_inputs(inputs_path), params, end=end)
    got = [dict(period=period, **record) for period, record in frame_to_records(frame)]
    if [r["period"] for r in want] != [r["period"] for r in got]:
        return ["expected_monthly.csv: committed and recomputed periods differ"]
    columns = [c for c in got[0] if c != "period"] if got else []
    if want and [c for c in want[0] if c != "period"] != columns:
        return ["expected_monthly.csv: committed and recomputed columns differ"]
    exact_keys, float_keys = comparison_keys(columns)
    for old, new in zip(want, got, strict=False):
        for message in compare.compare_rows(old, new, exact_keys=exact_keys, float_keys=float_keys):
            problems.append(f"{old['period']} {message}")
    return problems


def replay_hand(hand_dir) -> list[str]:
    """Recompute the hand tier on its toy methodology and compare with ``expected.json``.

    The hand tier is derived by hand: the formula must reproduce every value of ``months`` and
    ``support_months`` within the shared tolerances, bands and flags exactly. The toy methodology
    has no stored hash and no mode tables, so it is loaded without a hash check.
    """
    base = Path(hand_dir)
    expected_path = base / "expected.json"
    if not expected_path.is_file():
        return ["hand/expected.json: committed file is missing"]
    toy, _sha, _body = methodology_io.load_methodology(base / "methodology-toy.toml", check_hash=False, require_modes=False)
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    records = dict(frame_to_records(pipeline.compute_monthly(read_inputs(base / "inputs.csv"), toy, end=HAND_END)))
    problems: list[str] = []
    for group in ("months", "support_months"):
        for month, entries in expected[group].items():
            want = {name: entry["value"] for name, entry in entries.items()}
            exact_keys, float_keys = comparison_keys(list(want))
            for message in compare.compare_rows(want, records[month], exact_keys=exact_keys, float_keys=float_keys):
                problems.append(f"{month} {message}")
    return problems


def check_manifest_files(tiers_dir) -> list[str]:
    """Every file listed in ``manifest.json`` exists and has the listed SHA-256."""
    base = Path(tiers_dir)
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    problems = []
    for name, want in sorted(manifest["files"].items()):
        path = base / name
        if not path.is_file():
            problems.append(f"{name}: listed in the manifest but missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != want:
            problems.append(f"{name}: SHA-256 differs from the manifest")
    return problems


def replay_all(tiers_dir, params) -> dict[str, list[str]]:
    """Replay ``files`` (manifest hashes), ``hand``, ``synthetic`` (end 2016-12) and ``real`` (end from the manifest).

    Returns ``{name: problems}``; every list empty means the committed goldens are reproduced.
    """
    base = Path(tiers_dir)
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    real_end = manifest["tiers"]["real"]["last_period"]
    return {
        "files": check_manifest_files(base),
        "hand": replay_hand(base / "hand"),
        "synthetic": replay_tier(base / "synthetic", params, end=SYNTHETIC_END),
        "real": replay_tier(base / "real", params, end=real_end),
    }
