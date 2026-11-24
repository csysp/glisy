"""The ported parsers equal the frozen research copies on every recorded history fixture (D-06).

``gli.connectors.parsers`` and ``gli.connectors.rrp`` are ports of
``research/phase1/liqio/{loaders,rrp}.py`` (the research copies stay frozen). The reference here is
the research module itself, so a port that drifts fails.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest
from liqio import loaders as ref_loaders
from liqio import rrp as ref_rrp

from gli.connectors import parsers, rrp

HISTORY = "tests/fixtures_history"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
FRED_FILES = {
    "WALCL": False,
    "WDTGAL": False,
    "M2NS": True,  # monthly
    "DEXCAUS": False,
    "DEXCHUS": False,
    "DEXJPUS": False,
    "DEXSDUS": False,
    "DEXSZUS": False,
    "DEXUSEU": False,
    "DEXUSUK": False,
}
GOLDEN_ID = {"WALCL": "us_fed_total_assets", "WDTGAL": "us_tga", "M2NS": "us_m2"}


def _text(repo_root: Path, rel: str) -> str:
    return (repo_root / rel).read_bytes().decode("utf-8")


def _both(func_name, *args, **kwargs):
    """Run the port and the research copy; return (port result, research result)."""
    return getattr(parsers, func_name)(*args, **kwargs), getattr(ref_loaders, func_name)(*args, **kwargs)


def _error(func, *args, **kwargs):
    with pytest.raises(ValueError) as caught:
        func(*args, **kwargs)
    return str(caught.value)


@pytest.mark.parametrize("series_id", sorted(FRED_FILES))
def test_parse_fredgraph_equals_research_on_every_history_file(repo_root, series_id):
    text = _text(repo_root, f"{HISTORY}/fred/fredgraph_{series_id.lower()}.csv")
    port, ref = _both("parse_fredgraph", text, series_id, monthly=FRED_FILES[series_id])
    assert port == ref
    rows, _skipped = port
    assert len(rows) > 280


@pytest.mark.parametrize("series_id", sorted(GOLDEN_ID))
def test_parse_fredgraph_reproduces_the_golden_input_rows(repo_root, series_id):
    text = _text(repo_root, f"{HISTORY}/fred/fredgraph_{series_id.lower()}.csv")
    rows, _ = parsers.parse_fredgraph(text, series_id, monthly=FRED_FILES[series_id])
    parsed = [(d, v) for d, v in rows if d >= "2002-12"]
    with (repo_root / GOLDEN).open(encoding="utf-8", newline="") as handle:
        golden = [
            (r["obs_date"], r["value"])
            for r in csv.DictReader(handle)
            if r["series_id"] == GOLDEN_ID[series_id] and r["obs_date"] >= "2002-12"
        ]
    assert parsed == golden


@pytest.mark.parametrize(
    "name",
    ["ilm_eurosystem_assets_full", "bsi_m2_full", "exr_reference_rates_2013_onward"],
)
def test_parse_ecb_csv_and_week_to_friday_equal_research(repo_root, name):
    text = _text(repo_root, f"{HISTORY}/ecb/{name}.csv")
    port, ref = _both("parse_ecb_csv", text)
    assert port == ref
    assert len(port) > 280
    assert parsers.ECB_COLUMNS == ref_loaders.ECB_COLUMNS
    periods = {row["TIME_PERIOD"] for row in port}
    weekly = [p for p in periods if re.match(r"^\d{4}-W\d{2}$", p)]
    for period in sorted(weekly):
        assert parsers.ecb_week_to_friday(period) == ref_loaders.ecb_week_to_friday(period)
    if name.startswith("ilm"):
        assert len(weekly) == len(periods) > 1000


@pytest.mark.parametrize("bad", ["2002-W00", "2002-W54", "2002-01", "", None, "2002-W1", "x2002-W01"])
def test_ecb_week_to_friday_rejects_what_the_research_copy_rejects(bad):
    assert _error(parsers.ecb_week_to_friday, bad) == _error(ref_loaders.ecb_week_to_friday, bad)


@pytest.mark.parametrize("name", ["bs01_mabjmta_full", "md02_m2_full", "md02_m2cds_2003q1"])
def test_parse_boj_csv_equals_research(repo_root, name):
    text = _text(repo_root, f"{HISTORY}/boj/{name}.csv")
    port, ref = _both("parse_boj_csv", text)
    assert port == ref
    metadata, rows = port
    assert metadata["STATUS"] == "200" and metadata["NEXTPOSITION"] == ""
    assert rows
    # the three definition-step months are null in MAM1NAM2M2MO and carried by the M2+CDs series;
    # the only other null is the newest month, not yet published when the history was recorded
    if name == "md02_m2_full":
        nulls = [r["obs_date"] for r in rows if r["value"] is None]
        assert nulls[:3] == ["2003-01", "2003-02", "2003-03"]
        assert nulls[3:] == [rows[-1]["obs_date"]]


def test_parse_boj_csv_fails_closed_on_a_paged_or_malformed_response(repo_root):
    text = _text(repo_root, f"{HISTORY}/boj/bs01_mabjmta_full.csv")
    paged = text.replace("NEXTPOSITION,", "NEXTPOSITION,251", 1)
    assert paged != text
    assert "paged" in _error(parsers.parse_boj_csv, paged)
    assert _error(parsers.parse_boj_csv, paged) == _error(ref_loaders.parse_boj_csv, paged)
    for planted in (
        text.replace("STATUS,200", "STATUS,500", 1),
        text.replace("SERIES_CODE,NAME_OF_TIME_SERIES", "SERIES_CODE,NAME", 1),
        text.replace("NEXTPOSITION,\n", "", 1).replace("NEXTPOSITION,\r\n", "", 1),
        "STATUS,200\nNEXTPOSITION,\n",
        text.replace(",200212,", ",2002-12,", 1),
        text.replace(",200212,1251263", ",200212,not-a-number", 1),
    ):
        assert planted != text or planted.startswith("STATUS,200\nNEXT")
        assert _error(parsers.parse_boj_csv, planted) == _error(ref_loaders.parse_boj_csv, planted)


def test_parse_fredgraph_and_ecb_fail_closed_on_a_malformed_header(repo_root):
    fred = _text(repo_root, f"{HISTORY}/fred/fredgraph_walcl.csv")
    for planted in (
        fred.replace("observation_date,WALCL", "date,WALCL", 1),
        fred.replace("observation_date,WALCL", "observation_date,WDTGAL", 1),
        fred + "2026-01-01,1,2\n",
        fred + "not-a-date,5\n",
        fred + "2026-01-02,abc\n",
        "observation_date,WALCL\n",
    ):
        assert planted != fred
        assert _error(parsers.parse_fredgraph, planted, "WALCL") == _error(ref_loaders.parse_fredgraph, planted, "WALCL")
    ecb = _text(repo_root, f"{HISTORY}/ecb/bsi_m2_full.csv")
    for planted in (ecb.replace("TIME_PERIOD", "PERIOD", 1), ecb.replace("OBS_VALUE", "VALUE", 1), "KEY,TIME_PERIOD,OBS_VALUE\n"):
        assert planted != ecb
        assert _error(parsers.parse_ecb_csv, planted) == _error(ref_loaders.parse_ecb_csv, planted)


def _nyfed_end(repo_root: Path) -> str:
    sidecar = (repo_root / f"{HISTORY}/nyfed/rp_results_2003_onward.meta.json").read_text(encoding="utf-8")
    match = re.search(r"endDate=(\d{4}-\d{2}-\d{2})", sidecar)
    assert match, "the NY Fed sidecar names its endDate"
    return match.group(1)


def test_nyfed_operations_and_wednesday_stocks_equal_research(repo_root):
    raw = (repo_root / f"{HISTORY}/nyfed/rp_results_2003_onward.json").read_bytes()
    ops_port, ops_ref = parsers.parse_nyfed_operations(raw), ref_loaders.parse_nyfed_operations(raw)
    assert ops_port == ops_ref and len(ops_port) > 7000
    over_port, over_ref = rrp.overnight_reverse_repo(ops_port), ref_rrp.overnight_reverse_repo(ops_ref)
    assert over_port == over_ref and 0 < len(over_port) < len(ops_port)
    end = _nyfed_end(repo_root)
    port = rrp.wednesday_stocks(over_port, "2003-01-01", end)
    assert port == ref_rrp.wednesday_stocks(over_ref, "2003-01-01", end)
    assert port[0][0] == "2003-01-01" and len(port) > 1200
    assert rrp.opday_totals(ops_port) == ref_rrp.opday_totals(ops_ref)
    assert rrp.stock_on(over_port, "2021-06-30") == ref_rrp.stock_on(over_ref, "2021-06-30")


def test_wednesday_stocks_reproduce_the_golden_on_rrp_rows(repo_root):
    raw = (repo_root / f"{HISTORY}/nyfed/rp_results_2003_onward.json").read_bytes()
    over = rrp.overnight_reverse_repo(parsers.parse_nyfed_operations(raw))
    with (repo_root / GOLDEN).open(encoding="utf-8", newline="") as handle:
        golden = [(r["obs_date"], r["value"]) for r in csv.DictReader(handle) if r["series_id"] == "us_on_rrp"]
    built = rrp.wednesday_stocks(over, golden[0][0], golden[-1][0])
    assert [(d, str(v)) for d, v in built] == golden


@pytest.mark.parametrize(
    "raw",
    [b"not json", b"{}", b'{"repo": {}}', b'{"repo": {"operations": {}}}', b'{"repo": []}', None],
)
def test_parse_nyfed_operations_fails_closed(raw):
    assert _error(parsers.parse_nyfed_operations, raw) == _error(ref_loaders.parse_nyfed_operations, raw)


def test_wednesday_stock_builder_rejects_non_whole_dollar_amounts():
    ops = [
        {
            "operationId": "x",
            "operationDate": "2026-11-04",
            "maturityDate": "2026-11-05",
            "operationType": "Reverse Repo",
            "term": "Overnight",
            "totalAmtAccepted": 1.5,
        }
    ]
    assert _error(rrp.wednesday_stocks, ops, "2026-11-04", "2026-11-04") == _error(
        ref_rrp.wednesday_stocks, ops, "2026-11-04", "2026-11-04"
    )
    ops[0]["totalAmtAccepted"] = True
    assert _error(rrp.wednesday_stocks, ops, "2026-11-04", "2026-11-04")
