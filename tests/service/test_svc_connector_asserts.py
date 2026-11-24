"""The connector contract, the series catalog and the plausibility checks (RD-1, RD-2).

Tracer: the catalog and the three-part check applied to the recorded WDTGAL history. Every
recorded row passes; a planted latest value equal to the last value divided by 1000 sits
inside the static band (so the band alone misses it) and is rejected by the ratio guard.

Every number the checks use comes from data at test time (the golden inputs, the recorded
history fixtures and the recorded vintage files); none is typed here.
"""

from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import statistics
import sys
import tomllib
import types

import pytest

from gli.connectors import KNOWN, PRIMARY_ORDER, load
from gli.connectors.base import (
    RATIO_FACTOR,
    UNIT_SWITCH_FACTOR,
    UNIT_SWITCH_TOLERANCE,
    FetchContext,
    FetchFailure,
    Obs,
    ParseError,
    Payload,
    Request,
    RouteInfo,
    check_band,
    check_series,
    check_unit,
    fetch_requests,
    is_unit_switch,
    normalise_label,
    perform,
)
from gli.connectors.catalog import CatalogError, load_catalog
from gli.connectors.parsers import parse_fredgraph

HISTORY_START = "2002-12"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"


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


# ---------------------------------------------------------------------------
# Task 2: plausibility evidence over the full history
# ---------------------------------------------------------------------------


def _methodology(repo_root):
    return tomllib.loads((repo_root / "methodology/gli-v1.0.toml").read_text(encoding="utf-8"))


def _consumed_ids(repo_root):
    meth = _methodology(repo_root)
    fx = [s for s in meth["fx_series"] if s != "DEXCHUS"]  # DEXCHUS feeds only the frozen constant k
    return set(meth["inputs"]) | set(fx) | set(meth["fx_series_ecb"])


def _source_rows(repo_root, series_id, source):
    """Rows dated from 2002-12 as (date, text) from the file the catalog names as the band source."""
    with (repo_root / source).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if "series_id" in (reader.fieldnames or []):
            return [
                (r["obs_date"], r["value"])
                for r in reader
                if r["series_id"] == series_id and r["obs_date"] >= HISTORY_START
            ]
        return [(r["obs_date"], r["value"]) for r in reader if r["obs_date"] >= HISTORY_START]


def _history(repo_root, entry):
    rows = _source_rows(repo_root, entry.series_id, entry.band_source)
    return [(d, float(v)) for d, v in rows]


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def test_every_series_passes_its_full_history_with_no_false_positive(repo_root, catalog):
    for series_id in sorted(catalog):
        entry = catalog[series_id]
        rows = _history(repo_root, entry)
        assert len(rows) >= 280, series_id
        assert check_series(entry, rows, [], {}) == [], series_id


def test_every_series_passes_when_seeded_with_stored_values(repo_root, catalog):
    for series_id in sorted(catalog):
        entry = catalog[series_id]
        rows = _history(repo_root, entry)
        cut = len(rows) - 10
        stored = [v for _, v in rows[:cut]]
        previous = dict(rows[:cut])
        # the last ten rows arrive as a payload that also repeats three stored dates unchanged
        assert check_series(entry, rows[cut - 3 :], stored, previous) == [], series_id


def test_worst_ratio_outside_on_rrp_is_far_below_the_factor(repo_root, catalog):
    """The recorded evidence behind factor 100: the largest ratio to the window median per series."""
    worst = {}
    for series_id in sorted(catalog):
        entry = catalog[series_id]
        window, top = [], 0.0
        for _, value in _history(repo_root, entry):
            if len(window) >= 3 and value > 0:
                median = statistics.median(window)
                if median > 0:
                    top = max(top, value / median, median / value)
            window.append(value)
            window = window[-entry.ratio_window :]
        worst[series_id] = top
    for series_id, top in worst.items():
        if series_id == "us_on_rrp":
            continue
        assert top < RATIO_FACTOR, (series_id, top)
    assert worst["us_tga"] > 20  # the TGA is the volatile one; its worst value is the margin to read
    assert worst["us_on_rrp"] > 1000  # ON RRP is not comparable: see the next test


