"""Synthetic context-series bodies and helpers (K175, K176).

Every body here is generated in memory: linear ramps shaped like ``fredgraph.csv`` with blank
holiday rows, served through ``httpx2.MockTransport``. Nothing is written under a fixture
root and no real index level appears anywhere. Helpers do not import test modules.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import sqlite3
from collections.abc import Iterable, Mapping
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx2
from svc_stores import context as make_context
from svc_support import FakeClock

from gli import cli
from gli.config import load_settings
from gli.context import ecb_context, fred_context, refresh, store
from gli.httpclient import PoliteClient
from gli.redact import canonical_url

CSV_TYPE = "text/csv; charset=utf-8"
ECB_HOST = "data-api.ecb.europa.eu"
ECB_KEY = "M.U2.EUR.DS.EI.DJES50I.HSTA"
ECB_PATH = "/service/data/FM/"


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


def _cut_before(body: bytes, cosd: str) -> bytes:
    lines = body.split(b"\n")
    day = cosd.encode("ascii")
    kept = [lines[0]] + [line for line in lines[1:] if line.split(b",", 1)[0] >= day or not line]
    return b"\n".join(kept)


def ecb_months(first: str, last: str) -> list[str]:
    """``YYYY-MM`` from ``first`` to ``last``, both included."""
    year, month = int(first[:4]), int(first[5:7])
    out = []
    while f"{year:04d}-{month:02d}" <= last:
        out.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def ecb_values(
    first: str,
    last: str,
    *,
    base_value: float,
    step: float,
    overrides: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Month to value: ``base_value + step * k`` with k counted from ``first``; ``overrides`` replace months."""
    changed = dict(overrides or {})
    return {
        month: changed.get(month, base_value + step * k) for k, month in enumerate(ecb_months(first, last))
    }


def synthetic_ecb_csv(
    first: str,
    last: str,
    *,
    base_value: float,
    step: float,
    overrides: Mapping[str, float] | None = None,
    blanks: Iterable[str] = (),
    unit: str = "POINTS",
    unit_mult: str = "0",
    bom: bool = False,
    title: str = "",
) -> bytes:
    """An ECB ``csvdata`` body for the context series: one monthly row per month, synthetic levels only."""
    empty = set(blanks)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["KEY", "FREQ", "CURRENCY", "TIME_PERIOD", "OBS_VALUE", "OBS_STATUS", "UNIT", "UNIT_MULT", "TITLE"])
    values = ecb_values(first, last, base_value=base_value, step=step, overrides=overrides)
    for month, value in values.items():
        text = "" if month in empty else repr(value)
        writer.writerow([f"FM.{ECB_KEY}", "M", "EUR", month, text, "A", unit, unit_mult, title])
    return (("\ufeff" if bom else "") + out.getvalue()).encode("utf-8")


def standard_ecb() -> bytes:
    """Synthetic body for the ECB series: 2013-12 to 2026-11, a ramp from 100.0 in steps of 0.5."""
    return synthetic_ecb_csv("2013-12", "2026-11", base_value=100.0, step=0.5)


def _cut_ecb_before(body: bytes, start: str) -> bytes:
    try:
        lines = body.decode("utf-8").split("\n")
    except UnicodeDecodeError:
        return body
    kept = [lines[0]]
    for line in lines[1:]:
        cells = next(csv.reader([line]), [])
        if len(cells) > 3 and cells[3] < start:
            continue
        kept.append(line)
    return "\n".join(kept).encode("utf-8")


