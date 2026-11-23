"""Units and plausibility layer applied by every connector (D-25, RD-2, K56).

A scale or unit change at a publisher must not enter the index as data. Four layers, each
named in the ``Rejection`` it produces:

* ``unit``: the unit text a source states (FRED v2 ``units``, ECB ``UNIT`` and
  ``UNIT_MULT``, BOJ ``UNIT``, the PBOC unit row) must be the methodology ``native_unit``
  of the series, directly or through ``UNIT_ALIASES``.
* ``level``: the value lies inside the series' full-history band. The band follows the
  catalog's own rule (0.5 times the smallest positive value, 2 times the largest) applied
  to the whole frozen history instead of the short windows the catalog saw, so the whole
  history loads without a false rejection. The catalog bands are not used (K56): they
  reject 170 of 286 China M2 months.
* ``step``: an increment's absolute log step from the last stored value is at most
  ``STEP_MARGIN`` times the largest absolute log step in the recorded history. A history
  load never applies it; an increment always does. It sees a /1000 TGA, which the level
  band cannot. A series with zero stocks (ON RRP) has no step limit, because a log step to
  or from zero is undefined.
* ``cross_check``: a generic ratio check of one series against a reference (ON RRP against
  RRPONTSYD operation-day totals, factor 1e9), which is what catches an ON RRP scale error.

The band values are never typed here. ``derive_bands`` computes them from recorded
history, ``build_document`` reads the recorded files and adds their SHA-256, and the
packaged ``plausibility_bands.json`` is that document as rendered by ``render_document``.

This module imports nothing from ``gli.connectors`` or ``gli.store``; connectors map a
``Rejection`` to their own errors.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from importlib import resources
from itertools import pairwise
from pathlib import Path
from typing import Any

LAYERS = ("unit", "level", "step", "cross_check")

# Headroom over the largest absolute log step recorded in the history. ln(1000) = 6.908 is
# the step a x1000 or /1000 error makes; the headroom keeps every such error above the limit
# of every series that has one (the largest recorded step times this margin stays below it).
STEP_MARGIN = 1.5

BANDS_RESOURCE = "plausibility_bands.json"

# The recorded history the packaged bands are derived from, relative to the repository root.
INPUTS_HISTORY_FILE = "tests/golden/gli-v1.0/real/inputs.csv"
ECB_REFERENCE_FILES = tuple(
    f"research/phase1/inputs/ECB_EXR_{ccy}.csv"
    for ccy in ("USD", "JPY", "GBP", "CAD", "SEK", "CHF")
)

ZERO_STOCK_NOTE = "zero stocks; cross_check layer"

RULE = (
    "level_min = 0.5 x the smallest positive recorded value (0 when the series records a zero "
    "stock); level_max = 2 x the largest recorded value; step_limit = step_margin x the largest "
    "absolute log step between consecutive positive recorded values, null when the series "
    "records a zero stock (the log step is undefined; the cross_check layer covers it). Derived "
    "from the full recorded history, never from the provisional catalog windows (K56). A history "
    "load applies the level band only; an increment applies the level band and the step limit "
    "against the last stored value."
)


@dataclass(frozen=True)
class Rejection:
    """One value refused by one named layer."""

    series_id: str
    obs_date: str
    layer: str
    detail: str

    def __post_init__(self) -> None:
        if self.layer not in LAYERS:
            raise ValueError(f"unknown rejection layer {self.layer!r}")


class PlausibilityError(Exception):
    """Carries the rejections of one batch; the message names series, layer and date, not the data."""

    def __init__(self, rejections: Sequence[Rejection]) -> None:
        self.rejections = tuple(rejections)
        head = "; ".join(
            f"{r.series_id} {r.obs_date} [{r.layer}]" for r in self.rejections[:5]
        )
        more = (
            f" (+{len(self.rejections) - 5} more)" if len(self.rejections) > 5 else ""
        )
        super().__init__(f"{len(self.rejections)} value(s) rejected: {head}{more}")


def raise_if_rejected(rejections: Sequence[Rejection]) -> None:
    """Raise ``PlausibilityError`` when ``rejections`` is not empty."""
    if rejections:
        raise PlausibilityError(rejections)


# -- derivation -----------------------------------------------------------------------


def _log_step(previous: float, value: float) -> float:
    return abs(math.log(value / previous))


def derive_bands(
    history: Mapping[str, Sequence[float]], *, step_margin: float = STEP_MARGIN
) -> dict[str, Any]:
    """Level bands and step limits from recorded history, by the catalog's own rule (D-25).

    ``history`` maps a series id to its values in date order (blank values already dropped;
    non-finite values are ignored). A series needs at least one positive value; a negative
    value has no band rule here and is refused.
    """
    series: dict[str, Any] = {}
    for series_id in sorted(history):
        values = [float(v) for v in history[series_id] if math.isfinite(float(v))]
        if any(v < 0 for v in values):
            raise ValueError(f"{series_id}: negative recorded value, no band rule")
        positives = [v for v in values if v > 0]
        if not positives:
            raise ValueError(f"{series_id}: no positive recorded value")
        has_zero = any(v == 0 for v in values)
        steps = [_log_step(a, b) for a, b in pairwise(values) if a > 0 and b > 0]
        max_step = max(steps) if steps else None
        step_limit: float | None
        step_note: str | None
        if has_zero:
            step_limit, step_note = None, ZERO_STOCK_NOTE
        elif max_step is None:
            step_limit, step_note = None, "fewer than two consecutive positive values"
        else:
            step_limit, step_note = step_margin * max_step, None
        series[series_id] = {
            "level_min": 0.0 if has_zero else 0.5 * min(positives),
            "level_max": 2.0 * max(positives),
            "step_limit": step_limit,
            "step_note": step_note,
            "max_abs_log_step": max_step,
            "n_values": len(values),
        }
    return {"rule": RULE, "step_margin": step_margin, "series": series}


def _read_csv_history(
    root: Path,
) -> tuple[dict[str, list[float]], list[dict[str, str]]]:
    history: dict[str, list[tuple[str, float]]] = {}
    provenance: list[dict[str, str]] = []

    def note(rel: str) -> Path:
        path = root / rel
        provenance.append(
            {"path": rel, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        )
        return path

    with note(INPUTS_HISTORY_FILE).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["value"] != "":
                history.setdefault(row["series_id"], []).append(
                    (row["obs_date"], float(row["value"]))
                )
    for rel in ECB_REFERENCE_FILES:
        series_id = Path(rel).stem
        with note(rel).open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["value"] != "":
                    history.setdefault(series_id, []).append(
                        (row["obs_date"], float(row["value"]))
                    )
    ordered = {
        sid: [v for _, v in sorted(pairs, key=lambda p: p[0])]
        for sid, pairs in history.items()
    }
    return ordered, provenance


def build_document(root: Path) -> dict[str, Any]:
    """The packaged band document: ``derive_bands`` over the recorded files, plus their hashes."""
    history, provenance = _read_csv_history(Path(root))
    document = derive_bands(history)
    document["provenance"] = {
        "files": provenance,
        "derived_by": "gli.plausibility.build_document",
    }
    return document


def render_document(document: Mapping[str, Any]) -> str:
    """The exact text of ``plausibility_bands.json`` for ``document``."""
    return json.dumps(document, indent=2) + "\n"


def load_bands() -> dict[str, Any]:
    """The packaged bands (``plausibility_bands.json``), read through ``importlib.resources``."""
    text = resources.files("gli").joinpath(BANDS_RESOURCE).read_text(encoding="utf-8")
    loaded: dict[str, Any] = json.loads(text)
    return loaded


# -- level and step -------------------------------------------------------------------


def _band(bands: Mapping[str, Any], series_id: str) -> Mapping[str, Any]:
    try:
        entry: Mapping[str, Any] = bands["series"][series_id]
    except KeyError:
        raise ValueError(f"no plausibility band for series {series_id!r}") from None
    return entry


def check_level(
    series_id: str, value: float, bands: Mapping[str, Any], *, obs_date: str = ""
) -> Rejection | None:
    """``Rejection`` (layer ``level``) when ``value`` is not finite or lies outside the level band."""
    band = _band(bands, series_id)
    if not math.isfinite(value):
        return Rejection(series_id, obs_date, "level", "value is not finite")
    low, high = band["level_min"], band["level_max"]
    if value < low or value > high:
        return Rejection(
            series_id,
            obs_date,
            "level",
            f"value {value!r} outside the level band [{low!r}, {high!r}]",
        )
    return None


def check_step(
    series_id: str,
    previous: float | None,
    value: float,
    bands: Mapping[str, Any],
    *,
    obs_date: str = "",
) -> Rejection | None:
    """``Rejection`` (layer ``step``) when the log step from ``previous`` exceeds the series' limit.

    No check when there is no previous value, the series has no step limit (zero stocks), or
    either value is not positive.
    """
    limit = _band(bands, series_id)["step_limit"]
    if previous is None or limit is None:
        return None
    if (
        not (math.isfinite(previous) and math.isfinite(value))
        or previous <= 0
        or value <= 0
    ):
        return None
    step = _log_step(previous, value)
    if step > limit:
        return Rejection(
            series_id,
            obs_date,
            "step",
            f"absolute log step {step!r} from {previous!r} to {value!r} exceeds {limit!r}",
        )
    return None


def check_batch(
    series_id: str,
    rows: Iterable[tuple[str, float]],
    *,
    previous: float | None,
    bands: Mapping[str, Any],
    history_load: bool,
) -> list[Rejection]:
    """Apply the layers to ``rows`` (``(obs_date, value)`` in date order).

    A history load applies the level band only. Otherwise every row meets the level band, and
    the step limit against the previous row, or against ``previous`` (the last stored value)
    for the first row. A rejected row does not become the reference for the next one, so one
    bad value does not condemn its good successor.
    """
    rejections: list[Rejection] = []
    reference = previous
    for obs_date, value in rows:
        found: list[Rejection] = []
        level = check_level(series_id, value, bands, obs_date=obs_date)
        if level is not None:
            found.append(level)
        if not history_load:
            step = check_step(series_id, reference, value, bands, obs_date=obs_date)
            if step is not None:
                found.append(step)
        if found:
            rejections.extend(found)
        else:
            reference = value
    return rejections


# -- cross check ----------------------------------------------------------------------


def cross_check_ratio(
    pairs: Iterable[tuple[str, float, float]],
    *,
    factor: float,
    rel_tol: float,
    series_id: str = "cross_check",
) -> list[Rejection]:
    """Rejections (layer ``cross_check``) for ``(obs_date, a, b)`` where ``a != factor * b``.

    ``a`` is the value under test and ``b`` the reference; the relative difference is taken
    against the larger of the two magnitudes, so equal zeros pass.
    """
    rejections: list[Rejection] = []
    for obs_date, a, b in pairs:
        expected = factor * b
        scale = max(abs(a), abs(expected))
        if (
            not (math.isfinite(a) and math.isfinite(expected))
            or abs(a - expected) > rel_tol * scale
        ):
            rejections.append(
                Rejection(
                    series_id,
                    obs_date,
                    "cross_check",
                    f"{a!r} is not {factor!r} x {b!r} within {rel_tol!r}",
                )
            )
    return rejections


# -- units ----------------------------------------------------------------------------

# (series id, source, normalised unit text as seen in recorded metadata) -> methodology
# native_unit. Only texts that differ from the native unit need an entry; the native text itself
# is always accepted. Every key text is in the recorded fixtures: FRED v2 ``units`` of the
# fallback series, ECB ``UNIT`` and ``UNIT_MULT`` (see ``ecb_unit_text``), the PBOC unit row.
# The BIS fallback (CNY billions, UNIT_MULT 9) and FRED RRPONTSYD (billions of US dollars) are
# deliberately absent: they are a different scale from the native unit, so the connector must
# convert and the unit layer refuses them until it does.
_EUR_MILLIONS = "EUR millions (UNIT=EUR, UNIT_MULT=6)"
_YUAN_100M = "100 million yuan"
_PER_EUR = "currency units per 1 EUR"
UNIT_ALIASES: dict[tuple[str, str, str], str] = {
    ("ea_eurosystem_assets", "ecb", "UNIT=EUR, UNIT_MULT=6"): _EUR_MILLIONS,
    ("ea_eurosystem_assets", "fred", "Millions of Euros"): _EUR_MILLIONS,
    ("ea_m2", "ecb", "UNIT=EUR, UNIT_MULT=6"): _EUR_MILLIONS,
    ("jp_boj_assets", "fred", "100 Million Yen"): "100 million yen",
    ("cn_pboc_assets", "pboc", "Unit:100 Million Yuan"): _YUAN_100M,
    ("cn_m2", "pboc", "Unit:100 Million Yuan"): _YUAN_100M,
    ("ECB_EXR_USD", "ecb", "UNIT=USD, UNIT_MULT=0"): _PER_EUR,
    ("ECB_EXR_JPY", "ecb", "UNIT=JPY, UNIT_MULT=0"): _PER_EUR,
    ("ECB_EXR_GBP", "ecb", "UNIT=GBP, UNIT_MULT=0"): _PER_EUR,
    ("ECB_EXR_CAD", "ecb", "UNIT=CAD, UNIT_MULT=0"): _PER_EUR,
    ("ECB_EXR_SEK", "ecb", "UNIT=SEK, UNIT_MULT=0"): _PER_EUR,
    ("ECB_EXR_CHF", "ecb", "UNIT=CHF, UNIT_MULT=0"): _PER_EUR,
}

_UNIT_TABLES = ("inputs", "fx_series", "fx_series_ecb")


def normalise_unit(text: str) -> str:
    """Collapse white space (a PBOC unit row breaks across lines) and drop the blank after a colon."""
    collapsed = " ".join(text.replace("\xa0", " ").split())
    return re.sub(r":\s+", ":", collapsed)


def ecb_unit_text(unit: str, unit_mult: str | int) -> str:
    """The unit text a connector passes for an ECB row: its ``UNIT`` and ``UNIT_MULT`` columns."""
    return f"UNIT={unit}, UNIT_MULT={unit_mult}"


def native_unit(series_id: str, params: Mapping[str, Any]) -> str:
    """The methodology ``native_unit`` of ``series_id`` (an input, an H.10 member or an ECB rate)."""
    for table in _UNIT_TABLES:
        entry = params.get(table, {}).get(series_id)
        if entry is not None and "native_unit" in entry:
            return str(entry["native_unit"])
    raise ValueError(f"no native_unit in the methodology for series {series_id!r}")


def check_unit(
    series_id: str,
    source: str,
    unit_seen: str,
    params: Mapping[str, Any],
    *,
    obs_date: str = "",
) -> Rejection | None:
    """``Rejection`` (layer ``unit``) unless ``unit_seen`` is the native unit of ``series_id``.

    ``params`` is the loaded methodology; ``source`` names the connector (``fred``, ``ecb``,
    ``boj``, ``pboc``, ``nyfed``). The native text and the ``UNIT_ALIASES`` entries are accepted.
    """
    expected = native_unit(series_id, params)
    seen = normalise_unit(unit_seen)
    if seen == normalise_unit(expected):
        return None
    if UNIT_ALIASES.get((series_id, source, seen)) == expected:
        return None
    return Rejection(
        series_id,
        obs_date,
        "unit",
        f"unit {seen[:80]!r} from {source} is not the native unit {expected!r}",
    )
