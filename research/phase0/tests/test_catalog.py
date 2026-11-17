"""Checks for the draft series catalog (plan 01-07).

The catalog is a hand-off file, so every number in it must come from a recorded
fixture. These tests re-read the fixtures: a first or latest value, a route
that claims to be verified and each cross-check value must be found in the
fixture the entry cites, and the sidecar SHA-256 of that fixture must match.
Offline; nothing here opens the network or a terms or validation evidence file.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

import pytest

CATALOG = "research/phase0/series_catalog.json"
IDS = [
    "us_fed_total_assets",
    "us_tga",
    "us_on_rrp",
    "ea_eurosystem_assets",
    "jp_boj_assets",
    "cn_pboc_assets",
    "us_m2",
    "ea_m2",
    "jp_m2",
    "cn_m2",
    "fx_rates",
    "synthetic_dollar_index",
]
CROSS_IDS = [
    "ecb_ilm_vs_fred_ecbassetsw",
    "boj_vs_fred_jpnassets",
    "treasury_vs_fred_wdtgal",
    "nyfed_vs_fred_rrpontsyd",
    "pboc_vs_bis_total_assets",
    "dbnomics_vs_ecb_m2",
    "fed_h41_vs_walcl",
    "fed_h6_vs_m2ns",
    "ecb_exr_vs_fred_dexuseu",
    # added in the K33 follow-up: mirrors and a different compilation, none claimed independent
    "fred_jp_m2_nsa_vs_boj_m2",
    "dbnomics_nbs_vs_pboc_cn_m2",
    "dbnomics_imf_vs_pboc_cn_m2",
]
TOP_KEYS = {
    "catalog_status",
    "purpose",
    "generated_utc",
    "twelve_input_reading",
    "plausibility_band_rule",
    "inputs",
    "cross_checks",
}
ENTRY_KEYS = {
    "id",
    "input",
    "pillar",
    "primary",
    "fallbacks",
    "unit_as_published",
    "common_unit",
    "scale_to_common_unit",
    "frequency",
    "time_basis",
    "time_basis_evidence",
    "first_observation",
    "latest_observation",
    "release_schedule_stated",
    "release_lag_observed_days",
    "release_lag_basis",
    "plausibility_band",
    "earliest_vintage",
    "vintage_note",
    "verified",
    "notes",
}
ROUTE_KEYS = {"source", "key_or_url", "access_route", "fixture", "verified", "not_run", "note"}
BAND_KEYS = {"min", "max", "unit", "max_abs_dlog_step", "basis"}
TIME_BASES = {
    "wednesday_level",
    "week_average",
    "daily",
    "weekly_friday_position",
    "month_end_stock",
    "monthly_average",
    "formula",
    "unknown",
}
COMMON_UNITS = {"USD", "EUR", "JPY", "CNY", "ratio", "index"}
PILLARS = {1, 2, 3, "fx"}
URL = re.compile(r"https?://[^\s)>\]\"']+")
FORBIDDEN = ("DX" + "Y", "US" + "DX")
FX_MEMBERS = {
    "DEXUSEU": ("EUR", "usd_per_foreign"),
    "DEXJPUS": ("JPY", "foreign_per_usd"),
    "DEXUSUK": ("GBP", "usd_per_foreign"),
    "DEXCAUS": ("CAD", "foreign_per_usd"),
    "DEXSDUS": ("SEK", "foreign_per_usd"),
    "DEXSZUS": ("CHF", "foreign_per_usd"),
    "DEXCHUS": ("CNY", "foreign_per_usd"),
}


@pytest.fixture(scope="module")
def catalog(repo_root):
    return json.loads((repo_root / CATALOG).read_text(encoding="utf-8"))


def number(text: str) -> float:
    return float(text.replace(",", ""))


def fixture_bytes(repo_root, fixture: str) -> bytes:
    path = repo_root / fixture
    assert path.is_file(), f"missing fixture {fixture}"
    return path.read_bytes()


def needle(value: str, fixture: str) -> bytes:
    """The value as it must occur in the fixture bytes (PBOC pages are gb18030)."""
    if "/pboc/" in fixture:
        return value.encode("gb18030")
    return value.encode("utf-8")


def routes(entry):
    return [entry["primary"], *entry["fallbacks"]]


def observations(entry):
    """Every (label, observation) pair of an entry, including FX members."""
    out = []
    for key in ("first_observation", "latest_observation"):
        if entry[key] is not None:
            out.append((f"{entry['id']}.{key}", entry[key]))
    for member in entry.get("members", []):
        for key in ("first_observation", "latest_observation"):
            out.append((f"{entry['id']}.{member['series']}.{key}", member[key]))
    return out


def test_top_level(catalog):
    assert set(catalog) == TOP_KEYS
    assert catalog["catalog_status"] == "draft"
    assert "not the methodology file" in catalog["purpose"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", catalog["generated_utc"])
    reading = catalog["twelve_input_reading"]
    assert "eleven" in reading and "twelve" in reading
    assert "provisional" in catalog["plausibility_band_rule"].lower()
    assert isinstance(catalog["inputs"], list) and isinstance(catalog["cross_checks"], list)


def test_entry_schema(catalog):
    for entry in catalog["inputs"]:
        missing = ENTRY_KEYS - set(entry)
        assert not missing, f"{entry.get('id')} lacks {sorted(missing)}"
        assert entry["pillar"] in PILLARS, entry["id"]
        assert entry["time_basis"] in TIME_BASES, entry["id"]
        assert entry["common_unit"] in COMMON_UNITS, entry["id"]
        assert isinstance(entry["scale_to_common_unit"], (int, float)) and entry["scale_to_common_unit"] > 0
        assert isinstance(entry["verified"], bool)
        assert isinstance(entry["notes"], list) and entry["notes"]
        assert set(entry["time_basis_evidence"]) >= {"statement", "fixture"}
        assert entry["time_basis_evidence"]["statement"], entry["id"]
        assert set(entry["release_schedule_stated"]) >= {"text", "fixture"}
        assert entry["release_schedule_stated"]["text"], entry["id"]
        assert isinstance(entry["release_lag_observed_days"], int) and entry["release_lag_observed_days"] >= 0
        assert entry["release_lag_basis"], entry["id"]
        assert set(entry["plausibility_band"]) >= BAND_KEYS, entry["id"]
        assert entry["plausibility_band"]["basis"], entry["id"]
        assert entry["vintage_note"], entry["id"]
        if entry["earliest_vintage"] is not None:
            assert set(entry["earliest_vintage"]) >= {"date", "fixture"}
        for key in ("first_observation", "latest_observation"):
            obs = entry[key]
            if obs is not None:
                assert set(obs) >= {"date", "value_as_published", "fixture"}, f"{entry['id']}.{key}"
                assert isinstance(obs["value_as_published"], str)
        if entry["latest_observation"] is not None:
            assert entry["latest_observation"]["seen_utc"].endswith("Z")
        if entry["time_basis"] == "unknown":
            assert "unknown" in entry["time_basis_evidence"]["statement"].lower()


def test_routes_first_class(catalog, repo_root):
    """A fallback is a route object with its own verified flag and fixture or not-run reason."""
    for entry in catalog["inputs"]:
        assert isinstance(entry["fallbacks"], list) and entry["fallbacks"], entry["id"]
        for route in routes(entry):
            assert isinstance(route, dict), f"{entry['id']}: a route must be an object, not a name"
            assert set(route) == ROUTE_KEYS, f"{entry['id']}: {sorted(route)}"
            assert isinstance(route["verified"], bool)
            assert route["source"] and route["key_or_url"] and route["access_route"]
            if route["fixture"] is not None:
                assert (repo_root / route["fixture"]).is_file(), f"{entry['id']}: {route['fixture']}"
            else:
                assert route["not_run"], f"{entry['id']}: no fixture and no not_run reason"
                assert not route["verified"], f"{entry['id']}: verified without a fixture"
        assert entry["primary"]["fixture"] is not None, f"{entry['id']}: primary has no fixture"


def test_verified_routes_have_fixture(catalog, repo_root):
    checked = 0
    for entry in catalog["inputs"]:
        for route in routes(entry):
            if not route["verified"]:
                continue
            fixture = route["fixture"]
            assert fixture, f"{entry['id']}: verified route without fixture"
            body = fixture_bytes(repo_root, fixture)
            sidecar = json.loads((repo_root / fixture).with_suffix("").with_suffix(".meta.json").read_text())
            assert hashlib.sha256(body).hexdigest() == sidecar["sha256"], f"{entry['id']}: {fixture}"
            assert len(body) == sidecar["bytes"], f"{entry['id']}: {fixture}"
            checked += 1
        if entry["verified"]:
            assert entry["primary"]["verified"], f"{entry['id']}: entry verified but primary is not"
            if entry["latest_observation"] is not None:
                assert (repo_root / entry["latest_observation"]["fixture"]).is_file()
    assert checked >= len(catalog["inputs"])


def test_values_in_fixture(catalog, repo_root):
    seen = 0
    for entry in catalog["inputs"]:
        for label, obs in observations(entry):
            body = fixture_bytes(repo_root, obs["fixture"])
            assert needle(obs["value_as_published"], obs["fixture"]) in body, f"{label}: {obs['value_as_published']!r} not in {obs['fixture']}"
            seen += 1
    assert seen >= 2


def test_fx_members(catalog):
    entry = next((e for e in catalog["inputs"] if e["id"] == "fx_rates"), None)
    if entry is None:
        pytest.skip("fx_rates not in this stage of the catalog")
    members = {m["series"]: m for m in entry["members"]}
    assert set(members) == set(FX_MEMBERS)
    for series, (currency, direction) in FX_MEMBERS.items():
        member = members[series]
        assert member["currency"] == currency
        assert member["quote_direction"] == direction
        assert member["unit_as_published"]
        assert set(member["plausibility_band"]) >= BAND_KEYS
    # the unit string says which side is the dollar, and agrees with the direction
    for member in members.values():
        unit = member["unit_as_published"]
        if member["quote_direction"] == "usd_per_foreign":
            assert unit.startswith("U.S. Dollars to One"), unit
        else:
            assert unit.endswith("to One U.S. Dollar"), unit


def test_synthetic_dollar_index_entry(catalog):
    entry = next((e for e in catalog["inputs"] if e["id"] == "synthetic_dollar_index"), None)
    if entry is None:
        pytest.skip("synthetic_dollar_index not in this stage of the catalog")
    assert entry["pillar"] == 3 and entry["time_basis"] == "formula"
    assert set(entry["weights"]) == {"EUR", "JPY", "GBP", "CAD", "SEK", "CHF"}
    assert math.isclose(sum(number(v) for v in entry["weights"].values()), 1.0, abs_tol=1e-9)
    assert entry["constant"] and entry["quote_convention"] and entry["inversion_note"]
    assert entry["plausibility_band"]["basis"] == "formula"
    assert entry["plausibility_band"]["min"] is None
    # verified only when read from the stored ICE document
    assert entry["verified"] is entry["primary"]["verified"]
    assert entry["primary"]["fixture"].endswith("rulebook_dollar_index.pdf")


def check_band(label, band, first, latest, report_peak_unit_ok=True):
    lo, hi = band["min"], band["max"]
    assert lo is not None and hi is not None and lo <= hi, label
    for obs in (first, latest):
        value = number(obs["value_as_published"])
        assert lo <= value <= hi, f"{label}: {value} outside [{lo}, {hi}]"
    # a factor-of-1000 unit error must fall outside the band
    reference = number(latest["value_as_published"])
    if band["max_abs_dlog_step"] is None:
        # near-zero series (ON RRP): the latest value is tiny, so test the report's peak instead
        reference = band["report_peak"]
    assert reference * 1000 > hi, f"{label}: a 1000x value would be inside the band"
    step = band["max_abs_dlog_step"]
    if step is not None:
        assert step >= 0.05
        assert step < math.log(1000), f"{label}: step band would not reject a factor-of-1000 jump"


def test_band_contains_observations(catalog):
    checked = 0
    for entry in catalog["inputs"]:
        band = entry["plausibility_band"]
        if entry["id"] == "synthetic_dollar_index":
            continue
        if entry["id"] == "fx_rates":
            for member in entry["members"]:
                check_band(f"fx_rates.{member['series']}", member["plausibility_band"], member["first_observation"], member["latest_observation"])
                checked += 1
            continue
        check_band(entry["id"], band, entry["first_observation"], entry["latest_observation"])
        assert "provisional" in band["basis"], entry["id"]
        checked += 1
    assert checked >= 1
    # the near-zero rule is applied to ON RRP only and does not reject its own peak
    rrp = next((e for e in catalog["inputs"] if e["id"] == "us_on_rrp"), None)
    if rrp is not None:
        assert rrp["plausibility_band"]["min"] == 0
        assert rrp["plausibility_band"]["max"] >= 2 * 2370
        assert rrp["plausibility_band"]["max_abs_dlog_step"] is None
        assert rrp["plausibility_band"]["report_peak"] == 2370
    # a unit error of 1000 on a level series is rejected (millions read as billions)
    wal = next(e for e in catalog["inputs"] if e["id"] == "us_fed_total_assets")
    assert number(wal["latest_observation"]["value_as_published"]) * 1000 > wal["plausibility_band"]["max"]


def test_exactly_twelve_ids(catalog):
    assert [e["id"] for e in catalog["inputs"]] == IDS
    assert len(catalog["inputs"]) == 12
    assert len(set(e["id"] for e in catalog["inputs"])) == 12


def test_catalog_naming(repo_root):
    files = [
        repo_root / "research/phase0/series_catalog.json",
        repo_root / "research/phase0/digest_evidence.py",
        repo_root / "research/phase0/tests/test_catalog.py",
    ]
    for path in files:
        text = URL.sub("", path.read_text(encoding="utf-8")).lower()
        for word in FORBIDDEN:
            assert word.lower() not in text, f"{path.name} contains a forbidden name"


def side_check(repo_root, side, factor):
    body = fixture_bytes(repo_root, side["fixture"])
    assert needle(side["value_as_published"], side["fixture"]) in body, f"{side['value_as_published']!r} not in {side['fixture']}"
    return number(side["value_as_published"]) * factor


def test_cross_checks(catalog, repo_root):
    checks = catalog["cross_checks"]
    assert [c["id"] for c in checks] == CROSS_IDS
    for check in checks:
        a = side_check(repo_root, check["a"], check["a"]["factor"])
        b = side_check(repo_root, check["b"], check["b"]["factor"])
        assert math.isclose(check["a_scaled"], a, rel_tol=1e-9, abs_tol=1e-9), check["id"]
        assert math.isclose(check["b_scaled"], b, rel_tol=1e-9, abs_tol=1e-9), check["id"]
        assert math.isclose(check["diff"], abs(a - b), rel_tol=1e-6, abs_tol=1e-9), check["id"]
        assert check["scale_note"], check["id"]
        if check["informative_only"] or check["match"] is None:
            assert check["match"] is None, f"{check['id']}: no match claim allowed"
        else:
            assert check["match"] is (check["diff"] <= check["tolerance"]), check["id"]
        if check["match"] is not None:
            assert check["a"]["date"], check["id"]
    informative = [c["id"] for c in checks if c["informative_only"]]
    assert informative == ["ecb_exr_vs_fred_dexuseu", "dbnomics_imf_vs_pboc_cn_m2"]
    # the same reference date on both sides, apart from the stated holiday and week mappings
    by_id = {c["id"]: c for c in checks}
    assert by_id["nyfed_vs_fred_rrpontsyd"]["a"]["date"] == by_id["nyfed_vs_fred_rrpontsyd"]["b"]["date"]
    assert by_id["ecb_exr_vs_fred_dexuseu"]["a"]["date"] == by_id["ecb_exr_vs_fred_dexuseu"]["b"]["date"]
    assert by_id["treasury_vs_fred_wdtgal"]["a"]["date"] == "2026-11-12"
    assert by_id["treasury_vs_fred_wdtgal"]["b"]["date"] == "2026-11-11"
    assert by_id["treasury_vs_fred_wdtgal"]["a"]["factor"] == 1


def test_k33_time_bases_come_from_fixtures_that_state_them(catalog, repo_root):
    """K33: a time basis changed from unknown only where a stored fixture states it; the rest stay unknown."""
    by_id = {e["id"]: e for e in catalog["inputs"]}
    assert [e["id"] for e in catalog["inputs"] if e["time_basis"] == "unknown"] == []
    expectations = {
        # id: (time basis, fixture that states it, text that must be in that fixture)
        "us_m2": ("monthly_average", "tests/fixtures/fed/h6_technical_qa.htm", "monthly average levels for the most recent 17"),
        "cn_m2": ("month_end_stock", "tests/fixtures/pboc/cn_fsr_latest.html", "10月末，广义货币(M2)余额359.06万亿元"),
        "cn_pboc_assets": ("month_end_stock", "tests/fixtures/bis/cbta_cn_recent.csv", ",E,"),
        "jp_m2": ("monthly_average", "tests/fixtures/boj/metadata_md02.csv", "M2/Average Amounts Outstanding/Money Stock"),
    }
    for input_id, (basis, fixture, text) in expectations.items():
        entry = by_id[input_id]
        assert entry["time_basis"] == basis, input_id
        evidence = entry["time_basis_evidence"]
        assert evidence["statement"], input_id
        body = fixture_bytes(repo_root, fixture)
        assert text.encode("utf-8") in body, f"{input_id}: {text!r} not in {fixture}"
        for path in [evidence["fixture"], *evidence.get("also", [])]:
            assert (repo_root / path).is_file(), f"{input_id}: {path}"
    # the BIS fixture says End of period for code E, and the PBOC pages themselves are silent for total assets
    codes = json.loads(fixture_bytes(repo_root, "tests/fixtures/bis/codelist_collection.json"))["data"]["codelists"][0]["codes"]
    assert {c["id"]: c["name"] for c in codes}["E"] == "End of period"
    assert by_id["cn_pboc_assets"]["time_basis_evidence"]["stated_by"].startswith("BIS")
    assert "stated by BIS, not by the PBOC" in by_id["cn_pboc_assets"]["time_basis_evidence"]["statement"]


def test_k33_new_routes_are_recorded_facts_not_verified_fallbacks(catalog, repo_root):
    by_id = {e["id"]: e for e in catalog["inputs"]}
    jp = {r["source"].split(" (")[0]: r for r in by_id["jp_m2"]["fallbacks"]}
    for name in ("FRED MYAGM2JPM189S", "FRED MYAGM2JPM189N"):
        route = jp[name]
        assert route["verified"] is False and "ends 2017-02" in route["note"], name
        assert (repo_root / route["fixture"]).is_file(), name
    cn = [r["source"] for r in by_id["cn_m2"]["fallbacks"]]
    for needle in ("DBnomics (NBS candidate)", "DBnomics mirror of IMF IFS", "FRED mirror of IMF IFS MYAGM2CNM189N", "pboc.io"):
        assert any(s.startswith(needle) for s in cn), needle
    for route in by_id["cn_m2"]["fallbacks"]:
        if route["source"].startswith(("DBnomics", "FRED", "pboc.io")):
            assert route["verified"] is False, route["source"]
    pboc_io = next(r for r in by_id["cn_m2"]["fallbacks"] if r["source"].startswith("pboc.io"))
    assert "static offline snapshot downloaded via wget" in pboc_io["note"]
    page = fixture_bytes(repo_root, pboc_io["fixture"]).decode("utf-8")
    assert "Digital Ledger Initiative" in page


def test_k33_mirror_checks_are_not_called_independent(catalog):
    by_id = {c["id"]: c for c in catalog["cross_checks"]}
    for check_id in ("fred_jp_m2_nsa_vs_boj_m2", "dbnomics_nbs_vs_pboc_cn_m2"):
        assert "NOT an independent cross-check" in by_id[check_id]["note"], check_id
    assert by_id["dbnomics_imf_vs_pboc_cn_m2"]["match"] is None