def context_transport(
    bodies: Mapping[str, bytes],
    *,
    ignore_cosd: bool = False,
    status: Mapping[str, int] | None = None,
    log: list[str] | None = None,
    ecb: bytes | None = None,
    ecb_status: int | None = None,
    ignore_start: bool = False,
) -> httpx2.MockTransport:
    """Serve ``/graph/fredgraph.csv`` by the ``id`` query value; 599 for anything else.

    ``cosd`` is honoured (earlier rows dropped) unless ``ignore_cosd``. Every canonical request
    URL is appended to ``log``. ``status`` forces a status for an id. The ECB flow path is
    answered from ``ecb`` (rows before ``startPeriod`` dropped unless ``ignore_start``), with
    ``ecb_status`` forced when given, and with 599 when neither is given.
    """
    forced = dict(status or {})

    def handle(request: httpx2.Request) -> httpx2.Response:
        if log is not None:
            log.append(canonical_url(str(request.url)))
        parts = urlsplit(str(request.url))
        query = parse_qs(parts.query)
        if parts.hostname == ECB_HOST and parts.path.startswith(ECB_PATH):
            if ecb is None and ecb_status is None:
                return httpx2.Response(599, content=b"no fixture")
            if ecb_status is not None:
                return httpx2.Response(ecb_status, content=ecb if ecb is not None else b"error")
            body = ecb or b""
            start = (query.get("startPeriod") or [""])[0]
            if start and not ignore_start:
                body = _cut_ecb_before(body, start)
            return httpx2.Response(200, content=body, headers={"content-type": CSV_TYPE})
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


def combined_transport(
    inner: httpx2.MockTransport, context: httpx2.MockTransport, *, with_ecb: bool = False
) -> httpx2.MockTransport:
    """Answer a context FRED id from ``context`` and every other request from ``inner``.

    With ``with_ecb`` the ECB flow path of the context series is answered from ``context`` as well.
    """
    ids = {series.fred_id for series in fred_context.SERIES.values()}

    def handle(request: httpx2.Request) -> httpx2.Response:
        parts = urlsplit(str(request.url))
        fred_id = (parse_qs(parts.query).get("id") or [""])[0]
        if parts.path == "/graph/fredgraph.csv" and fred_id in ids:
            return context.handle_request(request)
        if with_ecb and parts.hostname == ECB_HOST and parts.path.startswith(ECB_PATH):
            return context.handle_request(request)
        return inner.handle_request(request)

    return httpx2.MockTransport(handle)


def polite_client(
    transport: httpx2.MockTransport, clock: FakeClock, hosts: frozenset[str] | None = None
) -> PoliteClient:
    """The client the runner builds, with no pause between calls (default hosts: the FRED set)."""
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
    """Synthetic bodies for both series: the S&P ten-year window and the long Nasdaq history."""
    return {
        "SP500": synthetic_fredgraph(
            "SP500", "2016-12-12", "2026-12-08", base_value=100.0, step=0.5, blanks=("2019-05-31",)
        ),
        "NASDAQCOM": synthetic_fredgraph(
            "NASDAQCOM", "1971-02-05", "2026-12-08", base_value=50.0, step=0.01, dots=("2020-02-12",)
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


def seed_context(
    db: Path,
    *,
    bodies: Mapping[str, bytes] | None = None,
    now: dt.datetime = RUN_AT,
    ecb: bytes | None = None,
) -> list:
    """Fill the context file beside the store ``db`` through ``refresh_all`` with synthetic ``bodies``.

    Writes only ``store.context_path(db)``. A series with no body answers 599 and keeps no observation
    (the ECB series has one only when ``ecb`` is given).
    """
    settings = load_settings({"GLI_CONTEXT": "1"}, db=db, methodology=Path(METHODOLOGY))
    transport = context_transport(bodies if bodies is not None else standard_bodies(), ecb=ecb)
    ctx = make_context(FakeClock(now), transport=transport)
    return refresh.refresh_all(settings, ctx, force=True)


def seed_ecb(
    db: Path, body: bytes | None = None, *, now: dt.datetime = RUN_AT, log: list[str] | None = None
):
    """Fill the ECB series of the context file beside ``db`` through ``ecb_context.refresh_series``.

    Writes only ``store.context_path(db)``; returns the ``Outcome``.
    """
    settings = load_settings({"GLI_CONTEXT": "1"}, db=db, methodology=Path(METHODOLOGY))
    clock = FakeClock(now)
    conn = store.open_writer(store.context_path(db), allow_below_floor=settings.allow_old_sqlite)
    transport = context_transport({}, ecb=body if body is not None else standard_ecb(), log=log)
    try:
        with polite_client(transport, clock, frozenset({ECB_HOST})) as client:
            return ecb_context.refresh_series(conn, client, "eurostoxx50", now=clock.now(), force=True)
    finally:
        conn.close()
