"""Tests for the guarded returns loader (D-14, T-3-13, T-3-17).

Synthetic archives are built in ``tmp_path`` (nothing is ever extracted); the real-fixture tests
read the recorded files under ``tests/fixtures_returns``. Research tooling for brief phase 2,
not the ``gli`` package (K36).
"""

from __future__ import annotations

import calendar
import datetime as dt
import json
import math
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import returns_loader as rl  # noqa: E402

CSV = (
    "This file was created by CMPT_ME_BEME_RETS using the 202509 CRSP database.\n"
    "\n"
    ",Mkt-RF,SMB,HML,RF\n"
    "201401,  -3.20, 0.90, -1.20, 0.00\n"
    "201402,   4.50, 0.10,  0.30, 0.00\n"
    "201403,   0.50,-0.20,  1.10, 0.01\n"
    "\n"
    " Annual Factors: January-December \n"
    ",Mkt-RF,SMB,HML,RF\n"
    "2014,  11.00, 1.00, 2.00, 0.03\n"
)


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return path


# -- read_zip_csv -------------------------------------------------------------------------


def test_read_zip_csv_returns_the_text_of_the_single_member(tmp_path):
    path = _zip(tmp_path / "a.zip", {"F-F_Research_Data_Factors.csv": CSV.encode("latin-1")})
    assert rl.read_zip_csv(path) == CSV
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.zip"]  # nothing extracted


@pytest.mark.parametrize(
    "members, reason",
    [
        ({"a.csv": b"x", "b.csv": b"y"}, "exactly one member"),
        ({"dir/a.csv": b"x"}, "unsafe"),
        ({"../a.csv": b"x"}, "unsafe"),
        ({"/abs.csv": b"x"}, "unsafe"),
        ({"a..csv": b"x"}, "unsafe"),
        ({"a.txt": b"x"}, "unsafe"),
    ],
)
def test_read_zip_csv_refuses_bad_archives(tmp_path, members, reason):
    path = _zip(tmp_path / "bad.zip", members)
    with pytest.raises(ValueError, match=reason):
        rl.read_zip_csv(path)


def test_read_zip_csv_refuses_an_encrypted_member(tmp_path):
    path = _zip(tmp_path / "enc.zip", {"a.csv": b"x,y\n"})
    data = bytearray(path.read_bytes())
    data[data.find(b"PK\x03\x04") + 6] |= 1  # local header flag bits
    data[data.find(b"PK\x01\x02") + 8] |= 1  # central directory flag bits
    path.write_bytes(bytes(data))
    with pytest.raises(ValueError, match="encrypted"):
        rl.read_zip_csv(path)


def test_read_zip_csv_refuses_a_member_above_the_size_limit(tmp_path):
    path = _zip(tmp_path / "big.zip", {"a.csv": b"0123456789" * 10})
    with pytest.raises(ValueError, match="above"):
        rl.read_zip_csv(path, max_member_bytes=10)


def test_read_zip_csv_refuses_a_decompression_bomb(tmp_path):
    path = _zip(tmp_path / "bomb.zip", {"a.csv": b"a" * 200_000})
    with pytest.raises(ValueError, match="ratio"):
        rl.read_zip_csv(path)


def test_read_zip_csv_refuses_a_file_that_is_not_a_zip(tmp_path):
    path = tmp_path / "x.zip"
    path.write_bytes(b"not a zip")
    with pytest.raises(ValueError, match="not a valid zip"):
        rl.read_zip_csv(path)


# -- parse_french_monthly ---------------------------------------------------------------------


def test_parse_french_monthly_returns_only_the_monthly_rows_in_order():
    rows = rl.parse_french_monthly(CSV)
    assert [r.month for r in rows] == ["2014-01", "2014-02", "2014-03"]
    assert (rows[0].mkt_rf, rows[0].smb, rows[0].hml, rows[0].rf) == (-3.20, 0.90, -1.20, 0.00)
    assert rows[2].rf == 0.01


@pytest.mark.parametrize("sentinel", ["-99.99", "-999"])
def test_parse_french_monthly_refuses_a_missing_value_sentinel(sentinel):
    text = CSV.replace("0.50,-0.20", f"{sentinel},-0.20")
    with pytest.raises(ValueError, match="sentinel"):
        rl.parse_french_monthly(text)


def test_parse_french_monthly_refuses_a_gap():
    text = CSV.replace("201402,   4.50, 0.10,  0.30, 0.00\n", "")
    with pytest.raises(ValueError, match="gap"):
        rl.parse_french_monthly(text)


def test_parse_french_monthly_refuses_another_header():
    with pytest.raises(ValueError, match="header"):
        rl.parse_french_monthly(CSV.replace(",Mkt-RF,SMB,HML,RF", ",Mkt-RF,SMB,HML,WML", 1))


def test_parse_french_monthly_refuses_a_non_numeric_cell():
    with pytest.raises(ValueError, match="non-numeric"):
        rl.parse_french_monthly(CSV.replace("4.50", "=1+1"))


