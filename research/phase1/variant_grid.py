"""The pre-registered variant grid of brief phase 1 (D-10), run beside the frozen index.

Research tooling, not the ``gli`` package (K36). Every variant is a *reported* alternative;
none is adopted (D-05). A variant replaces a stage function, edits a deep copy of the
methodology parameters or transforms a copy of the observations, inside this module only
(D-16): ``liqindex``, ``methodology/`` and ``preregistered.toml`` are never written, and
the ``params`` and ``obs`` passed in are never changed.

Public interface:

    VARIANT_IDS                                   the ids of ``[[variants.grid]]``, in file order
    run_variant(variant_id, obs, params, *, end)  the variant's monthly frame (same columns as
                                                  ``compute_monthly``) or a ``NotRun`` marker
    variant_metrics(variant_frame, frozen_frame, prereg)
                                                  the pre-registered comparison metrics

What "print months" means here. A variant's *own span* is every month with a score, except
a month listed in ``calendar.warmup_months`` that is the variant's first scored month (the
frozen run's first window, 2013-12, is a warm-up row and not a print; a variant with a
shorter window has prints before 2014-01). The frozen run's own span is therefore its
official prints. *Common months* are the months that are print months of both. Every
statistic carries its N.
"""

from __future__ import annotations

import copy
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import g2stats
from liqindex import pipeline, stages

REPO_ROOT = Path(__file__).resolve().parents[2]
PREREGISTERED = REPO_ROOT / "research" / "phase1" / "preregistered.toml"
FROZEN_ID = "norm_robust_z"


def load_prereg(path=PREREGISTERED) -> dict:
    """The parsed pre-registered rules file (read only)."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


_PREREG = load_prereg()
GRID = tuple(_PREREG["variants"]["grid"])
VARIANT_IDS = tuple(entry["id"] for entry in GRID)
FROZEN_IDS = tuple(entry["id"] for entry in GRID if entry["frozen"])
FAMILIES = tuple(dict.fromkeys(entry["family"] for entry in GRID))


@dataclass(frozen=True)
class NotRun:
    """A variant that could not run, with the reason; reported, never hidden."""

    variant_id: str
    reason: str


# -- parameter-only variants (a deep copy of the methodology parameters) ----------------

# (weight, annualisation, lag) of each single-leg growth variant, as in the pre-registered
# definitions; tests compare these tuples with the definition text of the grid.
GROWTH_LEGS = {
    "growth_6m": ((1.0, 2.0, 6),),
    "growth_12m": ((1.0, 1.0, 12),),
    "growth_3m": ((1.0, 4.0, 3),),
}


def _legs(spec):
    return [{"weight": w, "annualisation": a, "lag": lag} for w, a, lag in spec]


def variant_params(variant_id, params):
    """A deep copy of ``params`` with the variant's parameter edit applied (never the original)."""
    edited = copy.deepcopy(params)
    if variant_id in GROWTH_LEGS:
        edited["growth"]["legs"] = _legs(GROWTH_LEGS[variant_id])
    elif variant_id in FROZEN_IDS:
        pass
    else:
        raise NotImplementedError(f"{variant_id}: no parameter edit")
    return edited


# -- the frame and its comparison ---------------------------------------------------------


def _finish(frame, variant_id, params):
    frame.attrs["variant_id"] = variant_id
    frame.attrs["warmup_months"] = list(params["calendar"].get("warmup_months", []))
    return frame


def _frozen_run(obs, params, end):
    return pipeline.compute_monthly(obs, copy.deepcopy(params), end=end)


def _growth_run(variant_id):
    def run(obs, params, end):
        return pipeline.compute_monthly(obs, variant_params(variant_id, params), end=end)

    return run


_RUNNERS = {variant_id: _frozen_run for variant_id in FROZEN_IDS}
_RUNNERS["growth_6m"] = _growth_run("growth_6m")


def run_variant(variant_id, obs, params, *, end):
    """The monthly frame of ``variant_id`` (columns of ``compute_monthly``), or a ``NotRun``.

    ``params`` and ``obs`` are not changed. Frozen ids return the frozen run.
    """
    if variant_id not in VARIANT_IDS:
        raise KeyError(f"{variant_id!r} is not a pre-registered variant id")
    runner = _RUNNERS.get(variant_id)
    if runner is None:
        raise NotImplementedError(f"{variant_id}: runner not written")
    result = runner(obs, params, end)
    if isinstance(result, NotRun):
        return result
    return _finish(result, variant_id, params)


# -- metrics ------------------------------------------------------------------------------


def print_mask(frame, warmup=None):
    """Boolean array over ``frame.index``: the print months of the frame (see the module docstring)."""
    scored = frame["score"].notna().to_numpy()
    mask = scored.copy()
    if scored.any():
        first = int(np.flatnonzero(scored)[0])
        warm = frame.attrs.get("warmup_months", ()) if warmup is None else warmup
        if str(frame.index[first]) in set(warm):
            mask[first] = False
    return mask


def _r(a, b):
    if len(a) < 2:
        return None
    try:
        return g2stats.pearson(a, b)
    except ValueError:
        return None


def _stats(frame, prereg):
    """N, first and last month, band shares, tv_distance and r(z1, z2) of the rows of ``frame``."""
    n = len(frame)
    if n == 0:
        return {"n": 0, "first": None, "last": None, "band_shares": None, "tv_distance": None, "r_z1_z2": None}
    expected = prereg["expected_band_shares"]
    shares = g2stats.band_shares(frame["score"].to_numpy(float), expected["edges"])
    return {
        "n": int(n),
        "first": str(frame.index[0]),
        "last": str(frame.index[-1]),
        "band_shares": [float(v) for v in shares],
        "tv_distance": g2stats.tv_distance(shares, expected["shares"]),
        "r_z1_z2": _r(frame["z1"].to_numpy(float), frame["z2"].to_numpy(float)),
    }


