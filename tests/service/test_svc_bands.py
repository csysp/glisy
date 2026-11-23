"""Units and plausibility layer (plan 04-07, RD-2, D-25, T-4-19, T-4-20).

Every number is read from the recorded files at test time: the frozen golden inputs, the six
ECB reference-rate histories, the catalog and the methodology. Nothing here is typed from memory.
"""

from __future__ import annotations

import csv
import glob
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import pytest

from gli import plausibility as pl
from gli.core.methodology import load_methodology


def recorded_history(
    root: Path, files: list[str]
) -> dict[str, list[tuple[str, float]]]:
    """``(obs_date, value)`` per series from the named history files, in date order."""
    history: dict[str, list[tuple[str, float]]] = {}
    for rel in files:
        with (root / rel).open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["value"] == "":
                    continue
                series_id = row.get("series_id") or Path(rel).stem
                history.setdefault(series_id, []).append(
                    (row["obs_date"], float(row["value"]))
                )
    return {sid: sorted(pairs, key=lambda p: p[0]) for sid, pairs in history.items()}


@pytest.fixture(scope="module")
def packaged() -> dict[str, Any]:
    return pl.load_bands()


@pytest.fixture(scope="module")
def history(
    repo_root: Path, packaged: dict[str, Any]
) -> dict[str, list[tuple[str, float]]]:
    return recorded_history(
        repo_root, [f["path"] for f in packaged["provenance"]["files"]]
    )


def test_packaged_bands_equal_the_derivation(
    repo_root: Path, packaged: dict[str, Any]
) -> None:
    files = packaged["provenance"]["files"]
    assert [f["path"] for f in files] == [
        pl.INPUTS_HISTORY_FILE,
        *pl.ECB_REFERENCE_FILES,
    ]
    for entry in files:
        assert (
            hashlib.sha256((repo_root / entry["path"]).read_bytes()).hexdigest()
            == entry["sha256"]
        ), entry["path"]
    recorded = recorded_history(repo_root, [f["path"] for f in files])
    derived = pl.derive_bands(
        {sid: [v for _, v in pairs] for sid, pairs in recorded.items()}
    )
    assert packaged["series"] == derived["series"]
    assert packaged["rule"] == derived["rule"]
    assert packaged["step_margin"] == derived["step_margin"] == pl.STEP_MARGIN
    # The file text is exactly what the generator renders: nothing was edited by hand.
    text = (repo_root / "src" / "gli" / pl.BANDS_RESOURCE).read_text(encoding="utf-8")
    assert text == pl.render_document(pl.build_document(repo_root))
    assert len(packaged["series"]) >= 23


def test_x1000_fed_assets_increment_is_rejected_by_step(
    packaged: dict[str, Any], history: dict[str, Any]
) -> None:
    values = [v for _, v in history["us_fed_total_assets"]]
    previous, last = values[-2], values[-1]
    ok = pl.check_batch(
        "us_fed_total_assets",
        [("2026-11-11", last)],
        previous=previous,
        bands=packaged,
        history_load=False,
    )
    assert ok == []
    bad = pl.check_batch(
        "us_fed_total_assets",
        [("2026-11-11", last * 1000)],
        previous=previous,
        bands=packaged,
        history_load=False,
    )
    layers = {r.layer for r in bad}
    assert layers and layers <= {"level", "step"}, bad
    assert math.log(1000) > packaged["series"]["us_fed_total_assets"]["step_limit"]


# -- history acceptance (T-4-20) ----------------------------------------------------------

_SERIES = sorted(pl.load_bands()["series"])
_SCALED = [sid for sid in _SERIES if sid != "us_on_rrp"]


@pytest.mark.parametrize("series_id", _SERIES)
def test_every_frozen_history_value_passes_a_history_load(
    packaged: dict[str, Any],
    history: dict[str, list[tuple[str, float]]],
    series_id: str,
) -> None:
    rows = history[series_id]
    assert rows
    rejections = pl.check_batch(
        series_id, rows, previous=None, bands=packaged, history_load=True
    )
    assert rejections == []


