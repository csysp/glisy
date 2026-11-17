"""ON RRP as a Wednesday stock from NY Fed operations (D-24, K40, D-12).

Offline. The fixture cases read ``tests/fixtures_history/nyfed/rp_results_2003_onward.json``
(recorded in this plan) and the two Phase 1 FRED mirror files, which are the only
allowed cross-check for the copyright-tagged series (K37).
"""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

import recorder
from liqio import loaders, rrp

ROOT = Path(__file__).resolve().parents[3]
NYFED_FIXTURE = ROOT / "tests" / "fixtures_history" / "nyfed" / "rp_results_2003_onward.json"
FRED_MIRROR = [
    ROOT / "tests" / "fixtures" / "fred" / "v2_rel379_rrpontsyd_recent.json",
    ROOT / "tests" / "fixtures" / "fred" / "v2_rel379_rrpontsyd_first.json",
]


def op(date, maturity, amount, *, term="Overnight", kind="Reverse Repo", ident=None):
    return {
        "operationId": ident or f"{kind[:2]} {date} {amount}",
        "operationDate": date,
        "maturityDate": maturity,
        "operationType": kind,
        "term": term,
        "totalAmtAccepted": amount,
    }


@pytest.fixture
def no_sleep(monkeypatch):
    monkeypatch.setattr(recorder, "_sleep", lambda seconds: None)


@pytest.fixture(scope="module")
def operations():
    if not NYFED_FIXTURE.is_file():
        pytest.skip("NY Fed history fixture not recorded")
    return loaders.parse_nyfed_operations(NYFED_FIXTURE.read_bytes())


@pytest.fixture(scope="module")
def mirror():
    """FRED RRPONTSYD values (billions, text) on the dates the Phase 1 files hold."""
    values = {}
    for path in FRED_MIRROR:
        data = json.loads(path.read_text(encoding="utf-8"))
        series = next(s for s in data["series"] if s["series_id"] == "RRPONTSYD")
        for row in series["observations"]:
            values[row["date"]] = row["value"]
    return values


# -- the response-size cap (T-2-05) ---------------------------------------------


def _recorder(tmp_path, body, **kwargs):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
    return recorder.Recorder(
        "nyfed",
        fixtures_root=tmp_path / "fixtures",
        evidence_root=tmp_path / "evidence",
        transports={"httpx": transport},
        pause_s=0.0,
        **kwargs,
    )


def test_a_6_8_mb_body_needs_the_raised_cap(tmp_path, no_sleep):
    body = b" " * 6_800_000
    with _recorder(tmp_path, body, max_bytes=10_000_000) as rec:
        fetched = rec.fetch("big", "https://example.org/x", "json")
    assert fetched.fixture is not None
    assert Path(fetched.fixture).stat().st_size == 6_800_000

    other = tmp_path / "default"
    other.mkdir()
    with _recorder(other, body) as rec:
        with pytest.raises(recorder.ResponseTooLarge):
            rec.fetch("big", "https://example.org/x", "json")
    assert not list((other / "fixtures").rglob("*.json"))


# -- the construction -----------------------------------------------------------


def test_overnight_filter_drops_repo_and_term_rows():
    keep = op("2026-11-16", "2026-11-17", 1)
    rows = [
        keep,
        op("2026-11-16", "2026-11-17", 2, kind="Repo"),
        op("2026-11-16", "2026-12-14", 3, term="Term"),
        op("2026-11-16", "2026-12-14", 4, term="Term", kind="Repo"),
    ]
    assert rrp.overnight_reverse_repo(rows) == [keep]


def test_stock_counts_the_weekend_after_a_friday_operation():
    ops = [op("2026-11-13", "2026-11-16", 325)]  # Friday, matures Monday
    assert rrp.stock_on(ops, "2026-11-12") == 0
    assert rrp.stock_on(ops, "2026-11-13") == 325
    assert rrp.stock_on(ops, "2026-11-14") == 325  # Saturday
    assert rrp.stock_on(ops, "2026-11-15") == 325  # Sunday
    assert rrp.stock_on(ops, "2026-11-16") == 0  # matured that morning