def test_on_rrp_full_walk_flags_real_history(repo_root, catalog):
    """ON RRP cannot be walked row by row at factor 100: real history exceeds it, so scope is latest.

    This is the measured reason for ``ratio_scope = "latest"`` in the catalog: with scope ``all``
    the 2021 ramp (and earlier swings) of the recorded series are flagged.
    """
    entry = catalog["us_on_rrp"]
    assert entry.ratio_scope == "latest" and entry.ratio_scope_note
    rows = _history(repo_root, entry)
    walk_all = dataclasses.replace(entry, ratio_scope="all")
    flagged = [p for p in check_series(walk_all, rows, [], {}) if p.startswith("ratio:")]
    assert len(flagged) > 10
    assert "ratio:us_on_rrp:2021-03-31" in flagged
    # with the catalog scope the same payload is accepted
    assert check_series(entry, rows, [], {}) == []
    # only the series the note names needs the exception
    assert [s for s, e in catalog.items() if e.ratio_scope != "all"] == ["us_on_rrp"]


def test_planted_tga_divided_and_on_rrp_multiplied_by_1000_pass_the_band_but_fail_the_ratio(repo_root, catalog):
    for series_id, factor in (("us_tga", 1 / 1000.0), ("us_on_rrp", 1000.0)):
        entry = catalog[series_id]
        rows = _history(repo_root, entry)
        value = next(v for _, v in reversed(rows) if v > 0)
        planted = (_next_week(rows[-1][0]), value * factor)
        assert check_band(planted[1], entry.band, entry.zero_allowed), series_id
        problems = check_series(entry, [*rows, planted], [], {})
        assert problems == [f"ratio:{series_id}:{planted[0]}"], (series_id, problems)
        stored = [v for _, v in rows[-entry.ratio_window :]]
        assert check_series(entry, [planted], stored, {}) == [f"ratio:{series_id}:{planted[0]}"]


def test_a_latest_value_off_by_1000_in_either_direction_is_rejected_for_every_series(repo_root, catalog):
    for series_id in sorted(catalog):
        entry = catalog[series_id]
        rows = _history(repo_root, entry)
        stored = [v for _, v in rows[-entry.ratio_window :]]
        value = next(v for _, v in reversed(rows) if v > 0)
        for factor in (1000.0, 1 / 1000.0):
            planted = ("2099-01-07", value * factor)
            problems = check_series(entry, [planted], stored, {})
            assert problems, (series_id, factor)
            assert all(p.split(":")[0] in {"band", "ratio"} for p in problems)


def test_three_times_the_upper_band_fails_with_a_band_code(catalog):
    for series_id, entry in catalog.items():
        value = 3.0 * entry.band[1]
        assert not check_band(value, entry.band, entry.zero_allowed)
        problems = check_series(entry, [("2099-01-07", value)], [], {})
        assert problems == [f"band:{series_id}:2099-01-07"]


def test_zero_passes_only_for_a_series_that_has_zeros(catalog):
    allowed = [s for s, e in catalog.items() if e.zero_allowed]
    assert allowed == ["us_on_rrp"]
    for series_id, entry in catalog.items():
        assert check_band(0.0, entry.band, entry.zero_allowed) is (series_id in allowed)
    assert check_band(float("nan"), (0.0, 1.0), True) is False
    assert check_band(float("inf"), (0.0, 1.0), True) is False
    assert check_band(-1.0, (0.0, 1.0), True) is False


def test_ratio_check_is_skipped_for_a_zero_median_and_for_a_short_window(catalog):
    entry = catalog["us_on_rrp"]
    huge = entry.band[1] / 2
    assert check_series(entry, [("2099-01-07", huge)], [0.0] * 26, {}) == []
    assert check_series(entry, [("2099-01-07", huge)], [1e9, 1e9], {}) == []
    assert check_series(entry, [("2099-01-07", huge)], [1e9] * 3, {}) == ["ratio:us_on_rrp:2099-01-07"]
    # an exact zero is accepted when allowed and never ratio-checked
    assert check_series(entry, [("2099-01-07", 0.0)], [1e9] * 26, {}) == []


