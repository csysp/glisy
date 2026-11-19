"""Tests for the guarded returns loader (D-14, T-3-13, T-3-17).

Synthetic archives are built in ``tmp_path`` (nothing is ever extracted); the real-fixture tests
read the recorded files under ``tests/fixtures_returns``. Research tooling for brief phase 2,
not the ``gli`` package (K36).
"""

from __future__ import annotations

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
