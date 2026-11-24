"""The connector contract, the series catalog and the plausibility checks (RD-1, RD-2).

Tracer: the catalog and the three-part check applied to the recorded WDTGAL history. Every
recorded row passes; a planted latest value equal to the last value divided by 1000 sits
inside the static band (so the band alone misses it) and is rejected by the ratio guard.

Every number the checks use comes from data at test time (the golden inputs, the recorded
history fixtures and the recorded vintage files); none is typed here.
"""

from __future__ import annotations

import datetime as dt
import sys
import types

import pytest

from gli.connectors import KNOWN, PRIMARY_ORDER, load
from gli.connectors.base import (
    RATIO_FACTOR,
    check_band,
    check_series,
)
from gli.connectors.catalog import load_catalog
from gli.connectors.parsers import parse_fredgraph

HISTORY_START = "2002-12"


def _wdtgal_rows(repo_root):
    text = (repo_root / "tests/fixtures_history/fred/fredgraph_wdtgal.csv").read_text(encoding="utf-8")
    rows, _ = parse_fredgraph(text, "WDTGAL")
    return [(d, float(v)) for d, v in rows if d >= HISTORY_START]


def _next_week(date_text: str) -> str:
    return (dt.date.fromisoformat(date_text) + dt.timedelta(days=7)).isoformat()


def test_tracer_ratio_guard_catches_tga_divided_by_1000_that_the_band_misses(repo_root):
    entry = load_catalog()["us_tga"]
    rows = _wdtgal_rows(repo_root)
    assert len(rows) > 1000
    # The whole recorded history passes with an empty stored window.
    assert check_series(entry, rows, [], {}) == []

    last_date, last_value = rows[-1]
    planted = (_next_week(last_date), last_value / 1000.0)
    # The static band alone accepts the planted value ...
    assert check_band(planted[1], entry.band, entry.zero_allowed)
    # ... the ratio guard does not, and nothing else is reported.
    problems = check_series(entry, [*rows, planted], [], {})
    assert problems == [f"ratio:us_tga:{planted[0]}"]
    assert RATIO_FACTOR == 100.0


def test_tracer_planted_value_is_rejected_against_a_stored_window(repo_root):
    entry = load_catalog()["us_tga"]
    rows = _wdtgal_rows(repo_root)
    stored = [v for _, v in rows[-entry.ratio_window :]]
    planted = (_next_week(rows[-1][0]), rows[-1][1] / 1000.0)
    assert check_series(entry, [planted], stored, {}) == [f"ratio:us_tga:{planted[0]}"]
    # Too little history: with fewer than three stored values the ratio check is skipped.
    assert check_series(entry, [planted], stored[:2], {}) == []


def test_catalog_has_the_22_consumed_series_with_every_field():
    catalog = load_catalog()
    assert len(catalog) == 22
    for series_id, entry in catalog.items():
        assert entry.series_id == series_id
        assert entry.band[0] <= entry.band[1]
        assert entry.ratio_window == {"weekly": 26, "daily": 60, "monthly": 12}[entry.frequency]
        assert entry.band_rule and entry.band_source
        assert entry.primary in KNOWN
        assert all(name in KNOWN for name in entry.fallbacks)


def test_loader_refuses_names_outside_the_fixed_list():
    with pytest.raises(ValueError):
        load("os")
    with pytest.raises(ValueError):
        load("fred.__init__")
    with pytest.raises(ValueError):
        load("../fred")
    assert PRIMARY_ORDER == ("fred", "nyfed", "ecb", "boj", "pboc")
    assert set(PRIMARY_ORDER) <= set(KNOWN)


def test_loader_returns_the_module_level_connector(monkeypatch):
    fake = types.ModuleType("gli.connectors.fred")
    fake.CONNECTOR = object()
    monkeypatch.setitem(sys.modules, "gli.connectors.fred", fake)
    assert load("fred") is fake.CONNECTOR
