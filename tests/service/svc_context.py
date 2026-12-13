"""Synthetic context-series bodies and helpers (K175, K176).

Every body here is generated in memory: linear ramps shaped like ``fredgraph.csv`` with blank
holiday rows, served through ``httpx2.MockTransport``. Nothing is written under a fixture
root and no real index level appears anywhere. Helpers do not import test modules.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
import zoneinfo
from collections.abc import Iterable, Mapping
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import httpx2
from svc_stores import context as make_context
from svc_support import FakeClock

from gli import cli
from gli.config import load_settings
from gli.context import fred_context, refresh
from gli.httpclient import PoliteClient
from gli.redact import canonical_url

CSV_TYPE = "text/csv; charset=utf-8"
JSON_TYPE = "application/json;charset=utf-8"
YAHOO_HOST = "query1.finance.yahoo.com"
YAHOO_PATH = "/v8/finance/chart/"
# a literal list, independent of the registries under test
ALL_KEYS = ["sp500", "nasdaqcom", "nasdaqus500ew", "sp500ew", "rsp"]
NEW_YORK = zoneinfo.ZoneInfo("America/New_York")


def _day(value: str | dt.date) -> dt.date:
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(value)


def synthetic_rows(
    first: str | dt.date,
    last: str | dt.date,
    *,
    base_value: float,
    step: float,
    blanks: Iterable[str] = (),
    dots: Iterable[str] = (),
    overrides: Mapping[str, float] | None = None,
) -> list[tuple[str, float | None]]:
    """``(date, value)`` per weekday; ``None`` for a blank or dot day.

    The value of the k-th weekday row (blank rows included) is ``base_value + step * k``.
    """
    blank_days, dot_days = set(blanks), set(dots)
    changed = dict(overrides or {})
    rows: list[tuple[str, float | None]] = []
    day, end, k = _day(first), _day(last), 0
    while day <= end:
        if day.weekday() < 5:
            text = day.isoformat()
            value: float | None = changed.get(text, base_value + step * k)
            if text in blank_days or text in dot_days:
                value = None
            rows.append((text, value))
            k += 1
        day += dt.timedelta(days=1)
    return rows


def render(fred_id: str, rows: Iterable[tuple[str, float | None]], *, dots: Iterable[str] = ()) -> bytes:
    dot_days = set(dots)
    lines = [f"observation_date,{fred_id}"]
    for date, value in rows:
        if value is not None:
            lines.append(f"{date},{value!r}")
        else:
            lines.append(f"{date},{'.' if date in dot_days else ''}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def synthetic_fredgraph(
    fred_id: str,
    first: str | dt.date,
    last: str | dt.date,
    *,
    base_value: float,
    step: float,
    blanks: Iterable[str] = (),
    dots: Iterable[str] = (),
    overrides: Mapping[str, float] | None = None,
) -> bytes:
    """A ``fredgraph.csv`` body: header, then one row per weekday (see ``synthetic_rows``)."""
    dots = tuple(dots)
    rows = synthetic_rows(
        first, last, base_value=base_value, step=step, blanks=blanks, dots=dots, overrides=overrides
    )
    return render(fred_id, rows, dots=dots)


def month_ends(rows: Iterable[tuple[str, float | None]]) -> dict[str, tuple[str, float]]:
    """Expected ``{YYYY-MM: (date, value)}``: the last non-blank row of each month in ``rows``."""
    out: dict[str, tuple[str, float]] = {}
    for date, value in rows:
        if value is not None:
            out[date[:7]] = (date, value)
    return out


def ny_epoch(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> int:
    """The epoch second of a New York wall-clock time."""
    return int(dt.datetime(year, month, day, hour, minute, tzinfo=NEW_YORK).timestamp())


def _months(first: str, last: str) -> list[tuple[int, int]]:
    year, month = (int(part) for part in first.split("-"))
    end_year, end_month = (int(part) for part in last.split("-"))
    out: list[tuple[int, int]] = []
    while (year, month) <= (end_year, end_month):
        out.append((year, month))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def yahoo_doc(
    symbol: str,
    *,
    first: str,
    last: str,
    base_value: float,
    step: float,
    instrument_type: str,
    adj_first_ratio: float = 1.0,
) -> dict:
    """A synthetic Yahoo chart document: one bar per month at New York midnight on the first, then a live row.

    The close of bar ``i`` is ``base_value + step * i``; the live row (day 8 of the last month, 21:40 UTC)
    carries the last close plus 7.0 so a test can tell it from the bar. ``adjclose`` equals ``close`` when
    ``adj_first_ratio`` is 1.0, else it is the close times a ratio that rises linearly from
    ``adj_first_ratio`` at the first bar to 1.0 at the last. Every number is a synthetic ramp.
    """
    months = _months(first, last)
    stamps = [ny_epoch(year, month, 1) for year, month in months]
    closes = [base_value + step * i for i in range(len(months))]
    n = len(months)
    ratios = [adj_first_ratio + (1.0 - adj_first_ratio) * (i / (n - 1) if n > 1 else 1.0) for i in range(n)]
    adjusted = [c * r for c, r in zip(closes, ratios, strict=True)]
    last_year, last_month = months[-1]
    live_stamp = int(dt.datetime(last_year, last_month, 8, 21, 40, tzinfo=dt.UTC).timestamp())
    stamps.append(live_stamp)
    live_close = closes[-1] + 7.0
    closes.append(live_close)
    adjusted.append(live_close)
    return {
        "chart": {
            "result": [
                {
                    "meta": {
                        "currency": "USD",
                        "symbol": symbol,
                        "instrumentType": instrument_type,
                        "exchangeName": "SYN",
                        "longName": f"Synthetic {symbol}",
                        "shortName": f"Synth {symbol}",
                        "timezone": "EST",
                        "gmtoffset": -18000,
                        "regularMarketPrice": live_close,
                    },
                    "timestamp": stamps,
                    "indicators": {
                        "quote": [
                            {
                                "open": [c - 1.0 for c in closes],
                                "high": [c + 1.0 for c in closes],
                                "low": [c - 2.0 for c in closes],
                                "close": closes,
                                "volume": [1000 + i for i in range(len(closes))],
                            }
                        ],
                        "adjclose": [{"adjclose": adjusted}],
                    },
                }
            ],
            "error": None,
        }
    }


def yahoo_body(doc: object) -> bytes:
    return json.dumps(doc).encode("utf-8")


def _cut_before(body: bytes, cosd: str) -> bytes:
    lines = body.split(b"\n")
    day = cosd.encode("ascii")
    kept = [lines[0]] + [line for line in lines[1:] if line.split(b",", 1)[0] >= day or not line]
    return b"\n".join(kept)


def context_transport(
    bodies: Mapping[str, bytes],
    *,
    ignore_cosd: bool = False,
    status: Mapping[str, int] | None = None,
    log: list[str] | None = None,
    agents: list[str] | None = None,
) -> httpx2.MockTransport:
    """Serve ``/graph/fredgraph.csv`` by the ``id`` query value and ``/v8/finance/chart/<symbol>`` by the
    percent-decoded symbol, both from ``bodies``; 599 for anything else.

    ``cosd`` is honoured (earlier rows dropped) unless ``ignore_cosd``. Every canonical request
    URL is appended to ``log`` and every user-agent header to ``agents``. ``status`` forces a status
    for an id or a symbol.
    """
    forced = dict(status or {})

    def handle(request: httpx2.Request) -> httpx2.Response:
        if log is not None:
            log.append(canonical_url(str(request.url)))
        if agents is not None:
            agents.append(request.headers.get("user-agent", ""))
        parts = urlsplit(str(request.url))
        if parts.path.startswith(YAHOO_PATH):
            symbol = unquote(parts.path[len(YAHOO_PATH) :])
            if symbol not in bodies and symbol not in forced:
                return httpx2.Response(599, content=b"no fixture")
            if symbol in forced:
                return httpx2.Response(forced[symbol], content=bodies.get(symbol, b"error"))
            return httpx2.Response(200, content=bodies[symbol], headers={"content-type": JSON_TYPE})
        query = parse_qs(parts.query)
        fred_id = (query.get("id") or [""])[0]
        if parts.path != "/graph/fredgraph.csv" or fred_id not in bodies and fred_id not in forced:
            return httpx2.Response(599, content=b"no fixture")
        if fred_id in forced:
            return httpx2.Response(forced[fred_id], content=bodies.get(fred_id, b"error"))
        body = bodies[fred_id]
        cosd = (query.get("cosd") or [""])[0]
        if cosd and not ignore_cosd:
            body = _cut_before(body, cosd)
        return httpx2.Response(200, content=body, headers={"content-type": CSV_TYPE})

    return httpx2.MockTransport(handle)


def combined_transport(inner: httpx2.MockTransport, context: httpx2.MockTransport) -> httpx2.MockTransport:
    """Answer a context FRED id and every request to the Yahoo host from ``context``, the rest from ``inner``."""
    ids = {series.fred_id for series in fred_context.SERIES.values()}

    def handle(request: httpx2.Request) -> httpx2.Response:
        parts = urlsplit(str(request.url))
        fred_id = (parse_qs(parts.query).get("id") or [""])[0]
        if (parts.path == "/graph/fredgraph.csv" and fred_id in ids) or parts.hostname == YAHOO_HOST:
            return context.handle_request(request)
        return inner.handle_request(request)

    return httpx2.MockTransport(handle)


def request_target(url: str) -> str:
    """The FRED id or the percent-decoded Yahoo symbol of a logged request URL."""
    parts = urlsplit(url)
    if parts.path.startswith(YAHOO_PATH):
        return unquote(parts.path[len(YAHOO_PATH) :])
    return (parse_qs(parts.query).get("id") or [""])[0]


def polite_client(
    transport: httpx2.MockTransport, clock: FakeClock, hosts: Iterable[str] | None = None
) -> PoliteClient:
    """The client the runner builds, with no pause between calls (default hosts: the FRED host)."""
    return PoliteClient(
        transport,
        allowed_hosts=fred_context.ALLOWED_HOSTS if hosts is None else hosts,
        pause_s=0.0,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        now=clock.now,
    )


def dump_tables(db_path: str | Path) -> dict[str, list[tuple]]:
    """Every row of every table of a sqlite file, ordered by rowid, keyed by table name."""
    conn = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    try:
        names = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\' "
                "ORDER BY name"
            )
        ]
        return {name: [tuple(r) for r in conn.execute(f'SELECT * FROM "{name}" ORDER BY rowid')] for name in names}
    finally:
        conn.close()


# -- the run hook -----------------------------------------------------------

RUN_AT = dt.datetime(2026, 12, 9, 15, 0, 0, tzinfo=dt.UTC)
METHODOLOGY = "methodology/gli-v1.0.toml"


def failing_transport(factory) -> httpx2.MockTransport:
    """A transport whose every request raises ``factory(request)`` (a transport failure)."""

    def handle(request: httpx2.Request) -> httpx2.Response:
        raise factory(request)

    return httpx2.MockTransport(handle)


def standard_bodies() -> dict[str, bytes]:
    """A synthetic body for every registered series: the S&P ten-year window, the long Nasdaq history
    and the Yahoo documents (keyed by symbol)."""
    return {
        "SP500": synthetic_fredgraph(
            "SP500", "2016-12-12", "2026-12-08", base_value=100.0, step=0.5, blanks=("2019-05-31",)
        ),
        "NASDAQCOM": synthetic_fredgraph(
            "NASDAQCOM", "1971-02-05", "2026-12-08", base_value=50.0, step=0.01, dots=("2020-02-12",)
        ),
        "NASDAQNQUS500LCE": synthetic_fredgraph(
            "NASDAQNQUS500LCE", "2017-06-22", "2026-12-08", base_value=70.0, step=0.01
        ),
        "^SP500EW": yahoo_body(
            yahoo_doc(
                "^SP500EW", first="2007-01", last="2026-12", base_value=100.0, step=0.8, instrument_type="INDEX"
            )
        ),
        "RSP": yahoo_body(
            yahoo_doc(
                "RSP",
                first="2003-05",
                last="2026-12",
                base_value=60.0,
                step=0.5,
                instrument_type="ETF",
                adj_first_ratio=0.7,
            )
        ),
    }


def run_gli(
    db: Path,
    repo_root: Path,
    *,
    env: Mapping[str, str],
    transport: httpx2.MockTransport,
    clock: FakeClock | None = None,
    flags: Iterable[str] = ("--force",),
) -> tuple[int, str, str]:
    """``gli run --json <flags>`` over ``db`` (a copy of a world store); returns code, stdout, stderr."""
    clock = clock or FakeClock(RUN_AT)
    ctx = make_context(clock, env=dict(env), transport=transport)
    args = ["run", "--json", *flags, "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()  # type: ignore[attr-defined]


def seed_context(db: Path, *, bodies: Mapping[str, bytes] | None = None, now: dt.datetime = RUN_AT) -> list:
    """Fill the context file beside the store ``db`` through ``refresh_all`` with synthetic ``bodies``.

    Writes only ``store.context_path(db)``. A series with no body answers 599 and keeps no observation.
    """
    settings = load_settings({"GLI_CONTEXT": "1"}, db=db, methodology=Path(METHODOLOGY))
    ctx = make_context(FakeClock(now), transport=context_transport(bodies if bodies is not None else standard_bodies()))
    return refresh.refresh_all(settings, ctx, force=True)


def seed_yahoo(
    db: Path,
    *,
    bodies: Mapping[str, bytes] | None = None,
    now: dt.datetime = RUN_AT,
    status: Mapping[str, int] | None = None,
) -> list:
    """Fill the context file beside ``db`` with the Yahoo series only (forced, one client over the Yahoo host).

    Writes only ``store.context_path(db)``; ``bodies`` default to ``standard_bodies()``.
    """
    from gli.context import store, yahoo_context

    clock = FakeClock(now)
    transport = context_transport(bodies if bodies is not None else standard_bodies(), status=status)
    conn = store.open_writer(store.context_path(db))
    try:
        with polite_client(transport, clock, hosts=yahoo_context.ALLOWED_HOSTS) as client:
            return [
                yahoo_context.refresh_series(conn, client, key, now=clock.now(), force=True)
                for key in yahoo_context.SERIES
            ]
    finally:
        conn.close()
