"""Schema and provenance checks: every constant in the methodology file is pinned to its source (V-02).

Each literal below cites where it comes from (a CONTEXT decision, a docs/SOURCES.md
section, the ICE rulebook text or a recorded file). The methodology file is read through
``load_methodology()``; the inputs, provenance and census files are read from disk. Nothing
here tunes or edits the file. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import csv
import json
import math
import random
import re
import shutil
import statistics
import subprocess
from decimal import Decimal, getcontext

import pytest

import compute_k
from liqio import methodology_file as mf
from test_guards_phase1 import ALLOWED_SERIES

INPUTS = "research/phase1/inputs"
SOURCES = "docs/SOURCES.md"
RULEBOOK = "tests/fixtures/ice/rulebook_dollar_index.pdf"

# The ten inputs in the order of plan 02-05 (Task 1).
TEN_INPUTS = (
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
)
H10 = ("DEXUSEU", "DEXUSUK", "DEXJPUS", "DEXCAUS", "DEXSDUS", "DEXSZUS", "DEXCHUS")
ECB = ("ECB_EXR_USD", "ECB_EXR_JPY", "ECB_EXR_GBP", "ECB_EXR_CAD", "ECB_EXR_SEK", "ECB_EXR_CHF")


@pytest.fixture(scope="module")
def meth():
    params, digest = mf.load_methodology()
    return params


@pytest.fixture(scope="module")
def digest():
    return mf.load_methodology()[1]


def _provenance(repo_root, series_id):
    return json.loads((repo_root / INPUTS / f"{series_id}.provenance.json").read_text(encoding="utf-8"))


def _rows(repo_root, series_id):
    with (repo_root / INPUTS / f"{series_id}.csv").open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        assert next(reader) == ["obs_date", "value"]
        return [(row[0], row[1]) for row in reader]


def _walk_numbers(node):
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _walk_numbers(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_numbers(value)


# -- structure ------------------------------------------------------------------------


def test_the_file_validates_and_every_required_table_is_present(meth):
    mf.validate(meth)
    for name in mf.REQUIRED_TABLES + ("fx_series_ecb", "modes"):
        assert name in meth, name
    assert tuple(meth["inputs"]) == TEN_INPUTS
    assert tuple(meth["fx_series"]) == H10
    assert tuple(meth["fx_series_ecb"]) == ECB
    assert set(meth["aggregates"]) - {"level_rule"} == {"F", "R", "M", "D"}
    assert set(meth["fx"]["k"]) == {"EUR", "JPY", "CNY"}


def test_the_methodology_bytes_are_ascii_with_lf_endings(repo_root):
    data = (repo_root / mf.METHODOLOGY_PATH).read_bytes()
    data.decode("ascii")
    assert b"\r" not in data


FAULTS = [
    ("missing_table", lambda p: p.pop("pillars"), r"^pillars: missing"),
    ("term_input_unknown", lambda p: p["aggregates"]["F"]["terms"][0].update(input="nope"), r"aggregates\.F\.terms\[0\]\.input"),
    ("term_k_unknown", lambda p: p["aggregates"]["R"]["terms"][0].update(k="XXX"), r"aggregates\.R\.terms\[0\]\.k"),
    ("member_not_in_fx_series", lambda p: p["dollar_index"]["members"][0].update(series_id="nope"), r"dollar_index\.members\[0\]\.series_id"),
    ("weights_do_not_sum", lambda p: p["weights"]["base"].__setitem__(0, 0.41), r"weights\.base"),
    ("variant_weights_do_not_sum", lambda p: p["weights"]["variants"]["equal"].__setitem__(0, 0.5), r"weights\.variants\.equal"),
    ("edges_not_increasing", lambda p: p["bands"]["edges"].__setitem__(1, 10.0), r"bands\.edges"),
    ("ecb_numerator_unknown", lambda p: p["dollar_index"]["ecb_members"][1].update(numerator="nope"), r"ecb_members\[1\]\.numerator"),
    ("avg_input_without_weekday", lambda p: p["inputs"]["us_tga"].pop("observation_weekday"), r"inputs\.us_tga\.observation_weekday"),
    ("growth_leg_weights", lambda p: p["growth"]["legs"][0].update(weight=0.4), r"growth\.legs"),
    ("min_periods_above_window", lambda p: p["calendar"].update(min_periods=121), r"calendar\.min_periods"),
    ("fresh_unit_unknown_input", lambda p: p["modes"]["fresh_weight_units"][0]["inputs"].append("nope"), r"fresh_weight_units\[0\]\.inputs"),
]


@pytest.mark.parametrize("mutate,pattern", [f[1:] for f in FAULTS], ids=[f[0] for f in FAULTS])
def test_validate_names_the_key_path_of_a_structural_fault(meth, mutate, pattern):
    broken = copy.deepcopy(meth)
    mutate(broken)
    with pytest.raises(ValueError, match=pattern):
        mf.validate(broken)


def test_modes_are_optional_only_when_the_caller_says_so(meth):
    toy = copy.deepcopy(meth)
    toy.pop("modes")
    toy.pop("fx_series_ecb")
    toy["dollar_index"].pop("ecb_members")
    mf.validate(toy, require_modes=False)
    with pytest.raises(ValueError, match="modes: missing|fx_series_ecb: missing"):
        mf.validate(toy)


# -- constant-FX k (D-11, D-29) ---------------------------------------------------------


def test_k_equals_compute_k_at_1e_12_with_the_same_evidence(meth):
    computed = compute_k.compute_k()
    assert set(computed) == set(meth["fx"]["k"]) == {"EUR", "JPY", "CNY"}
    for currency, entry in meth["fx"]["k"].items():
        expected = computed[currency]
        assert math.isclose(entry["value"], expected["value"], rel_tol=1e-12, abs_tol=0.0), currency
        assert entry["count"] == expected["count"]
        assert entry["first_date"] == expected["first_date"]
        assert entry["last_date"] == expected["last_date"]
        assert entry["series"] == expected["series"]
        assert entry["quote"] == expected["quote"]
        # the stored note names the reciprocal-of-mean alternative to the digit
        assert repr(expected["reciprocal_of_mean"]) in entry["note"]


def test_k_is_the_2025_mean_of_the_daily_dollar_value_recomputed_without_compute_k(repo_root, meth):
    """Independent route: csv text to Decimal at 50 digits, no float, no compute_k."""
    getcontext().prec = 50
    for currency, entry in meth["fx"]["k"].items():
        rows = [(d, Decimal(v)) for d, v in _rows(repo_root, entry["series"]) if "2025-01-01" <= d <= "2025-12-31"]
        assert len(rows) == entry["count"] == 250
        if entry["quote"] == "usd_per_foreign":
            values = [v for _, v in rows]
        else:
            values = [Decimal(1) / v for _, v in rows]
        mean = sum(values) / len(values)
        assert abs(float(mean) - entry["value"]) <= 1e-12 * entry["value"], currency
        assert entry["inputs_file"] == f"{INPUTS}/{entry['series']}.csv"
        assert (repo_root / entry["fixture"]).is_file()
        assert entry["fixture"] in _provenance(repo_root, entry["series"])["fixtures"]
        assert rows[0][0] == entry["first_date"] and rows[-1][0] == entry["last_date"]


def test_k_reproduces_the_research_leads_to_a_few_parts_in_a_million(meth):
    # 02-RESEARCH.md 1.7 and D-29: EUR 1.130622, JPY 0.00669187, CNY 0.13914705 (leads, rounded)
    leads = {"EUR": 1.130622, "JPY": 0.00669187, "CNY": 0.13914705}
    for currency, lead in leads.items():
        assert math.isclose(meth["fx"]["k"][currency]["value"], lead, rel_tol=1e-6), currency


def test_the_dollar_index_level_constant_is_one_and_the_visual_constant_is_not_in_the_file(repo_root, meth):
    assert meth["dollar_index"]["level_constant"] == 1.0  # D-28, K27
    assert all(not math.isclose(n, 50.14348112, rel_tol=1e-9) for n in _walk_numbers(meth))
    text = (repo_root / mf.METHODOLOGY_PATH).read_text(encoding="utf-8")
    assert "50.14348112" not in text
    assert "cancels in log growth" in meth["dollar_index"]["level_constant_note"]
    assert "not relied on" in meth["dollar_index"]["level_constant_note"]


# -- the series and their provenance ---------------------------------------------------


def test_every_series_is_allowed_has_an_inputs_file_and_agrees_with_its_provenance(repo_root, meth):
    for name in list(meth["inputs"]) + list(meth["fx_series"]) + list(meth["fx_series_ecb"]):
        assert name in ALLOWED_SERIES, name
        assert (repo_root / INPUTS / f"{name}.csv").is_file(), name
        assert (repo_root / INPUTS / f"{name}.provenance.json").is_file(), name
    for name, entry in meth["inputs"].items():
        prov = _provenance(repo_root, name)
        assert prov["role"] == "input", name
        assert entry["series_id"] == name == prov["series_id"]
        assert entry["catalog_id"] == prov["input_id"] == name
        assert entry["native_unit"] == prov["unit"], name
        assert entry["time_basis"] == prov["time_basis"], name
        assert entry["frequency"] == prov["frequency"], name
    for name in tuple(meth["fx_series"]) + tuple(meth["fx_series_ecb"]):
        prov = _provenance(repo_root, name)
        table = meth["fx_series"] if name in meth["fx_series"] else meth["fx_series_ecb"]
        assert table[name]["native_unit"] == prov["unit"], name
        assert table[name]["frequency"] == prov["frequency"] == "daily", name


def test_the_k37_publisher_routes_replace_the_three_copyrighted_mirrors(meth):
    # K37, D-02: NY Fed, ECB and BOJ values replace RRPONTSYD, ECBASSETSW and JPNASSETS.
    assert meth["inputs"]["us_on_rrp"]["source"].startswith("Federal Reserve Bank of New York")
    assert meth["inputs"]["ea_eurosystem_assets"]["source"].startswith("European Central Bank")
    assert meth["inputs"]["jp_boj_assets"]["source"].startswith("Bank of Japan")
    for name in ("us_fed_total_assets", "us_tga", "us_m2"):
        assert meth["inputs"][name]["source"].startswith("FRED "), name


def test_scale_factors_to_currency_units(meth):
    # docs/SOURCES.md "Twelve inputs" units: WALCL and WDTGAL millions of dollars; ON RRP whole
    # dollars (provenance); ECB ILM and BSI EUR millions (UNIT_MULT 6); BOJ and PBOC 100 million;
    # M2NS billions (K38 S4).
    expected = [1e6, 1e6, 1.0, 1e6, 1e8, 1e8, 1e9, 1e6, 1e8, 1e8]
    assert [meth["inputs"][name]["scale"] for name in TEN_INPUTS] == expected


def test_aggregation_rules_per_input(meth):
    # K38 S2, RESEARCH 3.1: the three US weekly inputs and Eurosystem assets are averaged over the
    # month's observations; the six monthly inputs are used as published.
    avg = {n for n, e in meth["inputs"].items() if e["agg"] == "avg"}
    assert avg == {"us_fed_total_assets", "us_tga", "us_on_rrp", "ea_eurosystem_assets"}
    for name in avg:
        assert meth["inputs"][name]["min_obs_per_month"] == 4
        weekday = "friday" if name == "ea_eurosystem_assets" else "wednesday"
        assert meth["inputs"][name]["observation_weekday"] == weekday
    for name in set(TEN_INPUTS) - avg:
        assert meth["inputs"][name]["agg"] == "native"
        assert "min_obs_per_month" not in meth["inputs"][name]
    assert meth["dollar_index"]["min_days_per_month"] == 15


def _release_table(repo_root):
    text = (repo_root / SOURCES).read_text(encoding="utf-8")
    start = text.index("## Release calendars and observed lags")
    end = text.index("\n## ", start + 5)
    rows = {}
    for line in text[start:end].splitlines():
        if line.startswith("|") and not line.startswith("|---") and not line.startswith("| Input"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            assert len(cells) == 3, line
            rows[cells[0]] = cells
    return rows


def test_publication_lags_equal_the_sources_release_table(repo_root, meth):
    rows = _release_table(repo_root)
    label = {
        "us_fed_total_assets": "Fed total assets, TGA (H.4.1)",
        "us_tga": "Fed total assets, TGA (H.4.1)",
        "us_on_rrp": "ON RRP",
        "ea_eurosystem_assets": "Eurosystem assets",
        "jp_boj_assets": "BOJ total assets",
        "cn_pboc_assets": "PBOC total assets and M2",
        "us_m2": "US M2 (H.6)",
        "ea_m2": "Euro area M2",
        "jp_m2": "Japan M2",
        "cn_m2": "PBOC total assets and M2",
    }
    expected = {  # docs/SOURCES.md, "Release calendars and observed lags", Observed lag column
        "us_fed_total_assets": (1, "observation_date"),
        "us_tga": (1, "observation_date"),
        "us_on_rrp": (0, "observation_date"),
        "ea_eurosystem_assets": (4, "observation_date"),
        "jp_boj_assets": (5, "period_end"),
        "cn_pboc_assets": (13, "period_end"),
        "us_m2": (27, "period_end"),
        "ea_m2": (27, "period_end"),
        "jp_m2": (11, "period_end"),
        "cn_m2": (13, "period_end"),
    }
    for name, (lag, origin) in expected.items():
        publication = meth["inputs"][name]["publication"]
        assert (publication["lag_days"], publication["from"]) == (lag, origin), name
        observed = rows[label[name]][2]
        leading = re.match(r"^(\d+)", observed)
        assert leading and int(leading.group(1)) == lag, f"{name}: the SOURCES.md cell says {observed!r}"
    # H.10 is released on the Monday after the week; ECB reference rates the same day.
    assert "Monday" in rows["FX (H.10)"][1] and rows["FX (H.10)"][2].startswith("3 days")
    for name in H10:
        assert meth["fx_series"][name]["publication"] == {"rule": "following_monday"}
    for name in ECB:
        assert meth["fx_series_ecb"][name]["publication"] == {"lag_days": 0, "from": "observation_date"}


# -- aggregates and pillars --------------------------------------------------------------


def test_aggregates_use_k_only_for_foreign_currencies_and_match_each_inputs_currency(meth):
    terms = {name: meth["aggregates"][name]["terms"] for name in ("F", "R", "M")}
    assert [t["input"] for t in terms["F"]] == ["us_fed_total_assets", "us_tga", "us_on_rrp"]
    assert [t["sign"] for t in terms["F"]] == [1.0, -1.0, -1.0]
    assert [t["input"] for t in terms["R"]] == ["ea_eurosystem_assets", "jp_boj_assets", "cn_pboc_assets"]
    assert [t["input"] for t in terms["M"]] == ["us_m2", "ea_m2", "jp_m2", "cn_m2"]
    for name in ("F", "R", "M"):
        for term in terms[name]:
            currency = meth["inputs"][term["input"]]["currency"]
            if currency == "USD":
                assert "k" not in term, term
            else:
                assert term["k"] == currency, term
    for currency, entry in meth["fx"]["k"].items():
        assert meth["fx_series"][entry["series"]]["currency"] == currency
        assert meth["fx_series"][entry["series"]]["quote"] == entry["quote"]
    assert meth["aggregates"]["D"]["construction"] == "dollar_index"


def test_growth_pillars_and_normalisation_pins(meth):
    # design report formula table and D4: g = 0.5*[2 ln(L/L-6)] + 0.5*ln(L/L-12); x1 = 0.5 g(F) + 0.5 g(R);
    # x2 = g(M); x3 = -g(D); 120 months, 1.4826 * MAD, clip 3.
    assert meth["growth"]["legs"] == [
        {"weight": 0.5, "annualisation": 2.0, "lag": 6},
        {"weight": 0.5, "annualisation": 1.0, "lag": 12},
    ]
    assert meth["pillars"]["order"] == ["x1", "x2", "x3"]
    assert meth["pillars"]["x1"]["terms"] == [
        {"aggregate": "F", "weight": 0.5},
        {"aggregate": "R", "weight": 0.5},
    ]
    assert meth["pillars"]["x2"]["terms"] == [{"aggregate": "M", "weight": 1.0}]
    assert meth["pillars"]["x3"]["terms"] == [{"aggregate": "D", "weight": -1.0}]
    norm = meth["normalisation"]
    assert (norm["method"], norm["window"], norm["mad_scale"], norm["clip"]) == ("robust_z", 120, 1.4826, 3.0)
    assert "mean of the two middle values" in norm["median_even_rule"]
    assert "z = 0" in norm["mad_zero_rule"] and "mad_zero" in norm["mad_zero_rule"]
    assert "w1 * z1(s)" in norm["two_stage"] and "left to right" in norm["two_stage"]


def test_calendar_weights_headline_and_bands(meth):
    cal = meth["calendar"]
    assert (cal["inputs_start"], cal["growth_start"], cal["first_print"]) == ("2003-01", "2004-01", "2014-01")  # D-27
    assert cal["warmup_months"] == ["2013-12"]
    assert cal["window_includes_t"] is True and cal["min_periods"] == 120
    weights = meth["weights"]
    assert weights["base"] == [0.40, 0.35, 0.25]
    assert weights["variants"]["w45_35_20"] == [0.45, 0.35, 0.20]
    assert weights["variants"]["equal"] == [1 / 3, 1 / 3, 1 / 3]
    for values in (weights["base"], weights["variants"]["w45_35_20"], weights["variants"]["equal"]):
        assert abs(math.fsum(values) - 1.0) <= 1e-12
    assert weights["sum_tolerance"] == 1e-12
    bands = meth["bands"]
    assert bands["edges"] == [16.0, 31.0, 69.0, 84.0]
    assert bands["names"] == ["Crunch", "Tightening", "Neutral", "Expanding", "Abundant"]
    assert bands["regime_change_consecutive_official_prints"] == 2
    assert meth["headline"]["display_decimals"] == 1
    assert meth["headline"]["stored_precision"] == "full"
    assert "round half to even" in meth["headline"]["display_rounding"]
    assert "lower-inclusive" in bands["edge_rule"]


def test_the_pillar_weight_names_match_the_pre_registered_frozen_variants(repo_root, meth):
    import tomllib

    prereg = tomllib.loads((repo_root / "research/phase1/preregistered.toml").read_text(encoding="utf-8"))
    frozen = {v["id"] for v in prereg["variants"]["grid"] if v["frozen"]}
    # every frozen variant of the grid is what this file says (window, clip, split, weights, growth)
    assert {"window_120", "clip_3", "split_50_50", "weights_40_35_25", "growth_blend", "norm_robust_z"} <= frozen
    assert prereg["expected_band_shares"]["edges"] == meth["bands"]["edges"]


# -- the working readings (D-24 to D-27) ------------------------------------------------


def test_on_rrp_is_the_wednesday_stock_and_the_working_readings_are_labelled(repo_root, meth):
    rrp = meth["inputs"]["us_on_rrp"]  # D-24, K40 (1)
    assert rrp["time_basis"] == "wednesday_level" and rrp["agg"] == "avg"
    assert rrp["operation_filter"] == "operationType == 'Reverse Repo' and term == 'Overnight'"
    assert "operationDate <= d < maturityDate" in rrp["stock_rule"]
    assert "us_on_rrp_opdays" in rrp["reported_alternative"]
    assert _provenance(repo_root, "us_on_rrp")["time_basis"] == "wednesday_level"
    meta = meth["meta"]
    assert "K38" in meta["working_readings"] and "K40" in meta["working_readings"]
    assert "G2" in meta["working_readings"]
    for item in ("K24", "K26", "K27", "K30", "K33"):
        assert item in meta["open_owner_items"], item
    assert meta["dollar_pillar_name"] == "synthetic dollar index" == meth["dollar_index"]["name"]
    assert "new file" in meta["change_rule"]


def test_china_total_assets_chain_and_japan_m2_definition_step(repo_root, meth):
    china = meth["inputs"]["cn_pboc_assets"]  # D-25
    assert china["chain"] == ["pboc_table", "bis"] and china["bis_to_native"] == 10.0
    assert "BIS" in china["reported_alternative"]
    chain = _provenance(repo_root, "cn_pboc_assets")["source_chain"]
    assert set(chain.values()) <= set(china["chain"])
    assert "bis" in chain.values()  # the BIS backfill is real, so the file must name it
    japan = meth["inputs"]["jp_m2"]  # D-26
    flagged = [f["obs_date"] for f in _provenance(repo_root, "jp_m2")["flags"] if f["flag"] == "definition_step"]
    assert japan["definition_step_months"] == flagged == ["2003-01", "2003-02", "2003-03"]
    assert "MAMS3ANM2C" in japan["definition_step_source"]
    assert "no splice" in japan["reported_alternative"]


def test_both_censuses_report_no_stop_rule_trigger(repo_root):
    """T-2-16, D-07: the file was written only because neither census had triggered the stop rule."""
    core = json.loads((repo_root / INPUTS / "census_core.json").read_text(encoding="utf-8"))
    pboc = json.loads((repo_root / INPUTS / "census_pboc.json").read_text(encoding="utf-8"))
    assert core["stop_rule"]["triggered"] is False and core["stop_rule"]["reasons"] == []
    assert pboc["stop_rule"]["triggered"] is False and pboc["stop_rule"]["reasons"] == []


# -- the synthetic dollar index (D8, D-11, D-28) ----------------------------------------


def test_dollar_index_exponents_come_from_the_rulebook_text(tmp_path, repo_root, meth):
    members = meth["dollar_index"]["members"]
    assert [(m["series_id"], m["currency"], m["exponent"]) for m in members] == [
        ("DEXUSEU", "EUR", -0.576),
        ("DEXJPUS", "JPY", 0.136),
        ("DEXUSUK", "GBP", -0.119),
        ("DEXCAUS", "CAD", 0.091),
        ("DEXSDUS", "SEK", 0.042),
        ("DEXSZUS", "CHF", 0.036),
    ]
    assert abs(math.fsum(abs(m["exponent"]) for m in members) - 1.000) <= 1e-12
    pdftotext = shutil.which("pdftotext")
    assert pdftotext, "pdftotext is needed to re-read the weights from the stored rulebook"
    out = tmp_path / "rulebook.txt"
    subprocess.run([pdftotext, "-layout", str(repo_root / RULEBOOK), str(out)], check=True, timeout=60)
    lines = out.read_text(encoding="utf-8", errors="replace").splitlines()
    names = {"EUR": "Euro", "JPY": "Japanese yen", "GBP": "British pound", "CAD": "Canadian dollar", "SEK": "Swedish krona", "CHF": "Swiss franc"}
    for member in members:
        weight = f"{abs(member['exponent']):.3f}".lstrip("0")  # ".576"
        hits = [ln for ln in lines if names[member["currency"]] in ln and ln.rstrip().endswith(weight)]
        assert hits, f"{member['currency']}: weight {weight} is not on its line in the rulebook text"


def test_exponent_signs_follow_the_quote_direction_so_a_dollar_rise_raises_the_index(meth):
    """The rulebook quotes units of foreign currency per US dollar (docs/SOURCES.md, ICE); the two
    series quoted as US dollars per unit are inverted, so their exponents are negative."""
    for member in meth["dollar_index"]["members"]:
        quote = meth["fx_series"][member["series_id"]]["quote"]
        assert (member["exponent"] < 0) == (quote == "usd_per_foreign"), member
    rates = {m["series_id"]: 1.3 for m in meth["dollar_index"]["members"]}

    def level(scale_dollar):
        value = meth["dollar_index"]["level_constant"]
        for member in meth["dollar_index"]["members"]:
            rate = rates[member["series_id"]]
            if meth["fx_series"][member["series_id"]]["quote"] == "usd_per_foreign":
                rate = rate / scale_dollar
            else:
                rate = rate * scale_dollar
            value *= rate ** member["exponent"]
        return value

    assert level(1.05) / level(1.0) == pytest.approx(1.05, rel=1e-12)  # weights sum to 1 in absolute value


def test_ecb_cross_rates_reproduce_the_h10_rates_on_recorded_days(repo_root, meth):
    """The ecb_members mapping is checked against recorded data, not reasoning: on the days of
    2025-06 the ECB-derived rate sits within 1 percent of the H.10 rate (an inverted ratio would not)."""
    for member in meth["dollar_index"]["ecb_members"]:
        h10 = {d: float(v) for d, v in _rows(repo_root, member["series_id"]) if d.startswith("2025-06")}
        num = {d: float(v) for d, v in _rows(repo_root, member["numerator"]) if d.startswith("2025-06")}
        den = {d: float(v) for d, v in _rows(repo_root, member["denominator"]) if d.startswith("2025-06")} if "denominator" in member else None
        ratios = []
        for day, rate in h10.items():
            if day in num and (den is None or day in den):
                derived = num[day] if den is None else num[day] / den[day]
                ratios.append(derived / rate)
        assert len(ratios) >= 15, member["series_id"]
        assert abs(statistics.median(ratios) - 1.0) < 0.01, (member["series_id"], statistics.median(ratios))


# -- the mode rules (D-17, D-32) ---------------------------------------------------------


def test_mode_rule_constants(meth):
    modes = meth["modes"]
    assert modes["staleness_cutoff_days"] == 75  # report: marked degraded when any input exceeds 75 days
    assert modes["carry_months"] == 3  # report: last observed three-month average rate
    assert modes["nowcast"]["window_days"] == 28  # report: trailing 28-day averages
    assert modes["official"]["fx_source"] == "h10"
    assert modes["flash"]["fx_source"] == "ecb_reference"
    assert modes["nowcast"]["fx_source"] == "ecb_reference"
    assert modes["flash"]["yardstick"] == modes["nowcast"]["yardstick"] == "frozen"
    assert modes["flash"]["schedule"] == "first Monday of M+1"
    assert modes["nowcast"]["schedule"] == "every Monday"
    assert "carried, partial and stale" in modes["degraded_rule"]
    assert "pseudo-real-time" in modes["pseudo_real_time"]


def test_fresh_weight_units_cover_every_input_once_and_sum_to_one(meth):
    units = meth["modes"]["fresh_weight_units"]
    covered = [i for u in units for i in u["inputs"]]
    assert sorted(covered) == sorted(TEN_INPUTS)  # the dollar index has no input id and is the 9th unit
    assert len(units) == 9 and units[-1]["id"] == "synthetic_dollar_index"
    pillars = meth["pillars"]
    base = dict(zip(pillars["order"], meth["weights"]["base"]))
    for unit in units:
        term = [t for t in pillars[unit["pillar"]]["terms"] if t["aggregate"] == unit["block"]]
        assert len(term) == 1, unit["id"]
        assert unit["block_weight"] == abs(term[0]["weight"]), unit["id"]
    rng = random.Random(20261117)
    for _ in range(50):
        shares = {}
        for block in {u["block"] for u in units if u["share_of_block"]}:
            members = [u for u in units if u["block"] == block and u["share_of_block"]]
            raw = [rng.random() + 1e-3 for _ in members]
            total = math.fsum(raw)
            for unit, value in zip(members, raw):
                shares[unit["id"]] = value / total
        weights = [
            base[u["pillar"]] * u["block_weight"] * (shares[u["id"]] if u["share_of_block"] else 1.0) for u in units
        ]
        assert math.fsum(weights) == pytest.approx(1.0, abs=1e-12)
    # the fixed units from D-32: US net liquidity 0.40 * 0.5, dollar index 0.25
    by_id = {u["id"]: u for u in units}
    assert base["x1"] * by_id["us_net_liquidity"]["block_weight"] == pytest.approx(0.20)
    assert base["x3"] * by_id["synthetic_dollar_index"]["block_weight"] == pytest.approx(0.25)