def test_the_whole_history_also_passes_as_increments(
    packaged: dict[str, Any], history: dict[str, list[tuple[str, float]]]
) -> None:
    # The step limit is the largest recorded step times the margin, so the recorded
    # history is never a false rejection even when it arrives as increments.
    for series_id in _SERIES:
        rows = history[series_id]
        found = pl.check_batch(
            series_id,
            rows[1:],
            previous=rows[0][1],
            bands=packaged,
            history_load=False,
        )
        assert found == [], series_id


# -- the x1000 and /1000 matrix (T-4-19) --------------------------------------------------


def _layers_for(
    packaged: dict[str, Any],
    history: dict[str, list[tuple[str, float]]],
    series_id: str,
    factor: float,
) -> set[str]:
    values = history[series_id]
    previous = values[-2][1]
    obs_date, last = values[-1]
    found = pl.check_batch(
        series_id,
        [(obs_date, last * factor)],
        previous=previous,
        bands=packaged,
        history_load=False,
    )
    assert all(r.series_id == series_id and r.obs_date == obs_date for r in found)
    return {r.layer for r in found}


@pytest.mark.parametrize("series_id", _SCALED)
def test_x1000_and_div1000_increments_name_a_layer_for_every_series(
    packaged: dict[str, Any],
    history: dict[str, list[tuple[str, float]]],
    series_id: str,
) -> None:
    assert packaged["series"][series_id]["step_limit"] is not None
    assert math.log(1000) > packaged["series"][series_id]["step_limit"]
    for factor in (1000.0, 1 / 1000.0):
        layers = _layers_for(packaged, history, series_id, factor)
        assert layers, (series_id, factor)
        assert layers <= {"level", "step"}, (series_id, factor, layers)
        if (series_id, factor) == ("us_tga", 1 / 1000.0):
            # The one case the level band cannot see (research section 5): step does.
            assert layers == {"step"}
        else:
            assert "level" in layers, (series_id, factor, layers)


def test_us_on_rrp_has_no_step_limit_and_level_and_step_miss_a_x1000_stock(
    packaged: dict[str, Any], history: dict[str, list[tuple[str, float]]]
) -> None:
    band = packaged["series"]["us_on_rrp"]
    assert band["step_limit"] is None
    assert band["step_note"] == pl.ZERO_STOCK_NOTE
    assert band["level_min"] == 0.0  # zero stocks are recorded, so zero must pass
    values = [v for _, v in history["us_on_rrp"]]
    assert 0.0 in values
    index = max(i for i in range(1, len(values)) if values[i] > 0 and values[i - 1] > 0)
    previous, last = values[index - 1], values[index]
    for factor in (1000.0, 1 / 1000.0):
        found = pl.check_batch(
            "us_on_rrp",
            [("2026-01-01", last * factor)],
            previous=previous,
            bands=packaged,
            history_load=False,
        )
        assert found == [], factor
    assert pl.check_level("us_on_rrp", 0.0, packaged) is None


def _nyfed_totals(root: Path) -> dict[str, float]:
    totals: dict[str, float] = {}
    for name in ("rrp_search_window.json", "rrp_last2.json"):
        path = root / "tests/fixtures/nyfed" / name
        body = json.loads(path.read_text(encoding="utf-8"))
        seen: dict[str, float] = {}
        for op in body["repo"]["operations"]:
            is_overnight = op.get("term", "Overnight") == "Overnight"
            if op["operationType"] == "Reverse Repo" and is_overnight:
                date = op["operationDate"]
                seen[date] = seen.get(date, 0.0) + op["totalAmtAccepted"]
        for date, total in seen.items():
            assert totals.setdefault(date, total) == total  # overlapping files agree
    return totals


def _rrpontsyd_billions(root: Path) -> dict[str, float]:
    path = root / "tests/fixtures/fred/v2_rel379_rrpontsyd_recent.json"
    body = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, float] = {}
    for entry in body["series"]:
        if entry["series_id"] == "RRPONTSYD":
            out = {
                o["date"]: float(o["value"])
                for o in entry["observations"]
                if o["value"] != "."
            }
    return out


