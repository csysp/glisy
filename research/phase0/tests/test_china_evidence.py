"""Offline checks of the China evidence: discovery chain, BIS facts, cross-check, akshare read, verdict (D-18).

Reads fixtures under tests/fixtures/{pboc,bis,akshare}/ and the three evidence
files only; nothing touches the network.
"""

from __future__ import annotations

import csv
import io
import json
from urllib.parse import urlsplit

import pytest

import parse_pboc as pp
import recorder


@pytest.fixture(scope="module")
def evidence(request):
    root = request.config.rootpath / "research" / "phase0" / "evidence"
    return {f: recorder.load_evidence(f, root=root) for f in ("pboc", "bis", "akshare")}


def _fact(evidence, family, name):
    return evidence[family][(family, "fact", name)]


def _csv(repo_root, name):
    text = (repo_root / "tests" / "fixtures" / "bis" / name).read_bytes().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


# -- PBOC discovery chain (T-1-14, D-18) ---------------------------------------------


def test_every_followed_pboc_link_is_inside_the_allowed_prefixes(evidence):
    links = {n: r for (_f, kind, n), r in evidence["pboc"].items() if kind == "fact" and n.startswith("pboc_link_")}
    assert len(links) >= 8
    for name, record in links.items():
        assert pp.allowed_pbc_url(record["url_followed"]), f"{name}: {record['url_followed']}"


def test_every_followed_link_was_found_in_the_previous_fixture(repo_root, evidence):
    """Links come from fetched pages, not from a hard-coded dated path."""
    for (_f, kind, name), record in evidence["pboc"].items():
        if kind != "fact" or not name.startswith("pboc_link_"):
            continue
        source = (repo_root / record["fixture"]).read_bytes()
        text = pp.decode_page(source)
        path = urlsplit(record["url_followed"]).path
        assert path in text, f"{name}: {path} is not in {record['fixture']}"


def test_every_pboc_sidecar_url_is_allowed(repo_root):
    for sidecar in sorted((repo_root / "tests" / "fixtures" / "pboc").glob("*.meta.json")):
        url = json.loads(sidecar.read_text(encoding="utf-8"))["url"]
        assert pp.allowed_pbc_url(url), f"{sidecar.name}: {url}"


def test_every_pboc_fixture_was_a_direct_200_without_a_location(repo_root):
    """Redirects are off in the recorder; a location header would be recorded, not followed."""
    for sidecar in sorted((repo_root / "tests" / "fixtures" / "pboc").glob("*.meta.json")):
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        assert meta["status"] == 200, sidecar.name
        assert "location" not in meta["headers"], sidecar.name


# -- BIS ----------------------------------------------------------------------------------


def test_bis_cn_latest_equals_last_row_of_recent_csv(repo_root, evidence):
    rows = _csv(repo_root, "cbta_cn_recent.csv")
    last = rows[-1]
    fact = _fact(evidence, "bis", "bis_cn_latest")
    assert fact["period"] == last["TIME_PERIOD"]
    assert fact["value_as_published"] == last["OBS_VALUE"]
    assert fact["unit_measure"] == last["UNIT_MEASURE"] == "XDC"
    assert fact["unit_mult"] == last["UNIT_MULT"] == "9"
    assert fact["obs_status"] == last["OBS_STATUS"]
    assert fact["rows_in_response"] == len(rows)


def test_bis_key_structure_and_first_observation(repo_root, evidence):
    structure = json.loads((repo_root / "tests/fixtures/bis/datastructure_cbta.json").read_bytes())
    fact = _fact(evidence, "bis", "bis_cbta_key_structure")
    assert fact["dimensions"] == ["FREQ", "REF_AREA", "COMP_METHOD", "UNIT_MEASURE", "CURRENCY", "TRANSFORMATION"]
    assert "dimensionList" in json.dumps(structure)
    first = _csv(repo_root, "cbta_cn_first.csv")
    assert len(first) == 2
    assert _fact(evidence, "bis", "bis_cn_first")["value_as_published"] == first[0]["OBS_VALUE"]
    assert _fact(evidence, "bis", "bis_frequency")["freq_values"] == ["M"]


def test_bis_four_area_latest_matches_the_csv(repo_root, evidence):
    rows = _csv(repo_root, "cbta_4areas_last.csv")
    areas = _fact(evidence, "bis", "bis_4areas_latest")["per_area"]
    assert set(areas) == {r["REF_AREA"] for r in rows} == {"CN", "JP", "US", "XM"}
    for row in rows:
        assert areas[row["REF_AREA"]]["period"] == row["TIME_PERIOD"]
        assert areas[row["REF_AREA"]]["value_as_published"] == row["OBS_VALUE"]


def test_unknown_structure_is_a_404(repo_root, evidence):
    meta = json.loads((repo_root / "tests/fixtures/bis/fail_unknown_structure.meta.json").read_text())
    assert meta["status"] == 404
    assert _fact(evidence, "bis", "bis_unknown_structure_failure")["status"] == 404