def test_a_rejected_value_does_not_enter_the_window(catalog):
    entry = catalog["us_tga"]
    stored = [900_000.0] * 26
    rows = [("2099-01-07", 900.0), ("2099-01-14", 900_500.0), ("2099-01-21", 900.0)]
    problems = check_series(entry, rows, stored, {})
    assert problems == ["ratio:us_tga:2099-01-07", "ratio:us_tga:2099-01-21"]


def test_missing_values_are_not_checked(catalog):
    entry = catalog["us_tga"]
    assert check_series(entry, [Obs("us_tga", "2099-01-07", None, "k")], [900_000.0] * 5, {}) == []


def test_unit_label_mismatch_fails_and_a_missing_label_does_not(catalog):
    entry = catalog["us_fed_total_assets"]
    ok_row = [("2099-01-07", 7_000_000.0)]
    expected = entry.labels_for("fred", "v2")
    assert expected == ("Millions of U.S. Dollars",)
    assert check_unit(expected, "Millions of U.S. Dollars") is None
    assert check_unit(expected, "  millions of  U.S.\xa0Dollars ") is None
    assert check_unit(expected, "Billions of Dollars") is not None
    assert check_unit(expected, None) is None
    assert check_unit(expected, "") is None
    assert check_unit((), "anything") is None
    assert check_series(entry, ok_row, [], {}, connector="fred", route="v2", unit_seen="Billions of Dollars") == [
        "unit:us_fed_total_assets"
    ]
    assert check_series(entry, ok_row, [], {}, connector="fred", route="v2", unit_seen="Millions of U.S. Dollars") == []
    assert check_series(entry, ok_row, [], {}, connector="fred", route="v2", unit_seen=None) == []
    # a connector with no recorded expectation checks nothing
    assert check_series(entry, ok_row, [], {}, connector="nyfed", route="x", unit_seen="Billions of Dollars") == []


def test_pboc_label_spellings_normalise_together(catalog):
    entry = catalog["cn_m2"]
    expected = entry.labels_for("pboc", "money_supply")
    assert check_unit(expected, "Unit: 100 Million Yuan") is None
    assert check_unit(expected, "Unit:100 Million\r\n  Yuan") is None
    assert check_unit(expected, "Unit: Million Yuan") is not None
    assert normalise_label("A\xa0 B\n\tC") == "a b c"


def _vintage(repo_root, name, date):
    with (repo_root / "tests/fixtures/alfred" / name).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0][0] == "observation_date"
    return float(dict((r[0], r[1]) for r in rows[1:])[date])


def test_recorded_wtregen_switch_gives_unit_switch_and_the_wdtgal_pair_does_not(repo_root, catalog):
    before = _vintage(repo_root, "vintage_wtregen_20251105.csv", "2025-10-29")
    after = _vintage(repo_root, "vintage_wtregen_20251204.csv", "2025-10-29")
    assert before != after
    assert round(after / before, 6) == UNIT_SWITCH_FACTOR  # the recorded ratio, read from the files
    assert is_unit_switch(before, after) and is_unit_switch(after, before)
    # carried by the TGA entry: the new value is inside the band, only the switch guard objects
    entry = catalog["us_tga"]
    assert check_band(after, entry.band, entry.zero_allowed)
    problems = check_series(entry, [("2025-10-29", after)], [], {"2025-10-29": before})
    assert problems == ["unit_switch:us_tga:2025-10-29"]

    old = _vintage(repo_root, "vintage_wdtgal_20251016.csv", "2025-10-15")
    new = _vintage(repo_root, "vintage_wdtgal_20251204.csv", "2025-10-15")
    assert not is_unit_switch(old, new)
    assert check_series(entry, [("2025-10-15", new)], [], {"2025-10-15": old}) == []


