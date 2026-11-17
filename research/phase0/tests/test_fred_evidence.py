"""Offline checks of the FRED and ALFRED evidence recorded by probe_fred.py (plan 01-02).

Everything here reads fixtures and evidence already on disk; nothing calls the network.
Evidence values are compared with values recomputed from the fixture bytes, never
with constants copied from the research notes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import recorder

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "research" / "phase0" / "evidence"


def evidence(family):
    return recorder.load_evidence(family, root=EVIDENCE)


def fact(family, name):
    records = evidence(family)
    key = (family, "fact", name)
    assert key in records, f"no fact {name!r} in {family}.jsonl"
    return records[key]


def route(family, route_id):
    for (_fam, kind, _name), record in evidence(family).items():
        if kind == "route" and record.get("route_id") == route_id:
            return record
    raise AssertionError(f"no route record {route_id!r} in {family}.jsonl")


def fixture_bytes(path):
    return (ROOT / path).read_bytes()


def fixture_json(path):
    return json.loads(fixture_bytes(path).decode("utf-8"))


def v2_series(path, series):
    payload = fixture_json(path)
    for item in payload["series"]:
        if item["series_id"] == series:
            return payload, item
    raise AssertionError(f"{series} not in {path}")


def latest_good(entry):
    good = [o for o in entry["observations"] if o["value"] != "."]
    return good[-1]


def test_tracer_walcl_latest_fact_matches_its_fixture():
    record = fact("fred", "walcl_v2_latest")
    payload, entry = v2_series(record["fixture"], "WALCL")
    assert int(payload["release"]["release_id"]) == 20
    latest = latest_good(entry)
    assert record["value_as_published"] == latest["value"]
    assert record["date"] == latest["date"]


# --------------------------------------------------------------------------
# Task 2: FRED v2 for the 14 series, routes, series pages
# --------------------------------------------------------------------------

SERIES_14 = (
    "WALCL",
    "WDTGAL",
    "WTREGEN",
    "RRPONTSYD",
    "M2NS",
    "ECBASSETSW",
    "JPNASSETS",
    "DEXUSEU",
    "DEXJPUS",
    "DEXCHUS",
    "DEXUSUK",
    "DEXCAUS",
    "DEXSDUS",
    "DEXSZUS",
)
DEX_7 = SERIES_14[7:]
SERIES_PAGES_8 = ("WALCL", "WDTGAL", "WTREGEN", "RRPONTSYD", "M2NS", "DEXUSEU", "ECBASSETSW", "JPNASSETS")


@pytest.mark.parametrize("series", SERIES_14)
def test_v2_meta_latest_first_facts_match_their_fixtures(series):
    low = series.lower()
    meta = fact("fred", f"{low}_v2_meta")
    _payload, entry = v2_series(meta["fixture"], series)
    for key in ("units", "frequency", "last_updated", "copyright_id", "title", "seasonal_adjustment"):
        assert meta[key] == entry[key], f"{series} {key}"
    assert meta["units"] and meta["frequency"] and meta["last_updated"] and meta["copyright_id"]
    for which in ("latest", "first"):
        record = fact("fred", f"{low}_v2_{which}")
        assert record["value_as_published"] is not None, f"{series} {which} has no value"
        _payload, entry = v2_series(record["fixture"], series)
        good = [o for o in entry["observations"] if o["value"] != "."]
        expected = good[-1] if which == "latest" else good[0]
        assert record["value_as_published"] == expected["value"], f"{series} {which}"
        assert record["date"] == expected["date"], f"{series} {which}"


@pytest.mark.parametrize("series", DEX_7)
def test_dex_facts_carry_the_quote_direction_read_from_units(series):
    low = series.lower()
    meta = fact("fred", f"{low}_v2_meta")
    expected = "usd_per_foreign" if meta["units"].startswith("U.S. Dollars to One") else "foreign_per_usd"
    for name in (f"{low}_v2_meta", f"{low}_v2_latest", f"{low}_v2_first"):
        assert fact("fred", name)["quote_direction"] == expected
    assert expected == ("usd_per_foreign" if series in ("DEXUSEU", "DEXUSUK") else "foreign_per_usd")


def test_v2_ignores_vintage_params_matches_the_two_fixtures():
    import hashlib

    record = fact("fred", "v2_ignores_vintage_params")
    plain = hashlib.sha256(fixture_bytes("tests/fixtures/fred/v2_rel20_first_page.json")).hexdigest()
    with_params = hashlib.sha256(fixture_bytes("tests/fixtures/fred/v2_ignored_params.json")).hexdigest()
    assert record["sha256_without_params"] == plain
    assert record["sha256_with_params"] == with_params
    assert record["identical_body"] is (plain == with_params)


def test_failure_shapes_are_recorded_with_their_status():
    bad = json.loads(fixture_bytes("tests/fixtures/fred/v2_bad_cursor.json"))
    assert bad["code"] == 400 and "next_cursor" in bad["message"]
    v1 = json.loads(fixture_bytes("tests/fixtures/fred/v1_observations_no_key.json"))
    assert v1["error_code"] == 400 and "api_key" in v1["error_message"]
    for name, status in (
        ("v2_bad_cursor", 400),
        ("v1_observations_no_key", 400),
        ("fredgraph_unknown_series", 404),
    ):
        side = json.loads(fixture_bytes(f"tests/fixtures/fred/{name}.meta.json"))
        assert side["status"] == status, name


@pytest.mark.parametrize("route_id", ("fred_v2_header", "fredgraph_csv", "fred_v1_url_key"))
def test_fred_routes_exist_with_boolean_serves_vintages(route_id):
    record = route("fred", route_id)
    assert isinstance(record["serves_vintages"], bool)
    assert isinstance(record["serves_current"], bool)
    assert record["limits"] and record["verdict"]
    for path in record["evidence_fixtures"]:
        assert (ROOT / path).is_file(), path


def test_route_verdicts_agree_with_the_recorded_behaviour():
    ignores = fact("fred", "v2_ignores_vintage_params")["identical_body"]
    assert route("fred", "fred_v2_header")["serves_vintages"] is (not ignores)
    graph = fact("fred", "fredgraph_vintage_date_ignored")
    csv = fixture_bytes(graph["fixture"]).decode("utf-8").splitlines()[1:]
    after = [line for line in csv if line.split(",")[0] > "2020-01-09"]
    assert graph["vintage_ignored"] is bool(after)
    assert route("fred", "fredgraph_csv")["serves_vintages"] is (not bool(after))
    assert route("fred", "fred_v1_url_key")["works_in_container"] is False


def test_series_page_facts_are_reparsed_from_the_fixtures():
    import probe_fred

    for series in SERIES_PAGES_8:
        record = fact("fred", f"{series.lower()}_series_page")
        parsed = probe_fred.parse_series_page(fixture_bytes(record["fixture"]))
        for key in ("units_line", "frequency_line", "updated", "next_release_date", "release_name", "source"):
            assert record[key] == parsed[key], f"{series} {key}"
            assert parsed[key], f"{series} {key} empty"
        assert record["latest_observation"] == parsed["latest_observation"]
    assert len(list((ROOT / "tests/fixtures/fred").glob("series_page_*.meta.json"))) == 8


def test_key_free_csv_facts_match_their_fixtures():
    cur = fact("fred", "fredgraph_walcl_current_shape")
    rows = fixture_bytes(cur["fixture"]).decode("utf-8").strip().splitlines()
    assert rows[0].split(",") == cur["header"] == ["observation_date", "WALCL"]
    date, value = rows[-1].split(",")
    assert (cur["date"], cur["value_as_published"]) == (date, value)
    cn = fact("fred", "cn_m2_oecd_last_observation")
    assert cn["date"] and cn["value_as_published"]
    last_good = [r for r in fixture_bytes(cn["fixture"]).decode("utf-8").strip().splitlines()[1:] if r.split(",")[1] not in (".", "")][-1]
    assert last_good.split(",")[0] == cn["date"]