def test_cross_check_ratio_rejects_a_scaled_on_rrp_total_and_passes_equal_pairs(
    repo_root: Path,
) -> None:
    nyfed, fred = _nyfed_totals(repo_root), _rrpontsyd_billions(repo_root)
    dates = sorted(set(nyfed) & set(fred))
    assert len(dates) >= 4
    pairs = [(d, nyfed[d], fred[d]) for d in dates]
    equal = pl.cross_check_ratio(pairs, factor=1e9, rel_tol=1e-9, series_id="us_on_rrp")
    assert equal == []
    for factor in (1000.0, 1 / 1000.0):
        scaled = [(d, a * factor, b) for d, a, b in pairs]
        found = pl.cross_check_ratio(
            scaled, factor=1e9, rel_tol=1e-9, series_id="us_on_rrp"
        )
        assert [r.layer for r in found] == ["cross_check"] * len(dates)
        assert {r.series_id for r in found} == {"us_on_rrp"}
        assert [r.obs_date for r in found] == dates
    # one wrong date among right ones is found alone
    mixed = [pairs[0], (pairs[1][0], pairs[1][1] * 1000, pairs[1][2]), *pairs[2:]]
    found = pl.cross_check_ratio(mixed, factor=1e9, rel_tol=1e-9)
    assert [r.obs_date for r in found] == [pairs[1][0]]
    # equal zeros pass; a zero against a non-zero does not
    zeros = [("2026-01-01", 0.0, 0.0)]
    assert pl.cross_check_ratio(zeros, factor=1e9, rel_tol=1e-9) == []
    one = [("2026-01-01", 0.0, 1.0)]
    assert len(pl.cross_check_ratio(one, factor=1e9, rel_tol=1e-9)) == 1


# -- the catalog bands are not used (K56) --------------------------------------------------


def test_the_catalog_band_rejects_the_first_cn_m2_month_and_the_service_band_does_not(
    repo_root: Path,
    packaged: dict[str, Any],
    history: dict[str, list[tuple[str, float]]],
) -> None:
    path = repo_root / "research/phase0/series_catalog.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    entry = next(e for e in catalog["inputs"] if e["id"] == "cn_m2")
    catalog_min = entry["plausibility_band"]["min"]
    catalog_max = entry["plausibility_band"]["max"]
    rows = history["cn_m2"]
    first_date, first_value = rows[0]
    assert first_value < catalog_min
    outside = [d for d, v in rows if v < catalog_min or v > catalog_max]
    assert first_date in outside and len(outside) > 100
    assert pl.check_level("cn_m2", first_value, packaged, obs_date=first_date) is None
    found = pl.check_batch(
        "cn_m2", rows, previous=None, bands=packaged, history_load=True
    )
    assert found == []


# -- unit assertion ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def params(repo_root: Path) -> Any:
    loaded, _digest = load_methodology(repo_root / "methodology" / "gli-v1.0.toml")
    return loaded


def _fred_units(root: Path) -> dict[str, str]:
    units: dict[str, str] = {}
    pattern = str(root / "tests/fixtures/fred/v2_rel*_recent.json")
    for path in sorted(glob.glob(pattern)):
        body = json.loads(Path(path).read_text(encoding="utf-8"))
        for entry in body.get("series", []):
            units[entry["series_id"]] = entry["units"]
    return units


def _csv_rows(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))


def _boj_csv_units(path: Path) -> set[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("SERIES_CODE,"))
    return {row["UNIT"] for row in csv.DictReader(lines[start:])}


def _pboc_unit(path: Path) -> str:
    match = re.search(r"Unit:[^<]*", path.read_bytes().decode("gb18030"))
    assert match is not None
    return match.group(0)