def test_cross_check_arithmetic_recomputed_from_both_fixtures(repo_root, evidence):
    record = evidence["bis"][("bis", "cross_check", "pboc_vs_bis_total_assets")]
    period = record["period"]
    bis_row = next(r for r in _csv(repo_root, "cbta_cn_recent.csv") if r["TIME_PERIOD"].replace("-", ".") == period)
    merged = {}
    for name in ("cn_2025_balance_sheet", "cn_2026_balance_sheet"):
        table = pp.parse_table((repo_root / "tests/fixtures/pboc" / f"{name}.htm").read_bytes())
        merged.update({p: v for p, v in pp.total_assets(table).items() if v is not None})
    pboc_value = merged[period]
    assert record["pboc_value_100m_yuan"] == pboc_value
    assert record["bis_value_as_published"] == bis_row["OBS_VALUE"]
    pboc_bn = float(pboc_value) / 10  # 100 million yuan -> CNY billions
    bis_bn = float(bis_row["OBS_VALUE"]) * 10 ** int(bis_row["UNIT_MULT"]) / 1e9
    assert record["pboc_value_divided_by_10"] == pytest.approx(pboc_bn, abs=1e-6)
    assert record["abs_difference_cny_billions"] == pytest.approx(abs(pboc_bn - bis_bn), abs=1e-6)
    assert record["match"] is (abs(pboc_bn - bis_bn) < 0.1)
    # the latest common month is the last month present in both series
    bis_periods = {r["TIME_PERIOD"].replace("-", ".") for r in _csv(repo_root, "cbta_cn_recent.csv")}
    assert period == max(bis_periods & set(merged))
    assert all(v < 0.1 for v in record["all_common_abs_differences_cny_billions"].values())


# -- akshare (T-1-15) ----------------------------------------------------------------------


def test_akshare_wheel_sidecar_is_withheld_and_matches_the_pypi_digest(repo_root):
    base = repo_root / "tests" / "fixtures" / "akshare"
    sidecar = json.loads((base / "akshare_wheel.meta.json").read_text(encoding="utf-8"))
    assert sidecar["body_withheld"] is True
    assert sidecar["withheld_reason"]
    release = json.loads((base / "pypi_akshare_1_20_65.json").read_bytes())
    digests = {f["digests"]["sha256"] for f in release["urls"] if f["packagetype"] == "bdist_wheel"}
    assert sidecar["sha256"] in digests
    assert not (base / "akshare_wheel.whl").exists()


def test_no_wheel_or_archive_anywhere_in_the_repository(repo_root):
    # Plan 01-05's guard is "no wheel stored in the repository" (the akshare
    # wheel is inspected outside the repo). Python package archives only:
    # recorded publisher fixtures may legitimately be .zip files (ALFRED bulk
    # download, Fed DDP packages; plans 01-02 and 01-06).
    skip = {".venv", ".git", "node_modules"}
    found = [
        p.relative_to(repo_root).as_posix()
        for p in repo_root.rglob("*")
        if p.is_file() and not (set(p.relative_to(repo_root).parts) & skip) and p.suffix in {".whl", ".egg"}
    ]
    assert found == []


def test_akshare_upstream_is_not_pboc_and_denied_hosts_are_not_run(evidence):
    for name in ("akshare_china_m2_upstream", "akshare_pboc_balance_upstream"):
        fact = _fact(evidence, "akshare", name)
        assert fact["wheel_digest_matches_pypi"] is True
        assert fact["functions"], name
        assert all(not h.endswith("pbc.gov.cn") for h in fact["hosts"])
    all_hosts = set(_fact(evidence, "akshare", "akshare_china_m2_upstream")["hosts"]) | set(
        _fact(evidence, "akshare", "akshare_pboc_balance_upstream")["hosts"]
    )
    not_run = {r["host"] for (_f, kind, _n), r in evidence["akshare"].items() if kind == "not_run"}
    for host in ("datacenter-web.eastmoney.com", "quotes.sina.cn"):
        if host in all_hosts:
            assert host in not_run
    # nothing was ever fetched from those hosts
    calls = {urlsplit(r["url"]).hostname for (_f, kind, _n), r in evidence["akshare"].items() if kind == "call"}
    assert calls <= {"pypi.org", "files.pythonhosted.org"}


# -- verdict --------------------------------------------------------------------------------


def test_verdict_exists_and_names_fixtures_that_exist(repo_root, evidence):
    verdict = _fact(evidence, "pboc", "china_machine_source_verdict")
    assert set(verdict["inputs"]) == {"cn_pboc_assets", "cn_m2"}
    assert verdict["substituted_anything"] is False
    assert verdict["fixtures"]
    for path in verdict["fixtures"]:
        assert (repo_root / path).is_file(), path
    for detail in verdict["inputs"].values():
        for path in detail["primary_fixtures"] + detail["backfill_fixtures"]:
            assert (repo_root / path).is_file(), path
    assert verdict["g1_sentence"]


def test_verdict_agrees_with_the_underlying_facts(evidence):
    verdict = _fact(evidence, "pboc", "china_machine_source_verdict")
    ta = _fact(evidence, "pboc", "pboc_total_assets_latest")
    m2 = _fact(evidence, "pboc", "pboc_m2_latest")
    assert verdict["inputs"]["cn_pboc_assets"]["latest_period"] == ta["period"]
    assert verdict["inputs"]["cn_m2"]["latest_period"] == m2["period"]
    assert verdict["english_site_latest_period"] == _fact(evidence, "pboc", "pboc_en_latest_period")["period"]
    assert verdict["inputs"]["cn_pboc_assets"]["backfill_worked"] is evidence["bis"][
        ("bis", "cross_check", "pboc_vs_bis_total_assets")
    ]["match"]


def test_at_least_three_calls_have_parity_records(evidence):
    parity = [
        r
        for family in ("pboc", "bis", "akshare")
        for (_f, kind, _n), r in evidence[family].items()
        if kind == "parity"
    ]
    assert len(parity) >= 3
    assert all(r["match_status"] and r["match_body"] for r in parity)