def test_parse_french_monthly_refuses_a_row_with_the_wrong_field_count():
    with pytest.raises(ValueError, match="fields"):
        rl.parse_french_monthly(CSV.replace("201402,   4.50, 0.10,  0.30, 0.00", "201402, 4.50, 0.10"))


def test_french_log_returns_equals_a_hand_computation():
    out = rl.french_log_returns(rl.parse_french_monthly(CSV))
    assert set(out) == {"2014-01", "2014-02", "2014-03"}
    assert abs(out["2014-01"] - math.log(1 + (-3.20 + 0.00) / 100)) < 1e-15
    assert abs(out["2014-02"] - math.log(1.045)) < 1e-15
    assert abs(out["2014-03"] - math.log(1 + (0.50 + 0.01) / 100)) < 1e-15


def test_french_log_returns_refuses_a_total_loss():
    rows = rl.parse_french_monthly(CSV.replace("-3.20", "-100.00"))
    with pytest.raises(ValueError, match="-100"):
        rl.french_log_returns(rows)


# -- real fixture (the tracer) ------------------------------------------------------------------


def test_the_us_fixture_loads_from_2013_or_earlier_without_a_gap(repo_root):
    path = repo_root / "tests" / "fixtures_returns" / "french" / "f-f_research_data_factors_csv.zip"
    rows = rl.parse_french_monthly(rl.read_zip_csv(path))
    assert rows[0].month <= "2013-12"
    months = [r.month for r in rows]
    assert months == sorted(set(months))  # parse refuses a gap; also unique and ordered
    returns = rl.french_log_returns(rows)
    assert len(returns) == len(rows)


# -- Bitcoin from Coin Metrics PriceUSD ----------------------------------------------------------


def _cm_body(rows):
    data = [{"asset": "btc", "time": f"{d}T00:00:00.000000000Z", "PriceUSD": v} for d, v in rows]
    return json.dumps({"data": data}).encode()


def _daily(start, end, price):
    """Daily (date, price) pairs from ``start`` to ``end`` inclusive; ``price(day)`` gives the value."""
    day, out = dt.date.fromisoformat(start), []
    while day <= dt.date.fromisoformat(end):
        out.append((day.isoformat(), price(day)))
        day += dt.timedelta(days=1)
    return out


def _last_day(day):
    return calendar.monthrange(day.year, day.month)[1]


def test_parse_priceusd_returns_date_value_pairs_in_order():
    body = _cm_body([("2014-01-30", "800.5"), ("2014-01-31", "801.25")])
    assert rl.parse_priceusd(body) == [("2014-01-30", 800.5), ("2014-01-31", 801.25)]


@pytest.mark.parametrize(
    "rows, reason",
    [
        ([("2014-01-30", "800"), ("2014-01-30", "801")], "duplicate"),
        ([("2014-01-30", "abc")], "non-numeric"),
        ([("2014-01-30", "-5")], "non-numeric"),
    ],
)
def test_parse_priceusd_refuses_bad_values(rows, reason):
    with pytest.raises(ValueError, match=reason):
        rl.parse_priceusd(_cm_body(rows))


def test_parse_priceusd_refuses_another_asset_a_midday_stamp_and_a_missing_value():
    row = {"asset": "btc", "time": "2014-01-30T00:00:00.000000000Z", "PriceUSD": "1"}
    with pytest.raises(ValueError, match="asset"):
        rl.parse_priceusd(json.dumps({"data": [{**row, "asset": "eth"}]}).encode())
    with pytest.raises(ValueError, match="00:00:00"):
        rl.parse_priceusd(json.dumps({"data": [{**row, "time": "2014-01-30T12:00:00.000000000Z"}]}).encode())
    with pytest.raises(ValueError, match="PriceUSD"):
        rl.parse_priceusd(json.dumps({"data": [{k: v for k, v in row.items() if k != "PriceUSD"}]}).encode())
    with pytest.raises(ValueError, match="json"):
        rl.parse_priceusd(b"not json")


def test_bitcoin_month_end_returns_use_the_last_calendar_day():
    def price(day):  # the last day of a month carries the level, every other day a decoy
        return 100.0 * (1 + day.month / 10) if day.day == _last_day(day) else 50.0

    out = rl.bitcoin_month_end_log_returns(_daily("2014-01-01", "2014-04-15", price))
    assert sorted(out) == ["2014-02", "2014-03"]  # April is incomplete, January has no earlier level
    assert abs(out["2014-02"] - math.log(120.0 / 110.0)) < 1e-15
    assert abs(out["2014-03"] - math.log(130.0 / 120.0)) < 1e-15


