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
