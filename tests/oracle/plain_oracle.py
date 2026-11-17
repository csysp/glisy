"""Test oracle for the GLI formula: a second, independent reading of the written algorithm.

This is a TEST ORACLE, not a production implementation (D-19, PITFALLS C17,
ARCHITECTURE Anti-Pattern 1). It is the formula of RESEARCH 4.2 (the window-local
two-stage algorithm) and 4.3 (the numeric conventions) written a second time in plain
Python, from the methodology file schema and the design report only, so that golden
values are validated by something other than the code under test.

Rules it keeps:

* standard library only: no pandas, no numpy, nothing from research/phase1 (the
  formula package and the loaders). A guard test checks the imports both ways.
* it reads the same methodology TOML schema as methodology/gli-v1.0.toml (tables
  ``calendar``, ``inputs``, ``fx``, ``aggregates``, ``dollar_index``, ``growth``,
  ``pillars``, ``normalisation``, ``weights``, ``headline``, ``bands``); it does NOT
  check the file's hash (the hash check is the loader's job, tested elsewhere), so the
  toy methodology of the hand tier and GLI v1.0 go through the same code.
* it starts from native observations (long format: series_id, obs_date, value) and
  computes every stage, month by month, with plain loops.

Output vocabulary (``compute`` returns ``{month: {column: value}}``; a column is None
where the stage is missing for that month):

``agg.<input id>`` monthly value of each input in its native unit; ``D`` monthly
synthetic dollar index; ``F``, ``R``, ``M`` aggregate levels (sign * scale * value * k,
terms in listed order); ``g.F``, ``g.R``, ``g.M``, ``g.D`` growth; ``x1``..``x3``
pillar signals; ``z1``..``z3`` the pillar z at the print month (the diagonal);
``med1``..``med3`` and ``mad1``..``mad3`` the window median and the UNSCALED MAD (median
of absolute deviations from the window median; the scale constant is applied only
inside z and Z); ``mad_zero1``..``mad_zero3``; ``C``, ``medC``, ``madC`` (unscaled),
``Z``, ``mad_zeroC``; ``score``; ``sub1``..``sub3`` pillar subscores; ``band``;
``display`` (the one-decimal headline as a string); ``official``; the same six
second-stage columns for each weight variant, suffixed ``_<variant name>``
(``C_w45_35_20``, ``score_equal``, ...); ``weight_sensitive``.

A window must hold exactly ``normalisation.window`` consecutive months with every
pillar present: no short window, no interpolation, no forward fill.
"""

from __future__ import annotations

import csv
import math
import statistics
import tomllib
from decimal import ROUND_HALF_EVEN, Decimal


# -- loading ----------------------------------------------------------------------------


def load_params(path):
    """Parse a methodology TOML file (any file with the GLI v1.0 schema) with tomllib."""
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def read_long_csv(path):
    """Read ``series_id,obs_date,value`` rows as ``[(series_id, obs_date, float)]``; blank values are skipped."""
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh):
            text = (rec["value"] or "").strip()
            if text == "":
                continue
            rows.append((rec["series_id"], rec["obs_date"], float(text)))
    return rows


# -- months -----------------------------------------------------------------------------


def _month_index(text):
    """Integer month number of ``YYYY-MM`` or ``YYYY-MM-DD`` text."""
    return int(text[0:4]) * 12 + int(text[5:7]) - 1


