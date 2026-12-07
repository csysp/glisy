"""GLI v1.0 pipeline: native-frequency observations in, every stage out (pure).

Ported unchanged from the frozen research copy (research/phase1/liqindex) per D-06; the
research copy and tests/oracle are the independent checks of this code.

``compute_monthly`` is the only path from observations to prints; a print is the last
row of the frame it returns for observations that end at that month (D-16, RI-1).
``score_from_signals`` runs the same stage-one and stage-two kernels on pillar signals
alone, so research that needs only the standardisation (the G2 surrogates and the
calibration) goes through the real code. Both call the same private ``_standardise``.

The stage kernels are keyword arguments (``stage_one_fn``, ``stage_two_fn``) so research
variants can substitute a stage without editing this package.

Output columns (``stage_columns(params)``; ``STAGE_COLUMNS`` is the list for GLI v1.0
without the per-input ``agg.<input id>`` columns, which come from the methodology file):

    agg.<input id>   monthly value of each input, native units
    D F R M          levels in US dollars (D is the synthetic dollar index)
    g.F g.R g.M g.D growth of each level
    x1 x2 x3         pillar signals
    for months whose window of ``normalisation.window`` months ending at t (t included)
    is complete for all three signals (a window with a missing value gives no print and
    is never shortened):
    z1 z2 z3 med1.. mad1.. mad_zero1..   pillar z at t and its window yardstick
    C medC madC Z mad_zeroC               composite at t and its yardstick
    score sub1 sub2 sub3 band display     headline, pillar sub-scores, band, one decimal
    official                              score exists, period >= calendar.first_print and not in calendar.warmup_months
    C_<v> medC_<v> madC_<v> Z_<v> score_<v> band_<v>   each weights.variants entry
    weight_sensitive                      the base and variant bands are not all equal
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd

from . import stages

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}

_PILLARS = ("1", "2", "3")
_VARIANTS_V1 = ("w45_35_20", "equal")


def _columns(agg_columns, variants, with_variants):
    cols = list(agg_columns)
    cols += ["D", "F", "R", "M", "g.F", "g.R", "g.M", "g.D", "x1", "x2", "x3"]
    for stem in ("z", "med", "mad", "mad_zero"):
        cols += [f"{stem}{i}" for i in _PILLARS]
    cols += ["C", "medC", "madC", "Z", "mad_zeroC", "score", "sub1", "sub2", "sub3", "band", "display", "official"]
    if with_variants:
        for v in variants:
            cols += [f"C_{v}", f"medC_{v}", f"madC_{v}", f"Z_{v}", f"score_{v}", f"band_{v}"]
        cols.append("weight_sensitive")
    return cols


STAGE_COLUMNS = _columns([], _VARIANTS_V1, True)


def _variant_weights(params):
    """The ``weights.variants`` entries that are weight lists (the table also holds a prose rule)."""
    return {k: v for k, v in params["weights"].get("variants", {}).items() if isinstance(v, list)}


def stage_columns(params, *, weights_variants=True):
    """Ordered output columns of ``compute_monthly`` for ``params``."""
    agg = [f"agg.{name}" for name in params["inputs"]]
    return _columns(agg, list(_variant_weights(params)), weights_variants)


def _norm(params):
    norm = params["normalisation"]
    if norm.get("method") != "robust_z":
        raise NotImplementedError(f"normalisation.method {norm.get('method')!r} is not implemented")
    if not params["calendar"].get("window_includes_t", True):
        raise NotImplementedError("GLI v1.0 windows include month t (calendar.window_includes_t)")
    return norm


def _standardise(x, *, window, mad_scale, clip, weight_sets, stage_one_fn, stage_two_fn):
    """Stage one and stage two for every complete window of ``x`` (T, 3).

    Returns a dict for the ``n = T - window + 1`` windows ending at rows ``window - 1``
    to ``T - 1``: ``complete`` (n,), ``z_t``, ``med``, ``mad`` and ``mad_zero`` (n, 3),
    and ``two[name]`` with ``C_t``, ``medC``, ``madC``, ``Z`` and ``mad_zero`` (n,) for
    each weight set. Windows with a missing value are not scored (NaN, flags False).
    """
    x = np.asarray(x, dtype=float)
    n = x.shape[0] - window + 1
    if n < 1:
        n = 0
    out: dict[str, Any] = {
        "complete": np.zeros(n, dtype=bool),
        "z_t": np.full((n, 3), np.nan),
        "med": np.full((n, 3), np.nan),
        "mad": np.full((n, 3), np.nan),
        "mad_zero": np.zeros((n, 3), dtype=bool),
        "two": {
            name: {
                "C_t": np.full(n, np.nan),
                "medC": np.full(n, np.nan),
                "madC": np.full(n, np.nan),
                "Z": np.full(n, np.nan),
                "mad_zero": np.zeros(n, dtype=bool),
            }
            for name in weight_sets
        },
    }
    if n == 0:
        return out
    windows = np.moveaxis(np.lib.stride_tricks.sliding_window_view(x, window, axis=0), 2, 1)  # (n, W, 3)
    complete = ~np.isnan(windows).any(axis=(1, 2))
    out["complete"] = complete
    if not complete.any():
        return out
    first = stage_one_fn(windows[complete], mad_scale=mad_scale, clip=clip)
    out["z_t"][complete] = first.z[:, -1, :]
    out["med"][complete] = first.med
    out["mad"][complete] = first.mad
    out["mad_zero"][complete] = first.mad_zero
    for name, weights in weight_sets.items():
        second = stage_two_fn(first.z, weights, mad_scale=mad_scale, clip=clip)
        target = out["two"][name]
        target["C_t"][complete] = second.C_t
        target["medC"][complete] = second.medC
        target["madC"][complete] = second.madC
        target["Z"][complete] = second.Z
        target["mad_zero"][complete] = second.mad_zero
    return out


def _place(values, total, window):
    """Full-length array with ``values`` at rows ``window - 1`` onward, NaN before."""
    values = np.asarray(values)
    if values.dtype == bool:
        full = np.zeros((total,) + values.shape[1:], dtype=bool)
    else:
        full = np.full((total,) + values.shape[1:], np.nan)
    if values.shape[0]:
        full[window - 1 :] = values
    return full


def compute_monthly(
    obs,
    params,
    *,
    end,
    weights_variants=True,
    stage_one_fn=stages.stage_one,
    stage_two_fn=stages.stage_two,
    dollar_source="h10",
):
    """One row per month from ``calendar.inputs_start`` to ``end`` with every stage.

    ``obs`` is the long frame ``series_id, obs_date, value`` of native-frequency
    observations (``liqio.inputs.load_observations`` shape). See the module docstring for
    the columns. ``weights_variants=False`` leaves out the weight-variant columns.
    """
    norm = _norm(params)
    window = norm["window"]
    mad_scale, clip = norm["mad_scale"], norm["clip"]
    edges, names = params["bands"]["edges"], params["bands"]["names"]

    monthly = stages.aggregate_inputs(obs, params, end=end)
    d_monthly = stages.dollar_index_monthly(obs, params, end=end, source=dollar_source)
    levels = stages.aggregate_levels(monthly, d_monthly, params)
    g = stages.growth(levels, params["growth"]["legs"])
    x = stages.pillar_signals(g, params)
    index = monthly.index
    total = len(index)

    weight_sets = {"base": params["weights"]["base"]}
    variants = _variant_weights(params) if weights_variants else {}
    for name, weights in variants.items():
        weight_sets[name] = weights

    res = _standardise(
        x.to_numpy(),
        window=window,
        mad_scale=mad_scale,
        clip=clip,
        weight_sets=weight_sets,
        stage_one_fn=stage_one_fn,
        stage_two_fn=stage_two_fn,
    )

    cols = {f"agg.{name}": monthly[name] for name in monthly.columns}
    cols["D"] = levels["D"]
    for name in ("F", "R", "M"):
        cols[name] = levels[name]
    for name in ("F", "R", "M", "D"):
        cols[f"g.{name}"] = g[f"g.{name}"]
    for name in ("x1", "x2", "x3"):
        cols[name] = x[name]

    z_t = _place(res["z_t"], total, window)
    med = _place(res["med"], total, window)
    mad = _place(res["mad"], total, window)
    mad_zero = _place(res["mad_zero"], total, window)
    for i in range(3):
        cols[f"z{i + 1}"] = z_t[:, i]
    for i in range(3):
        cols[f"med{i + 1}"] = med[:, i]
    for i in range(3):
        cols[f"mad{i + 1}"] = mad[:, i]
    for i in range(3):
        cols[f"mad_zero{i + 1}"] = mad_zero[:, i]

    base = res["two"]["base"]
    cols["C"] = _place(base["C_t"], total, window)
    cols["medC"] = _place(base["medC"], total, window)
    cols["madC"] = _place(base["madC"], total, window)
    Z = _place(base["Z"], total, window)
    cols["Z"] = Z
    cols["mad_zeroC"] = _place(base["mad_zero"], total, window)
    score = stages.headline(Z)
    cols["score"] = score
    for i in range(3):
        cols[f"sub{i + 1}"] = stages.subscore(z_t[:, i])
    band_idx = {"base": stages.band_index_of(score, edges)}
    cols["band"] = [stages.band_of(s, edges, names) for s in score]
    cols["display"] = [stages.display_score(s) for s in score]
    first_print = stages.to_period(params["calendar"]["first_print"])
    warmup = {stages.to_period(m) for m in params["calendar"].get("warmup_months", [])}
    cols["official"] = np.array([p >= first_print and p not in warmup for p in index], dtype=bool) & ~np.isnan(score)

    for name in variants:
        two = res["two"][name]
        Zv = _place(two["Z"], total, window)
        sv = stages.headline(Zv)
        cols[f"C_{name}"] = _place(two["C_t"], total, window)
        cols[f"medC_{name}"] = _place(two["medC"], total, window)
        cols[f"madC_{name}"] = _place(two["madC"], total, window)
        cols[f"Z_{name}"] = Zv
        cols[f"score_{name}"] = sv
        cols[f"band_{name}"] = [stages.band_of(s, edges, names) for s in sv]
        band_idx[name] = stages.band_index_of(sv, edges)
    if weights_variants:
        stacked = np.vstack(list(band_idx.values()))
        cols["weight_sensitive"] = (stacked != stacked[0]).any(axis=0) & (stacked >= 0).all(axis=0)

    frame = pd.DataFrame(cols, index=index)
    return frame[stage_columns(params, weights_variants=weights_variants)]


def score_from_signals(
    x,
    params,
    *,
    weights=None,
    window=None,
    stage_one_fn=stages.stage_one,
    stage_two_fn=stages.stage_two,
):
    """The same stage-one and stage-two kernels on pillar signals ``x`` of shape (T, 3).

    Returns arrays for the ``T - window + 1`` windows ending at rows ``window - 1`` to
    ``T - 1`` (window defaults to ``normalisation.window``, weights to ``weights.base``):
    ``score`` and ``Z`` (n,), ``z_t`` (n, 3), ``band_index`` (n,) int (-1 when the window
    is incomplete), ``mad_zero`` (n, 3) and ``mad_zero_C`` (n,). A window with a missing
    value is not scored (NaN).
    """
    norm = _norm(params)
    window = norm["window"] if window is None else window
    weights = params["weights"]["base"] if weights is None else weights
    arr = x.to_numpy(dtype=float) if hasattr(x, "to_numpy") else np.asarray(x, dtype=float)
    res = _standardise(
        arr,
        window=window,
        mad_scale=norm["mad_scale"],
        clip=norm["clip"],
        weight_sets={"w": weights},
        stage_one_fn=stage_one_fn,
        stage_two_fn=stage_two_fn,
    )
    two = res["two"]["w"]
    score = stages.headline(two["Z"])
    return {
        "score": score,
        "Z": two["Z"],
        "z_t": res["z_t"],
        "band_index": stages.band_index_of(score, params["bands"]["edges"]),
        "mad_zero": res["mad_zero"],
        "mad_zero_C": two["mad_zero"],
    }


def _last_day(month: str) -> date:
    year, mon = int(month[:4]), int(month[5:7])
    first_next = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return first_next - timedelta(days=1)


def _completeness_index(obs, params):
    """What ``is_complete`` needs from ``obs``, computed once: per-input dates and per-member newest dates."""
    by_series = {sid: g for sid, g in obs[["series_id", "obs_date"]].groupby("series_id")}

    def dates(series_id):
        sub = by_series.get(series_id)
        return [] if sub is None else sorted(sub["obs_date"].tolist())

    native_months = {}
    avg_dates = {}
    for name, spec in params["inputs"].items():
        listed = dates(spec["series_id"])
        if spec["agg"] == "native":
            native_months[name] = {d[:7] for d in listed}
        else:
            avg_dates[name] = (set(listed), listed[-1] if listed else "", spec["observation_weekday"])
    member_latest = {}
    for member in params["dollar_index"]["members"]:
        listed = dates(member["series_id"])
        member_latest[member["series_id"]] = listed[-1] if listed else ""
    return native_months, avg_dates, member_latest


def is_complete(obs, params, month, *, index=None) -> bool:
    """Whether ``month`` (``"YYYY-MM"`` or a Period) is complete under ``aggregation.history_end_rule``.

    A month M is complete when every native input has a value in M, every avg input has an
    observation dated after M or on M's last occurrence of its observation weekday, and every
    dollar-index member has an observation dated after M. ``index`` is the precomputed
    ``_completeness_index(obs, params)`` (``last_complete_month`` passes it to avoid recomputing it
    for every month); it never changes the result.
    """
    native_months, avg_dates, member_latest = _completeness_index(obs, params) if index is None else index
    key = str(month)
    last_day = _last_day(key).isoformat()
    ok = all(key in months for months in native_months.values())
    if ok:
        for have, newest, weekday in avg_dates.values():
            target = _WEEKDAYS[weekday]
            day = _last_day(key)
            while day.weekday() != target:
                day -= timedelta(days=1)
            if not (newest > last_day or day.isoformat() in have):
                ok = False
                break
    if ok:
        ok = all(newest > last_day for newest in member_latest.values())
    return ok


def last_complete_month(obs, params):
    """The last complete month ``"YYYY-MM"`` under ``aggregation.history_end_rule``.

    A month M is complete when every native input has a value in M, every avg input has
    an observation dated after M or on M's last occurrence of its observation weekday,
    and every dollar-index member has an observation dated after M. Returns the greatest
    such month from ``inputs_start`` on; raises ``ValueError`` when there is none.
    """
    start = params["calendar"]["inputs_start"]
    index = _completeness_index(obs, params)
    native_months, avg_dates, _member_latest = index

    latest = max(
        [m for months in native_months.values() for m in months]
        + [max(s[1][:7] for s in avg_dates.values()) if avg_dates else start],
        default=start,
    )
    month = stages.to_period(latest)
    first = stages.to_period(start)
    while month >= first:
        key = str(month)
        if is_complete(obs, params, key, index=index):
            return key
        month -= 1
    raise ValueError("no complete month: the inputs never satisfy history_end_rule")
