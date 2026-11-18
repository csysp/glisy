"""The pre-registered variant grid of brief phase 1 (plan 02-11; D-05, D-10, D-16).

Research tooling, not the ``gli`` package (K36). Every variant is a REPORTED alternative
to the frozen run: nothing here is adopted, recommended or written back to the methodology
file (D-05). A variant is built only from

* a deep copy of the methodology parameters (the loaded dict is never edited),
* a transformed copy of the observation frame, or
* substitute stage functions handed to ``liqindex.pipeline.compute_monthly`` through its
  ``stage_one_fn`` / ``stage_two_fn`` seams,

so ``liqindex`` and ``methodology/gli-v1.0.toml`` stay as they are (T-2-27). The grid, its
ids and the comparison metrics are read from ``research/phase1/preregistered.toml``; this
module holds no grid constant of its own (a rule edited here could not change what the
pre-registration says). Variants with their own second stage use their own composite,
median and MAD, never the frozen run's yardstick (pre-registered note, RESEARCH 4.2).

Readings where the pre-registered definition leaves a detail open are in ``VARIANT_NOTES``
and are recorded next to each variant's metrics; they are readings, not decisions.

Every number is current vintage (D-13). The dollar pillar is the "synthetic dollar index" (D8).
"""

from __future__ import annotations

import copy
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from g2stats import band_index, band_shares, pearson, tv_distance
from liqindex import pipeline, stages

REPO = Path(__file__).resolve().parents[2]
PREREGISTERED = REPO / "research" / "phase1" / "preregistered.toml"

DEFAULT_OWN_FROM = "print_span"  # sentinel: the first month of the pre-registered print span


