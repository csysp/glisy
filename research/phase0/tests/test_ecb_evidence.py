"""Offline checks of the recorded ECB fixtures and facts (family ``ecb``).

Nothing here touches the network: every fact is recomputed from the fixture that
``research/phase0/probe_ecb.py`` stored. Facts are looked up with
``recorder.load_evidence("ecb")`` so only the ECB evidence file is opened.
"""

from __future__ import annotations

import pytest

import recorder
from probe_ecb import iso_week_friday, parse_sdmx_csv


@pytest.fixture(scope="module")
def evidence(repo_root):
    return recorder.load_evidence("ecb", root=repo_root / "research" / "phase0" / "evidence")


@pytest.fixture(scope="module")
def fixtures_dir(repo_root):
    return repo_root / "tests" / "fixtures" / "ecb"


def fact(evidence, name):
    return evidence[("ecb", "fact", name)]


def rows_of(repo_root, record):
    return parse_sdmx_csv((repo_root / record["fixture"]).read_bytes())


# -- week to Friday mapping ----------------------------------------------------


def test_week_45_of_2026_is_friday_6_november():
    assert iso_week_friday("2026-W45") == "2026-11-06"


def test_week_53_of_1998_is_friday_1_january_1999():
    assert iso_week_friday("1998-W53") == "1999-01-01"


def test_iso_week_friday_rejects_a_non_week_period():
    with pytest.raises(ValueError):
        iso_week_friday("2026-10")


def test_parse_sdmx_csv_tolerates_bom_and_crlf():
    raw = b"\xef\xbb\xbfA,B\r\n1,2\r\n3,4\r\n"
    assert parse_sdmx_csv(raw) == [{"A": "1", "B": "2"}, {"A": "3", "B": "4"}]


# -- Eurosystem assets, recent window -----------------------------------------


def test_ilm_latest_value_is_the_last_fixture_row(repo_root, evidence):
    record = fact(evidence, "ilm_latest")
    last = rows_of(repo_root, record)[-1]
    assert record["value_as_published"] == last["OBS_VALUE"]
    assert record["time_period"] == last["TIME_PERIOD"]
    assert record["friday"] == iso_week_friday(last["TIME_PERIOD"])


def test_ilm_meta_unit_mult_equals_the_fixture_column(repo_root, evidence):
    record = fact(evidence, "ilm_meta")
    rows = rows_of(repo_root, record)
    assert {row["UNIT_MULT"] for row in rows} == {record["unit_mult"]}
    assert record["unit_mult"] == record["value_as_published"]
    assert {row["UNIT"] for row in rows} == {record["unit"]}


def test_ilm_week_45_fact_matches_its_row(repo_root, evidence):
    record = fact(evidence, "ilm_2026w45")
    row = next(r for r in rows_of(repo_root, record) if r["TIME_PERIOD"] == "2026-W45")
    assert record["value_as_published"] == row["OBS_VALUE"]
    assert record["friday"] == "2026-11-06"


# -- euro area M2 ----------------------------------------------------------------


def test_m2_latest_value_and_status_equal_the_last_row(repo_root, evidence):
    record = fact(evidence, "bsi_m2_latest")
    last = rows_of(repo_root, record)[-1]
    assert record["value_as_published"] == last["OBS_VALUE"]
    assert record["obs_status"] == last["OBS_STATUS"]
    assert record["time_period"] == last["TIME_PERIOD"]


def test_m2_meta_matches_the_fixture_columns(repo_root, evidence):
    record = fact(evidence, "bsi_m2_meta")
    rows = rows_of(repo_root, record)
    for column, field in (("UNIT", "unit"), ("UNIT_MULT", "unit_mult"), ("DECIMALS", "decimals")):
        assert {row[column] for row in rows} == {record[field]}


def test_earliest_windows_match_their_first_rows(repo_root, evidence):
    for name in ("bsi_m2_first", "ilm_first_obs"):
        record = fact(evidence, name)
        rows = rows_of(repo_root, record)
        assert record["value_as_published"] == rows[0]["OBS_VALUE"]
        assert record["time_period"] == rows[0]["TIME_PERIOD"]
        assert record["periods"] == [r["TIME_PERIOD"] for r in rows]
    ilm = fact(evidence, "ilm_first_obs")
    assert ilm["fridays"] == [iso_week_friday(p) for p in ilm["periods"]]


# -- reference FX --------------------------------------------------------------------

EXPECTED_FX_KEYS = {
    f"EXR.D.{ccy}.EUR.SP00.A" for ccy in ("USD", "JPY", "GBP", "CAD", "SEK", "CHF", "CNY")
}


def test_exr_keys_lists_exactly_the_seven_keys_in_the_fixture(repo_root, evidence):
    record = fact(evidence, "exr_keys")
    in_fixture = {row["KEY"] for row in rows_of(repo_root, record)}
    assert in_fixture == EXPECTED_FX_KEYS
    assert {entry["key"] for entry in record["keys"]} == in_fixture
    assert record["key_count"] == 7