def frozen_metrics(frozen_frame, prereg):
    """The frozen run on its own span (its official prints)."""
    return _stats(frozen_frame.loc[print_mask(frozen_frame)], prereg)


def variant_metrics(variant_frame, frozen_frame, prereg):
    """The pre-registered comparison of a variant with the frozen run.

    ``own_span``: the variant's statistics on its own print months. ``common_months``: the
    variant's and the frozen run's statistics on the months that are print months of both,
    the mean and maximum absolute headline difference (score points) and the share of
    those months in a different band (edges from ``[expected_band_shares]``, lower-inclusive).
    """
    own = variant_frame.loc[print_mask(variant_frame)]
    ref = frozen_frame.loc[print_mask(frozen_frame)]
    common = own.index.intersection(ref.index)
    v, f = own.loc[common], ref.loc[common]
    block = {"n": int(len(common)), "variant": _stats(v, prereg), "frozen": _stats(f, prereg)}
    if len(common):
        diff = np.abs(v["score"].to_numpy(float) - f["score"].to_numpy(float))
        edges = prereg["expected_band_shares"]["edges"]
        differs = g2stats.band_index(v["score"].to_numpy(float), edges) != g2stats.band_index(
            f["score"].to_numpy(float), edges
        )
        block.update(
            mean_abs_headline_diff=float(diff.mean()),
            max_abs_headline_diff=float(diff.max()),
            share_band_differs=float(differs.mean()),
        )
    else:
        block.update(mean_abs_headline_diff=None, max_abs_headline_diff=None, share_band_differs=None)
    return {"own_span": _stats(own, prereg), "common_months": block}


# -- the table the notebook records -------------------------------------------------------

# Where the pre-registered definition leaves a detail open, the reading used here (reported
# with the variant, never adopted).
VARIANT_NOTES = {
    "growth_6m": "single leg (1.0, 2, 6) on a deep copy of the growth parameters",
}


def grid_spec(variant_id):
    return next(entry for entry in GRID if entry["id"] == variant_id)


def grid_entry(variant_id, obs, params, prereg, *, end, frozen_frame, cell):
    """One row of the variant table: definition, reading, status and metrics (never adopted)."""
    spec = grid_spec(variant_id)
    entry = {
        "id": variant_id,
        "family": spec["family"],
        "frozen": bool(spec["frozen"]),
        "adopted": False,
        "definition": spec["definition"],
        "note": VARIANT_NOTES.get(variant_id, ""),
        "cell": cell,
    }
    if spec["frozen"]:
        entry.update(status="frozen_run", points_to="frozen", metrics=None, reason=None)
        return entry
    result = run_variant(variant_id, obs, params, end=end)
    if isinstance(result, NotRun):
        entry.update(status="not_run", points_to=None, metrics=None, reason=result.reason)
        return entry
    entry.update(status="run", points_to=None, metrics=variant_metrics(result, frozen_frame, prereg), reason=None)
    return entry


def run_family(family, obs, params, prereg, *, end, frozen_frame, cell, only=None):
    """``{variant id: entry}`` for every grid id of ``family`` (or just ``only``), in grid order."""
    return {
        spec["id"]: grid_entry(spec["id"], obs, params, prereg, end=end, frozen_frame=frozen_frame, cell=cell)
        for spec in GRID
        if spec["family"] == family and (only is None or spec["id"] in only)
    }


def _fmt(value, spec):
    return "-" if value is None else format(value, spec)


def _shares(stats):
    return "/".join(f"{100 * s:.0f}" for s in stats["band_shares"]) if stats["band_shares"] else "-"


def format_family(entries, frozen_stats):
    """A fixed-width text table of the entries (deterministic; no timings)."""
    lines = [
        f"{'id':<26}{'own N':>6} {'first':<8}{'last':<8}{'tv':>7}{'r12':>7}"
        f"{'common N':>9}{'mean|d|':>9}{'max|d|':>8}{'band chg':>9}   band shares (Cr/Ti/Ne/Ex/Ab, %)",
        f"{'frozen (reference)':<26}{frozen_stats['n']:>6} {frozen_stats['first']:<8}{frozen_stats['last']:<8}"
        f"{_fmt(frozen_stats['tv_distance'], '.3f'):>7}{_fmt(frozen_stats['r_z1_z2'], '.3f'):>7}"
        f"{'':>9}{'':>9}{'':>8}{'':>9}   {_shares(frozen_stats)}",
    ]
    for variant_id, entry in entries.items():
        if entry["status"] == "frozen_run":
            lines.append(f"{variant_id:<26}  is the frozen run")
        elif entry["status"] == "not_run":
            lines.append(f"{variant_id:<26}  NOT RUN: {entry['reason']}")
        else:
            own, com = entry["metrics"]["own_span"], entry["metrics"]["common_months"]
            chg = None if com["share_band_differs"] is None else 100 * com["share_band_differs"]
            lines.append(
                f"{variant_id:<26}{own['n']:>6} {_fmt(own['first'], ''):<8}{_fmt(own['last'], ''):<8}"
                f"{_fmt(own['tv_distance'], '.3f'):>7}{_fmt(own['r_z1_z2'], '.3f'):>7}"
                f"{com['n']:>9}{_fmt(com['mean_abs_headline_diff'], '.2f'):>9}"
                f"{_fmt(com['max_abs_headline_diff'], '.2f'):>8}{_fmt(chg, '.1f'):>8}%"
                f"   {_shares(own)}"
            )
    return "\n".join(lines)