def test_unit_switch_tolerance_edges():
    assert UNIT_SWITCH_TOLERANCE == 0.05
    assert is_unit_switch(1.0, 1000.0 * 10**0.04)
    assert is_unit_switch(1.0, 1000.0 / 10**0.04)
    assert not is_unit_switch(1.0, 1000.0 * 10**0.06)
    assert not is_unit_switch(1.0, 1.0) and not is_unit_switch(1.0, 100.0) and not is_unit_switch(1.0, 10_000.0)
    assert not is_unit_switch(0.0, 1000.0) and not is_unit_switch(1.0, 0.0) and not is_unit_switch(-1.0, -1000.0)


def test_every_catalog_band_equals_the_band_recomputed_by_its_rule(repo_root, catalog):
    for series_id, entry in catalog.items():
        assert "0.5 x smallest positive" in entry.band_rule and "2 x largest" in entry.band_rule
        values = [float(text) for _, text in _source_rows(repo_root, series_id, entry.band_source)]
        assert values, series_id
        zero = any(v == 0.0 for v in values)
        lo = 0.0 if zero else 0.5 * min(v for v in values if v > 0.0)
        hi = 2.0 * max(values)
        assert repr(entry.band[0]) == repr(lo), series_id
        assert repr(entry.band[1]) == repr(hi), series_id
        assert entry.zero_allowed is zero, series_id
        if series_id.startswith("ECB_EXR_"):
            assert entry.band_source == f"research/phase1/inputs/{series_id}.csv"
        else:
            assert entry.band_source == GOLDEN


def test_catalog_series_are_exactly_the_series_the_methodology_consumes(repo_root, catalog):
    assert set(catalog) == _consumed_ids(repo_root)
    assert len(catalog) == 22


def test_catalog_carries_the_methodology_constants_and_the_coverage_fallbacks(repo_root, catalog):
    meth = _methodology(repo_root)
    assert catalog["jp_m2"].definition_step_months == tuple(meth["inputs"]["jp_m2"]["definition_step_months"])
    assert catalog["cn_pboc_assets"].bis_to_native == meth["inputs"]["cn_pboc_assets"]["bis_to_native"]
    assert [s for s, e in catalog.items() if e.bis_to_native is not None] == ["cn_pboc_assets"]
    assert [s for s, e in catalog.items() if e.definition_step_months] == ["jp_m2"]
    expected = {
        "us_tga": ("treasury",),
        "us_m2": ("fedboard",),
        "us_on_rrp": ("fred",),
        "ea_m2": ("dbnomics",),
        "cn_pboc_assets": ("bis",),
    }
    for series_id, entry in catalog.items():
        if series_id.startswith("DEX"):
            assert entry.primary == "fred" and entry.fallbacks == ("fred", "fedboard")
            assert entry.labels_for("fred", "v2") == (meth["fx_series"][series_id]["native_unit"],)
        elif series_id.startswith("ECB_EXR_"):
            assert entry.primary == "ecb" and entry.fallbacks == ()
        else:
            assert entry.fallbacks == expected.get(series_id, ()), series_id
    assert {e.primary for e in catalog.values()} == set(PRIMARY_ORDER)
    for series_id, window in (("us_tga", 26), ("us_m2", 12), ("DEXJPUS", 60), ("ECB_EXR_USD", 60)):
        assert catalog[series_id].ratio_window == window


def test_catalog_validation_rejects_a_bad_entry():
    from gli.connectors import catalog as cat

    good = {
        "frequency": "weekly",
        "unit_labels": {},
        "band": [1.0, 2.0],
        "band_rule": "r",
        "band_source": "s",
        "zero_allowed": False,
        "ratio_window": 26,
        "primary": "fred",
        "fallbacks": [],
    }
    assert cat._entry("x", good).band == (1.0, 2.0)
    for patch in (
        {"band": [2.0, 1.0]},
        {"band": [0.0, 1.0]},
        {"primary": "os"},
        {"fallbacks": ["nope"]},
        {"frequency": "hourly"},
        {"ratio_window": 2},
        {"ratio_scope": "latest"},
        {"unit_labels": {"os": ["x"]}},
    ):
        with pytest.raises(CatalogError):
            cat._entry("x", {**good, **patch})
    with pytest.raises(CatalogError):
        cat._entry("x", {k: v for k, v in good.items() if k != "band_rule"})