def test_check_unit_accepts_the_unit_text_recorded_in_each_fixture(
    repo_root: Path, params: Any
) -> None:
    fixtures = repo_root / "tests/fixtures"
    seen: list[tuple[str, str, str]] = []  # (series id, source, unit text as recorded)

    fred = _fred_units(repo_root)
    dex = ("USEU", "USUK", "JPUS", "CAUS", "SDUS", "SZUS", "CHUS")
    fred_map = {
        "WALCL": "us_fed_total_assets",
        "WDTGAL": "us_tga",
        "M2NS": "us_m2",
        "JPNASSETS": "jp_boj_assets",
        "ECBASSETSW": "ea_eurosystem_assets",
        **{f"DEX{c}": f"DEX{c}" for c in dex},
    }
    for fred_id, series_id in fred_map.items():
        seen.append((series_id, "fred", fred[fred_id]))

    ecb_files = (
        ("ilm_recent.csv", "ea_eurosystem_assets"),
        ("bsi_m2_recent.csv", "ea_m2"),
    )
    for name, series_id in ecb_files:
        rows = _csv_rows(fixtures / "ecb" / name)
        texts = {pl.ecb_unit_text(r["UNIT"], r["UNIT_MULT"]) for r in rows}
        assert len(texts) == 1
        seen.append((series_id, "ecb", texts.pop()))
    exr = _csv_rows(fixtures / "ecb" / "exr_recent.csv")
    for ccy in ("USD", "JPY", "GBP", "CAD", "SEK", "CHF"):
        texts = {
            pl.ecb_unit_text(r["UNIT"], r["UNIT_MULT"])
            for r in exr
            if r["CURRENCY"] == ccy
        }
        assert len(texts) == 1, ccy
        seen.append((f"ECB_EXR_{ccy}", "ecb", texts.pop()))

    boj_path = fixtures / "boj/data_bs01_total_assets_recent.json"
    boj = json.loads(boj_path.read_text(encoding="utf-8"))
    seen.append(("jp_boj_assets", "boj", boj["RESULTSET"][0]["UNIT"]))
    (m2_unit,) = _boj_csv_units(fixtures / "boj/data_md02_m2_recent.csv")
    seen.append(("jp_m2", "boj", m2_unit))

    pboc = fixtures / "pboc"
    seen.append(
        ("cn_pboc_assets", "pboc", _pboc_unit(pboc / "cn_2026_balance_sheet.htm"))
    )
    seen.append(("cn_pboc_assets", "pboc", _pboc_unit(pboc / "en_balance_sheet.htm")))
    seen.append(("cn_m2", "pboc", _pboc_unit(pboc / "cn_2026_money_supply.htm")))

    assert len(seen) == 25  # 12 FRED, 8 ECB, 2 BOJ, 3 PBOC
    for series_id, source, unit_text in seen:
        found = pl.check_unit(series_id, source, unit_text, params)
        assert found is None, (series_id, source, unit_text)


def test_check_unit_rejects_other_units_with_layer_unit(params: Any) -> None:
    planted = [
        ("us_fed_total_assets", "fred", "Billions of U.S. Dollars"),
        ("us_tga", "fred", "Billions of U.S. Dollars"),
        # RRPONTSYD as published: billions, not whole dollars
        ("us_on_rrp", "fred", "Billions of US Dollars"),
        ("us_m2", "fred", "Millions of Dollars"),
        ("ea_eurosystem_assets", "ecb", pl.ecb_unit_text("EUR", 3)),
        ("ea_m2", "ecb", pl.ecb_unit_text("EUR", 9)),
        ("cn_pboc_assets", "bis", "UNIT_MEASURE=XDC, UNIT_MULT=9"),
        ("cn_m2", "pboc", "Unit:Million Yuan"),
        ("jp_boj_assets", "boj", "million yen"),
        # an alias of another series or another source must not leak
        ("cn_m2", "ecb", pl.ecb_unit_text("EUR", 6)),
        ("ea_m2", "pboc", "Unit:100 Million Yuan"),
        ("ECB_EXR_USD", "ecb", pl.ecb_unit_text("JPY", 0)),
    ]
    for series_id, source, unit_text in planted:
        found = pl.check_unit(
            series_id, source, unit_text, params, obs_date="2026-01-01"
        )
        assert found is not None, (series_id, source, unit_text)
        assert found.layer == "unit"
        assert found.series_id == series_id and found.obs_date == "2026-01-01"
    with pytest.raises(ValueError):
        pl.check_unit("not_a_series", "fred", "x", params)