def _month_label(index):
    return "%04d-%02d" % (index // 12, index % 12 + 1)


# -- observations to monthly values -----------------------------------------------------


def _group(rows, start, stop):
    """``{series_id: {month index: [(obs_date, value), ...]}}`` for months start..stop, each list in date order."""
    grouped = {}
    for series_id, obs_date, value in rows:
        month = _month_index(obs_date)
        if month < start or month > stop:
            continue  # before inputs_start nothing is used; after the end month nothing is needed
        grouped.setdefault(series_id, {}).setdefault(month, []).append((obs_date, value))
    for by_month in grouped.values():
        for obs in by_month.values():
            obs.sort()
    return grouped


def _input_monthly(obs, spec, name, month):
    """The monthly value of one input, or None when the month is missing."""
    values = obs.get(month, [])
    if spec["agg"] == "avg":
        if len(values) < spec["min_obs_per_month"]:
            return None
        total = 0.0
        for _, value in values:
            total = total + value
        return total / len(values)
    if spec["agg"] == "native":
        if not values:
            return None
        if len(values) > 1:
            raise ValueError("%s has %d values in %s; a native input has one per month" % (name, len(values), _month_label(month)))
        return values[0][1]
    raise ValueError("inputs.%s.agg must be avg or native" % name)


def _dollar_index_monthly(grouped, params, month):
    """Mean over the days of the month of D_daily = c * product(rate ** exponent), on days with every member present."""
    spec = params["dollar_index"]
    members = spec["members"]
    per_member = []
    for member in members:
        by_date = {}
        for obs_date, value in grouped.get(member["series_id"], {}).get(month, []):
            if obs_date in by_date:
                raise ValueError("%s has two values on %s" % (member["series_id"], obs_date))
            by_date[obs_date] = value
        per_member.append(by_date)
    days = sorted(set.intersection(*[set(d) for d in per_member])) if per_member else []
    if len(days) < spec["min_days_per_month"]:
        return None
    total = 0.0
    for day in days:
        daily = spec["level_constant"]
        for member, by_date in zip(members, per_member):
            daily = daily * (by_date[day] ** member["exponent"])
        total = total + daily
    return total / len(days)


def _levels(params, grouped, months):
    """``(agg, levels)``: monthly input values by input id, and aggregate levels by aggregate name."""
    inputs = params["inputs"]
    agg = {name: {} for name in inputs}
    for name, spec in inputs.items():
        obs = grouped.get(spec["series_id"], {})
        for month in months:
            agg[name][month] = _input_monthly(obs, spec, name, month)
    k_table = params["fx"]["k"]
    levels = {}
    for name, spec in params["aggregates"].items():
        if not isinstance(spec, dict):
            continue  # the level_rule text
        levels[name] = {}
        for month in months:
            if "terms" in spec:
                level = 0.0
                for term in spec["terms"]:
                    value = agg[term["input"]][month]
                    if value is None:
                        level = None
                        break
                    k = k_table[term["k"]]["value"] if "k" in term else 1.0
                    level = level + term["sign"] * inputs[term["input"]]["scale"] * value * k
                levels[name][month] = level
            elif spec.get("construction") == "dollar_index":
                levels[name][month] = _dollar_index_monthly(grouped, params, month)
            else:
                raise ValueError("aggregates.%s has neither terms nor a dollar_index construction" % name)
    return agg, levels


def _growth(params, level, month, growth_start):
    """g_t = sum over legs of weight * (annualisation * ln(L_t / L_t-lag)), or None when any level is missing."""
    if month < growth_start:
        return None
    now = level.get(month)
    if now is None:
        return None
    total = 0.0
    for leg in params["growth"]["legs"]:
        before = level.get(month - leg["lag"])
        if before is None:
            return None
        if now <= 0 or before <= 0:
            raise ValueError("non-positive level at %s; the log ratio is undefined" % _month_label(month))
        total = total + leg["weight"] * (leg["annualisation"] * math.log(now / before))
    return total


# -- standardisation, composite, score --------------------------------------------------


def _robust(values, mad_scale, clip):
    """Window median, unscaled MAD about that median, clipped z for every value, and the mad-zero flag."""
    med = statistics.median(values)  # even length: the mean of the two middle values
    mad = statistics.median([abs(v - med) for v in values])
    if mad == 0:
        return med, mad, [0.0] * len(values), True
    divisor = mad_scale * mad
    return med, mad, [max(-clip, min(clip, (v - med) / divisor)) for v in values], False


def _phi100(z):
    return 100 * 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _band(score, edges, names):
    """Lower-inclusive bands: an exact edge belongs to the band above it; taken from the unrounded score."""
    return names[sum(1 for edge in edges if score >= edge)]


def _display(score, decimals):
    quantum = Decimal(1).scaleb(-decimals)
    return str(Decimal(repr(score)).quantize(quantum, rounding=ROUND_HALF_EVEN))


def score_from_signals(x_rows, params, *, weights=None):
    """Two-stage standardisation of one window.

    ``x_rows`` is the window's pillar signals in month order, one ``(x1, x2, x3)`` tuple per
    month, exactly ``normalisation.window`` of them, the last being the print month t.
    ``weights`` overrides ``weights.base`` (a variant). Returns the stage-one and stage-two
    columns for t: ``z<i>``, ``med<i>``, ``mad<i>``, ``mad_zero<i>``, ``C``, ``medC``,
    ``madC``, ``Z``, ``mad_zeroC``, ``score``, ``sub<i>``, ``band``, ``display``.
    """
    norm = params["normalisation"]
    window = norm["window"]
    if len(x_rows) != window:
        raise ValueError("a window holds exactly %d months, got %d" % (window, len(x_rows)))
    wts = list(params["weights"]["base"] if weights is None else weights)
    scale, clip = norm["mad_scale"], norm["clip"]
    count = len(wts)

    out = {}
    z_by_pillar = []
    for i in range(count):
        column = [row[i] for row in x_rows]
        med, mad, z, flag = _robust(column, scale, clip)
        z_by_pillar.append(z)
        tag = str(i + 1)
        out["z" + tag] = z[-1]
        out["med" + tag] = med
        out["mad" + tag] = mad
        out["mad_zero" + tag] = flag
        out["sub" + tag] = _phi100(z[-1])

    composite = []
    for s in range(window):
        c = 0.0
        for i in range(count):
            c = c + wts[i] * z_by_pillar[i][s]  # left to right over the pillars
        composite.append(c)
    med_c, mad_c, z_c, flag_c = _robust(composite, scale, clip)
    out["C"] = composite[-1]
    out["medC"] = med_c
    out["madC"] = mad_c
    out["Z"] = z_c[-1]
    out["mad_zeroC"] = flag_c
    out["score"] = _phi100(z_c[-1])
    out["band"] = _band(out["score"], params["bands"]["edges"], params["bands"]["names"])
    out["display"] = _display(out["score"], params["headline"]["display_decimals"])
    return out


# -- the whole calculation --------------------------------------------------------------

_STAGE_TWO = ("C", "medC", "madC", "Z", "score", "band")


def compute(rows, params, *, end):
    """Every stage for every month from ``calendar.inputs_start`` to ``end`` (``YYYY-MM``).

    ``rows`` is ``[(series_id, obs_date, value)]`` in native units. Returns
    ``{"YYYY-MM": {column: value}}``; see the module docstring for the columns.
    """
    cal = params["calendar"]
    norm = params["normalisation"]
    window = norm["window"]
    if not cal["window_includes_t"]:
        raise ValueError("the oracle implements window_includes_t = true only")
    if cal["min_periods"] != window:
        raise ValueError("the oracle requires min_periods == window (no short windows)")

    start = _month_index(cal["inputs_start"])
    growth_start = _month_index(cal["growth_start"])
    first_print = _month_index(cal["first_print"])
    warmup = {_month_index(m) for m in cal["warmup_months"]}
    stop = _month_index(end)
    months = list(range(start, stop + 1))

    grouped = _group(rows, start, stop)
    agg, levels = _levels(params, grouped, months)
    growth = {name: {m: _growth(params, level, m, growth_start) for m in months} for name, level in levels.items()}

    order = params["pillars"]["order"]
    x = {}
    for m in months:
        pillars = []
        for name in order:
            total = 0.0
            for term in params["pillars"][name]["terms"]:
                g = growth[term["aggregate"]][m]
                if g is None:
                    total = None
                    break
                total = total + term["weight"] * g
            pillars.append(total)
        x[m] = pillars

    variants = {name: w for name, w in params["weights"]["variants"].items() if isinstance(w, list)}

    result = {}
    for m in months:
        col = {}
        for name in params["inputs"]:
            col["agg." + name] = agg[name][m]
        for name in levels:
            col[name] = levels[name][m]
        for name in levels:
            col["g." + name] = growth[name][m]
        for i, name in enumerate(order):
            col[name] = x[m][i]
        window_months = range(m - window + 1, m + 1)
        complete = (m - window + 1) >= start and all(
            s in x and all(v is not None for v in x[s]) for s in window_months
        )
        stage = {}
        if complete:
            x_rows = [tuple(x[s]) for s in window_months]
            stage = score_from_signals(x_rows, params)
        for i in range(len(order)):
            tag = str(i + 1)
            for key in ("z", "med", "mad", "mad_zero"):
                col[key + tag] = stage.get(key + tag)
        for key in ("C", "medC", "madC", "Z", "mad_zeroC", "score"):
            col[key] = stage.get(key)
        for i in range(len(order)):
            col["sub" + str(i + 1)] = stage.get("sub" + str(i + 1))
        col["band"] = stage.get("band")
        col["display"] = stage.get("display")
        col["official"] = None if not complete else (m >= first_print and m not in warmup)
        bands = [stage.get("band")]
        for vname, vweights in variants.items():
            vstage = score_from_signals(x_rows, params, weights=vweights) if complete else {}
            for key in _STAGE_TWO:
                col["%s_%s" % (key, vname)] = vstage.get(key)
            bands.append(vstage.get("band"))
        col["weight_sensitive"] = (len(set(bands)) > 1) if complete else None
        result[_month_label(m)] = col
    return result
