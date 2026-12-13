"""The Yahoo chart fetcher of the chart page overlay (quick 261213-n33, K187 to K189).

Bodies are synthetic documents generated in memory (``svc_context.yahoo_doc``) and served through
``httpx2.MockTransport``; nothing is committed under a fixture root, no real level appears and nothing
here reached Yahoo. The shape of the documents is the one the owner observed on 2026-12-13 (monthly bars
stamped at New York midnight on the first, a trailing live row, adjclose next to close).
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path

import httpx2
import pytest
import svc_context as ctxs
from svc_support import FakeClock, raising, scripted_transport

from gli.context import fred_context, store, view, yahoo_context

START = dt.datetime(2026, 12, 12, 12, 0, 0, tzinfo=dt.UTC)
KEY = "sp500ew"
SYMBOL = "^SP500EW"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5ESP500EW?range=max&interval=1d"
FIRST_STORED = "2013-12-01"


def doc(**kwargs):
    base = {
        "first": "2007-01",
        "last": "2026-12",
        "base_value": 100.0,
        "step": 0.8,
        "instrument_type": "INDEX",
    }
    base.update(kwargs)
    return ctxs.yahoo_doc(SYMBOL, **base)


def body_of(document) -> bytes:
    return ctxs.yahoo_body(document)


def result_of(document) -> dict:
    return document["chart"]["result"][0]


def closes_of(document) -> list:
    return result_of(document)["indicators"]["quote"][0]["close"]


def bar_index(period: str, first: str = "2007-01") -> int:
    y1, m1 = (int(p) for p in first.split("-"))
    y2, m2 = (int(p) for p in period.split("-"))
    return (y2 - y1) * 12 + (m2 - m1)


def scaled(document, factor: float):
    out = copy.deepcopy(document)
    inds = result_of(out)["indicators"]
    inds["quote"][0]["close"] = [c * factor for c in inds["quote"][0]["close"]]
    if "adjclose" in inds:
        inds["adjclose"][0]["adjclose"] = [c * factor for c in inds["adjclose"][0]["adjclose"]]
    return out


def fetch(
    tmp_path: Path,
    body: bytes,
    *,
    key: str = KEY,
    clock: FakeClock | None = None,
    force: bool = False,
    hosts=None,
    **transport_args,
):
    """One refresh through a real PoliteClient into ``tmp_path/gli.context.db``."""
    clock = clock or FakeClock(START)
    log: list[str] = []
    symbol = yahoo_context.SERIES[key].symbol
    transport = ctxs.context_transport({symbol: body}, log=log, **transport_args)
    conn = store.open_writer(store.context_path(tmp_path / "gli.db"))
    try:
        with ctxs.polite_client(transport, clock, hosts or yahoo_context.ALLOWED_HOSTS) as client:
            outcome = yahoo_context.refresh_series(conn, client, key, now=clock.now(), force=force)
    finally:
        conn.close()
    return outcome, log


def ctx_file(tmp_path: Path) -> Path:
    return store.context_path(tmp_path / "gli.db")


def rows_of(db: Path, sql: str, params=()):
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def observations(tmp_path: Path, key: str = KEY):
    return rows_of(
        ctx_file(tmp_path), "SELECT obs_date, value FROM ctx_observation WHERE series_key = ? ORDER BY obs_id", (key,)
    )


# -- the request ------------------------------------------------------------


def test_yahoo_overlay_the_request_is_exactly_the_one_the_owner_observed(tmp_path):
    log: list[str] = []
    agents: list[str] = []
    clock = FakeClock(START)
    transport = ctxs.context_transport({SYMBOL: body_of(doc())}, log=log, agents=agents)
    conn = store.open_writer(ctx_file(tmp_path))
    try:
        with ctxs.polite_client(transport, clock, yahoo_context.ALLOWED_HOSTS) as client:
            outcome = yahoo_context.refresh_series(conn, client, KEY, now=clock.now(), force=True)
    finally:
        conn.close()
    assert outcome.status == "ok"
    assert log == [URL]  # the caret is %5E; range and interval are the only query keys; no date
    assert agents == ["Mozilla/5.0"]
    ((stored_url,),) = rows_of(ctx_file(tmp_path), "SELECT request_redacted FROM ctx_fetch")
    assert stored_url == URL


def test_yahoo_overlay_the_registry_facts(tmp_path):
    assert yahoo_context.ALLOWED_HOSTS == frozenset({ctxs.YAHOO_HOST})
    assert fred_context.ALLOWED_HOSTS == frozenset({"fred.stlouisfed.org"})
    request = yahoo_context.build_request(yahoo_context.SERIES[KEY])
    assert dict(request.params or {}) == {"range": "max", "interval": "1d"}
    assert dict(request.headers or {}) == {"User-Agent": "Mozilla/5.0"}
    assert request.url == "https://query1.finance.yahoo.com/v8/finance/chart/%5ESP500EW"
    names = " ".join(str(k).lower() for k in (request.params or {}))
    assert "key" not in names and "crumb" not in names and "token" not in names
    assert yahoo_context.START_DATE == fred_context.START_DATE == FIRST_STORED


def test_yahoo_overlay_the_generator_gives_the_owners_row_count():
    document = doc()
    assert len(result_of(document)["timestamp"]) == 241  # 240 monthly bars and the live row
    stamps = result_of(document)["timestamp"][:-1]
    hours = {dt.datetime.fromtimestamp(ts, dt.UTC).hour for ts in stamps}
    assert hours == {4, 5}  # summer and winter New York midnight


# -- bars, the live row and the month in progress ---------------------------------------


def test_yahoo_overlay_one_row_per_new_york_month_from_the_start_date_and_the_live_row_is_not_stored(tmp_path):
    document = doc()
    body = body_of(document)
    outcome, _log = fetch(tmp_path, body)
    assert outcome.status == "ok" and outcome.rows_seen == outcome.rows_new == 157
    rows = observations(tmp_path)
    dates = [d for d, _v in rows]
    assert dates[0] == FIRST_STORED and dates[-1] == "2026-12-01" and len(dates) == 157
    assert all(d.endswith("-01") for d in dates)
    assert dates == sorted(set(dates))
    closes = closes_of(document)
    for date, value in rows:
        assert value == closes[bar_index(date[:7])]
    live_close = closes[-1]
    assert value != live_close and value == closes[-2]  # the 2026-12 bar, not the live row
    ((sha, content_type),) = rows_of(ctx_file(tmp_path), "SELECT sha256, content_type FROM ctx_raw_payload")
    assert sha == hashlib.sha256(body).hexdigest() and content_type == ctxs.JSON_TYPE
    ((raw,),) = rows_of(ctx_file(tmp_path), "SELECT body FROM ctx_raw_payload")
    assert zlib.decompress(raw) == body
    bases = {b for (b,) in rows_of(ctx_file(tmp_path), "SELECT DISTINCT basis FROM ctx_observation")}
    assert bases == {"monthly close as served by Yahoo"}


def test_yahoo_overlay_the_month_in_progress_is_stored_and_never_read_as_a_month(tmp_path):
    outcome, _ = fetch(tmp_path, body_of(doc()))
    assert outcome.status == "ok"
    series = view.read(tmp_path / "gli.db", KEY)
    assert series is not None
    assert series.first_period == "2013-12" and series.last_period == "2026-11"
    assert series.points[0].obs_date == "2013-12-01"
    assert all(p.obs_date == p.ref_period + "-01" for p in series.points)
    assert series.label == "S&P 500 Equal Weight" and series.basis == "monthly close as served by Yahoo"
    assert len(series.points) == 156


def test_yahoo_overlay_a_later_month_makes_the_partial_month_count_and_restates_it_as_a_new_vintage(tmp_path):
    clock = FakeClock(START)
    first = doc()
    fetch(tmp_path, body_of(first), clock=clock)
    clock.advance(days=20)
    second = doc(last="2027-01")
    dec = bar_index("2026-12")
    restated = closes_of(first)[dec] * 1.01
    closes_of(second)[dec] = restated
    outcome, _ = fetch(tmp_path, body_of(second), clock=clock)
    assert outcome.status == "ok" and outcome.rows_new == 2  # the restated December and the new January
    series = view.read(tmp_path / "gli.db", KEY)
    assert series is not None and series.last_period == "2026-12"
    assert series.points[-1].value == restated
    earlier = view.read(tmp_path / "gli.db", KEY, as_of="2026-12-12T12:00:00Z")
    assert earlier is not None and earlier.last_period == "2026-11"
    # both vintages of December sit in the table under the same stored date
    december = rows_of(
        ctx_file(tmp_path), "SELECT value FROM ctx_observation WHERE obs_date = '2026-12-01' ORDER BY obs_id"
    )
    assert [v for (v,) in december] == [closes_of(first)[dec], restated]


def test_yahoo_overlay_a_body_from_before_the_start_date_stores_nothing_older(tmp_path):
    outcome, _ = fetch(tmp_path, body_of(doc(first="2003-05")))
    assert outcome.status == "ok"
    ((first,),) = rows_of(ctx_file(tmp_path), "SELECT MIN(obs_date) FROM ctx_observation")
    assert first == FIRST_STORED
    assert rows_of(ctx_file(tmp_path), "SELECT COUNT(*) FROM ctx_raw_payload") == [(1,)]


# -- the New York month mapping ------------------------------------------------------


def quarantined(tmp_path, outcome, *, body: bytes, codes=("parse",)):
    assert (outcome.status, outcome.rows_new) == ("failed", 0), outcome
    assert outcome.code in codes, outcome
    db = ctx_file(tmp_path)
    assert rows_of(db, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]
    ((parse_ok, error_code, sha, new),) = rows_of(
        db, "SELECT parse_ok, error_code, payload_sha256, rows_new FROM ctx_fetch"
    )
    assert (parse_ok, new) == (0, 0) and error_code == outcome.code
    assert sha == hashlib.sha256(body).hexdigest()  # the raw bytes are kept
    ((stored,),) = rows_of(db, "SELECT sha256 FROM ctx_raw_payload")
    assert stored == sha


def test_yahoo_overlay_a_body_stamped_at_utc_midnight_is_refused(tmp_path):
    document = doc()
    result = result_of(document)
    result["timestamp"] = [
        int(dt.datetime.fromtimestamp(ts, ctxs.NEW_YORK).replace(tzinfo=dt.UTC, hour=0).timestamp())
        for ts in result["timestamp"]
    ]
    body = body_of(document)
    outcome, _ = fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


def test_yahoo_overlay_two_bars_in_one_month_are_a_granularity_change(tmp_path):
    document = doc()
    result = result_of(document)
    k = bar_index("2015-06")
    for lists in (result, result["indicators"]["quote"][0], result["indicators"]["adjclose"][0]):
        for values in list(lists.values()):
            if isinstance(values, list):
                values.insert(k + 1, values[k])
    result["timestamp"][k + 1] = result["timestamp"][k] + 12 * 3600  # the same New York day, later
    body = body_of(document)
    outcome, _ = fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


def test_yahoo_overlay_daily_bars_are_a_granularity_change(tmp_path):
    document = doc()
    result = result_of(document)
    n = 40
    result["timestamp"] = [ctxs.ny_epoch(2020, 1, 1) + i * 86400 for i in range(n)]
    quote = result["indicators"]["quote"][0]
    for name in quote:
        quote[name] = quote[name][:n]
    result["indicators"]["adjclose"][0]["adjclose"] = result["indicators"]["adjclose"][0]["adjclose"][:n]
    body = body_of(document)
    outcome, _ = fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


def test_yahoo_overlay_a_live_row_on_the_first_of_the_month_is_dropped_as_a_duplicate(tmp_path):
    document = doc()
    result = result_of(document)
    result["timestamp"][-1] = result["timestamp"][-2] + 16 * 3600  # the same New York day as the bar
    outcome, _ = fetch(tmp_path, body_of(document))
    assert outcome.status == "ok" and outcome.rows_new == 157
    assert observations(tmp_path)[-1] == ("2026-12-01", closes_of(document)[-2])


def test_yahoo_overlay_a_live_row_alone_after_the_last_bar_is_dropped_not_stored(tmp_path):
    document = doc()
    outcome, _ = fetch(tmp_path, body_of(document))
    assert outcome.status == "ok"
    stored = {v for _d, v in observations(tmp_path)}
    assert closes_of(document)[-1] not in stored


def test_yahoo_overlay_a_null_close_skips_that_month_only(tmp_path):
    document = doc()
    k = bar_index("2015-01")
    closes_of(document)[k] = None
    outcome, _ = fetch(tmp_path, body_of(document))
    assert outcome.status == "ok" and outcome.rows_new == 156
    dates = [d for d, _v in observations(tmp_path)]
    assert "2015-01-01" not in dates and "2014-12-01" in dates and "2015-02-01" in dates


def test_yahoo_overlay_all_null_closes_are_quarantined(tmp_path):
    document = doc()
    result_of(document)["indicators"]["quote"][0]["close"] = [None] * len(closes_of(document))
    body = body_of(document)
    outcome, _ = fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


# -- the malformed-body matrix ------------------------------------------------------------


def edit(fn):
    def make() -> bytes:
        document = doc()
        fn(document)
        return body_of(document)

    return make


def raw(content: bytes):
    return lambda: content


def _set_item(path, value):
    def apply(document):
        target = document
        for step in path[:-1]:
            target = target[step]
        target[path[-1]] = value

    return apply


def _drop(path):
    def apply(document):
        target = document
        for step in path[:-1]:
            target = target[step]
        del target[path[-1]]

    return apply


R = ("chart", "result", 0)
TS = (*R, "timestamp")
CLOSE = (*R, "indicators", "quote", 0, "close")


def _hostile_value(index):
    def apply(document):
        closes_of(document)[index] = "HOSTILE-text"

    return apply


def _bool_value(document):
    closes_of(document)[7] = True


def _nan_value(document):
    closes_of(document)[7] = float("nan")


def _deep_nesting():
    return b'{"a":' * 5000 + b"1" + b"}" * 5000


def _huge_number():
    document = doc()
    closes_of(document)[7] = 123456789.5
    return body_of(document).replace(b"123456789.5", b"1e999")


def _descending(document):
    stamps = result_of(document)["timestamp"]
    stamps[5], stamps[6] = stamps[6], stamps[5]


def _repeated(document):
    stamps = result_of(document)["timestamp"]
    stamps[6] = stamps[5]


def _short_close(document):
    closes_of(document).pop()


def _float_stamp(document):
    result_of(document)["timestamp"][3] = result_of(document)["timestamp"][3] + 0.5


def _bool_stamp(document):
    result_of(document)["timestamp"][3] = True


def _string_stamp(document):
    result_of(document)["timestamp"][3] = "HOSTILE-stamp"


def _absurd_stamp(document):
    result_of(document)["timestamp"][-1] = 10**15


def _wrong_currency(document):
    result_of(document)["meta"]["currency"] = "HOSTILE<b>EUR"


def _wrong_instrument(document):
    result_of(document)["meta"]["instrumentType"] = "HOSTILE-ETF"


def _error_object(document):
    document["chart"]["error"] = {"code": "Not Found", "description": "HOSTILE <script>alert(1)</script>"}
    document["chart"]["result"] = None


def _all_null(document):
    result_of(document)["indicators"]["quote"][0]["close"] = [None] * len(closes_of(document))


MATRIX = {
    "html_page": raw(b"<html><body>HOSTILE consent page</body></html>"),
    "not_utf8": raw(b'{"chart":\xff\xfe}'),
    "empty": raw(b""),
    "json_list": raw(b"[1, 2, 3]"),
    "json_scalar": raw(b"7"),
    "deep_nesting": _deep_nesting,
    "huge_number": _huge_number,
    "chart_missing": edit(_drop(("chart",))),
    "chart_not_object": edit(_set_item(("chart",), "HOSTILE")),
    "error_object": edit(_error_object),
    "result_empty": edit(_set_item(("chart", "result"), [])),
    "result_null": edit(_set_item(("chart", "result"), None)),
    "result_not_list": edit(_set_item(("chart", "result"), {"a": 1})),
    "result_item_not_object": edit(_set_item(("chart", "result"), [1])),
    "meta_missing": edit(_drop((*R, "meta"))),
    "timestamp_missing": edit(_drop(TS)),
    "timestamp_not_list": edit(_set_item(TS, "HOSTILE")),
    "indicators_missing": edit(_drop((*R, "indicators"))),
    "quote_missing": edit(_drop((*R, "indicators", "quote"))),
    "quote_not_list": edit(_set_item((*R, "indicators", "quote"), {"close": []})),
    "close_missing": edit(_drop(CLOSE)),
    "close_not_list": edit(_set_item(CLOSE, 5)),
    "length_mismatch": edit(_short_close),
    "string_timestamp": edit(_string_stamp),
    "bool_timestamp": edit(_bool_stamp),
    "float_timestamp": edit(_float_stamp),
    "string_value": edit(_hostile_value(7)),
    "bool_value": edit(_bool_value),
    "nan_token": edit(_nan_value),
    "absurd_timestamp": edit(_absurd_stamp),
    "wrong_currency": edit(_wrong_currency),
    "wrong_instrument_type": edit(_wrong_instrument),
    "descending_timestamps": edit(_descending),
    "repeated_timestamps": edit(_repeated),
    "all_null_closes": edit(_all_null),
}


def test_yahoo_overlay_the_matrix_has_at_least_24_cases():
    assert len(MATRIX) >= 24


@pytest.mark.parametrize("name", sorted(MATRIX))
def test_yahoo_overlay_a_malformed_body_is_quarantined_whole_and_never_raises(tmp_path, name):
    body = MATRIX[name]()
    outcome, log = fetch(tmp_path, body)
    assert log == [URL]
    quarantined(tmp_path, outcome, body=body, codes=("parse", "source_error"))
    db = ctx_file(tmp_path)
    ((error_text,),) = rows_of(db, "SELECT error_redacted FROM ctx_fetch")
    assert error_text is None or len(error_text) <= 200
    assert "HOSTILE" not in repr(rows_of(db, "SELECT * FROM ctx_fetch"))  # no text of the body is stored
    assert view.read(tmp_path / "gli.db", KEY).points == ()  # type: ignore[union-attr]


def test_yahoo_overlay_an_error_object_keeps_only_a_short_code_and_never_its_description(tmp_path):
    body = MATRIX["error_object"]()
    outcome, _ = fetch(tmp_path, body)
    assert (outcome.status, outcome.code) == ("failed", "source_error")
    ((text,),) = rows_of(ctx_file(tmp_path), "SELECT error_redacted FROM ctx_fetch")
    assert text is not None and len(text) <= 40 and "script" not in text and "HOSTILE" not in text


# -- failures of the answer ------------------------------------------------------------


@pytest.mark.parametrize("status", [429, 500])
def test_yahoo_overlay_an_http_error_records_its_code_with_no_payload(tmp_path, status):
    outcome, _ = fetch(tmp_path, b"HOSTILE gone", status={SYMBOL: status})
    assert (outcome.status, outcome.code) == ("failed", f"http_{status}")
    db = ctx_file(tmp_path)
    assert rows_of(db, "SELECT http_status, error_code, payload_sha256, parse_ok FROM ctx_fetch") == [
        (status, f"http_{status}", None, 0)
    ]
    assert rows_of(db, "SELECT COUNT(*) FROM ctx_raw_payload") == [(0,)]
    assert rows_of(db, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]


def test_yahoo_overlay_a_transport_failure_records_the_client_code_and_no_exception_text(tmp_path):
    clock = FakeClock(START)
    transport = scripted_transport([raising(httpx2.ConnectError)] * 3)
    conn = store.open_writer(ctx_file(tmp_path))
    try:
        with ctxs.polite_client(transport, clock, yahoo_context.ALLOWED_HOSTS) as client:
            outcome = yahoo_context.refresh_series(conn, client, KEY, now=clock.now())
    finally:
        conn.close()
    assert (outcome.status, outcome.code) == ("failed", "transport")
    ((url, status, code, text, sha),) = rows_of(
        ctx_file(tmp_path),
        "SELECT request_redacted, http_status, error_code, error_redacted, payload_sha256 FROM ctx_fetch",
    )
    assert (status, code, text, sha) == (None, "transport", None, None) and url == URL
    assert "simulated failure" not in repr(ctxs.dump_tables(ctx_file(tmp_path)))


def test_yahoo_overlay_a_client_without_the_yahoo_host_records_host_not_allowed(tmp_path):
    outcome, log = fetch(tmp_path, body_of(doc()), hosts=fred_context.ALLOWED_HOSTS)
    assert (outcome.status, outcome.code) == ("failed", "host_not_allowed") and log == []
    assert rows_of(ctx_file(tmp_path), "SELECT http_status, error_code, payload_sha256 FROM ctx_fetch") == [
        (None, "host_not_allowed", None)
    ]


# -- scale, restatement and repetition -----------------------------------------------------


@pytest.mark.parametrize("factor", [1000.0, 100.0, 10.0])
def test_yahoo_overlay_a_rescaled_refetch_is_quarantined_and_the_earlier_vintage_is_intact(tmp_path, factor):
    clock = FakeClock(START)
    document = doc()
    fetch(tmp_path, body_of(document), clock=clock)
    before = rows_of(ctx_file(tmp_path), "SELECT * FROM ctx_observation ORDER BY obs_id")
    clock.advance(days=1)
    outcome, _ = fetch(tmp_path, body_of(scaled(document, factor)), clock=clock)
    assert (outcome.status, outcome.code) == ("failed", "plausibility")
    assert rows_of(ctx_file(tmp_path), "SELECT * FROM ctx_observation ORDER BY obs_id") == before
    ((text,),) = rows_of(
        ctx_file(tmp_path), "SELECT error_redacted FROM ctx_fetch WHERE parse_ok = 0 ORDER BY fetch_id DESC LIMIT 1"
    )
    # the first five problems are kept: at 1000x the base unit-switch rule names them first, below that the
    # restatement bound is the only rule that sees the change
    assert text and ("restated" in text if factor < 1000.0 else "unit_switch" in text)


def test_yahoo_overlay_a_small_restatement_is_accepted_as_a_new_vintage(tmp_path):
    clock = FakeClock(START)
    document = doc()
    fetch(tmp_path, body_of(document), clock=clock)
    clock.advance(days=1)
    outcome, _ = fetch(tmp_path, body_of(scaled(document, 1.02)), clock=clock)
    assert outcome.status == "ok" and outcome.rows_new == 157
    assert len(observations(tmp_path)) == 314
    now_series = view.read(tmp_path / "gli.db", KEY)
    assert now_series is not None and now_series.points[0].value == closes_of(document)[bar_index("2013-12")] * 1.02


def test_yahoo_overlay_an_identical_refetch_stores_no_observation(tmp_path):
    clock = FakeClock(START)
    body = body_of(doc())
    fetch(tmp_path, body, clock=clock)
    clock.advance(days=1)
    outcome, _ = fetch(tmp_path, body, clock=clock)
    assert outcome.status == "ok" and outcome.rows_new == 0
    assert len(observations(tmp_path)) == 157
    assert rows_of(ctx_file(tmp_path), "SELECT COUNT(*) FROM ctx_fetch") == [(2,)]
    assert rows_of(ctx_file(tmp_path), "SELECT COUNT(*) FROM ctx_raw_payload") == [(1,)]


def test_yahoo_overlay_one_fetch_per_utc_day_unless_forced(tmp_path):
    clock = FakeClock(START)
    body = body_of(doc())
    first, log1 = fetch(tmp_path, body, clock=clock)
    clock.advance(hours=1)
    second, log2 = fetch(tmp_path, body, clock=clock)
    assert first.status == "ok" and len(log1) == 1
    assert (second.status, second.code) == ("skipped", "today") and log2 == []
    third, log3 = fetch(tmp_path, body, clock=clock, force=True)
    assert third.status == "ok" and len(log3) == 1


# -- RSP: the adjusted close and its restatements (K187) ---------------------------------

RSP_KEY = "rsp"
RSP_SYMBOL = "RSP"


def rsp_doc(**kwargs):
    base = {
        "first": "2003-05",
        "last": "2026-12",
        "base_value": 60.0,
        "step": 0.5,
        "instrument_type": "ETF",
        "adj_first_ratio": 0.7,
    }
    base.update(kwargs)
    return ctxs.yahoo_doc(RSP_SYMBOL, **base)


def adj_of(document) -> list:
    return result_of(document)["indicators"]["adjclose"][0]["adjclose"]


def rsp_fetch(tmp_path: Path, document, **kwargs):
    body = body_of(document) if not isinstance(document, bytes) else document
    return fetch(tmp_path, body, key=RSP_KEY, **kwargs)


def rsp_rows(tmp_path: Path):
    return observations(tmp_path, RSP_KEY)


def test_rsp_the_generator_gives_the_owners_row_count_and_an_adjusted_series():
    document = rsp_doc()
    assert len(result_of(document)["timestamp"]) == 285  # 284 monthly bars and the live row
    assert adj_of(document)[0] == pytest.approx(closes_of(document)[0] * 0.7)
    assert adj_of(document)[-2] == closes_of(document)[-2]


def test_rsp_the_value_is_the_adjusted_close_and_the_raw_payload_keeps_both_lists(tmp_path):
    document = rsp_doc()
    body = body_of(document)
    outcome, log = rsp_fetch(tmp_path, document)
    assert outcome.status == "ok" and outcome.rows_new == 157
    assert log == ["https://query1.finance.yahoo.com/v8/finance/chart/RSP?range=max&interval=1d"]
    rows = rsp_rows(tmp_path)
    for date, value in rows:
        k = bar_index(date[:7], "2003-05")
        assert value == adj_of(document)[k]
    early = rows[0]
    k0 = bar_index(early[0][:7], "2003-05")
    assert early[1] != closes_of(document)[k0]  # not read from close
    ((raw,),) = rows_of(ctx_file(tmp_path), "SELECT body FROM ctx_raw_payload")
    assert zlib.decompress(raw) == body
    parsed = result_of(json.loads(zlib.decompress(raw)))
    assert parsed["indicators"]["quote"][0]["close"] == closes_of(document)
    assert parsed["indicators"]["adjclose"][0]["adjclose"] == adj_of(document)
    bases = {b for (b,) in rows_of(ctx_file(tmp_path), "SELECT DISTINCT basis FROM ctx_observation")}
    assert bases == {"monthly close as served by Yahoo, adjusted for dividends"}


def test_rsp_a_dividend_restatement_is_a_new_vintage_and_the_earlier_view_is_reproducible(tmp_path):
    clock = FakeClock(START)
    first = rsp_doc()
    rsp_fetch(tmp_path, first, clock=clock)
    stamp = "2026-12-12T12:00:00Z"
    clock.advance(days=30)
    second = rsp_doc(last="2027-01")
    # a dividend: every adjusted close before the latest bar is restated by 0.995
    adj = adj_of(second)
    for i in range(len(adj) - 3):
        adj[i] = adj_of(first)[i] * 0.995
    adj[-3] = adj_of(first)[-2]  # the 2026-12 bar is unchanged
    outcome, _ = rsp_fetch(tmp_path, second, clock=clock)
    # one new row per changed date: 156 restated dates (2013-12 .. 2026-11) and the new 2027-01
    assert outcome.status == "ok" and outcome.rows_new == 156 + 1
    now_view = view.read(tmp_path / "gli.db", RSP_KEY)
    old_view = view.read(tmp_path / "gli.db", RSP_KEY, as_of=stamp)
    assert now_view is not None and old_view is not None
    k = bar_index("2013-12", "2003-05")
    assert old_view.points[0].value == adj_of(first)[k]
    assert now_view.points[0].value == adj_of(first)[k] * 0.995
    assert old_view.last_period == "2026-11" and now_view.last_period == "2026-12"
    assert len(rsp_rows(tmp_path)) == 157 + 157  # the first vintage, then the restated dates and January


@pytest.mark.parametrize("factor, accepted", [(1.4, True), (2.0, False), (10.0, False), (100.0, False), (1000.0, False)])
def test_rsp_a_rescaled_adjusted_series_is_accepted_only_below_the_restatement_bound(tmp_path, factor, accepted):
    clock = FakeClock(START)
    document = rsp_doc()
    rsp_fetch(tmp_path, document, clock=clock)
    before = rows_of(ctx_file(tmp_path), "SELECT * FROM ctx_observation ORDER BY obs_id")
    clock.advance(days=1)
    outcome, _ = rsp_fetch(tmp_path, scaled(document, factor), clock=clock)
    if accepted:
        assert outcome.status == "ok" and outcome.rows_new == 157
        return
    assert (outcome.status, outcome.code) == ("failed", "plausibility")
    assert rows_of(ctx_file(tmp_path), "SELECT * FROM ctx_observation ORDER BY obs_id") == before


def test_rsp_the_ratio_rule_is_what_quarantines_a_hundredfold_rescale(tmp_path, monkeypatch):
    document = rsp_doc()
    for name, bound in (("with-bound", None), ("without-bound", 1e9)):
        folder = tmp_path / name
        folder.mkdir()
        clock = FakeClock(START)
        rsp_fetch(folder, document, clock=clock)
        clock.advance(days=1)
        with monkeypatch.context() as patch:
            if bound is not None:
                patch.setattr(yahoo_context, "RESTATE_FACTOR", bound)
            outcome, _ = rsp_fetch(folder, scaled(document, 100.0), clock=clock)
        if bound is None:
            assert (outcome.status, outcome.code) == ("failed", "plausibility")
            ((text,),) = rows_of(
                ctx_file(folder), "SELECT error_redacted FROM ctx_fetch WHERE parse_ok = 0 ORDER BY fetch_id DESC LIMIT 1"
            )
            assert "restated" in text
        else:
            assert outcome.status == "ok"  # the base unit-switch and ratio rules alone do not see it


def test_rsp_a_body_without_the_adjusted_series_is_quarantined_never_read_from_close(tmp_path):
    document = rsp_doc()
    del result_of(document)["indicators"]["adjclose"]
    body = body_of(document)
    outcome, _ = rsp_fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


def test_rsp_a_short_adjusted_series_is_quarantined(tmp_path):
    document = rsp_doc()
    adj_of(document).pop()
    body = body_of(document)
    outcome, _ = rsp_fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)


def test_rsp_an_index_labelled_body_is_quarantined_for_the_etf_series(tmp_path):
    body = body_of(rsp_doc(instrument_type="INDEX"))
    outcome, _ = rsp_fetch(tmp_path, body)
    quarantined(tmp_path, outcome, body=body)
