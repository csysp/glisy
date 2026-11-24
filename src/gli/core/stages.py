"""GLI v1.0 stage functions (pure; pandas and numpy only).

Ported unchanged from the frozen research copy (research/phase1/liqindex) per D-06; the
research copy and tests/oracle are the independent checks of this code.

One function per stage of the formula, in the order the pipeline calls them:

    aggregate_inputs, dollar_index_monthly   native observations -> monthly values
    aggregate_levels                         monthly values -> F, R, M, D in US dollars
    growth                                   levels -> g per aggregate
    pillar_signals                           g -> x1, x2, x3
    apply_yardstick                          the one place a robust z is formed and clipped
    stage_one                                per-pillar robust z over each 120-month window
    stage_two                                composite C over the window, then Z
    headline, subscore, band_of, display_score

Every parameter is read from the methodology dict passed in (``params``); the only
numbers written here are the definitional ones of the score mapping (100, 0.5 and
the square root of 2 in the normal-CDF form of the headline).

Conventions pinned by RESEARCH 4.2 and 4.3 and the methodology file:

* every monthly index is a ``pandas.PeriodIndex`` with freq ``M`` (complete, no gaps);
* a missing value stays missing: no forward fill, no interpolation;
* median of an even-length window is the mean of the two middle values; MAD is the
  median of absolute deviations from the window median, scaled after;
* a window with MAD 0 gives z = 0 and a ``mad_zero`` flag;
* the normal CDF is ``math.erf``; there is no scipy here.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_EVEN, Decimal
from typing import NamedTuple

import numpy as np
import pandas as pd

_SQRT2 = math.sqrt(2.0)


# -- calendar helpers -------------------------------------------------------------


def to_period(value) -> pd.Period:
    """A ``Period`` of freq M from ``"YYYY-MM"`` text or a Period."""
    return pd.Period(value, freq="M")


def month_index(params, end) -> pd.PeriodIndex:
    """Complete monthly index from ``calendar.inputs_start`` to ``end`` inclusive."""
    start = to_period(params["calendar"]["inputs_start"])
    stop = to_period(end)
    if stop < start:
        raise ValueError(f"end {stop} is before inputs_start {start}")
    return pd.period_range(start=start, end=stop, freq="M")


def _month_keys(index: pd.PeriodIndex) -> list[str]:
    return [str(p) for p in index]


def _month_of(dates: pd.Series | pd.Index):
    """``YYYY-MM`` text of ISO dates (``YYYY-MM-DD``) or month stamps (``YYYY-MM``)."""
    return dates.str.slice(0, 7)


# -- stage 0: native observations to monthly values -------------------------------


def aggregate_inputs(obs, params, *, end) -> pd.DataFrame:
    """Monthly value of every ``[inputs]`` series, in native units.

    ``agg = "avg"``: arithmetic mean of the observations dated in the calendar month,
    missing when fewer than ``min_obs_per_month``. ``agg = "native"``: the month's own
    value. Observations before ``inputs_start`` (or after ``end``) are not used.
    """
    index = month_index(params, end)
    keys = _month_keys(index)
    columns = {}
    for name, spec in params["inputs"].items():
        sub = obs.loc[obs["series_id"] == spec["series_id"], ["obs_date", "value"]]
        sub = sub[sub["value"].notna()]
        values = sub["value"].astype(float)
        months = _month_of(sub["obs_date"]).to_numpy()
        stats = values.groupby(months).agg(["mean", "count", "last"])
        if spec["agg"] == "avg":
            counts = stats["count"].reindex(keys).fillna(0)
            result = stats["mean"].reindex(keys)
            result = result.where(counts >= spec["min_obs_per_month"])
        elif spec["agg"] == "native":
            if (stats["count"] > 1).any():
                raise ValueError(f"{name}: more than one value in a month for a native input")
            result = stats["last"].reindex(keys)
        else:
            raise ValueError(f"{name}: unknown agg {spec['agg']!r}")
        columns[name] = pd.Series(result.to_numpy(dtype=float), index=index)
    return pd.DataFrame(columns, index=index)


def _daily_dollar_index(obs, params, source: str) -> pd.Series:
    """Daily synthetic dollar index on the days where all six members are present."""
    di = params["dollar_index"]
    exponents = [(m["series_id"], m["exponent"]) for m in di["members"]]
    if source == "h10":
        needed = [sid for sid, _ in exponents]
        recipe = {sid: (sid, None) for sid in needed}
    elif source == "ecb":
        recipe = {m["series_id"]: (m["numerator"], m.get("denominator")) for m in di["ecb_members"]}
        needed = sorted({s for pair in recipe.values() for s in pair if s})
    else:
        raise ValueError(f"unknown dollar index source {source!r}")
    sub = obs.loc[obs["series_id"].isin(needed), ["series_id", "obs_date", "value"]]
    sub = sub[sub["value"].notna()]
    if sub.empty:
        return pd.Series([], index=pd.Index([], dtype="str"), dtype=float)
    wide = sub.pivot(index="obs_date", columns="series_id", values="value").reindex(columns=needed)
    rates = {}
    for sid, _ in exponents:
        numerator, denominator = recipe[sid]
        rate = wide[numerator] if denominator is None else wide[numerator] / wide[denominator]
        rates[sid] = rate
    frame = pd.DataFrame(rates).dropna()
    if (frame.to_numpy() <= 0).any():
        raise ValueError("a non-positive exchange rate cannot enter the dollar index")
    daily = np.full(len(frame), float(di["level_constant"]))
    for sid, exponent in exponents:
        daily = daily * frame[sid].to_numpy() ** exponent
    return pd.Series(daily, index=frame.index)


def dollar_index_monthly(obs, params, *, end, source="h10") -> pd.Series:
    """Monthly synthetic dollar index: mean of the daily index over the month's days.

    The daily index exists only on days where all six members are present (compute
    first, then average); a month with fewer than ``dollar_index.min_days_per_month``
    such days is missing. ``source="ecb"`` builds the six members from the ECB
    reference rates (the ``ecb_members`` recipe); H.10 and ECB days are never mixed.
    """
    index = month_index(params, end)
    keys = _month_keys(index)
    daily = _daily_dollar_index(obs, params, source)
    months = _month_of(daily.index).to_numpy()
    stats = daily.groupby(months).agg(["mean", "count"])
    counts = stats["count"].reindex(keys).fillna(0)
    result = stats["mean"].reindex(keys).where(counts >= params["dollar_index"]["min_days_per_month"])
    return pd.Series(result.to_numpy(dtype=float), index=index, name="D")


def aggregate_levels(monthly, d_monthly, params) -> pd.DataFrame:
    """F, R, M (US dollars) and D, in the order of ``[aggregates]``.

    ``level = sum over terms of sign * scale * value * k`` (k = 1 when absent), terms
    in listed order, so a missing term makes the level missing. ``D`` is the monthly
    synthetic dollar index.
    """
    index = monthly.index
    columns = {}
    for name, table in params["aggregates"].items():
        if not isinstance(table, dict):
            continue  # level_rule: prose
        if "terms" in table:
            total = None
            for term in table["terms"]:
                spec = params["inputs"][term["input"]]
                k = params["fx"]["k"][term["k"]]["value"] if "k" in term else 1.0
                piece = term["sign"] * spec["scale"] * monthly[term["input"]].to_numpy(dtype=float) * k
                total = piece if total is None else total + piece
            columns[name] = pd.Series(total, index=index)
        elif table.get("construction") == "dollar_index":
            columns[name] = pd.Series(d_monthly.reindex(index).to_numpy(dtype=float), index=index)
        else:
            raise ValueError(f"aggregates.{name}: neither terms nor a dollar_index construction")
    return pd.DataFrame(columns, index=index)


# -- stage 1: growth and pillar signals -------------------------------------------


def growth(levels, legs) -> pd.DataFrame:
    """``g.<name>`` columns: sum over legs of ``weight * annualisation * log(L_t / L_(t-lag))``.

    ``levels`` must have a complete monthly ``PeriodIndex`` so that ``shift`` counts
    calendar months; a missing level makes every growth that uses it missing.
    """
    index = levels.index
    if not isinstance(index, pd.PeriodIndex) or index.freqstr != "M":
        raise ValueError("levels must be indexed by a monthly PeriodIndex")
    if len(index) and (index[-1] - index[0]).n + 1 != len(index):
        raise ValueError("levels index has gaps; reindex to the complete monthly index first")
    columns = {}
    for name in levels.columns:
        level = levels[name].astype(float)
        if (level.dropna() <= 0).any():
            raise ValueError(f"{name}: a non-positive level has no logarithm")
        total = None
        for leg in legs:
            ratio = level / level.shift(leg["lag"])
            piece = leg["weight"] * leg["annualisation"] * np.log(ratio)
            total = piece if total is None else total + piece
        columns[f"g.{name}"] = total
    return pd.DataFrame(columns, index=index)


def pillar_signals(g, params) -> pd.DataFrame:
    """``x_i = sum over terms of weight * g(aggregate)``, terms in listed order."""
    columns = {}
    for name in params["pillars"]["order"]:
        total = None
        for term in params["pillars"][name]["terms"]:
            piece = term["weight"] * g[f"g.{term['aggregate']}"]
            total = piece if total is None else total + piece
        columns[name] = total
    return pd.DataFrame(columns, index=g.index)


# -- stage 2: two-stage robust z --------------------------------------------------


class StageOne(NamedTuple):
    z: np.ndarray  # (n, W, 3): every in-window z from that window's own median and MAD
    med: np.ndarray  # (n, 3)
    mad: np.ndarray  # (n, 3) unscaled MAD about the window median
    mad_zero: np.ndarray  # (n, 3) bool


class StageTwo(NamedTuple):
    C: np.ndarray  # (n, W): composite for every in-window month
    C_t: np.ndarray  # (n,): composite at the window's last month
    medC: np.ndarray  # (n,)
    madC: np.ndarray  # (n,)
    Z: np.ndarray  # (n,): clipped robust z of C(t) in its window
    mad_zero: np.ndarray  # (n,) bool


def _median_mad(values, axis):
    med = np.median(values, axis=axis)
    mad = np.median(np.abs(values - np.expand_dims(med, axis)), axis=axis)
    return med, mad


def apply_yardstick(values, med, mad, *, mad_scale, clip):
    """``z = clip((value - med) / (mad_scale * mad), -clip, clip)``, or 0 where ``mad == 0``.

    Returns ``(z, mad_zero)``. This is the single place where a robust z is formed and
    clipped: ``stage_one``, ``stage_two`` and the frozen-yardstick modes all call it.
    ``med`` and ``mad`` must broadcast against ``values``; ``mad_zero`` has the shape of
    ``mad``. A missing value stays missing.
    """
    values = np.asarray(values, dtype=float)
    med = np.asarray(med, dtype=float)
    mad = np.asarray(mad, dtype=float)
    mad_zero = mad == 0
    denominator = mad_scale * np.where(mad_zero, 1.0, mad)
    z = np.clip((values - med) / denominator, -clip, clip)
    z = np.where(mad_zero, 0.0, z)
    return z, mad_zero


def stage_one(windows, *, mad_scale, clip) -> StageOne:
    """Robust z of every in-window value of every pillar, window by window.

    ``windows`` has shape (n, W, 3): n windows of W months of the three pillar signals,
    each complete. Each window is scored with its own median and MAD, so the z of a
    month in an earlier window is never reused (RESEARCH 4.2).
    """
    windows = np.asarray(windows, dtype=float)
    med, mad = _median_mad(windows, axis=1)
    z, zero = apply_yardstick(windows, med[:, None, :], mad[:, None, :], mad_scale=mad_scale, clip=clip)
    return StageOne(z, med, mad, zero[:, 0, :])


def stage_two(z, weights, *, mad_scale, clip) -> StageTwo:
    """Composite and its robust z, from the clipped stage-one ``z`` of shape (n, W, 3).

    ``C(s) = w1 * z1(s) + w2 * z2(s) + w3 * z3(s)`` is summed left to right for every
    month of the window; ``Z`` is the clipped robust z of ``C(t)`` against the median
    and MAD of ``C`` over the same window (a weight variant has its own second stage).
    """
    z = np.asarray(z, dtype=float)
    if z.shape[-1] != len(weights):
        raise ValueError("one weight per pillar is required")
    C = weights[0] * z[..., 0]
    for i in range(1, len(weights)):
        C = C + weights[i] * z[..., i]
    C_t = C[:, -1]
    medC, madC = _median_mad(C, axis=1)
    Z, zero = apply_yardstick(C_t, medC, madC, mad_scale=mad_scale, clip=clip)
    return StageTwo(C, C_t, medC, madC, Z, zero)


# -- stage 3: score, bands, display -----------------------------------------------


def _normal_score(z):
    """``100 * 0.5 * (1 + erf(z / sqrt(2)))`` element by element with ``math.erf``."""
    arr = np.asarray(z, dtype=float)
    flat = [100.0 * 0.5 * (1.0 + math.erf(float(v) / _SQRT2)) for v in arr.ravel()]
    out = np.array(flat, dtype=float).reshape(arr.shape)
    return float(out) if out.ndim == 0 else out


def headline(Z):
    """The 0 to 100 headline of a second-stage ``Z`` (full precision, never rounded here)."""
    return _normal_score(Z)


def subscore(z):
    """The 0 to 100 pillar sub-score of a pillar's ``z_i(t)``."""
    return _normal_score(z)


def band_index_of(score, edges):
    """Number of band edges at or below ``score`` (lower-inclusive); -1 when missing."""
    arr = np.asarray(score, dtype=float)
    edge = np.asarray(edges, dtype=float)
    index = (arr[..., None] >= edge).sum(axis=-1)
    index = np.where(np.isnan(arr), -1, index)
    return int(index) if index.ndim == 0 else index


def band_of(score, edges, names):
    """Band name of the unrounded ``score``; edges belong to the band above (lower-inclusive)."""
    index = band_index_of(score, edges)
    return None if index < 0 else names[index]


def display_score(score):
    """One-decimal headline text: half-even on the shortest round-trip decimal of ``score``."""
    value = float(score)
    if value != value:
        return None
    return str(Decimal(repr(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))
