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
    # the eight pages above, the Japan M2 page recorded for the owner's G1 answer on K25, and the two
    # pages recorded in the K33 follow-up (MYAGM2CNM189N China M2 and MYAGM2JPM189N Japan M2 not seasonally adjusted)
    assert len(list((ROOT / "tests/fixtures/fred").glob("series_page_*.meta.json"))) == 11


def test_japan_m2_fred_mirror_facts_match_their_fixtures():
    """K25 (owner, G1): MYAGM2JPM189S facts are re-derived from the stored fixtures."""
    import probe_fred

    series = fact("fred", "jp_m2_fred_series")
    rows = fixture_bytes(series["fixture"]).decode("utf-8").strip().splitlines()
    assert rows[0].split(",") == series["header"] == ["observation_date", "MYAGM2JPM189S"]
    data = [row.split(",") for row in rows[1:]]
    assert series["row_count"] == len(data)
    assert (series["first_date"], series["first_value"]) == tuple(data[0])
    assert (series["last_date"], series["last_value"]) == tuple(data[-1])
    page = fact("fred", "myagm2jpm189s_series_page")
    parsed = probe_fred.parse_series_page(fixture_bytes(page["fixture"]))
    for key in ("units_line", "frequency_line", "updated", "next_release_date", "release_name", "source"):
        assert page[key] == parsed[key], key
    assert page["latest_observation"] == parsed["latest_observation"]
    compare = fact("fred", "jp_m2_fred_vs_boj_2003_04")
    by_date = {date: value for date, value in data}
    assert compare["fred_value_yen"] == by_date["2003-04-01"]
    boj_rows = fixture_bytes(compare["compared_fixture"]).decode("utf-8").splitlines()
    boj = [r.split(",")[7] for r in boj_rows if r.startswith("MAM1NAM2M2MO,") and r.split(",")[6] == "200304"]
    assert boj == [compare["boj_value_100_million_yen"]]
    assert int(compare["boj_value_yen"]) == int(boj[0]) * 100_000_000
    assert compare["ratio"] == int(compare["fred_value_yen"]) / int(compare["boj_value_yen"])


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


# --------------------------------------------------------------------------
# Task 3: ALFRED vintage lists, sample vintages, unit switch, traps, bulk POST
# --------------------------------------------------------------------------

import re
from urllib.parse import parse_qs, urlsplit

ALFRED_DIR = ROOT / "tests" / "fixtures" / "alfred"
TRAP_NAMES = {"vintage_before_first_walcl", "vintage_multi_id_trap", "vintage_comma_list"}


def sidecar(family, name):
    return json.loads((ROOT / "tests" / "fixtures" / family / f"{name}.meta.json").read_text(encoding="utf-8"))


def csv_rows(path):
    lines = fixture_bytes(path).decode("utf-8-sig").splitlines()
    return lines[0].split(","), [line.split(",") for line in lines[1:] if line.strip()]


def option_dates(downloaddata_path):
    """Vintage option dates of the downloaddata form, parsed with a regex of its own."""
    html = fixture_bytes(downloaddata_path).decode("utf-8")
    block = re.search(r'<select id="form_selected_vintage_dates".*?</select>', html, flags=re.S)
    assert block, f"no vintage select in {downloaddata_path}"
    return re.findall(r'<option value="(\d{4}-\d{2}-\d{2})"', block.group(0))


@pytest.mark.parametrize("series", SERIES_14)
def test_vintage_facts_match_the_downloaddata_fixture(series):
    record = fact("alfred", f"{series.lower()}_vintages")
    dates = option_dates(record["fixture"])
    assert dates, series
    assert record["vintage_count"] == len(dates)
    assert record["earliest_vintage"] == min(dates)
    assert record["latest_vintage"] == max(dates)
    html = fixture_bytes(record["fixture"]).decode("utf-8")
    assert re.search(r'name="form\[obs_start_date\]"[^>]*value="%s"' % record["obs_start"], html)
    assert re.search(r'name="form\[obs_end_date\]"[^>]*value="%s"' % record["obs_end"], html)


def test_every_series_has_a_downloaddata_fixture():
    assert len(list(ALFRED_DIR.glob("downloaddata_*.meta.json"))) >= 14


def test_sample_vintage_headers_carry_the_requested_vintage():
    samples = sorted(
        p.name[: -len(".meta.json")]
        for p in ALFRED_DIR.glob("vintage_*.meta.json")
        if p.name[: -len(".meta.json")] not in TRAP_NAMES
    )
    assert len(samples) >= 12
    for name in samples:
        meta = sidecar("alfred", name)
        assert meta["status"] == 200, name
        requested = parse_qs(urlsplit(meta["url"]).query)["vintage_date"]
        assert len(requested) == 1 and "," not in requested[0], name
        header, rows = csv_rows(f"tests/fixtures/alfred/{name}.csv")
        assert len(header) == 2, f"{name}: one value column expected"
        assert header[1].endswith("_" + requested[0].replace("-", "")), f"{name}: {header}"
        assert rows, name
        # nothing newer than the vintage can be known on the vintage date
        assert rows[-1][0] <= requested[0], f"{name}: last row {rows[-1][0]} after vintage {requested[0]}"


def _number(text):
    return float(text.replace(",", ""))


def _recomputed_ratio(old_name, new_name):
    _h, old_rows = csv_rows(f"tests/fixtures/alfred/{old_name}.csv")
    _h, new_rows = csv_rows(f"tests/fixtures/alfred/{new_name}.csv")
    old = {r[0]: r[1] for r in old_rows if r[1] not in (".", "")}
    new = {r[0]: r[1] for r in new_rows if r[1] not in (".", "")}
    common = max(set(old) & set(new))
    return common, old[common], new[common], _number(new[common]) / _number(old[common])