# ---------------------------------------------------------------------------
# The contract helpers: perform, fetch_requests, records
# ---------------------------------------------------------------------------


class _Secret:
    """Stand-in for gli.redact.Secret: anything with reveal()."""

    def __init__(self, value):
        self._v = value

    def reveal(self):
        return self._v

    def __repr__(self):
        return "Secret('****')"


class _Resp:
    status = 200
    content_type = "text/csv"
    body = b"a,b\n"
    url_redacted = "https://example.test/x?id=A"


class FetchFailed(Exception):
    """Same shape as gli.httpclient.FetchFailed: code and url_redacted, nothing else."""

    def __init__(self, code, url_redacted):
        super().__init__(f"{code}: {url_redacted}")
        self.code = code
        self.url_redacted = url_redacted


class _Client:
    def __init__(self, fail_for=()):
        self.calls = []
        self.fail_for = set(fail_for)

    def get(self, url, *, params=None, headers=None):
        self.calls.append((url, params, headers))
        if url in self.fail_for:
            raise FetchFailed("timeout", url)
        return _Resp()


class _Conn:
    name = "demo"
    version = "1"

    def __init__(self, requests):
        self._requests = requests

    def requests(self, ctx):
        return self._requests


NOW = dt.datetime(2026, 11, 24, 12, 0, tzinfo=dt.UTC)


def test_perform_reveals_secrets_only_at_call_time_and_stores_the_redacted_url(sentinel_key):
    request = Request("demo:r:A", "r", "https://example.test/x", params={"api_key": _Secret(sentinel_key), "id": "A"})
    assert sentinel_key not in repr(request)
    client = _Client()
    payload = perform(client, request, connector=_Conn([]), now=NOW)
    assert client.calls == [("https://example.test/x", {"api_key": sentinel_key, "id": "A"}, None)]
    assert isinstance(payload, Payload)
    assert payload.url_redacted == _Resp.url_redacted and sentinel_key not in repr(payload)
    assert (payload.connector, payload.connector_version, payload.source_key, payload.route) == (
        "demo",
        "1",
        "demo:r:A",
        "r",
    )
    assert payload.fetched_at == "2026-11-24T12:00:00Z" and payload.origin == "live" and payload.body == b"a,b\n"


def test_fetch_requests_records_a_failed_request_without_its_text_and_lets_faults_through():
    ok = Request("demo:r:A", "r", "https://example.test/a")
    bad = Request("demo:r:B", "r", "https://example.test/b", params={"api_key": _Secret("zz")})
    ctx = FetchContext(now=NOW, settings=None, purpose="run")
    out = fetch_requests(_Conn([ok, bad, ok]), _Client(fail_for={"https://example.test/b"}), ctx)
    assert [type(o).__name__ for o in out] == ["Payload", "FetchFailure", "Payload"]
    assert out[1] == FetchFailure("demo:r:B", "r", "timeout", "https://example.test/b")

    class Boom(Exception):
        code = "x"
        url_redacted = "y"

    class _BoomClient(_Client):
        def get(self, url, *, params=None, headers=None):
            raise Boom("secret text")

    with pytest.raises(Boom):
        fetch_requests(_Conn([ok]), _BoomClient(), ctx)


def test_records_validate_their_arguments():
    with pytest.raises(ValueError):
        FetchContext(now=NOW, settings=None, purpose="sometimes")
    with pytest.raises(ValueError):
        RouteInfo("r", "primary", enabled=False)
    with pytest.raises(ValueError):
        RouteInfo("r", "boss", enabled=True)
    assert RouteInfo("r", "fallback", enabled=False, reason="no recorded response").enabled is False
    err = ParseError("bad")
    assert err.code == "parse" and isinstance(err, ValueError)
    assert ParseError("gone", code="not_found").code == "not_found"
    obs = Obs("us_tga", "2026-11-11", 1.0, "fred:v1:WDTGAL")
    assert (obs.role, obs.flag, obs.known_at, obs.vintage_kind) == ("primary", None, None, "snapshot")
