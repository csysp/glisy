"""Seeded generator of native-frequency synthetic observations for the full-spec synthetic tier.

Test support (plan 02-07; D-19): for all ten GLI v1.0 inputs and the seven H.10 rates it writes
made-up observations at their native frequency and in their native units, from 2002-12 to
2016-12 by default, so that the oracle (and, in plan 02-08, the formula) can run the full
120-month window (growth from 2004-01, first window ending 2013-12, official prints from
2014-01) without touching any real series.

Rules it keeps:

* standard library only (``random``, ``math``, ``datetime``); ``random.Random`` is seeded per
  series from the text ``"<seed>:<series id>"``, so a series never depends on the order or
  the existence of another series and the output is the same on every machine.
* levels are geometric random walks with drift and occasional drift regime shifts, scaled to
  the native unit of each input (so the methodology's scale factors and k give F, R and M of
  realistic size); the ON RRP stock is zero until 2013-09, like the real facility, and is
  capped below Fed assets; the TGA is capped at a quarter of Fed assets, so net liquidity
  stays positive.
* values are text: the shortest round-trip decimal of the value rounded to 2 decimals
  (levels) or 4 decimals (rates), so the CSV round-trips exactly.
* weekly inputs sit on Wednesdays (Fed, TGA, ON RRP) or Fridays (Eurosystem); monthly inputs
  are ``YYYY-MM``; the rates are on weekdays except a fixed rule-based set of US holidays.

The synthetic numbers are not data from any source and carry no meaning. This module writes no
file by itself; ``write_long_csv`` is the only writer.
"""

from __future__ import annotations

import datetime
import math
import random

SEED = 20261117

# series id: (kind, start level, annual drift, annual volatility, drift s.d. at a regime shift)
LEVEL_PROFILES = {
    # native units as in methodology/gli-v1.0.toml: millions USD, millions EUR, 100 million
    # yen or yuan, billions USD, whole US dollars (ON RRP)
    "us_fed_total_assets": ("wednesday", 720_000.0, 0.12, 0.04, 0.05),
    "us_tga": ("wednesday", 50_000.0, 0.05, 0.35, 0.05),
    "us_on_rrp": ("wednesday", 10_000_000_000.0, 0.10, 0.50, 0.10),
    "ea_eurosystem_assets": ("friday", 700_000.0, 0.10, 0.05, 0.05),
    "jp_boj_assets": ("month", 1_300_000.0, 0.09, 0.04, 0.05),
    "cn_pboc_assets": ("month", 40_000.0, 0.16, 0.03, 0.04),
    "us_m2": ("month", 5_900.0, 0.06, 0.01, 0.02),
    "ea_m2": ("month", 5_600_000.0, 0.05, 0.01, 0.02),
    "jp_m2": ("month", 7_000_000.0, 0.02, 0.005, 0.01),
    "cn_m2": ("month", 200_000.0, 0.16, 0.03, 0.04),
}
RATE_PROFILES = {
    # start level, annual drift, annual volatility, drift s.d.
    "DEXUSEU": (1.0, 0.0, 0.09, 0.03),
    "DEXJPUS": (120.0, 0.0, 0.10, 0.03),
    "DEXUSUK": (1.6, 0.0, 0.08, 0.03),
    "DEXCAUS": (1.55, 0.0, 0.07, 0.03),
    "DEXSDUS": (8.5, 0.0, 0.10, 0.03),
    "DEXSZUS": (1.4, 0.0, 0.10, 0.03),
    "DEXCHUS": (8.28, -0.02, 0.01, 0.01),
}
ON_RRP_START = datetime.date(2013, 9, 1)
TGA_CAP = 0.25  # of Fed assets (both in millions of dollars)
RRP_CAP = 0.10  # of Fed assets in dollars
STEPS_PER_YEAR = {"wednesday": 52, "friday": 52, "month": 12, "day": 260}


# -- calendar ---------------------------------------------------------------------------


