"""The level-triggered planner ``gli.planner.due`` (plan 04-08, D-10, D-16, D-23, D-27).

Task 1 tracer: the weekly nowcast becomes due at Monday 08:25 New York time and not a minute before.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pandas as pd
import pytest

from gli import kinds, planner
from gli.core import calendar
from gli.core.methodology import load_methodology


@pytest.fixture(scope="module")
def params(pytestconfig):
    return load_methodology(pytestconfig.rootpath / "methodology" / "gli-v1.0.toml")[0]


@pytest.fixture(scope="module")
def empty_obs():
    return pd.DataFrame({"series_id": pd.Series([], dtype=object), "obs_date": pd.Series([], dtype=object), "value": pd.Series([], dtype=float)})


def test_monday_0824_new_york_plans_nothing_and_0825_plans_one_nowcast(params, empty_obs):
    before = datetime(2026, 1, 5, 13, 24, tzinfo=UTC)  # Monday 08:24 EST
    at = datetime(2026, 1, 5, 13, 25, tzinfo=UTC)  # Monday 08:25 EST
    assert planner.due(before, params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01") == []
    items = planner.due(at, params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01")
    assert len(items) == 1
    item = items[0]
    assert item.kind == "nowcast"
    assert item.compute_kind == "nowcast"
    assert item.print_key == "nowcast:2026-W02" == kinds.print_key("nowcast", "2026-01", iso_week="2026-W02")
    assert item.ref_period == "2026-01"
    assert item.asof_date == date(2026, 1, 5)
    assert item.late is False


def test_the_summer_release_is_one_hour_earlier_in_utc(params, empty_obs):
    kwargs = {"params": params, "obs": empty_obs, "existing_keys": set(), "first_ref": "2026-07"}
    assert planner.due(datetime(2026, 7, 6, 12, 24, tzinfo=UTC), **kwargs) == []
    assert [i.print_key for i in planner.due(datetime(2026, 7, 6, 12, 25, tzinfo=UTC), **kwargs)] == ["nowcast:2026-W28"]


def test_once_the_key_is_stored_nothing_is_due(params, empty_obs):
    now = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    first = planner.due(now, params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01")
    again = planner.due(now, params=params, obs=empty_obs, existing_keys={i.print_key for i in first}, first_ref="2026-01")
    assert len(first) == 1
    assert again == []


def test_a_naive_now_is_refused(params, empty_obs):
    with pytest.raises(ValueError, match="aware"):
        planner.due(datetime(2026, 1, 5, 13, 25), params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01")


def test_a_late_run_in_the_week_makes_one_nowcast_with_its_true_asof_and_the_late_flag(params, empty_obs):
    wednesday = datetime(2026, 1, 7, 15, 0, tzinfo=UTC)
    items = planner.due(wednesday, params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01")
    assert [(i.print_key, i.asof_date, i.late) for i in items] == [("nowcast:2026-W02", date(2026, 1, 7), True)]


def test_sunday_evening_new_york_still_belongs_to_the_week_that_began_the_monday_before(params, empty_obs):
    sunday_evening = datetime(2026, 1, 12, 2, 0, tzinfo=UTC)  # Sunday 11 January, 21:00 New York
    items = planner.due(sunday_evening, params=params, obs=empty_obs, existing_keys=set(), first_ref="2026-01")
    assert [(i.print_key, i.asof_date) for i in items] == [("nowcast:2026-W02", date(2026, 1, 11))]


def test_the_work_item_is_frozen():
    item = planner.WorkItem("nowcast", "nowcast", "2026-01", date(2026, 1, 5), "nowcast:2026-W02", False, "weekly")
    with pytest.raises(AttributeError):
        item.late = True  # type: ignore[misc]


def test_print_keys_have_the_four_documented_shapes():
    assert kinds.print_key("nowcast", "2025-11", iso_week="2025-W47") == "nowcast:2025-W47"
    assert kinds.print_key("flash", "2025-10") == "flash:2025-10"
    assert kinds.print_key("preliminary", "2025-10") == "preliminary:2025-10:0"
    assert kinds.print_key("final", "2025-10") == "final:2025-10:0"
    assert kinds.print_key("final", "2025-10", revision=1) == "final:2025-10:1"
    with pytest.raises(ValueError):
        kinds.print_key("nowcast", "2025-11")
    with pytest.raises(ValueError):
        kinds.print_key("flash", "2025-10", revision=1)
    with pytest.raises(ValueError):
        kinds.print_key("official", "2025-10")


def test_the_kind_vocabulary_is_one_mapping():
    assert kinds.STORED_KINDS == ("nowcast", "flash", "preliminary", "final")
    assert kinds.OFFICIAL_KINDS == ("preliminary", "final")
    assert kinds.COMPUTE_KIND == {"nowcast": "nowcast", "flash": "flash", "preliminary": "official", "final": "official"}
    assert kinds.ORIGINS == ("live", "backfill")
    assert set(kinds.COMPUTE_KIND.values()) == {"nowcast", "flash", "official"}
    assert kinds.BACKFILL_BASIS_TEXT == "US history from ALFRED vintages; other sources start vintages at first fetch"
    assert kinds.BACKFILL_BASIS_CODE == "us_pit+others_first_fetch"


def test_compute_kinds_are_the_ones_the_core_accepts():
    from gli.core import modes

    assert set(kinds.COMPUTE_KIND.values()) == set(modes.KINDS)


def test_the_regime_needs_two_consecutive_official_prints_in_a_band():
    assert kinds.confirmed_regime([]) is None
    assert kinds.confirmed_regime(["Neutral"]) is None
    assert kinds.confirmed_regime(["Neutral", "Easy"]) is None
    assert kinds.confirmed_regime(["Easy", "Neutral", "Neutral"]) == "Neutral"
    assert kinds.confirmed_regime(["Neutral", "Neutral", "Easy"]) is None
    assert kinds.confirmed_regime(("Tight", "Tight")) == "Tight"


def test_calendar_helpers_agree_with_the_planner_on_the_week_key():
    now = datetime(2025, 12, 29, 14, 0, tzinfo=UTC)  # Monday that opens ISO 2026
    asof = now.astimezone(calendar.NEW_YORK).date()
    assert asof == date(2025, 12, 29)
    assert calendar.iso_week_key(asof) == "2026-W01"
