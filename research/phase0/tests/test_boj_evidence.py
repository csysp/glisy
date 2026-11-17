"""Offline checks that the recorded BOJ facts match the recorded BOJ fixtures.

Nothing here touches the network: every assertion re-derives a recorded fact from
the bytes under ``tests/fixtures/boj`` with the same helpers the probe uses.
"""

from __future__ import annotations

import json

import pytest

import recorder
from probe_boj import (
    csv_periods,
    find_code_by_name,
    json_series,
    last_non_null,
    parse_boj_csv,
    parse_boj_json,
)

FAMILY = "boj"


@pytest.fixture(scope="module")
def fixtures(repo_root):
    return repo_root / "tests" / "fixtures" / FAMILY


@pytest.fixture(scope="module")
def evidence(repo_root):
    return recorder.load_evidence(FAMILY, root=repo_root / "research" / "phase0" / "evidence")


def _fact(evidence, name):
    return evidence[(FAMILY, "fact", name)]


def _sidecar(fixtures, name):
    return json.loads((fixtures / f"{name}.meta.json").read_text(encoding="utf-8"))


# -- parse helpers ----------------------------------------------------------------


def test_parse_boj_csv_reads_preamble_and_rows():
    raw = (
        b"STATUS,200\r\nMESSAGEID,M181000I\r\nMESSAGE,Successfully completed\r\n"
        b"DATE,2026-11-17T04:46:32.995+09:00\r\nPARAMETER,DB,BS01\r\n"
        b"NEXTPOSITION,\r\nSERIES_CODE,NAME_OF_TIME_SERIES,VALUES\r\n"
        b'X1,"A, with comma",12\r\nX2,B,\r\n'
    )
    pre, rows = parse_boj_csv(raw)
    assert pre["STATUS"] == "200"
    assert pre["PARAMETER"] == {"DB": "BS01"}
    assert pre["NEXTPOSITION"] == ""
    assert [r["SERIES_CODE"] for r in rows] == ["X1", "X2"]
    assert rows[0]["NAME_OF_TIME_SERIES"] == "A, with comma"


def test_find_code_by_name_needs_every_needle():
    rows = [
        {"NAME_OF_TIME_SERIES": "Bank of Japan Accounts/Assets/Total (s)"},
        {"NAME_OF_TIME_SERIES": "Bank of Japan Accounts/Liabilities/Total (s)"},
    ]
    assert len(find_code_by_name(rows, "total", "ASSETS")) == 1
    assert find_code_by_name(rows, "total", "nothing") == []


# -- tracer facts -------------------------------------------------------------------


def test_total_assets_code_is_rediscovered_from_the_metadata_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_total_assets_code")
    pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    assert pre["STATUS"] == "200"
    assert pre["DB"] == "BS01"
    matches = [
        r
        for r in find_code_by_name(rows, "Assets", "Total")
        if "/assets/total" in r["NAME_OF_TIME_SERIES"].lower()
    ]
    assert [r["SERIES_CODE"] for r in matches] == [fact["series"]]
    assert fact["value_as_published"] == fact["series"]
    assert matches[0]["NAME_OF_TIME_SERIES"] == fact["series_name"]


def test_bs01_frequencies_match_the_metadata_fixture(fixtures, evidence):
    fact = _fact(evidence, "bs01_frequencies")
    _pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    series_rows = [r for r in rows if r["SERIES_CODE"]]
    assert fact["frequencies"] == sorted({r["FREQUENCY"] for r in series_rows})
    assert fact["series_count"] == len(series_rows)
    assert fact["heading_rows"] == len(rows) - len(series_rows)
    assert fact["frequencies"] == ["MONTHLY"]


def test_total_assets_latest_is_the_last_non_null_value_in_its_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_total_assets_latest")
    parsed = parse_boj_json((fixtures / "data_bs01_total_assets_recent.json").read_bytes())
    assert parsed["STATUS"] == "200"
    series = json_series(parsed)
    assert len(series) == 1
    assert series[0]["code"] == fact["series"]
    date, value = last_non_null(series[0]["dates"], series[0]["values"])
    assert (date, value) == (fact["survey_date"], fact["value_as_published"])


def test_metadata_fixture_was_recorded_with_a_parity_pair(evidence):
    parity = evidence[(FAMILY, "parity", "metadata_bs01")]
    assert parity["clients"] == ["httpx", "httpx2"]
    assert parity["status"] == [200, 200]
