"""Loaders and inputs files for the non-China inputs of brief phase 1 (D-02, D-10, D-26).

Offline. The loader cases use small synthetic strings and Phase 1 fixtures; the data
cases read the inputs files written by ``pull_history.py`` and the history fixtures
they cite. Plan 02-03 owns every ``cn_*`` file and is not looked at here.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
from decimal import Decimal
from pathlib import Path

import pytest

from liqio import inputs, loaders

ROOT = Path(__file__).resolve().parents[3]
INPUTS = ROOT / "research" / "phase1" / "inputs"
CATALOG = json.loads((ROOT / "research" / "phase0" / "series_catalog.json").read_text("utf-8"))
M2CDS_FIXTURE = ROOT / "tests" / "fixtures" / "boj" / "data_md02_m2cds_start.csv"
BOJ_M2_START = ROOT / "tests" / "fixtures" / "boj" / "data_md02_m2_start.csv"

FX = ["DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS", "DEXCHUS"]
MODE_FX = [f"ECB_EXR_{c}" for c in ("USD", "JPY", "GBP", "CAD", "SEK", "CHF")]
CORE = [
    "us_fed_total_assets",
    "us_tga",
    "us_on_rrp",
    "us_on_rrp_opdays",
    "ea_eurosystem_assets",
    "jp_boj_assets",
    "us_m2",
    "ea_m2",
    "jp_m2",
]
WRITTEN = CORE + FX + MODE_FX  # DTWEXBGS is conditional, tested on its own
KEYS = set(inputs.PROVENANCE_KEYS)


def _catalog_entry(input_id):
    return next(i for i in CATALOG["inputs"] if i["id"] == input_id)


def catalog_unit(series_id):
    if series_id in FX:
        member = next(m for m in _catalog_entry("fx_rates")["members"] if m["series"] == series_id)
        return member["unit_as_published"]
    return _catalog_entry(series_id)["unit_as_published"]


# -- parse_fredgraph ------------------------------------------------------------


def test_fredgraph_skips_blank_and_dot_values_and_counts_them():
    text = "observation_date,DEXUSEU\n1999-01-04,1.1812\n1999-01-05,\n1999-01-06,.\n1999-01-07,1.18\n"
    rows, skipped = loaders.parse_fredgraph(text, "DEXUSEU")
    assert rows == [("1999-01-04", "1.1812"), ("1999-01-07", "1.18")]
    assert skipped == 2


def test_fredgraph_monthly_dates_lose_the_day():
    text = "observation_date,M2NS\n2003-01-01,6000.1\n2003-02-01,6010.2\n"
    rows, skipped = loaders.parse_fredgraph(text, "M2NS", monthly=True)
    assert rows == [("2003-01", "6000.1"), ("2003-02", "6010.2")]
    assert skipped == 0


@pytest.mark.parametrize(
    "text",
    [
        "date,DEXUSEU\n1999-01-04,1.1\n",  # wrong first header cell
        "observation_date,OTHER\n1999-01-04,1.1\n",  # wrong series column
        "observation_date,DEXUSEU\n1999-01-04,abc\n",  # not a number
        "observation_date,DEXUSEU\n99-01-04,1.1\n",  # not an ISO date
        "<html>not csv</html>",
        "",
    ],
)
def test_fredgraph_fails_closed_on_shape_mismatch(text):
    with pytest.raises(ValueError):
        loaders.parse_fredgraph(text, "DEXUSEU")


# -- ECB ------------------------------------------------------------------------


def test_ecb_week_to_friday_known_dates():
    assert loaders.ecb_week_to_friday("2026-W46") == "2026-11-13"
    assert loaders.ecb_week_to_friday("1998-W53") == "1999-01-01"
    assert loaders.ecb_week_to_friday("2002-W01") == "2002-01-04"


def test_ecb_week_to_friday_rejects_other_shapes():
    for bad in ("2026-11-13", "2026-W54", "2026W46", "", "2026-W00"):
        with pytest.raises(ValueError):
            loaders.ecb_week_to_friday(bad)


def test_consecutive_weeks_map_exactly_seven_days_apart():
    weeks = []
    for year in (2014, 2015, 2020, 2026):
        last = dt.date(year, 12, 28).isocalendar().week
        weeks += [f"{year}-W{w:02d}" for w in range(1, last + 1)]
    days = [dt.date.fromisoformat(loaders.ecb_week_to_friday(w)) for w in weeks]
    gaps = {(b - a).days for a, b in zip(days, days[1:]) if b.year - a.year <= 1 and b.year == a.year}
    assert gaps == {7}


def test_parse_ecb_csv_keeps_the_named_columns():
    text = (
        "KEY,FREQ,TIME_PERIOD,OBS_VALUE,OBS_STATUS,UNIT,UNIT_MULT,EXTRA\n"
        "ILM.W,W,2026-W45,5900000,A,EUR,6,x\n"
        "ILM.W,W,2026-W46,5906258,A,EUR,6,y\n"
    )
    rows = loaders.parse_ecb_csv(text)
    assert [r["TIME_PERIOD"] for r in rows] == ["2026-W45", "2026-W46"]
    assert rows[1]["OBS_VALUE"] == "5906258"
    assert rows[1]["UNIT_MULT"] == "6" and rows[1]["OBS_STATUS"] == "A"
    assert "EXTRA" not in rows[0]


def test_parse_ecb_csv_fails_closed():
    for bad in ("", "<html></html>", "KEY,FREQ\nx,y\n"):
        with pytest.raises(ValueError):
            loaders.parse_ecb_csv(bad)


# -- BOJ ------------------------------------------------------------------------


def test_parse_boj_csv_reads_metadata_and_maps_dates_and_null():
    meta, rows = loaders.parse_boj_csv(BOJ_M2_START.read_text("utf-8"))
    assert meta["STATUS"] == "200"
    assert meta["NEXTPOSITION"] == ""
    assert [r["obs_date"] for r in rows] == [f"2003-0{m}" for m in range(1, 7)]
    assert [r["value"] for r in rows[:3]] == [None, None, None]
    assert rows[3]["value"] == "6767067"
    assert rows[0]["series_code"] == "MAM1NAM2M2MO"
    assert rows[0]["unit"] == "100 million yen"


def test_parse_boj_csv_rejects_paging_and_bad_status():
    text = BOJ_M2_START.read_text("utf-8")
    with pytest.raises(ValueError):
        loaders.parse_boj_csv(text.replace("NEXTPOSITION,\n", "NEXTPOSITION,501\n"))
    with pytest.raises(ValueError):
        loaders.parse_boj_csv(text.replace("STATUS,200", "STATUS,400"))
    with pytest.raises(ValueError):
        loaders.parse_boj_csv("<html>nope</html>")


# -- the written inputs files ---------------------------------------------------


def _fixture_bytes(path_text):
    return (ROOT / path_text).read_bytes()


@pytest.mark.parametrize("series_id", WRITTEN)
def test_each_written_series_is_well_formed(series_id):
    csv_path = INPUTS / f"{series_id}.csv"
    prov_path = INPUTS / f"{series_id}.provenance.json"
    assert csv_path.is_file() and prov_path.is_file()
    raw = csv_path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw
    assert raw.endswith(b"\n")
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))
    assert rows[0] == ["obs_date", "value"]
    body = rows[1:]
    assert body and all(len(r) == 2 and r[1] != "" for r in body)
    dates = [r[0] for r in body]
    assert dates == sorted(set(dates))
    prov = json.loads(prov_path.read_text("utf-8"))
    assert set(prov) == KEYS
    assert prov["series_id"] == series_id
    assert prov["vintage"] == "current vintage"
    assert prov["first"] == dates[0] and prov["last"] == dates[-1] and prov["count"] == len(dates)
    assert prov["role"] in {"input", "variant", "mode_fx"}
    assert prov["fixtures"], "provenance names its fixtures"
    for fixture in prov["fixtures"]:
        assert (ROOT / fixture).is_file(), fixture
    pattern = 7 if prov["frequency"] == "monthly" else 10
    assert all(len(d) == pattern for d in dates)
    # first and last values are in the fixture bytes the series was parsed from
    blob = b"\n".join(_fixture_bytes(f) for f in prov["fixtures"])
    if not series_id.startswith("us_on_rrp"):  # constructed from operations, not copied
        assert body[0][1].encode() in blob and body[-1][1].encode() in blob


@pytest.mark.parametrize("series_id", [s for s in WRITTEN if not s.startswith(("us_on_rrp", "ECB_EXR"))])
def test_provenance_unit_equals_the_catalog_unit_as_published(series_id):
    prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text("utf-8"))
    assert prov["unit"] == catalog_unit(series_id)


def test_on_rrp_units_are_the_publishers_whole_dollars():
    for series_id in ("us_on_rrp", "us_on_rrp_opdays"):
        prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text("utf-8"))
        assert prov["unit"] == "US dollars"


def test_mode_fx_series_are_units_per_euro():
    for series_id in MODE_FX:
        prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text("utf-8"))
        assert prov["role"] == "mode_fx"
        assert prov["unit"] == "currency units per 1 EUR"


def test_the_seven_h10_series_are_role_input():
    for series_id in FX:
        prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text("utf-8"))
        assert prov["role"] == "input" and prov["frequency"] == "daily"


def test_ecb_assets_are_fridays_seven_days_apart():
    rows = inputs.read_series("ea_eurosystem_assets")
    days = [dt.date.fromisoformat(d) for d, _ in rows]
    assert all(d.weekday() == 4 for d in days)
    assert {(b - a).days for a, b in zip(days, days[1:])} == {7}


def test_ecb_provisional_months_are_flagged():
    prov = json.loads((INPUTS / "ea_m2.provenance.json").read_text("utf-8"))
    flagged = [f for f in prov["flags"] if f["flag"] == "provisional"]
    blob = _fixture_bytes(prov["fixtures"][0]).decode("utf-8")
    provisional = [
        row["TIME_PERIOD"] for row in csv.DictReader(io.StringIO(blob)) if row["OBS_STATUS"] == "P"
    ]
    assert provisional and sorted(f["obs_date"] for f in flagged) == sorted(provisional)


def test_japan_m2_uses_the_bank_of_japan_m2_plus_cds_values_for_2003_q1():
    prov = json.loads((INPUTS / "jp_m2.provenance.json").read_text("utf-8"))
    steps = sorted(f["obs_date"] for f in prov["flags"] if f["flag"] == "definition_step")
    assert steps == ["2003-01", "2003-02", "2003-03"]
    assert all("no growth-rate link" in f["note"] for f in prov["flags"] if f["flag"] == "definition_step")
    rows = dict(inputs.read_series("jp_m2"))
    cds = {}
    for line in csv.reader(io.StringIO(M2CDS_FIXTURE.read_text("utf-8"))):
        if line and line[0] == "MAMS3ANM2C":
            cds[f"{line[6][:4]}-{line[6][4:]}"] = line[7]
    for month in ("2003-01", "2003-02", "2003-03"):
        assert rows[month] == cds[month]
    assert [rows[m] for m in ("2003-01", "2003-02", "2003-03")] == ["6756623", "6714952", "6740837"]
    assert rows["2003-04"] == "6767067"  # MAM1NAM2M2MO from 2003-04 (not the M2+CDs 6795761)
    assert len(rows) == prov["count"]


def test_dtwexbgs_is_written_if_and_only_if_the_page_shows_the_public_domain_tag():
    page = ROOT / "tests" / "fixtures_history" / "fred" / "series_page_dtwexbgs.html"
    assert page.is_file(), "the DTWEXBGS series page is recorded first"
    tagged = b"public domain: citation requested" in page.read_bytes().lower()
    exists = (INPUTS / "DTWEXBGS.csv").is_file()
    assert exists == tagged
    evidence = [
        json.loads(x)
        for x in (ROOT / "research" / "phase1" / "evidence" / "fred.jsonl").read_text("utf-8").splitlines()
        if x.strip()
    ]
    not_run = [r for r in evidence if r["kind"] == "not_run" and r["name"] == "dtwexbgs_variant"]
    assert bool(not_run) == (not tagged)
    if exists:
        prov = json.loads((INPUTS / "DTWEXBGS.provenance.json").read_text("utf-8"))
        assert prov["role"] == "variant"


def test_load_observations_returns_the_long_format():
    frame = inputs.load_observations(["us_tga", "DEXUSEU"])
    assert list(frame.columns) == ["series_id", "obs_date", "value"]
    assert set(frame["series_id"]) == {"us_tga", "DEXUSEU"}
    assert frame["value"].dtype.kind == "f"
    assert Decimal(str(frame[frame.series_id == "us_tga"]["value"].iloc[0])) > 0
