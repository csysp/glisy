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