def _bounds(start, end):
    first = datetime.date(int(start[0:4]), int(start[5:7]), 1)
    year, month = int(end[0:4]), int(end[5:7])
    nxt = datetime.date(year + month // 12, month % 12 + 1, 1)
    return first, nxt - datetime.timedelta(days=1)


def _nth_weekday(year, month, weekday, n):
    day = datetime.date(year, month, 1)
    day += datetime.timedelta(days=(weekday - day.weekday()) % 7)
    return day + datetime.timedelta(days=7 * (n - 1))


def _last_weekday(year, month, weekday):
    nxt = datetime.date(year + month // 12, month % 12 + 1, 1)
    day = nxt - datetime.timedelta(days=1)
    return day - datetime.timedelta(days=(day.weekday() - weekday) % 7)


def _holidays(year):
    """A fixed, rule-based set of US holidays: the same for every seed and every rate."""
    fixed = {datetime.date(year, 1, 1), datetime.date(year, 7, 4), datetime.date(year, 11, 11), datetime.date(year, 12, 25)}
    return fixed | {
        _nth_weekday(year, 1, 0, 3),  # third Monday of January
        _nth_weekday(year, 2, 0, 3),  # third Monday of February
        _last_weekday(year, 5, 0),  # last Monday of May
        _nth_weekday(year, 9, 0, 1),  # first Monday of September
        _nth_weekday(year, 10, 0, 2),  # second Monday of October
        _nth_weekday(year, 11, 3, 4),  # fourth Thursday of November
    }


def _weekly_dates(first, last, weekday):
    day = first + datetime.timedelta(days=(weekday - first.weekday()) % 7)
    while day <= last:
        yield day
        day += datetime.timedelta(days=7)


def _rate_dates(first, last):
    holidays = set()
    for year in range(first.year, last.year + 1):
        holidays |= _holidays(year)
    day = first
    while day <= last:
        if day.weekday() < 5 and day not in holidays:
            yield day
        day += datetime.timedelta(days=1)


def _month_labels(first, last):
    year, month = first.year, first.month
    while (year, month) <= (last.year, last.month):
        yield "%04d-%02d" % (year, month)
        year, month = year + month // 12, month % 12 + 1


# -- values -----------------------------------------------------------------------------


def _walk(rng, count, level, drift, vol, drift_sd, steps_per_year):
    """Geometric random walk with drift and occasional regime shifts (about two per year)."""
    mu = drift
    shift = 2.0 / steps_per_year
    out = []
    for _ in range(count):
        if rng.random() < shift:
            mu = drift + rng.gauss(0.0, drift_sd)
        level = level * math.exp(mu / steps_per_year + vol / math.sqrt(steps_per_year) * rng.gauss(0.0, 1.0))
        out.append(level)
    return out


def _rng(seed, series_id):
    return random.Random("%d:%s" % (seed, series_id))


def _text(value, decimals):
    return repr(round(value, decimals))


def generate(seed=SEED, start="2002-12", end="2016-12"):
    """Return ``[(series_id, obs_date, value_text)]``, sorted by series id then date.

    Ten inputs and seven H.10 rates from the first day of ``start`` to the last day of ``end``
    (``YYYY-MM``). Deterministic for a seed; a different seed gives the same dates and
    different values.
    """
    first, last = _bounds(start, end)
    rows = []

    wednesdays = list(_weekly_dates(first, last, 2))
    fridays = list(_weekly_dates(first, last, 4))
    months = list(_month_labels(first, last))
    dates_for = {"wednesday": wednesdays, "friday": fridays, "month": months}

    values = {}
    for series_id, (kind, level, drift, vol, drift_sd) in LEVEL_PROFILES.items():
        dates = dates_for[kind]
        steps = STEPS_PER_YEAR[kind]
        rng = _rng(seed, series_id)
        if series_id == "us_on_rrp":
            active = [d for d in dates if d >= ON_RRP_START]
            walk = _walk(rng, len(active), level, drift, vol, drift_sd, steps)
            series = [0.0] * (len(dates) - len(active)) + walk
        else:
            series = _walk(rng, len(dates), level, drift, vol, drift_sd, steps)
        values[series_id] = series

    # keep net liquidity F = Fed assets - TGA - ON RRP positive on every Wednesday
    fed = values["us_fed_total_assets"]
    values["us_tga"] = [min(v, TGA_CAP * f) for v, f in zip(values["us_tga"], fed)]
    values["us_on_rrp"] = [min(v, RRP_CAP * f * 1_000_000.0) for v, f in zip(values["us_on_rrp"], fed)]

    for series_id, (kind, *_rest) in LEVEL_PROFILES.items():
        for obs_date, value in zip(dates_for[kind], values[series_id]):
            text_date = obs_date if isinstance(obs_date, str) else obs_date.isoformat()
            rows.append((series_id, text_date, _text(value, 2)))

    rate_days = list(_rate_dates(first, last))
    for series_id, (level, drift, vol, drift_sd) in RATE_PROFILES.items():
        walk = _walk(_rng(seed, series_id), len(rate_days), level, drift, vol, drift_sd, STEPS_PER_YEAR["day"])
        for day, value in zip(rate_days, walk):
            rows.append((series_id, day.isoformat(), _text(value, 4)))

    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def write_long_csv(rows, path):
    """Write ``series_id,obs_date,value`` sorted by series id then date; values are the given text."""
    ordered = sorted(rows, key=lambda r: (r[0], r[1]))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("series_id,obs_date,value\n")
        for series_id, obs_date, text in ordered:
            fh.write("%s,%s,%s\n" % (series_id, obs_date, text))