def test_bitcoin_month_end_shift_uses_the_second_to_last_calendar_day():
    daily = _daily("2014-01-01", "2014-03-31", lambda d: float(d.toordinal()))
    ordinal = lambda text: float(dt.date.fromisoformat(text).toordinal())  # noqa: E731
    plain = rl.bitcoin_month_end_log_returns(daily)
    shifted = rl.bitcoin_month_end_log_returns(daily, shift_days=1)
    assert abs(plain["2014-03"] - math.log(ordinal("2014-03-31") / ordinal("2014-02-28"))) < 1e-15
    assert abs(shifted["2014-03"] - math.log(ordinal("2014-03-30") / ordinal("2014-02-27"))) < 1e-15


def test_bitcoin_month_end_refuses_a_missing_last_day_value():
    daily = [(d, v) for d, v in _daily("2014-01-01", "2014-03-31", lambda d: 10.0) if d != "2014-02-28"]
    with pytest.raises(ValueError, match="2014-02-28"):
        rl.bitcoin_month_end_log_returns(daily)


# -- descriptive helpers -----------------------------------------------------------------------------


def test_rf_differences_lists_the_overlapping_months_that_differ():
    a = rl.parse_french_monthly(CSV)
    b = rl.parse_french_monthly(CSV.replace("0.01", "0.02"))
    assert rl.rf_differences(a, a) == []
    assert rl.rf_differences(a, b) == [("2014-03", 0.01, 0.02)]
    assert rl.rf_differences(a, b[:2]) == []  # only overlapping months are compared


def test_last_common_month_is_the_latest_month_in_every_series():
    series = {"a": {"2014-01": 0.0, "2014-02": 0.0, "2014-03": 0.0}, "b": {"2014-01": 0.0, "2014-02": 0.0}}
    assert rl.last_common_month(series) == "2014-02"
    with pytest.raises(ValueError, match="no common month"):
        rl.last_common_month({"a": {"2014-01": 0.0}, "b": {"2015-01": 0.0}})


def test_descriptive_summary_reports_count_first_last_mean_sd_min_max():
    out = rl.descriptive_summary({"2014-01": 1.0, "2014-02": 2.0, "2014-03": 4.0})
    assert out["count"] == 3 and out["first"] == "2014-01" and out["last"] == "2014-03"
    mean = 7 / 3
    assert abs(out["mean"] - mean) < 1e-15
    assert abs(out["sd"] - math.sqrt(((1 - mean) ** 2 + (2 - mean) ** 2 + (4 - mean) ** 2) / 2)) < 1e-15
    assert out["min"] == 1.0 and out["max"] == 4.0


# -- the seven recorded targets --------------------------------------------------------------------------

FRENCH_FILES = {
    "french_us": "f-f_research_data_factors_csv",
    "french_developed": "developed_3_factors_csv",
    "french_europe": "europe_3_factors_csv",
    "french_japan": "japan_3_factors_csv",
    "french_asia_pacific_ex_japan": "asia_pacific_ex_japan_3_factors_csv",
    "french_north_america": "north_america_3_factors_csv",
}


def test_load_targets_returns_all_seven_series_without_a_gap_from_2013_or_earlier(repo_root):
    root = str(repo_root / "tests" / "fixtures_returns")
    series = rl.load_targets(root, FRENCH_FILES, "priceusd_btc_1d")
    assert tuple(series) == rl.TARGET_IDS
    for target, values in series.items():
        months = sorted(values)
        assert months[0] <= "2013-12", target
        for earlier, later in zip(months, months[1:]):
            assert later == rl._next_month(earlier), f"{target}: gap between {earlier} and {later}"
        assert all(math.isfinite(v) for v in values.values()), target


# -- FRED fredgraph month-end values (private cross-check only) -----------------------------------------

FRED = (
    "observation_date,CBBTCUSD\n"
    "2020-01-30,100\n"
    "2020-01-31,.\n"
    "2020-02-28,200.5\n"
    "2020-02-29,210\n"
    "2020-03-01,300\n"
)


def test_fred_month_end_values_use_the_last_day_and_fall_back_to_the_last_earlier_value():
    values, fallbacks = rl.fred_month_end_values(FRED, "CBBTCUSD")
    # January 31 is missing, so January 30 stands in (one fallback); March is incomplete
    assert values == {"2020-01": 100.0, "2020-02": 210.0}
    assert fallbacks == 1


def test_fred_month_end_values_refuse_another_header_a_bad_cell_and_an_empty_month():
    with pytest.raises(ValueError, match="header"):
        rl.fred_month_end_values(FRED.replace("CBBTCUSD", "OTHER"), "CBBTCUSD")
    with pytest.raises(ValueError, match="non-numeric"):
        rl.fred_month_end_values(FRED.replace("210", "=1+1"), "CBBTCUSD")
    empty_month = "observation_date,CBBTCUSD\n2020-01-30,100\n2020-02-28,.\n2020-02-29,.\n2020-03-31,5\n"
    with pytest.raises(ValueError, match="2020-02"):
        rl.fred_month_end_values(empty_month, "CBBTCUSD")