def test_exr_latest_values_are_the_last_row_per_key(repo_root, evidence):
    record = fact(evidence, "exr_keys")
    last_per_key = {}
    for row in rows_of(repo_root, record):
        last_per_key[row["KEY"]] = row
    for entry in record["keys"]:
        row = last_per_key[entry["key"]]
        assert entry["latest_value"] == row["OBS_VALUE"]
        assert entry["latest_date"] == row["TIME_PERIOD"]


def test_exr_quote_direction_follows_from_the_fixture_columns(repo_root, evidence):
    record = fact(evidence, "exr_keys")
    rows = rows_of(repo_root, record)
    assert record["quote_direction"] == "foreign currency per 1 EUR"
    assert {row["CURRENCY_DENOM"] for row in rows} == {"EUR"} == set(record["currency_denom_values"])
    assert all(row["UNIT"] == row["CURRENCY"] for row in rows)
    assert record["unit_equals_currency"] is True
    assert all("/Euro " in row["TITLE"] + " " for row in rows)
    assert record["titles_are_currency_over_euro"] is True
    assert all("2.15 pm (C.E.T.)" in row["TITLE_COMPL"] for row in rows)


def test_exr_first_usd_matches_its_row(repo_root, evidence):
    record = fact(evidence, "exr_first_usd")
    first = rows_of(repo_root, record)[0]
    assert record["value_as_published"] == first["OBS_VALUE"]
    assert record["time_period"] == first["TIME_PERIOD"]


# -- accession-month break windows -----------------------------------------------------


def _break_fact_names(evidence):
    return sorted(
        name for (_f, kind, name) in evidence if kind == "fact" and name.startswith("breaks_")
    )


def test_there_is_a_break_fact_for_each_of_the_six_windows(evidence):
    names = _break_fact_names(evidence)
    for window in (
        "bsi_m2_full_2015",
        "bsi_m2_full_2023",
        "bsi_m2_full_2026",
        "ilm_full_2015",
        "ilm_full_2023",
        "ilm_full_2026",
    ):
        assert any(n in (f"breaks_{window}", f"breaks_{window}_dates") for n in names), window


def test_break_fact_values_appear_in_their_fixture(repo_root, evidence):
    for name in _break_fact_names(evidence):
        record = fact(evidence, name)
        rows = rows_of(repo_root, record)
        fixture_values = {
            (r["TIME_PERIOD"], col, val) for r in rows for col, val in r.items() if val
        }
        for entry in record["nonempty_values"]:
            assert (entry["time_period"], entry["column"], entry["value"]) in fixture_values, name
        # the fixture holds no non-empty value in those columns that the fact omits
        recomputed = [
            (r["TIME_PERIOD"], c, r[c]) for r in rows for c in record["columns"] if r.get(c)
        ]
        assert len(recomputed) == len(record["nonempty_values"]), name
        assert record["rows"] == len(rows), name
        # break attributes proper (everything but the TITLE_COMPL wording) agree too
        assert record["nonempty_break_attribute_values"] == [
            v for v in record["nonempty_values"] if v["column"] != "TITLE_COMPL"
        ], name


# -- structure endpoints -----------------------------------------------------------------


def test_structure_dimension_ids_are_in_the_xml_in_listed_order(repo_root, evidence):
    for name in ("datastructure_ecb_bsi1", "datastructure_ecb_ilm1"):
        record = fact(evidence, f"structure_{name}")
        text = (repo_root / record["fixture"]).read_text(encoding="utf-8")
        positions = [text.index(f'id="{dim}"') for dim in record["dimensions"]]
        assert positions == sorted(positions), name
        assert record["dimensions"], name


# -- failure shapes -------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["fail_unknown_key", "fail_unknown_flow", "fail_malformed_key"])
def test_failure_fixture_has_the_recorded_status(repo_root, evidence, fixtures_dir, name):
    import json

    record = fact(evidence, f"failure_{name}")
    sidecar = json.loads((fixtures_dir / f"{name}.meta.json").read_text(encoding="utf-8"))
    assert sidecar["status"] == record["status"] == record["expected_status"]
    body = (repo_root / record["fixture"]).read_bytes().decode("utf-8", errors="replace")
    assert body.startswith(record["body_start"])
    assert len(record["body_start"]) <= 120


# -- revision behaviour -------------------------------------------------------------------


def test_include_history_fact_matches_the_two_fixtures(repo_root, evidence):
    record = fact(evidence, "include_history_serves_versions")
    counts = {}
    for path in record["fixtures"]:
        rows = parse_sdmx_csv((repo_root / path).read_bytes())
        assert rows, path
        for row in rows:
            counts[row["TIME_PERIOD"]] = counts.get(row["TIME_PERIOD"], 0) + 1
    assert record["serves_versions"] is any(n > 1 for n in counts.values())
    for info in record["per_fixture"].values():
        for attrs in info["version_attributes"]:
            assert attrs["time_period"] in counts
    # the periods tested are the oldest and latest the updatedAfter call returned
    updated = fact(evidence, "bsi_m2_updated_after")
    assert record["tested_period_old"] == updated["earliest_period"]
    assert record["tested_period_latest"] == updated["latest_period"]


