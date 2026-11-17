"""Deterministic synthetic native-frequency observations for the formula tests.

A test helper, not a golden generator: it makes plausible positive series in each input's
own frequency and unit so the pipeline can be run end to end without real data. Values are
geometric random walks from ``random.Random(seed)`` (plausible, not realistic); each value
is rounded, written as ``repr(float)`` text and parsed back, as the inputs files are.

Series and frequencies follow ``methodology/gli-v1.0.toml``: Wednesday weekly (three US
inputs), Friday weekly (Eurosystem assets), monthly (six inputs, ``YYYY-MM``) and weekday
daily for the seven H.10 rates, with a few deterministic missing days. Research tooling,
not the ``gli`` package (K36).
"""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pandas as pd

# series id: (start level, drift per step, volatility per step, decimals)
_WEEKLY_WEDNESDAY = {
    "us_fed_total_assets": (720_000.0, 0.0012, 0.004, 0),  # USD millions
    "us_tga": (50_000.0, 0.0005, 0.02, 0),  # USD millions
    "us_on_rrp": (2_000_000_000.0, 0.0, 0.05, 0),  # whole USD
}
_WEEKLY_FRIDAY = {
    "ea_eurosystem_assets": (900_000.0, 0.0012, 0.004, 0),  # EUR millions
}
_MONTHLY = {
    "jp_boj_assets": (1_000_000.0, 0.004, 0.01, 0),  # 100 million yen
    "cn_pboc_assets": (300_000.0, 0.008, 0.01, 0),  # 100 million yuan
    "us_m2": (5_800.0, 0.004, 0.004, 1),  # USD billions
    "ea_m2": (4_600_000.0, 0.004, 0.004, 0),  # EUR millions
    "jp_m2": (6_700_000.0, 0.002, 0.003, 0),  # 100 million yen
    "cn_m2": (200_000.0, 0.01, 0.005, 0),  # 100 million yuan
}
_DAILY_RATES = {
    "DEXUSEU": (1.05, 0.005),  # USD per EUR
    "DEXJPUS": (120.0, 0.005),  # JPY per USD
    "DEXUSUK": (1.6, 0.005),  # USD per GBP
    "DEXCAUS": (1.55, 0.004),  # CAD per USD
    "DEXSDUS": (8.0, 0.005),  # SEK per USD
    "DEXSZUS": (1.4, 0.005),  # CHF per USD
    "DEXCHUS": (8.3, 0.001),  # CNY per USD
}
_MISSING_DAY_PROBABILITY = 0.015
_MAX_MISSING_DAYS_PER_MONTH = 3  # across all rates, so every month keeps at least 17 usable weekdays


def _first_of(month: str) -> date:
    return date(int(month[:4]), int(month[5:7]), 1)


def _last_of(month: str) -> date:
    year, mon = int(month[:4]), int(month[5:7])
    nxt = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return nxt - timedelta(days=1)


def _months(start: str, end: str) -> list[str]:
    out, year, mon = [], int(start[:4]), int(start[5:7])
    while (year, mon) <= (int(end[:4]), int(end[5:7])):
        out.append(f"{year:04d}-{mon:02d}")
        mon += 1
        if mon == 13:
            year, mon = year + 1, 1
    return out


def _days(first: date, last: date):
    day = first
    while day <= last:
        yield day
        day += timedelta(days=1)


def _parsed(value: float, decimals: int) -> float:
    return float(repr(round(value, decimals)))


def build(seed, start="2002-12", end="2016-12"):
    """Long frame ``series_id, obs_date, value`` for the synthetic inputs, deterministic per seed."""
    rng = random.Random(seed)
    first, last = _first_of(start), _last_of(end)
    records = []

    for weekday, table in ((2, _WEEKLY_WEDNESDAY), (4, _WEEKLY_FRIDAY)):
        stamps = [d.isoformat() for d in _days(first, last) if d.weekday() == weekday]
        for series_id, (level, drift, vol, decimals) in table.items():
            for stamp in stamps:
                level *= math.exp(rng.gauss(drift, vol))
                records.append((series_id, stamp, _parsed(level, decimals)))

    months = _months(start, end)
    for series_id, (level, drift, vol, decimals) in _MONTHLY.items():
        for month in months:
            level *= math.exp(rng.gauss(drift, vol))
            records.append((series_id, month, _parsed(level, decimals)))

    weekdays = [d.isoformat() for d in _days(first, last) if d.weekday() < 5]
    missing_days = {}  # month -> days on which at least one rate is empty
    for series_id, (level, vol) in _DAILY_RATES.items():
        for stamp in weekdays:
            level *= math.exp(rng.gauss(0.0, vol))
            if rng.random() < _MISSING_DAY_PROBABILITY:
                gaps = missing_days.setdefault(stamp[:7], set())
                if stamp in gaps or len(gaps) < _MAX_MISSING_DAYS_PER_MONTH:
                    gaps.add(stamp)
                    continue  # an empty day: the walk goes on, the observation is absent
            records.append((series_id, stamp, _parsed(level, 4)))

    frame = pd.DataFrame.from_records(records, columns=["series_id", "obs_date", "value"])
    frame["series_id"] = frame["series_id"].astype(object)
    frame["obs_date"] = frame["obs_date"].astype(object)
    return frame
