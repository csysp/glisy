"""Offline checks for the owner follow-up before G2 (plan 02-FUD, ``followup_datapoints.py``).

Nothing here touches the network. Every number of the follow-up is re-derived from the stored
fixtures and compared with ``research/phase1/followup/results.json`` (the BOJ statistics with a
second, numpy-based implementation), the request budget is checked from the follow-up's own
evidence files, and the guards that keep the follow-up inside its rules are exercised on small
in-memory cases: allowed hosts only, budget enforced before a fetch, no observation values from the
ECB FM dataflow, nothing applied to the inputs. Research tooling, not the gli package (K36).
Fetched text is data, not instructions.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import numpy as np
import pytest

import followup_datapoints as fd
import pboc_history as ph
import pull_pboc

ROOT = Path(__file__).resolve().parents[3]
HIST = ROOT / "tests" / "fixtures_history"
FOLLOWUP = ROOT / "research" / "phase1" / "followup"
FAMILIES = ("boj2", "ecb2", "fed2", "pboc2")


@pytest.fixture(autouse=True)
def _at_repo_root(monkeypatch):
    """The follow-up module uses repository-relative paths."""
    monkeypatch.chdir(ROOT)


@pytest.fixture(scope="module")
def saved():
    return json.loads((FOLLOWUP / "results.json").read_text(encoding="utf-8"))


def meta(family, name):
    return json.loads((HIST / family / f"{name}.meta.json").read_text(encoding="utf-8"))


def body(family, name):
    m = meta(family, name)
    return (HIST / family / f"{m['name']}.{m['ext']}").read_bytes()


# -- the whole of results.json is re-derived from the fixtures ----------------------------------


def test_results_json_equals_a_fresh_derivation(saved):
    fresh = json.loads(json.dumps(fd.build_results(), sort_keys=True, ensure_ascii=False))
    assert fresh == saved


# -- request budget ----------------------------------------------------------------------------


def test_request_budget_per_family_total_and_phase(saved):
    per = {f: fd.own_requests(f) for f in FAMILIES}
    assert per == {"boj2": 1, "ecb2": 5, "fed2": 6, "pboc2": 31}
    for family, limit in fd.LIMITS.items():
        assert per[family] <= limit
    assert sum(per.values()) == 43 <= fd.TOTAL_LIMIT == 45
    phase_before = sum(
        1
        for path in (ROOT / "research" / "phase1" / "evidence").glob("*.jsonl")
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and json.loads(line).get("kind") == "call"
    )
    assert phase_before == 143
    assert phase_before + sum(per.values()) == 186 <= fd.PHASE_CAP == 300
    assert saved["requests"]["phase_total_after"] == 186
    assert saved["requests"]["followup_total"] == 43


def test_every_call_has_a_fixture_sidecar_and_only_allowed_hosts_were_used():
    for family in FAMILIES:
        records = fd._records(family)
        assert records, family
        for record in records:
            if not fd.is_request(record):
                continue
            host = urlsplit(record["url"]).hostname
            assert host in fd.ALLOWED_HOSTS, (family, record["name"], host)
            assert urlsplit(record["url"]).scheme == "https"
            if record["kind"] == "call":
                sidecar = HIST / family / f"{record['name']}.meta.json"
                assert sidecar.is_file()
                assert json.loads(sidecar.read_text(encoding="utf-8"))["sha256"] == record["sha256"]
        assert not [r for r in records if r["kind"] == "host_denied"], f"{family}: a host was denied"
        assert not [r for r in records if r["kind"] == "parity"]
    for forbidden in ("camlmac.pbc.gov.cn", "nanjing.pbc.gov.cn", "api.stlouisfed.org"):
        for family in FAMILIES:
            assert forbidden not in (FOLLOWUP / "evidence" / f"{family}.jsonl").read_text(encoding="utf-8")


def test_no_fred_api_and_no_equity_observation_window_was_requested():
    for family in FAMILIES:
        for sidecar in sorted((HIST / family).glob("*.meta.json")):
            url = json.loads(sidecar.read_text(encoding="utf-8"))["url"].lower()
            assert "api_key" not in url and "api.stlouisfed.org" not in url
            if family == "ecb2":
                for window in ("startperiod", "endperiod", "firstnobservations", "lastnobservations",
                               "detail=dataonly", "detail=full"):
                    assert window not in url, (sidecar.name, window)


def test_polite_gaps_and_one_attempt_per_counted_call():
    for family in FAMILIES:
        for record in fd._records(family):
            if record["kind"] == "call":
                assert record["attempts"] == 1, (family, record["name"])
    stamps = sorted(
        (meta("pboc2", p.name[: -len(".meta.json")])["fetched_utc"], p.name)
        for p in (HIST / "pboc2").glob("*.meta.json")
    )
    assert len(stamps) == 31
    # at least 60 s between two attempts on the same dead URL (retry3, retry4, retry5)
    for year in fd.PBOC_YEARS:
        times = [fd._utc_epoch(meta("pboc2", fd.attempt_name(year, a))["fetched_utc"]) for a in (1, 2, 3)]
        assert times[1] - times[0] >= 60 and times[2] - times[1] >= 60, year


# -- Part A: BOJ, a second implementation with numpy ----------------------------------------------


def _boj_series():
    old = fd.parse_boj_series(body("boj2", fd.BOJ_OLD_NAME), "MAMS3ANM2C")
    new = fd.parse_boj_series((ROOT / fd.BOJ_NEW_FIXTURE).read_bytes(), "MAM1NAM2M2MO")
    q1 = fd.parse_boj_series((ROOT / fd.BOJ_OLD_Q1_FIXTURE).read_bytes(), "MAMS3ANM2C")
    return old, new, q1


def test_boj_old_series_fixture_shape():
    old, new, _q1 = _boj_series()
    assert len(old) == 61 and min(old) == "2003-04" and max(old) == "2008-04"
    assert meta("boj2", fd.BOJ_OLD_NAME)["status"] == 200


def test_boj_statistics_agree_with_numpy(saved):
    old, new, _q1 = _boj_series()
    months = fd.month_range("2003-04", "2008-03")
    o = np.array([int(old[m]) for m in months], dtype=float)
    n = np.array([int(new[m]) for m in months], dtype=float)
    ratio, gap = o / n, o - n
    x = np.arange(60, dtype=float)
    for key, values in (("ratio", ratio), ("gap", gap)):
        got = saved["boj"][key]
        slope = np.polyfit(x, values, 1)[0]
        assert got["n"] == 60
        assert got["mean"] == pytest.approx(values.mean(), rel=1e-12)
        assert got["sd"] == pytest.approx(values.std(ddof=1), rel=1e-12)
        assert got["min"] == pytest.approx(values.min()) and got["max"] == pytest.approx(values.max())
        assert got["cv"] == pytest.approx(values.std(ddof=1) / values.mean(), rel=1e-12)
        assert got["slope_per_month"] == pytest.approx(slope, rel=1e-9)
        assert got["drift_over_span_pct_of_mean"] == pytest.approx(slope * 59 / values.mean() * 100, rel=1e-9)
    assert saved["boj"]["ratio"]["min"] == pytest.approx(6795761 / 6767067)
    assert months[int(ratio.argmax())] == "2006-03" and months[int(gap.argmax())] == "2006-04"
    assert months[int(ratio.argmin())] == "2003-04" and months[int(gap.argmin())] == "2003-04"
    # constant-at-mean residuals, percent of the old level
    pred_r = n * ratio.mean()
    pred_g = n + gap.mean()
    res_r, res_g = (pred_r - o) / o * 100, (pred_g - o) / o * 100
    cm = saved["boj"]["constant_at_mean"]
    assert cm["ratio_model"]["rms_pct"] == pytest.approx(np.sqrt((res_r**2).mean()), rel=1e-9)
    assert cm["ratio_model"]["max_abs_pct"] == pytest.approx(np.abs(res_r).max(), rel=1e-9)
    assert cm["gap_model"]["rms_pct"] == pytest.approx(np.sqrt((res_g**2).mean()), rel=1e-9)
    assert cm["gap_model"]["max_abs_pct"] == pytest.approx(np.abs(res_g).max(), rel=1e-9)
    assert saved["boj"]["more_stable_by_cv"] == "ratio"
    assert saved["boj"]["more_stable_by_level_scaled_residual"] == "ratio"
    assert cm["ratio_model"]["rms_pct"] < cm["gap_model"]["rms_pct"]
    # anchored at 2003-04
    for label, sl in (("months_1_to_3_after_anchor", slice(1, 4)), ("months_1_to_59_after_anchor", slice(1, 60))):
        pr = (n[sl] * ratio[0] - o[sl]) / o[sl] * 100
        pg = (n[sl] + gap[0] - o[sl]) / o[sl] * 100
        a = saved["boj"]["anchored_at_2003_04"][label]
        assert a["ratio"]["rms_pct"] == pytest.approx(np.sqrt((pr**2).mean()), rel=1e-9)
        assert a["ratio"]["max_abs_pct"] == pytest.approx(np.abs(pr).max(), rel=1e-9)
        assert a["gap"]["rms_pct"] == pytest.approx(np.sqrt((pg**2).mean()), rel=1e-9)
        assert a["gap"]["max_abs_pct"] == pytest.approx(np.abs(pg).max(), rel=1e-9)
    assert saved["boj"]["max_month_to_month_ratio_change_pct"] == pytest.approx(
        np.abs(ratio[1:] / ratio[:-1] - 1).max() * 100, rel=1e-9
    )
    assert saved["boj"]["max_month_to_month_gap_change_pct_of_level"] == pytest.approx(
        np.abs(np.diff(gap) / o[1:]).max() * 100, rel=1e-9
    )


def test_boj_2008_04_and_the_backcast_of_the_first_three_months(saved):
    old, new, q1 = _boj_series()
    apr = saved["boj"]["month_2008_04"]
    assert (apr["old"], apr["new"]) == (old["2008-04"], new["2008-04"]) == ("7385144", "7345919")
    assert apr["ratio"] == pytest.approx(7385144 / 7345919, rel=1e-12)
    assert apr["gap"] == 7385144 - 7345919
    for month, default in (("2003-01", 6756623), ("2003-02", 6714952), ("2003-03", 6740837)):
        got = saved["boj"]["backcast_2003_q1"][month]
        assert int(got["frozen_default_old_series"]) == default == int(q1[month])
        exact = Fraction(default) * Fraction(int(new["2003-04"]), int(old["2003-04"]))
        assert Decimal(got["ratio_backcast_anchored_2003_04"]) == Decimal(round(exact * 1000)) / 1000
        assert got["ratio_backcast_pct_difference"] == pytest.approx(float((exact / default - 1) * 100), rel=1e-12)
        assert got["ratio_backcast_pct_difference"] == pytest.approx(-0.42223, abs=1e-5)
        assert int(got["gap_backcast_anchored_2003_04"]) == default - 28694


def test_boj_inputs_and_older_fixtures_agree_and_nothing_was_changed(saved):
    checks = saved["boj"]["checks"]
    assert all(checks.values()), checks
    inputs = list(csv.DictReader((ROOT / "research/phase1/inputs/jp_m2.csv").open(encoding="utf-8")))
    flagged = json.loads((ROOT / "research/phase1/inputs/jp_m2.provenance.json").read_text(encoding="utf-8"))
    assert [f["obs_date"] for f in flagged["flags"]] == ["2003-01", "2003-02", "2003-03"]
    assert inputs[0] == {"obs_date": "2003-01", "value": "6756623"}


# -- Part B: PBOC ------------------------------------------------------------------------------------


def test_the_six_pages_attempt_history_matches_the_sidecars(saved):
    expected = {
        2009: [404] * 5 + [200], 2010: [404] * 5 + [200],
        2011: [404] * 6, 2012: [404] * 6, 2013: [404] * 6, 2014: [404] * 5,
    }
    for year, statuses in expected.items():
        got = [a["http_status"] for a in saved["pboc"]["attempts"][str(year)]]
        assert got == statuses, year
    assert saved["pboc"]["still_missing"] == [2011, 2012, 2013, 2014]
    assert saved["pboc"]["steps"] == {
        "retries_retry3_to_retry5": 18, "fresh_listing_pages": 6, "candidate_table_pages": 5, "pages_2002": 2,
    }


def test_no_404_body_is_parsed_as_a_table():
    for year in fd.PBOC_YEARS:
        for sidecar in sorted((HIST / "pboc2").glob(f"*bs_{year}.meta.json")):
            name = sidecar.name[: -len(".meta.json")]
            data = body("pboc2", name)
            if meta("pboc2", name)["status"] != 200:
                assert ph.is_missing(404, data) and b"<table" not in data.lower()


def test_fresh_listings_are_byte_identical_and_link_the_same_addresses(saved):
    for year in fd.PBOC_YEARS:
        fresh = body("pboc2", f"crawl_listing_{year}")
        old = body("pboc", f"listing_{year}")
        assert fresh == old
        link = ph.find_tables(fresh, meta("pboc2", f"crawl_listing_{year}")["url"])["balance_sheet"]
        assert link == meta("pboc", f"bs_{year}")["url"]
        assert saved["pboc"]["listings"][str(year)]["link_same_as_recorded"] is True


def test_recovered_tables_against_bis_times_ten(saved):
    bis = pull_pboc.bis_rows((ROOT / fd.BIS_FIXTURE).read_bytes())
    rows = []
    for label, name in (("2002", "y2002_bs"), ("2009", "crawl_bs_2009"), ("2010", "crawl_bs_2010")):
        table = ph.parse_table_any(body("pboc2", name))
        assert any("100 million" in u.lower() or "亿元" in u for u in table["unit_text"])
        series = ph.total_assets_row(table)
        assert len(series) == 12 and all(v is not None for v in series.values())
        worst, equal = Decimal(0), 0
        for period, value in series.items():
            month = period.replace(".", "-")
            b10 = Decimal(bis[month]) * 10
            worst = max(worst, abs(Decimal(value) - b10) / Decimal(value))
            equal += Decimal(value) == b10
            rows.append((month, value))
        got = saved["pboc"]["recovered"][label]
        assert Decimal(got["max_relative_difference"]) == worst
        assert got["months_exactly_equal"] == equal and got["months_compared"] == 12
        assert got["months_above_1e-6"] == [] and worst < Decimal("1e-6")
    assert round(float(Decimal(saved["pboc"]["recovered"]["2009"]["max_relative_difference"])), 11) == 2.085e-08
    assert round(float(Decimal(saved["pboc"]["recovered"]["2010"]["max_relative_difference"])), 11) == 2.002e-08
    candidates = list(csv.DictReader((FOLLOWUP / "pboc_assets_candidates.csv").open(encoding="utf-8")))
    assert [(r["obs_date"], r["value_100_million_yuan"]) for r in candidates] == sorted(rows)
    assert len(candidates) == 36


def test_chain_effect_counts_and_the_inputs_were_not_changed(saved):
    chain = json.loads((ROOT / "research/phase1/inputs/cn_pboc_assets.provenance.json").read_text(encoding="utf-8"))
    counts = {s: list(chain["source_chain"].values()).count(s) for s in ("pboc_table", "bis")}
    assert counts == {"pboc_table": 214, "bis": 73}  # the frozen K41 chain, nothing applied
    bis_months = {m for m, s in chain["source_chain"].items() if s == "bis"}
    replaced = {r["obs_date"] for r in csv.DictReader((FOLLOWUP / "pboc_assets_candidates.csv").open(encoding="utf-8"))} & bis_months
    assert len(replaced) == saved["pboc"]["chain_months_candidates_would_replace"] == 25
    assert saved["pboc"]["bis_months_left_if_adopted"] == 48
    assert min(bis_months - replaced) == "2011-01" and max(bis_months - replaced) == "2014-12"
    for name in ("cn_pboc_assets.csv", "cn_m2.csv"):
        text = (ROOT / "research/phase1/inputs" / name).read_text(encoding="utf-8")
        assert "2009-01" in text  # the files still hold the frozen content, built by plan 02-03b


def test_2002_survey_m2_parses_and_is_written_to_a_new_file(saved):
    table = ph.parse_table_any(body("pboc2", "y2002_survey"))
    m2 = ph.m2_row(table)
    assert list(m2) == [f"2002.{i:02d}" for i in range(1, 13)]
    rows = list(csv.DictReader((FOLLOWUP / "pboc_m2_2002_candidates.csv").open(encoding="utf-8")))
    assert [r["value_100_million_yuan"] for r in rows] == list(m2.values())
    import math

    first_2003 = pull_pboc.load_year_tables()[2003]["survey"]["values"]["2003.01"]
    assert saved["pboc"]["survey_2002"]["log_change_2002_12_to_2003_01"] == pytest.approx(
        math.log(float(first_2003) / float(m2["2002.12"])), rel=1e-12
    )


# -- Part C: ECB ----------------------------------------------------------------------------------------


def test_ecb_references_all_exceeded_the_cap_and_nothing_was_stored(saved):
    ref = saved["ecb"]["references_all"]
    assert ref["kind"] == "not_run" and ref["reason"] == "response larger than max_bytes" and ref["max_bytes"] == 5_000_000
    assert not (HIST / "ecb2" / "dataflow_fm_all.meta.json").exists()


def test_ecb_structure_and_the_meaning_of_EI(saved):
    structure = fd.parse_fm_structure(body("ecb2", "dataflow_fm_children"))
    assert structure["datastructure"] == "ECB_FMD2"
    assert [d["id"] for d in structure["dimensions"]] == [
        "FREQ", "REF_AREA", "CURRENCY", "PROVIDER_FM", "INSTRUMENT_FM", "PROVIDER_FM_ID", "DATA_TYPE_FM",
    ]
    assert structure["time_dimensions"] == ["TIME_PERIOD"]
    codelist = fd.parse_codelist(body("ecb2", "codelist_instrument_fm"))
    assert codelist["id"] == "CL_INSTRUMENT_FM" and len(codelist["codes"]) == 257
    assert codelist["codes"]["EI"] == "Equity/index"
    assert saved["ecb"]["instrument_codelist"] == {"id": "CL_INSTRUMENT_FM", "codes": 257, "EI": "Equity/index"}
    assert b"Constraint" not in body("ecb2", "dataflow_fm_children") and b"TimeRange" not in body("ecb2", "dataflow_fm_children")


def test_ecb_key_listing_has_no_observation_cells_and_the_counts(saved):
    raw = body("ecb2", "fm_ei_serieskeys")
    header = raw.decode("utf-8-sig").splitlines()[0].split(",")
    assert header == ["KEY", "FREQ", "REF_AREA", "CURRENCY", "PROVIDER_FM", "INSTRUMENT_FM", "PROVIDER_FM_ID", "DATA_TYPE_FM"]
    assert not fd.csv_has_observations(raw)
    keys = fd.read_key_listing(raw)
    assert len(keys) == 12 == saved["ecb"]["keys_listing"]["series"]
    assert all(k.startswith("FM.M.U2.EUR.DS.EI.") and k.endswith(".HSTA") for k in keys)
    phase0 = list(csv.DictReader((ROOT / "tests/fixtures/validation/ecb_fm_serieskeys.csv").open(encoding="utf-8-sig")))
    ei = [r for r in phase0 if r["INSTRUMENT_FM"] == "EI"]
    assert (len(phase0), len(ei)) == (115, 42)
    assert saved["ecb"]["phase0_whole_fm_listing"]["ei_by_frequency"] == {"A": 14, "M": 14, "Q": 14}
    for name in ("fm_ei_serieskeys",):
        assert meta("ecb2", name)["url"].endswith("/data/FM/M..EUR.DS.EI..HSTA?detail=serieskeysonly&format=csvdata")


def test_ecb_availability_answered_404_as_in_phase0(saved):
    attempt = saved["ecb"]["availability_attempts"][0]
    assert attempt["status"] == 404 and attempt["content_type"] == "application/problem+json"
    assert attempt["body"].startswith('{"detail":"No static resource service/availableconstraint/FM/')
    assert [a["status"] for a in saved["ecb"]["phase0_availability_attempts"]] == [404, 404]


# -- Part D: Fed -----------------------------------------------------------------------------------------


def test_fed_landing_pages_and_link_patterns(saved):
    for key in ("h41", "h6", "h10"):
        page = body("fed2", f"{key}_landing").decode("utf-8", "replace")
        assert meta("fed2", f"{key}_landing")["status"] == 200
        assert 'getJSON("releaseDates.json"' in page
        assert f"href=\"/releases/{key}/' +" in page
        links = fd.fed_machine_links(page.encode(), meta("fed2", f"{key}_landing")["url"])
        assert links == [f"https://www.federalreserve.gov/releases/{key}/data/FRB_{key}_xml.zip"]
        assert saved["fed"]["releases"][key]["release_dates_json_url"] == f"https://www.federalreserve.gov/releases/{key}/releaseDates.json"
    # the date list itself was not requested
    assert not any("releaseDates" in json.dumps(r) for f in ("fed2",) for r in fd._records(f) if r["kind"] == "call")


def test_fed_package_sizes_members_and_identities(saved):
    head = meta("fed2", "h41_xml_zip_head")
    assert head["method"] == "HEAD" and head["body_withheld"] is True
    assert int(head["headers"]["content-length"]) == 9_105_650 > fd.FIVE_MB
    assert not (HIST / "fed2" / "h41_xml_zip_head.txt").exists()
    for key, members, series, obs in (
        ("h6", {"frb_common.xsd", "H6_data.xml", "H6_struct.xml"}, 165, 213575),
        ("h10", {"H10_H10.xsd", "H10_data.xml", "H10_struct.xml", "frb_common.xsd"}, 87, 348366),
    ):
        raw = body("fed2", f"{key}_xml_zip")
        assert hashlib.sha256(raw).hexdigest() == meta("fed2", f"{key}_xml_zip")["sha256"]
        names = {i.filename: i for i in zipfile.ZipFile(io.BytesIO(raw)).infolist()}
        assert members <= set(names)
        assert len(raw) == meta("fed2", f"{key}_xml_zip")["bytes"] < fd.FIVE_MB
        got = saved["fed"][f"{key}_xml_zip"]
        assert (got["series"], got["obs"]) == (series, obs)
        assert got["data_file"] == f"{key.upper()}_data.xml"
    assert saved["fed"]["h6_xml_zip"]["same_bytes_as_phase0_ddp_package"] is False
    assert saved["fed"]["h10_xml_zip"]["same_bytes_as_phase0_ddp_package"] is True
    assert saved["fed"]["h10_xml_zip"]["last_period"] == "2026-11-13"
    assert saved["fed"]["h6_xml_zip"]["prepared"] == "2026-10-19T15:17:34"


# -- guards on the follow-up code itself ------------------------------------------------------------------


def _session(tmp_path, handler):
    return fd.Session(
        fixtures_root=str(tmp_path / "fx"), evidence_root=str(tmp_path / "ev"),
        transports={"httpx": httpx.MockTransport(handler)},
    )


def test_a_disallowed_host_or_a_pbc_mirror_is_refused_before_any_request(tmp_path):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=b"x")

    with _session(tmp_path, handler) as session:
        for url in (
            "https://camlmac.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2009s04.htm",
            "https://nanjing.pbc.gov.cn/diaochatongjisi/x.htm",
            "http://www.federalreserve.gov/releases/h41/default.htm",
            "https://www.federalreserve.gov:8443/releases/h41/default.htm",
            "https://evil.example/releases/h41/default.htm",
            "https://user@www.federalreserve.gov/releases/h41/default.htm",
        ):
            with pytest.raises(ValueError):
                session.get("fed2", "x_test", url, "htm")
        with pytest.raises(ValueError):
            session.get("pboc2", "x_test", "https://www.pbc.gov.cn/rmyh/105145/index.html", "html")  # not a history path
    assert calls == []


def test_budget_is_enforced_before_a_fetch_and_disk_is_read_first(tmp_path, monkeypatch):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=b"STATUS,200\n", headers={"content-type": "text/csv"})

    monkeypatch.setitem(fd.LIMITS, "boj2", 2)
    url = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAMS3ANM2C"
    with _session(tmp_path, handler) as session:
        first = session.get("boj2", "t_one", url + "&startDate=200304", "csv")
        assert first.ok and not first.from_disk and len(calls) == 1
        again = session.get("boj2", "t_one", url + "&startDate=200304", "csv")  # same name: from disk
        assert again.from_disk and len(calls) == 1
        second = session.get("boj2", "t_two", url + "&startDate=200305", "csv")
        assert second.ok and len(calls) == 2
        with pytest.raises(fd.BudgetExceeded):
            session.get("boj2", "t_three", url + "&startDate=200306", "csv")
    assert len(calls) == 2
    assert fd.own_requests("boj2", str(tmp_path / "ev")) == 2


def test_family_limit_follow_up_total_and_phase_cap_each_stop_a_fetch(tmp_path, monkeypatch):
    evidence = tmp_path / "ev"
    evidence.mkdir()
    record = json.dumps({"kind": "call", "name": "n", "url": "https://www.stat-search.boj.or.jp/x"}) + "\n"
    (evidence / "pboc2.jsonl").write_text(record * 31, encoding="utf-8")
    with pytest.raises(fd.BudgetExceeded, match="budget of 31 for pboc2"):
        fd.check_budget("pboc2", str(evidence), prior=0)
    fd.check_budget("ecb2", str(evidence), prior=0)  # another family still has room
    # the follow-up total: raise one family limit so the total is what stops
    monkeypatch.setitem(fd.LIMITS, "boj2", 60)
    (evidence / "boj2.jsonl").write_text(record * 14, encoding="utf-8")  # 31 + 14 = 45
    with pytest.raises(fd.BudgetExceeded, match="follow-up budget of 45"):
        fd.check_budget("boj2", str(evidence), prior=0)
    with pytest.raises(fd.BudgetExceeded, match="phase cap"):
        fd.check_budget("ecb2", str(tmp_path / "none"), prior=300)
    fd.check_budget("ecb2", str(tmp_path / "none"), prior=299)


def test_an_oversized_response_is_a_recorded_failure_not_a_fixture(tmp_path):
    def handler(request):
        return httpx.Response(200, content=b"y" * 6_000_000)

    with _session(tmp_path, handler) as session:
        res = session.get("ecb2", "t_big", "https://data-api.ecb.europa.eu/service/dataflow/ECB/FM?references=all", "xml")
        assert res.status is None and res.error == "response larger than max_bytes"
        assert not (Path(session.fixtures_root) / "ecb2" / "t_big.meta.json").exists()
        again = session.get("ecb2", "t_big", "https://data-api.ecb.europa.eu/service/dataflow/ECB/FM?references=all", "xml")
        assert again.from_disk and again.error  # recorded: never a second request
    assert fd.own_requests("ecb2", str(tmp_path / "ev")) == 1


def test_a_denied_host_is_recorded_and_not_worked_around(tmp_path):
    def handler(request):
        raise httpx.ProxyError("Connect tunnel failed, response 403")

    with _session(tmp_path, handler) as session:
        res = session.get("fed2", "t_denied", "https://www.federalreserve.gov/releases/h41/default.htm", "htm")
        assert res.denied
        again = session.get("fed2", "t_denied", "https://www.federalreserve.gov/releases/h41/default.htm", "htm")
        assert again.denied and again.from_disk
    assert fd.own_requests("fed2", str(tmp_path / "ev")) == 1


def test_observation_cells_in_a_csv_are_detected_and_keys_only_pass():
    keys = b"KEY,FREQ,REF_AREA\nFM.M.U2.EUR.DS.EI.X.HSTA,M,U2\n"
    assert not fd.csv_has_observations(keys)
    assert fd.csv_has_observations(b"KEY,TIME_PERIOD,OBS_VALUE\nFM.M.U2.EUR.DS.EI.X.HSTA,2020-01,123.4\n")
    assert not fd.csv_has_observations(b"KEY,TIME_PERIOD,OBS_VALUE\nFM.M.U2.EUR.DS.EI.X.HSTA,,\n")
    assert fd.csv_has_observations(b"\xff\xfe\x00")  # unknown content is treated as unsafe
    assert fd.pick_monthly_ei_keys(["FM.A.U2.EUR.DS.EI.A.HSTA"]) == []
    picks = fd.pick_monthly_ei_keys([f"FM.M.U2.EUR.DS.EI.K{i}.HSTA" for i in range(7)])
    assert picks == ["FM.M.U2.EUR.DS.EI.K0.HSTA", "FM.M.U2.EUR.DS.EI.K3.HSTA", "FM.M.U2.EUR.DS.EI.K6.HSTA"]


def test_xml_with_a_doctype_is_not_parsed():
    with pytest.raises(ValueError):
        fd.parse_codelist(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><Codelist id="X"/>')


def test_the_follow_up_names_no_forbidden_dollar_index_word():
    forbidden = ("DX" + "Y", "US" + "DX")
    for path in (ROOT / "research/phase1/followup_datapoints.py", FOLLOWUP / "results.json"):
        text = path.read_text(encoding="utf-8")
        assert not any(w in text for w in forbidden)