def test_two_operations_on_one_date_are_summed_and_gaps_are_zero():
    ops = [op("2026-11-10", "2026-11-11", 100), op("2026-11-10", "2026-11-11", 50)]
    assert rrp.stock_on(ops, "2026-11-10") == 150
    assert rrp.stock_on(ops, "2026-11-11") == 0
    assert rrp.stock_on([], "2026-11-10") == 0


def test_wednesday_stocks_span_and_type():
    ops = [op("2026-11-10", "2026-11-12", 7)]
    out = rrp.wednesday_stocks(ops, "2026-11-04", "2026-11-18")
    assert [d for d, _ in out] == ["2026-11-04", "2026-11-11", "2026-11-18"]
    assert all(dt.date.fromisoformat(d).weekday() == 2 for d, _ in out)
    assert all(type(v) is int for _, v in out)
    assert dict(out)["2026-11-11"] == 7
    # start on a Thursday and end on a Tuesday trims to the Wednesdays inside
    trimmed = rrp.wednesday_stocks(ops, "2026-11-05", "2026-11-17")
    assert [d for d, _ in trimmed] == ["2026-11-11"]


def test_opday_totals_sum_overnight_only():
    ops = [
        op("2014-12-08", "2014-12-09", 104_199_000_000),
        op("2014-12-08", "2015-01-05", 50_000_000_000, term="Term"),
        op("2014-12-08", "2014-12-09", 1, kind="Repo"),
        op("2014-12-09", "2014-12-10", 5),
        op("2014-12-09", "2014-12-10", 6),
    ]
    assert rrp.opday_totals(ops) == {"2014-12-08": 104_199_000_000, "2014-12-09": 11}


def test_a_fractional_amount_fails_closed():
    with pytest.raises(ValueError):
        rrp.stock_on([op("2026-11-10", "2026-11-11", 1.5)], "2026-11-10")


# -- the recorded history -------------------------------------------------------


def test_opday_totals_equal_the_phase_1_fred_mirror_exactly(operations, mirror):
    totals = rrp.opday_totals(operations)
    compared = 0
    for date, text in mirror.items():
        if text == ".":
            assert date not in totals, f"FRED has no value on {date} but the NY Fed has an operation"
            continue
        assert date in totals, f"FRED has a value on {date} but no NY Fed overnight operation"
        assert Decimal(text) * Decimal(10) ** 9 == Decimal(totals[date]), date
        compared += 1
    assert compared >= 6  # the five recent dates and the first observation 2003-02-07


def test_no_term_operation_enters_a_wednesday_stock(operations):
    overnight = rrp.overnight_reverse_repo(operations)
    reverse_all = [o for o in operations if o["operationType"] == rrp.REVERSE_REPO]
    terms = [o for o in reverse_all if o["term"] != rrp.OVERNIGHT]
    assert terms, "the recorded history holds term reverse-repo operations"
    start, end = "2003-01-01", "2026-11-17"
    right = rrp.wednesday_stocks(overnight, start, end)
    wrong = rrp.wednesday_stocks(reverse_all, start, end)
    assert right != wrong
    # every Wednesday on which a term operation is outstanding differs between the two
    for t in terms:
        s, e = dt.date.fromisoformat(t["operationDate"]), dt.date.fromisoformat(t["maturityDate"])
        for (d, a), (_, b) in zip(right, wrong):
            if s <= dt.date.fromisoformat(d) < e:
                assert b >= a + t["totalAmtAccepted"]


def test_the_written_wednesday_file_matches_a_recomputation(operations):
    from liqio import inputs

    rows = inputs.read_series("us_on_rrp")
    again = rrp.wednesday_stocks(rrp.overnight_reverse_repo(operations), rows[0][0], rows[-1][0])
    assert rows == [(d, str(v)) for d, v in again]
    assert rows[0][0] == "2003-01-01"
    assert dt.date.fromisoformat(rows[-1][0]).weekday() == 2
    days = [dt.date.fromisoformat(d) for d, _ in rows]
    assert all((b - a).days == 7 for a, b in zip(days, days[1:]))