def load_prereg(path=PREREGISTERED) -> dict:
    """The parsed pre-registered file (read only)."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


_PREREG = load_prereg()
_GRID = _PREREG["variants"]["grid"]
VARIANT_IDS: tuple[str, ...] = tuple(entry["id"] for entry in _GRID)
FROZEN_IDS: tuple[str, ...] = tuple(entry["id"] for entry in _GRID if entry["frozen"])
FAMILIES: dict[str, tuple[str, ...]] = {}
for _entry in _GRID:
    FAMILIES[_entry["family"]] = FAMILIES.get(_entry["family"], ()) + (_entry["id"],)

# A variant's own span starts at the first month it has a score on or after the first
# official print (2014-01), except where the pre-registered definition names another start.
# ``None`` means: from the variant's first scored month (window_60 has prints from 2008-12).
OWN_FROM_OVERRIDES: dict[str, str | None] = {
    "window_60": None,
    "dollar_fed_broad": "2017-01",
}

VARIANT_NOTES: dict[str, str] = {
    "norm_plain_z": "window mean and population standard deviation (ddof 0) replace median and 1.4826 MAD in both stages; same clip",
    "norm_percentile": (
        "reading: each pillar enters the composite as its centred mid-rank p - 0.5 in the window (no clip); the headline is "
        "100 times the mid-rank percentile of C(t) among the window's C; the stage-two Z handed on is the normal quantile of that "
        "percentile so the shared headline function returns it; pillar z columns hold p - 0.5; sub-scores are not meaningful"
    ),
    "window_60": "60 months ending at t; own span starts at the first scored month",
    "window_180": "180 months ending at t",
    "window_expanding": (
        "reading: windows from 2004-01 (the first growth month) to t with at least 120 values, through the same stage kernels "
        "called on one window at a time"
    ),
    "growth_6m": "single leg (1.0, 2, 6); growth starts 2003-07 so windows start earlier, own span starts 2014-01",
    "growth_12m": "single leg (1.0, 1, 12)",
    "growth_3m": "single leg (1.0, 4, 3); growth starts 2003-04 so windows start earlier, own span starts 2014-01",
    "weights_45_35_20": "pillar weights 0.45, 0.35, 0.20 as the base weights; own second stage",
    "weights_equal": "equal pillar weights as the base weights; own second stage",
    "split_dollar_sum": "x1 = g(F + R): growth of the plain dollar sum of the US and foreign balance sheets",
    "split_us_only": "x1 = g(F)",
    "clip_none": "no clipping at either stage (clip set to infinity in a parameter copy)",
    "stocks_two_month_mean": (
        "reading: mean of the current and the previous month-end value of ea_m2, jp_boj_assets, cn_pboc_assets and cn_m2; a month "
        "whose previous month-end is not in the inputs file is missing (cn_m2 starts 2003-01, so 2003-01 is missing)"
    ),
    "jp_m2_no_splice": "the three definition_step months (2003-01 to 2003-03) are dropped; Japan growth is missing for 2004-01 to 2004-03",
    "cn_assets_bis_spliced": "BIS value (converted to the PBOC unit) for every month the BIS file covers, the PBOC table value otherwise",
    "dollar_fed_broad": (
        "reading: g(D) is the growth of the monthly mean of DTWEXBGS (same minimum days per month as the synthetic dollar index); "
        "runs only if the inputs file exists; own span starts 2017-01 as pre-registered"
    ),
    "rrp_opday_average": (
        "reading: monthly mean of the operation-day totals; a month with no overnight operation counts as zero take-up "
        "(the facility had no balance); a month needs one value instead of four"
    ),
}


@dataclass(frozen=True)
class NotRun:
    """A variant that was not run, with the reason (reported, never silently dropped)."""

    reason: str


# -- parameter and observation transforms ------------------------------------------------


def _edited(params, edit):
    """A deep copy of ``params`` after ``edit(copy)``; the original is never touched."""
    clone = copy.deepcopy(params)
    edit(clone)
    return clone


def _with_legs(params, legs):
    def edit(p):
        p["growth"]["legs"] = [dict(leg) for leg in legs]

    return _edited(params, edit)


# -- the runners ---------------------------------------------------------------------------


def _frozen(obs, params, end):
    return pipeline.compute_monthly(obs, params, end=end)


def _leg_runner(weight, annualisation, lag):
    def run(obs, params, end):
        legs = [{"weight": weight, "annualisation": annualisation, "lag": lag}]
        return pipeline.compute_monthly(obs, _with_legs(params, legs), end=end)

    return run


_RUNNERS = {
    "growth_6m": _leg_runner(1.0, 2.0, 6),
}


def run_variant(variant_id, obs, params, *, end):
    """The frame of ``compute_monthly`` for one pre-registered variant, or a ``NotRun`` marker.

    ``params`` is never edited. The frozen ids all run the frozen configuration. ``end`` is
    the history end (the last complete month of the frozen run), used for every variant so
    that spans are comparable.
    """
    if variant_id not in VARIANT_IDS:
        raise ValueError(f"{variant_id!r} is not a pre-registered variant id")
    if variant_id in FROZEN_IDS:
        return _frozen(obs, params, end)
    if variant_id not in _RUNNERS:
        raise NotImplementedError(f"{variant_id!r} is not implemented yet")
    return _RUNNERS[variant_id](obs, params, end)


# -- comparison metrics ---------------------------------------------------------------------


def own_from_for(variant_id, prereg=None):
    """The first month of the variant's own span: ``None`` for the first scored month, else ``YYYY-MM``.

    The default is the first month of the pre-registered print span (``meta.print_span``).
    """
    if variant_id in OWN_FROM_OVERRIDES:
        return OWN_FROM_OVERRIDES[variant_id]
    prereg = _PREREG if prereg is None else prereg
    return prereg["meta"]["print_span"].split(" ")[0]


def _print_mask(frame, own_from, *, frozen=False):
    if frozen:
        return frame["official"].to_numpy(dtype=bool)
    mask = frame["score"].notna().to_numpy()
    if own_from is not None:
        mask = mask & np.asarray(frame.index >= pd.Period(own_from, freq="M"))
    return mask


def _describe(frame, mask, edges, expected):
    n = int(mask.sum())
    if n == 0:
        return {"N": 0, "first": None, "last": None, "band_shares": None, "tv_distance": None, "r_z1_z2": None}
    index = frame.index[mask]
    score = frame["score"].to_numpy(dtype=float)[mask]
    try:
        r = pearson(frame["z1"].to_numpy(dtype=float)[mask], frame["z2"].to_numpy(dtype=float)[mask])
    except ValueError:
        r = None
    shares = band_shares(score, edges)
    return {
        "N": n,
        "first": str(index[0]),
        "last": str(index[-1]),
        "band_shares": [float(v) for v in shares],
        "tv_distance": float(tv_distance(shares, expected)),
        "r_z1_z2": r,
    }


def variant_metrics(variant_frame, frozen_frame, prereg, *, own_from=DEFAULT_OWN_FROM):
    """The pre-registered metrics of one variant against the frozen run.

    ``common`` holds the metrics on the months common with the frozen run (the frozen run's
    official prints that the variant also scores from ``own_from``), the frozen run's own
    band shares, ``tv_distance`` and ``r_z1_z2`` on the same months, the mean and maximum
    absolute headline difference and the share of common months in a different band. ``own``
    holds the variant's metrics on its own span (its scored months from ``own_from``; the
    first scored month when ``own_from`` is None). N is stated in each block.
    """
    if not variant_frame.index.equals(frozen_frame.index):
        raise ValueError("the variant and the frozen frame must cover the same months")
    if own_from == DEFAULT_OWN_FROM:
        own_from = prereg["meta"]["print_span"].split(" ")[0]
    edges = prereg["expected_band_shares"]["edges"]
    expected = prereg["expected_band_shares"]["shares"]
    own_mask = _print_mask(variant_frame, own_from)
    frozen_mask = _print_mask(frozen_frame, None, frozen=True)
    common = own_mask & frozen_mask
    result = {
        "own_from": own_from,
        "own": _describe(variant_frame, own_mask, edges, expected),
        "common": _describe(variant_frame, common, edges, expected),
    }
    on_common = result["common"]
    frozen_on_common = _describe(frozen_frame, common, edges, expected)
    on_common["frozen_band_shares"] = frozen_on_common["band_shares"]
    on_common["frozen_tv_distance"] = frozen_on_common["tv_distance"]
    on_common["frozen_r_z1_z2"] = frozen_on_common["r_z1_z2"]
    if on_common["N"] == 0:
        on_common.update(mean_abs_diff=None, max_abs_diff=None, share_different_band=None)
        return result
    a = variant_frame["score"].to_numpy(dtype=float)[common]
    b = frozen_frame["score"].to_numpy(dtype=float)[common]
    diff = np.abs(a - b)
    different = band_index(a, edges) != band_index(b, edges)
    on_common["mean_abs_diff"] = float(diff.mean())
    on_common["max_abs_diff"] = float(diff.max())
    on_common["share_different_band"] = float(different.mean())
    return result


def frozen_metrics(frozen_frame, prereg):
    """The frozen run's own metrics over its official print months (N stated)."""
    edges = prereg["expected_band_shares"]["edges"]
    expected = prereg["expected_band_shares"]["shares"]
    return _describe(frozen_frame, _print_mask(frozen_frame, None, frozen=True), edges, expected)