def test_include_history_version_attributes_are_in_the_fixtures(repo_root, evidence):
    record = fact(evidence, "include_history_serves_versions")
    for path in record["fixtures"]:
        rows = parse_sdmx_csv((repo_root / path).read_bytes())
        label = "old" if path.endswith("_old.csv") else "latest"
        recorded = record["per_fixture"][label]["version_attributes"]
        assert recorded == [
            {
                "time_period": r["TIME_PERIOD"],
                "ACTION": r.get("ACTION"),
                "VALID_FROM": r.get("VALID_FROM"),
                "VALID_TO": r.get("VALID_TO"),
                "OBS_STATUS": r.get("OBS_STATUS"),
            }
            for r in rows
        ]


def test_updated_after_counts_equal_the_fixture_row_count(repo_root, evidence):
    record = fact(evidence, "bsi_m2_updated_after")
    rows = rows_of(repo_root, record)
    periods = sorted({r["TIME_PERIOD"] for r in rows})
    assert record["observations"] == len(rows)
    assert record["earliest_period"] == periods[0]
    assert record["latest_period"] == periods[-1]
    assert record["value_as_published"] == rows[-1]["OBS_VALUE"]


def test_ilm_updated_after_periods_and_fridays(repo_root, evidence):
    record = fact(evidence, "ilm_updated_after")
    rows = rows_of(repo_root, record)
    assert record["periods"] == [r["TIME_PERIOD"] for r in rows]
    assert record["fridays"] == [iso_week_friday(p) for p in record["periods"]]


# -- release calendar and statement timing ------------------------------------------------


def test_calendar_oct_2026_date_time_text_is_in_the_page(repo_root, evidence):
    from probe_ecb import calendar_entries, page_text

    record = fact(evidence, "ecb_calendar_oct2026")
    raw = (repo_root / record["fixture"]).read_bytes().decode("utf-8")
    assert f"{record['date_text']} {record['time_text']}" in raw
    assert "Reference period: Oct-2026" in raw
    entry = next(e for e in calendar_entries(page_text(raw.encode("utf-8"))) if e["reference_period"] == "Oct-2026")
    assert (entry["date"], entry["time"]) == (record["date_text"], record["time_text"])
    assert record["printed_text"] == entry["printed"]
    # whether a zone is printed is read from the printed line, not assumed
    assert record["zone_printed"] is any(z in entry["printed"] for z in ("CET", "CEST", "C.E.T"))


def test_calendar_next_scheduled_dates_are_in_the_page(repo_root, evidence):
    record = fact(evidence, "ecb_calendar_oct2026")
    raw = (repo_root / record["fixture"]).read_bytes().decode("utf-8")
    assert record["next_scheduled"]
    for item in record["next_scheduled"]:
        assert f"{item['date']} {item['time']}" in raw
        assert f"Reference period: {item['reference_period']}" in raw


def test_wfs_rule_is_in_the_page_and_the_derived_dates_follow_it(repo_root, evidence):
    import datetime as dt

    record = fact(evidence, "ecb_wfs_publication")
    assert record["status"] == 200
    raw = (repo_root / record["fixture"]).read_bytes().decode("utf-8")
    assert record["value_as_published"] in raw
    assert "published on a Tuesday" in record["rule_text"]
    for item in record["derived_latest_two"]:
        friday = dt.date.fromisoformat(item["reporting_friday"])
        assert friday.weekday() == 4
        assert item["derived"] is True
        assert dt.date.fromisoformat(item["publication_by_rule"]) - friday == dt.timedelta(days=4)
    for exc in record["exceptions"]:
        assert exc["reporting_date"] in raw and exc["publication_date"] in raw


def test_wfs_old_path_redirect_is_recorded(fixtures_dir):
    import json

    old = json.loads((fixtures_dir / "wfs_index.meta.json").read_text(encoding="utf-8"))
    new = json.loads((fixtures_dir / "wfs_index_moved.meta.json").read_text(encoding="utf-8"))
    assert old["status"] in (301, 302, 307, 308)
    assert old["headers"]["location"] == new["url"]
    assert new["status"] == 200


def test_release_lags_recompute_from_the_fixtures(repo_root, evidence):
    import datetime as dt

    from probe_ecb import period_end

    record = fact(evidence, "ecb_release_lags")
    today = dt.date.fromisoformat(record["today_utc"])
    m2 = parse_sdmx_csv((repo_root / "tests/fixtures/ecb/bsi_m2_recent.csv").read_bytes())[-1]
    ilm = parse_sdmx_csv((repo_root / "tests/fixtures/ecb/ilm_recent.csv").read_bytes())[-1]
    assert record["m2_latest_period"] == m2["TIME_PERIOD"]
    assert record["m2_obs_status"] == m2["OBS_STATUS"]
    assert record["m2_days_since_period_end"] == (today - period_end(m2["TIME_PERIOD"])).days
    assert record["ilm_latest_friday"] == iso_week_friday(ilm["TIME_PERIOD"])
    friday = dt.date.fromisoformat(record["ilm_latest_friday"])
    assert record["ilm_days_since_friday"] == (today - friday).days