def test_wtregen_unit_switch_is_recomputed_from_the_fixtures():
    record = fact("alfred", "wtregen_unit_switch")
    common, old, new, ratio = _recomputed_ratio("vintage_wtregen_20251105", "vintage_wtregen_20251204")
    assert (record["common_date"], record["older_value"], record["newer_value"]) == (common, old, new)
    assert record["ratio"] == pytest.approx(ratio)
    assert record["switch_observed"] is (500 < ratio < 2000)


def test_wdtgal_unit_check_is_recomputed_from_the_fixtures():
    record = fact("alfred", "wdtgal_unit_check")
    common, old, new, ratio = _recomputed_ratio("vintage_wdtgal_20251016", "vintage_wdtgal_20251204")
    assert (record["common_date"], record["older_value"], record["newer_value"]) == (common, old, new)
    assert record["ratio"] == pytest.approx(ratio)
    assert record["switch_observed"] is (500 < ratio < 2000)


def test_vintage_before_the_first_one_is_a_404():
    assert sidecar("alfred", "vintage_before_first_walcl")["status"] == 404
    record = fact("alfred", "vintage_before_first_walcl_shape")
    assert record["status"] == 404
    assert record["bytes"] == sidecar("alfred", "vintage_before_first_walcl")["bytes"]


def test_multi_id_and_comma_traps_match_their_fixtures():
    header, rows = csv_rows("tests/fixtures/alfred/vintage_multi_id_trap.csv")
    record = fact("alfred", "vintage_multi_id_trap_shape")
    assert record["header"] == header
    suffixes = [h.rsplit("_", 1)[1] for h in header[1:]]
    assert record["suffixes"] == suffixes
    assert record["suffix_honours_vintage"] == [s == "20200109" for s in suffixes]
    honoured = rows[0][0] >= "2019-12-01" and rows[-1][0] <= "2020-01-31"
    assert record["cosd_coed_honoured"] is honoured
    header, _rows = csv_rows("tests/fixtures/alfred/vintage_comma_list.csv")
    comma = fact("alfred", "vintage_comma_list_shape")
    assert comma["applied"] == header[1].rsplit("_", 1)[1]


def test_alfred_routes_exist():
    graph = route("alfred", "alfredgraph_csv")
    post = route("alfred", "alfred_downloaddata_post")
    for record in (graph, post):
        assert isinstance(record["serves_vintages"], bool)
        assert record["limits"] and record["verdict"]
        for path in record["evidence_fixtures"]:
            assert (ROOT / path).is_file(), path


def test_bulk_post_outcome_is_recomputed_from_the_zip():
    import io
    import zipfile

    record = fact("alfred", "downloaddata_post_walcl_shape")
    meta = sidecar("alfred", "downloaddata_post_walcl")
    assert meta["method"] == "POST" and meta["request_form_keys"] == record["request_form_keys"]
    assert "form[selected_vintage_dates][]" in meta["request_form_keys"]
    body = fixture_bytes(record["fixture"])
    suffixes = set()
    if body[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            for member in archive.namelist():
                if member.endswith(".csv"):
                    first = archive.read(member).decode("utf-8").splitlines()[0]
                    suffixes |= {c.rsplit("_", 1)[1] for c in first.split(",")[1:] if "_" in c}
    wanted = {"20200109", "20200116", "20200123"}
    assert record["holds_requested_vintages"] is wanted.issubset(suffixes)
    assert route("alfred", "alfred_downloaddata_post")["serves_vintages"] is wanted.issubset(suffixes)
    assert len(list(ALFRED_DIR.glob("downloaddata_post_*.meta.json"))) == 1, "exactly one POST fixture"
    calls = [k for k in evidence("alfred") if k[1] == "call" and k[2].startswith("downloaddata_post")]
    assert len(calls) == 1


def test_full_backfill_request_count_equals_the_recomputed_sums():
    record = fact("alfred", "full_backfill_request_count")
    counts = {s: len(option_dates(f"tests/fixtures/alfred/downloaddata_{s.lower()}.html")) for s in SERIES_14}
    pillar = ("WALCL", "WDTGAL", "RRPONTSYD", "M2NS")
    assert record["us_pillar_requests"] == sum(counts[s] for s in pillar)
    assert record["all_14_requests"] == sum(counts.values())
    assert record["run_in_this_phase"] is False


def test_fred_and_alfred_request_volume_stays_within_the_cap():
    """D-10, D-20: at most 120 requests; parity repeats and retried attempts count too."""
    total = 0
    for family in ("fred", "alfred"):
        records = evidence(family)
        calls = [rec for (_f, kind, _n), rec in records.items() if kind == "call"]
        parity = [1 for (_f, kind, _n) in records if kind == "parity"]
        total += sum(rec.get("attempts", 1) for rec in calls) + len(parity)
    assert total <= 120, total


def test_no_key_reaches_a_sidecar_or_an_evidence_file():
    for family in ("fred", "alfred"):
        for path in sorted((ROOT / "tests" / "fixtures" / family).glob("*.meta.json")):
            text = path.read_text(encoding="utf-8").lower()
            assert "api_key=" not in text and "authorization" not in text and "bearer " not in text, path.name
        text = (EVIDENCE / f"{family}.jsonl").read_text(encoding="utf-8").lower()
        assert "api_key=" not in text and "bearer " not in text, family
