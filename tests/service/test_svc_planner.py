"""The level-triggered planner ``gli.planner.due`` (plan 04-08, D-10, D-16, D-23, D-27).

Task 1 tracer: the weekly nowcast becomes due at Monday 08:25 New York time and not a minute before.
Task 2: the completeness predicate against ``pipeline.last_complete_month`` on the real inputs, and every
planner rule, including catch-up after missed runs. Expected values come from the golden case files and
from the frozen methodology, never from typed numbers.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta

import cases
import pandas as pd
import pytest

from gli import kinds, planner
from gli.core import calendar, modes, pipeline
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


# -- Task 2: the completeness predicate ------------------------------------------------------------

GOLDEN_CASES = "tests/golden/gli-v1.0/real/cases"
CUT_DATES = (
    "2015-03-18",
    "2016-07-05",
    "2017-11-30",
    "2018-02-12",
    "2019-05-27",
    "2020-04-28",
    "2021-08-02",
    "2022-01-31",
    "2023-06-14",
    "2024-09-27",
    "2025-11-03",
    "2025-11-28",
    "2026-02-03",
    "2026-09-29",
)


@pytest.fixture(scope="module")
def real_obs():
    return cases.load_tier_observations("real")


def _case(root, case_id):
    return json.loads((root / GOLDEN_CASES / f"{case_id}.json").read_text(encoding="utf-8"))


def _at(day: str, hour: int = 15, minute: int = 0) -> datetime:
    """An aware UTC instant on ``day`` (a New York afternoon or evening when hour >= 15)."""
    year, month, dom = (int(part) for part in day.split("-"))
    return datetime(year, month, dom, hour, minute, tzinfo=UTC)


def _cut(obs, params, names, after):
    """``obs`` without the rows of the inputs ``names`` dated after ``after`` (a late-arriving input)."""
    sids = {params["inputs"][name]["series_id"] for name in names}
    return obs[~(obs["series_id"].isin(sids) & (obs["obs_date"] > after))].reset_index(drop=True)


def _plan(now, params, obs, existing=(), first_ref="2025-10"):
    return planner.due(now, params=params, obs=obs, existing_keys=set(existing), first_ref=first_ref)


def _keys(items):
    return [i.print_key for i in items]


@pytest.mark.parametrize("cut_date", CUT_DATES)
def test_is_complete_agrees_with_last_complete_month_when_the_inputs_are_truncated(params, real_obs, cut_date):
    truncated = modes.pseudo_real_time(real_obs, params, cut_date)
    latest = pipeline.last_complete_month(truncated, params)
    month = calendar.month_add(latest, -8)
    while month <= calendar.month_add(latest, 4):
        assert planner.is_complete(truncated, params, month) is (month <= latest), (cut_date, month, latest)
        month = calendar.month_add(month, 1)


def test_is_complete_holds_for_every_month_from_the_inputs_start_to_the_last_complete_month(params, real_obs):
    truncated = modes.pseudo_real_time(real_obs, params, "2026-02-03")
    latest = pipeline.last_complete_month(truncated, params)
    start = params["calendar"]["inputs_start"]
    month = start
    while month <= latest:
        assert planner.is_complete(truncated, params, month), month
        month = calendar.month_add(month, 1)
    assert not planner.is_complete(truncated, params, calendar.month_add(start, -1))


def test_is_complete_is_false_on_an_empty_frame(params, empty_obs):
    assert planner.is_complete(empty_obs, params, "2025-10") is False


# -- Preliminary and Final -------------------------------------------------------------------------


def test_the_preliminary_is_due_when_the_month_is_complete_and_not_before(params, real_obs):
    before = _plan(_at("2025-11-26"), params, real_obs)  # US and euro area M2 are published on the 27th
    on_time = _plan(_at("2025-11-28"), params, real_obs)
    assert "preliminary:2025-10:0" not in _keys(before)
    prelim = [i for i in on_time if i.kind == "preliminary"]
    assert [(i.print_key, i.reason, i.compute_kind, i.late) for i in prelim] == [("preliminary:2025-10:0", "complete", "official", False)]
    assert prelim[0].asof_date == date(2025, 11, 28)
    assert "flash:2025-10" not in _keys(on_time)  # complete: the official print replaces the Flash


def test_the_preliminary_is_published_degraded_at_the_backstop_when_an_input_is_missing(params, real_obs):
    late_inputs = _cut(real_obs, params, ["us_m2", "ea_m2"], "2025-09")
    day_before = _plan(_at("2025-11-30"), params, late_inputs)  # a Sunday: still waiting
    backstop = _plan(_at("2025-12-01", 14), params, late_inputs)  # first Monday of M+2
    assert "preliminary:2025-10:0" not in _keys(day_before)
    prelim = [i for i in backstop if i.kind == "preliminary"]
    assert [(i.print_key, i.reason) for i in prelim] == [("preliminary:2025-10:0", "backstop")]
    assert calendar.preliminary_backstop("2025-10") == date(2025, 12, 1)
    # the item is computable and the print comes out degraded with the missing inputs carried
    result = modes.compute_print(
        late_inputs, params, kind=prelim[0].compute_kind, ref_period=prelim[0].ref_period, asof=prelim[0].asof_date, methodology_sha256="0" * 64
    )
    assert result["degraded"] is True
    assert {"us_m2", "ea_m2"} <= set(result["carried"])
    # with the data in, the same day gives the same key by completeness
    assert [i.reason for i in _plan(_at("2025-12-01", 14), params, real_obs) if i.kind == "preliminary"] == ["complete"]


def test_a_final_needs_its_preliminary_and_the_next_one_stored_or_planned(params, real_obs):
    now = _at("2025-11-28")
    alone = _plan(now, params, real_obs, existing={"preliminary:2025-09:0"}, first_ref="2025-09")
    assert _keys(alone)[:2] == ["final:2025-09:0", "preliminary:2025-10:0"]  # Final(09) rides with Preliminary(10)
    assert [i.reason for i in alone if i.kind == "final"] == ["next_preliminary"]
    no_prelim = _plan(now, params, real_obs, existing={"preliminary:2025-10:0"}, first_ref="2025-10")
    assert not [i for i in no_prelim if i.kind == "final"]  # Preliminary(11) is neither stored nor due
    stored = _plan(now, params, real_obs, existing={"preliminary:2025-09:0", "preliminary:2025-10:0"}, first_ref="2025-09")
    assert [i.print_key for i in stored if i.kind == "final"] == ["final:2025-09:0"]
    done = _plan(now, params, real_obs, existing={"preliminary:2025-09:0", "preliminary:2025-10:0", "final:2025-09:0"}, first_ref="2025-09")
    assert not [i for i in done if i.kind in kinds.OFFICIAL_KINDS]


def test_the_final_backstop_publishes_without_the_next_preliminary(params, real_obs):
    late_inputs = _cut(real_obs, params, ["us_m2", "ea_m2"], "2025-10")
    stored = {"preliminary:2025-10:0"}
    friday = _plan(_at("2026-01-02"), params, late_inputs, existing=stored)
    assert not [i for i in friday if i.kind == "final"]
    monday = _plan(_at("2026-01-05", 14), params, late_inputs, existing=stored)
    assert calendar.final_backstop("2025-10") == date(2026, 1, 5)
    assert [(i.print_key, i.reason) for i in monday if i.kind == "final"] == [("final:2025-10:0", "backstop")]


# -- Flash -----------------------------------------------------------------------------------------


def test_the_flash_golden_date_plans_the_flash_of_its_reference_month(pytestconfig, params, real_obs):
    case = _case(pytestconfig.rootpath, "flash-2025-10")
    asof = date.fromisoformat(case["asof_date"])
    items = _plan(_at(case["asof_date"], 14), params, real_obs, first_ref=case["ref_period"])
    flash = [i for i in items if i.kind == "flash"]
    assert [(i.ref_period, i.asof_date, i.compute_kind, i.print_key) for i in flash] == [
        (case["ref_period"], asof, case["kind"], f"flash:{case['ref_period']}")
    ]
    assert not [i for i in items if i.kind in kinds.OFFICIAL_KINDS]  # the month is not complete on its first Monday
    # the planned item reproduces the committed print
    result = modes.compute_print(
        real_obs,
        params,
        kind=flash[0].compute_kind,
        ref_period=flash[0].ref_period,
        asof=flash[0].asof_date,
        methodology_sha256=case["methodology_sha256"],
    )
    assert result["inputs_hash"] == case["inputs_hash"]


def test_the_degraded_golden_date_is_before_the_month_is_complete_so_the_flash_is_still_the_only_print(pytestconfig, params, real_obs):
    # Measured: on the degraded case's as-of date the last complete month is the one before its
    # reference month (US and euro area M2 arrive on the 27th), so the planner offers the Flash then
    # and the Preliminary on completion or at the backstop. The committed degraded print is the
    # official computation on that date, which the backstop test above reproduces with the inputs cut.
    case = _case(pytestconfig.rootpath, "degraded-2025-10")
    truncated = modes.pseudo_real_time(real_obs, params, case["asof_date"])
    assert pipeline.last_complete_month(truncated, params) == calendar.month_add(case["ref_period"], -1)
    items = _plan(_at(case["asof_date"], 20), params, real_obs, first_ref=case["ref_period"])
    assert [i.kind for i in items if i.ref_period == case["ref_period"]] == ["flash"]
    assert case["kind"] == "official"


def test_a_late_flash_is_allowed_inside_the_following_month_while_the_preliminary_is_absent(params, real_obs):
    for day in ("2025-11-03", "2025-11-12", "2025-11-26"):
        flash = [i for i in _plan(_at(day), params, real_obs) if i.kind == "flash"]
        assert _keys(flash) == ["flash:2025-10"], day


def test_no_flash_before_the_first_monday_of_the_following_month(params, real_obs):
    for day in ("2025-11-01", "2025-11-02"):  # Saturday and Sunday before the first Monday, 3 November
        assert "flash:2025-10" not in _keys(_plan(_at(day), params, real_obs)), day
    assert "flash:2025-10" not in _keys(_plan(_at("2025-10-31"), params, real_obs))


def test_no_flash_once_the_preliminary_is_stored_or_the_flash_is_stored(params, real_obs):
    now = _at("2025-11-12")
    assert "flash:2025-10" not in _keys(_plan(now, params, real_obs, existing={"preliminary:2025-10:0"}))
    assert "flash:2025-10" not in _keys(_plan(now, params, real_obs, existing={"flash:2025-10"}))


def test_no_flash_once_the_as_of_month_has_moved_on(params, real_obs):
    late_inputs = _cut(real_obs, params, ["us_m2", "ea_m2"], "2025-09")
    items = _plan(_at("2025-12-02"), params, late_inputs)
    assert "flash:2025-10" not in _keys(items)
    assert "flash:2025-11" in _keys(items)  # the current Flash is the one for the month just ended


# -- first_ref, catch-up and idempotency -----------------------------------------------------------


def test_nothing_before_first_ref_is_planned(params, real_obs):
    now = _at("2025-12-02")
    assert all(i.ref_period >= "2025-11" for i in _plan(now, params, real_obs, first_ref="2025-11"))
    assert _keys(_plan(now, params, real_obs, first_ref="2025-12")) == ["nowcast:2025-W49"]
    assert _plan(now, params, real_obs, first_ref="2026-01") == []


def test_ten_weeks_without_runs_are_caught_up_in_order_and_idempotently(params, real_obs):
    now = _at("2025-12-02")  # a Tuesday, after the last run of ten weeks ago
    items = _plan(now, params, real_obs, first_ref="2025-08")
    assert _keys(items) == [
        "preliminary:2025-08:0",
        "final:2025-08:0",
        "preliminary:2025-09:0",
        "final:2025-09:0",
        "preliminary:2025-10:0",
        "flash:2025-11",
        "nowcast:2025-W49",
    ]
    official = [(i.ref_period, kinds.OFFICIAL_KINDS.index(i.kind)) for i in items if i.kind in kinds.OFFICIAL_KINDS]
    assert official == sorted(official)
    assert len([i for i in items if i.kind == "nowcast"]) == 1
    nowcast = items[-1]
    assert nowcast.late is True and nowcast.asof_date == date(2025, 12, 2)  # true as-of, not the missed Monday
    assert all(i.asof_date == date(2025, 12, 2) for i in items)
    again = _plan(now, params, real_obs, existing=_keys(items), first_ref="2025-08")
    assert again == []


def test_missed_mondays_are_never_back_filled(params, real_obs):
    nowcasts = [i for i in _plan(_at("2025-12-17"), params, real_obs, first_ref="2025-08") if i.kind == "nowcast"]
    assert _keys(nowcasts) == ["nowcast:2025-W51"]


def test_a_weekly_runner_stores_each_print_once_and_the_planner_stays_idempotent(params, real_obs):
    stored: set[str] = set()
    plans: list[planner.WorkItem] = []
    monday = date(2025, 9, 1)
    while monday <= date(2026, 3, 30):
        now = _at(monday.isoformat(), 14)
        items = _plan(now, params, real_obs, existing=stored, first_ref="2025-09")
        assert not (set(_keys(items)) & stored)
        assert len(set(_keys(items))) == len(items)
        stored |= set(_keys(items))
        assert _plan(now, params, real_obs, existing=stored, first_ref="2025-09") == []
        plans.extend(items)
        monday += timedelta(days=7)
    by_kind = {kind: [i for i in plans if i.kind == kind] for kind in kinds.STORED_KINDS}
    assert [i.ref_period for i in by_kind["preliminary"]] == ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02"]
    assert [i.ref_period for i in by_kind["final"]] == ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01"]
    assert len(by_kind["nowcast"]) == 31 and not any(i.late for i in by_kind["nowcast"])
    assert {i.ref_period for i in by_kind["flash"]} == {"2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02"}
    for preliminary in by_kind["preliminary"]:  # on the first Monday after the data is in, never at the backstop
        assert preliminary.reason == "complete"


def test_an_immutable_set_of_stored_keys_is_accepted(params, real_obs):
    items = planner.due(_at("2025-12-02"), params=params, obs=real_obs, existing_keys=frozenset({"nowcast:2025-W49"}), first_ref="2025-12")
    assert items == []