def test_every_alias_target_is_a_methodology_native_unit_of_its_own_series(
    params: Any,
) -> None:
    native_units = {
        entry["native_unit"]
        for table in ("inputs", "fx_series", "fx_series_ecb")
        for entry in params[table].values()
        if "native_unit" in entry
    }
    assert pl.UNIT_ALIASES
    for (series_id, _source, text), target in pl.UNIT_ALIASES.items():
        assert target in native_units, (series_id, target)
        assert target == pl.native_unit(series_id, params), series_id
        assert text == pl.normalise_unit(text), text  # keys are stored normalised
    # Every consumed series has a native unit and a band.
    for series_id in _SERIES:
        assert pl.native_unit(series_id, params)


def test_a_pboc_unit_row_broken_across_lines_is_normalised(params: Any) -> None:
    assert pl.check_unit("cn_m2", "pboc", "Unit:100 Million\r\n  Yuan", params) is None
    assert pl.check_unit("cn_m2", "pboc", "Unit: 100 Million Yuan", params) is None


# -- small contracts -----------------------------------------------------------------------


def test_step_check_needs_a_usable_previous_value_and_a_rejected_row_is_not_the_reference(
    packaged: dict[str, Any], history: dict[str, list[tuple[str, float]]]
) -> None:
    sid = "us_fed_total_assets"
    last = history[sid][-1][1]
    assert pl.check_step(sid, None, last * 1000, packaged) is None
    assert pl.check_step(sid, 0.0, last, packaged) is None
    step = pl.check_step(sid, last, last * 1000, packaged, obs_date="d")
    assert step is not None and step.layer == "step"
    # A bad row between two good ones is the only rejection: the good successor is
    # compared to the last accepted value, not to the bad one.
    rows = [
        ("d1", last),
        ("d2", last * 1.0001),
        ("d3", last * 1000.0),
        ("d4", last * 1.0002),
    ]
    found = pl.check_batch(sid, rows, previous=last, bands=packaged, history_load=False)
    assert {r.obs_date for r in found} == {"d3"}
    assert {r.layer for r in found} == {"level", "step"}


def test_non_finite_values_and_unknown_series_are_refused(
    packaged: dict[str, Any],
) -> None:
    found = pl.check_level("us_tga", float("nan"), packaged)
    assert found is not None and found.layer == "level"
    with pytest.raises(ValueError):
        pl.check_level("no_such_series", 1.0, packaged)
    with pytest.raises(ValueError):
        pl.Rejection("us_tga", "d", "nonsense", "x")


def test_plausibility_error_names_series_layer_and_date_but_not_details() -> None:
    rejections = [
        pl.Rejection("us_tga", f"2026-01-0{i}", "step", "detail-text")
        for i in range(1, 8)
    ]
    with pytest.raises(pl.PlausibilityError) as raised:
        pl.raise_if_rejected(rejections)
    message = str(raised.value)
    assert "7 value(s) rejected" in message
    assert "us_tga 2026-01-01 [step]" in message and "+2 more" in message
    assert "detail-text" not in message
    assert raised.value.rejections == tuple(rejections)
    pl.raise_if_rejected([])


def test_derive_bands_rule_on_a_small_history() -> None:
    derived = pl.derive_bands(
        {"a": [10.0, 20.0, 15.0], "z": [0.0, 5.0, 7.0], "one": [3.0]}
    )
    a = derived["series"]["a"]
    assert (a["level_min"], a["level_max"]) == (5.0, 40.0)
    assert a["step_limit"] == pl.STEP_MARGIN * math.log(2.0)
    z = derived["series"]["z"]
    assert (z["level_min"], z["level_max"]) == (0.0, 14.0)
    assert (z["step_limit"], z["step_note"]) == (None, pl.ZERO_STOCK_NOTE)
    assert derived["series"]["one"]["step_limit"] is None
    with pytest.raises(ValueError):
        pl.derive_bands({"neg": [1.0, -1.0]})
    with pytest.raises(ValueError):
        pl.derive_bands({"empty": [0.0, 0.0]})