def variant_entry(variant_id, obs, params, frozen_frame, prereg, *, end, cell):
    """The results entry of one pre-registered variant (what ``02_variants.json`` records).

    A frozen id points at the frozen run; every other id has its metrics on the common months
    and on its own span, or a not-run marker with the reason. ``cell`` is the notebook cell
    that produced it. Nothing here adopts a variant (D-05).
    """
    grid = {entry["id"]: entry for entry in prereg["variants"]["grid"]}[variant_id]
    entry = {
        "family": grid["family"],
        "frozen": bool(grid["frozen"]),
        "definition": grid["definition"],
        "cell": cell,
    }
    if grid["frozen"]:
        entry.update(status="frozen_run", points_to="frozen")
        return entry
    entry["note"] = VARIANT_NOTES.get(variant_id, "")
    out = run_variant(variant_id, obs, params, end=end)
    if isinstance(out, NotRun):
        entry.update(status="not_run", reason=out.reason)
        return entry
    scored = out.index[out["score"].notna().to_numpy()]
    entry.update(
        status="run",
        first_scored=str(scored[0]) if len(scored) else None,
        last_scored=str(scored[-1]) if len(scored) else None,
    )
    entry.update(variant_metrics(out, frozen_frame, prereg, own_from=own_from_for(variant_id, prereg)))
    return entry
