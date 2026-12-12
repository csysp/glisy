"""``gli run``: lock, fetch with failure isolation, fallbacks, due prints, exit codes (RS-2, RD-2, D-08).

One invocation is the whole job (in this phase every ``gli run`` is the boot; Phase 5's scheduler
calls :func:`run_once` too):

1. load the methodology with its hash check, take the single-run lock, open the one writer;
2. fetch every primary connector in its own error boundary. A connector whose last fetch is
   younger than ``settings.min_refetch_hours`` is skipped (``recent``) unless forced (K30, D-08);
   a connector without a key is skipped (``no key``), which is not an error. Every payload goes
   through ``ingest_payload``; every failed request is recorded as a code and a redacted URL;
3. for each catalog series whose primary connector failed or was skipped for a missing key, fetch
   the series' named fallback connectors (their ``fallback_requests``). Fallback rows carry the
   role ``fallback`` and never replace a primary value (the store refuses it);
4. write ``live_from_period`` once, so history months are never fired as live prints (T-4-50);
5. evaluate the planner against one strict snapshot (high-water mark taken after all ingestion,
   cutoff the run instant), compute and store each due print, and repeat up to four passes until a
   pass stores nothing new (a final becomes due once a preliminary is stored).

The clock, sleep and transport come only from the CLI ``Context``. The run report holds codes and
redacted URLs only: never an exception message from a connector (T-4-52).

Exit codes: 0 ok, 2 completed with connector failures, 4 another run holds the lock, 1 a fault
(or every connector failed).
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib
import sqlite3
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, Field

from gli import __version__, connectors, disclaimer, methodology_io, planner, prints, svg
from gli.cli import EXIT_BUSY, EXIT_FAULT, EXIT_OK, EXIT_PARTIAL, Context
from gli.config import ConfigError, Settings, load_settings
from gli.connectors import base
from gli.connectors.base import (
    FetchContext,
    FetchFailure,
    ParseResult,
    Payload,
    Skipped,
)
from gli.connectors.catalog import CatalogEntry, load_catalog
from gli.core import pipeline
from gli.httpclient import MAX_BYTES, PoliteClient
from gli.ingest import error_text, ingest_payload, record_failure
from gli.lock import Busy, single_run_lock
from gli.store import open_writer, reader, writer

PASSES = 4
BUSY_MESSAGE = "gli: another run holds the lock"
LIVE_FROM_KEY = "live_from_period"
SKIP_RECENT = "recent"
DETAIL_CHARS = 200

STATUS_EXIT = {"ok": EXIT_OK, "partial": EXIT_PARTIAL, "failed": EXIT_FAULT}


# ---------------------------------------------------------------------------
# the report
# ---------------------------------------------------------------------------


class ConnectorReport(BaseModel):
    name: str
    status: str  # ok, failed or skipped
    detail: str = ""
    payloads: int = 0
    rows_new: int = 0
    failure_codes: list[str] = Field(default_factory=list)


class FallbackReport(BaseModel):
    connector: str
    series: list[str]
    status: str  # ok, failed or skipped
    detail: str = ""
    payloads: int = 0
    rows_new: int = 0
    failure_codes: list[str] = Field(default_factory=list)


class DueReport(BaseModel):
    kind: str
    ref_period: str
    reason: str
    late: bool = False


class PrintStored(BaseModel):
    print_id: int
    kind: str
    ref_period: str
    degraded: bool
    reason: str = ""


class PrintRef(BaseModel):
    kind: str
    ref_period: str


class PrintFailed(BaseModel):
    kind: str
    ref_period: str
    reason: str


class RunReport(BaseModel):
    run_id: int
    status: str
    started_at: str
    finished_at: str
    connectors: list[ConnectorReport] = Field(default_factory=list)
    fallbacks_used: list[FallbackReport] = Field(default_factory=list)
    due: list[DueReport] = Field(default_factory=list)
    prints_stored: list[PrintStored] = Field(default_factory=list)
    prints_existing: list[PrintRef] = Field(default_factory=list)
    prints_failed: list[PrintFailed] = Field(default_factory=list)
    live_from_period: str | None = None
    disclaimer: str = disclaimer.STANDING_LINE


# ---------------------------------------------------------------------------
# fetching
# ---------------------------------------------------------------------------


class _Tally:
    """Counts for one connector (or one fallback group) while its results are ingested."""

    def __init__(self) -> None:
        self.payloads = 0
        self.rows_new = 0
        self.codes: list[str] = []
        self.skipped: str | None = None

    def status(self) -> str:
        if self.codes:
            return "failed"
        if self.skipped is not None and self.payloads == 0:
            return "skipped"
        return "ok"

    def detail(self) -> str:
        if self.codes:
            unique = list(dict.fromkeys(self.codes))
            return ",".join(unique)[:DETAIL_CHARS]
        if self.skipped is not None and self.payloads == 0:
            return self.skipped
        return f"{self.payloads} payloads, {self.rows_new} new rows"


class _Scoped:
    """A connector that reports only the series a fallback was asked for.

    A fallback package (the Board's H.6 or H.10 zip) holds more series than the run needs; the rest
    must not be stored from a fallback source.
    """

    def __init__(self, inner: Any, series: Sequence[str]) -> None:
        self._inner = inner
        self._series = frozenset(series)
        self.name = inner.name
        self.version = inner.version

    def parse(self, payload: Payload) -> ParseResult:
        parsed = self._inner.parse(payload)
        keep = [obs for obs in parsed.observations if obs.series_id in self._series]
        labels = {key: value for key, value in parsed.unit_labels.items() if key in self._series}
        return ParseResult(keep, labels, parsed.links)


def _fault_code(exc: BaseException) -> str:
    return f"fault:{type(exc).__name__}"


def _max_bytes(name: str) -> int:
    module = importlib.import_module(f"gli.connectors.{name}")
    return int(getattr(module, "MAX_BYTES", MAX_BYTES))


def _client(ctx: Context, settings: Settings, connector: Any, name: str) -> PoliteClient:
    return PoliteClient(
        ctx.transport,
        allowed_hosts=connector.allowed_hosts,
        pause_s=settings.pause_s,
        sleep=ctx.sleep,
        monotonic=ctx.monotonic,
        now=ctx.now,
        max_bytes=_max_bytes(name),
    )


def _parse_stamp(text: str) -> dt.datetime:
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)


def _recent(conn: sqlite3.Connection, name: str, now: dt.datetime, hours: float) -> bool:
    """True when the connector's last *successful* fetch is younger than ``hours`` (K30 caching).

    A failed or quarantined fetch does not count: it must neither hide the failure from the exit
    code nor stop the fallbacks and the next run from trying again (amends K130; the scheduler
    still waits the full interval after any fetch before it asks for a refetch)."""
    if hours <= 0:
        return False
    row = reader.last_ok_fetch(conn, name)
    if row is None:
        return False
    try:
        fetched = _parse_stamp(str(row["fetched_at"]))
    except ValueError:
        return False
    return (now - fetched) < dt.timedelta(hours=hours)


def _perform_all(client: Any, connector: Any, requests: Sequence[base.Request], now: dt.datetime) -> list[Any]:
    """Perform each request; a ``FetchFailed`` becomes a ``FetchFailure`` (code and redacted URL)."""
    out: list[Any] = []
    for request in requests:
        try:
            out.append(base.perform(client, request, connector=connector, now=now))
        except Exception as exc:
            if not base._is_fetch_failed(exc):
                raise
            out.append(FetchFailure(request.source_key, request.route, exc.code, exc.url_redacted))  # type: ignore[attr-defined]
    return out


def _ingest_results(
    conn: sqlite3.Connection,
    connector: Any,
    results: Sequence[Any],
    tally: _Tally,
    *,
    run_id: int,
    now: dt.datetime,
    catalog: dict[str, CatalogEntry],
) -> None:
    for item in results:
        if isinstance(item, Skipped):
            tally.skipped = item.reason
        elif isinstance(item, FetchFailure):
            record_failure(conn, connector.name, item, run_id=run_id, now=now, connector_version=connector.version)
            tally.codes.append(item.code)
        elif isinstance(item, Payload):
            tally.payloads += 1
            try:
                outcome = ingest_payload(conn, connector, item, run_id=run_id, now=now, catalog=catalog)
            except Exception as exc:  # noqa: BLE001 - a fault in one payload: rolled back, the others still run
                tally.codes.append(_fault_code(exc))
                continue
            tally.rows_new += outcome.rows_new
            if not outcome.parse_ok:
                tally.codes.append(outcome.error_code or "parse")


def _record_fault(
    conn: sqlite3.Connection, connector: Any, name: str, code: str, tally: _Tally, *, run_id: int, now: dt.datetime
) -> None:
    tally.codes.append(code)
    failure = FetchFailure(f"{name}:fault", "fetch", code, f"connector:{name}")
    record_failure(conn, name, failure, run_id=run_id, now=now, connector_version=connector.version)


def _fetch_primaries(
    conn: sqlite3.Connection,
    settings: Settings,
    ctx: Context,
    *,
    run_id: int,
    now: dt.datetime,
    force: bool,
    catalog: dict[str, CatalogEntry],
) -> list[ConnectorReport]:
    fetch_ctx = FetchContext(now=now, settings=settings, purpose="run")
    reports: list[ConnectorReport] = []
    for name in connectors.PRIMARY_ORDER:
        connector = connectors.load(name)
        started = base.utc_text(ctx.now())
        tally = _Tally()
        if not force and _recent(conn, name, now, settings.min_refetch_hours):
            tally.skipped = SKIP_RECENT
        else:
            try:
                with _client(ctx, settings, connector, name) as client:
                    results = list(connector.fetch(client, fetch_ctx))
            except Exception as exc:  # noqa: BLE001 - the error boundary: this connector fails, the others run
                _record_fault(conn, connector, name, _fault_code(exc), tally, run_id=run_id, now=now)
                results = []
            _ingest_results(conn, connector, results, tally, run_id=run_id, now=now, catalog=catalog)
        status, detail = tally.status(), tally.detail()
        writer.record_connector(
            conn,
            run_id=run_id,
            connector=name,
            status=status,
            detail=detail,
            started_at=started,
            finished_at=base.utc_text(ctx.now()),
        )
        reports.append(
            ConnectorReport(
                name=name,
                status=status,
                detail=detail,
                payloads=tally.payloads,
                rows_new=tally.rows_new,
                failure_codes=list(tally.codes),
            )
        )
    return reports


def _fallback_groups(
    primaries: Sequence[ConnectorReport], catalog: dict[str, CatalogEntry]
) -> dict[str, list[str]]:
    """``fallback connector -> series`` for every series whose primary failed or lacked a key."""
    needs = {
        report.name
        for report in primaries
        if report.status == "failed" or (report.status == "skipped" and report.detail == "no key")
    }
    groups: dict[str, list[str]] = {}
    for series_id, entry in sorted(catalog.items()):
        if entry.primary not in needs:
            continue
        for name in entry.fallbacks:
            groups.setdefault(name, []).append(series_id)
    return {name: groups[name] for name in connectors.KNOWN if name in groups}


def _fetch_fallbacks(
    conn: sqlite3.Connection,
    settings: Settings,
    ctx: Context,
    primaries: Sequence[ConnectorReport],
    *,
    run_id: int,
    now: dt.datetime,
    catalog: dict[str, CatalogEntry],
) -> list[FallbackReport]:
    fetch_ctx = FetchContext(now=now, settings=settings, purpose="run")
    reports: list[FallbackReport] = []
    for name, series in _fallback_groups(primaries, catalog).items():
        connector = connectors.load(name)
        tally = _Tally()
        try:
            with _client(ctx, settings, connector, name) as client:
                if name == "fred":
                    from gli.connectors import fred

                    results = list(fred.fetch_fallback(client, fetch_ctx, series))
                else:
                    results = _perform_all(client, connector, connector.fallback_requests(fetch_ctx, series), now)
        except Exception as exc:  # noqa: BLE001 - the error boundary of one fallback connector
            _record_fault(conn, connector, name, _fault_code(exc), tally, run_id=run_id, now=now)
            results = []
        _ingest_results(conn, _Scoped(connector, series), results, tally, run_id=run_id, now=now, catalog=catalog)
        reports.append(
            FallbackReport(
                connector=name,
                series=list(series),
                status=tally.status(),
                detail=tally.detail(),
                payloads=tally.payloads,
                rows_new=tally.rows_new,
                failure_codes=list(tally.codes),
            )
        )
    return reports


# ---------------------------------------------------------------------------
# the planner passes
# ---------------------------------------------------------------------------


def _write_live_from(conn: sqlite3.Connection, now: dt.datetime) -> str:
    """The ``live_from_period`` marker, written once (an existing marker is never changed)."""
    existing = reader.get_meta(conn, LIVE_FROM_KEY)
    if existing is not None:
        return existing
    row = conn.execute("SELECT MAX(ref_period) FROM print WHERE origin = 'backfill'").fetchone()
    last_backfilled = None if row is None else row[0]
    value = planner.initial_live_from(now, last_backfilled)
    writer.set_meta_once(conn, LIVE_FROM_KEY, value, now=base.utc_text(now))
    return reader.get_meta(conn, LIVE_FROM_KEY) or value


def _planner_state(conn: sqlite3.Connection, live_from: str) -> planner.PlannerState:
    stored: set[tuple[str, str]] = set()
    weeks: set[tuple[int, int]] = set()
    for row in conn.execute("SELECT kind, ref_period, asof_date FROM print WHERE origin = 'live'"):
        stored.add((row[0], row[1]))
        if row[0] == "nowcast":
            iso = dt.date.fromisoformat(row[2]).isocalendar()
            weeks.add((iso.year, iso.week))
    return planner.PlannerState(live_from, frozenset(stored), frozenset(weeks))


def _compute_due(
    conn: sqlite3.Connection,
    params: dict,
    sha256: str,
    *,
    run_id: int,
    now: dt.datetime,
    live_from: str,
) -> tuple[list[DueReport], list[PrintStored], list[PrintRef], list[PrintFailed]]:
    """Up to ``PASSES`` planner passes over one strict snapshot; returns what was due and what happened."""
    cutoff = base.utc_text(now)
    asof = planner.asof_date(now).isoformat()
    hwm = reader.max_obs_id(conn)
    frame = reader.snapshot(conn, hwm=hwm, policy="strict", asof_date=asof, cutoff=cutoff)
    index = pipeline._completeness_index(frame, params)
    known: dict[str, bool] = {}

    def is_complete(month: str) -> bool:
        if month not in known:
            known[month] = bool(pipeline.is_complete(frame, params, month, index=index))
        return known[month]

    due_report: list[DueReport] = []
    stored: list[PrintStored] = []
    existing: list[PrintRef] = []
    failed: list[PrintFailed] = []
    attempted: set[tuple[str, str]] = set()
    for _ in range(PASSES):
        items = [
            item
            for item in planner.due(now, _planner_state(conn, live_from), is_complete)
            if (item.kind, item.ref_period) not in attempted
        ]
        if not items:
            break
        stored_this_pass = 0
        for item in items:
            attempted.add((item.kind, item.ref_period))
            due_report.append(DueReport(kind=item.kind, ref_period=item.ref_period, reason=item.reason, late=item.late))
            spec = prints.SnapshotSpec(hwm, "strict", item.asof_date, cutoff)
            try:
                result = prints.compute(conn, params, sha256, kind=item.kind, ref_period=item.ref_period, spec=spec)
            except ValueError as exc:  # not computable at this snapshot: reported, never invented
                failed.append(PrintFailed(kind=item.kind, ref_period=item.ref_period, reason=error_text(exc)))
                continue
            extra: dict[str, Any] = {"planner_reason": item.reason}
            if item.late:
                extra["late"] = True
            if svg.wants_chart(item.kind, "live"):  # a live preliminary or final carries its chart (RA-3, K155)
                extra["chart_svg"] = svg.chart_for_new_print(
                    conn,
                    kind=item.kind,
                    ref_period=item.ref_period,
                    origin="live",
                    revision=0,
                    score=result.score,
                    edges=params["bands"]["edges"],
                    names=params["bands"]["names"],
                    standing_line=disclaimer.STANDING_LINE,
                )
                extra["chart_svg_sha256"] = svg.chart_digest(extra["chart_svg"])
            print_id = prints.store(
                conn,
                result,
                origin="live",
                vintage_basis=disclaimer.vintage_basis_text("strict"),
                revision=0,
                run_id=run_id,
                code_version=__version__,
                now=now,
                extra=extra,
            )
            if print_id is None:
                existing.append(PrintRef(kind=item.kind, ref_period=item.ref_period))
                continue
            stored_this_pass += 1
            stored.append(
                PrintStored(
                    print_id=print_id,
                    kind=item.kind,
                    ref_period=item.ref_period,
                    degraded=result.degraded,
                    reason=item.reason,
                )
            )
        if stored_this_pass == 0:
            break
    return due_report, stored, existing, failed


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


def _run_status(connector_reports: Sequence[ConnectorReport]) -> str:
    attempted = [report for report in connector_reports if report.status != "skipped"]
    failed = [report for report in attempted if report.status == "failed"]
    if not failed:
        return "ok"
    return "failed" if len(failed) == len(attempted) else "partial"


def _refresh_context(settings: Settings, ctx: Context, *, force: bool) -> None:
    """Fetch the chart page's context series; never raises and never touches the run (K176).

    A recorded failure (an HTTP error, a quarantined payload) is a row in the context store and
    writes nothing here. An unexpected fault writes one line naming the exception type only.
    """
    try:
        from gli.context import refresh

        refresh.refresh_all(settings, ctx, force=force)
    except Exception as exc:
        with contextlib.suppress(Exception):
            ctx.stderr.write(f"gli: context fetch failed ({type(exc).__name__})\n")


def run_once(settings: Settings, *, ctx: Context, force: bool = False, fetch: bool = True) -> RunReport:
    """One whole ``gli run``. Raises ``gli.lock.Busy`` when another run holds the lock."""
    params, sha256, body = methodology_io.load_methodology(settings.methodology_path)
    catalog = load_catalog()
    now = ctx.now()
    started_text = base.utc_text(now)
    with single_run_lock(settings.db_path):
        conn = open_writer(settings.db_path, allow_below_floor=settings.allow_old_sqlite)
        try:
            writer.store_methodology(
                conn, version=str(params["meta"]["version"]), sha256=sha256, body=body, now=started_text
            )
            run_id = writer.begin_run(conn, trigger="run", now=started_text, code_version=__version__)
            try:
                primaries: list[ConnectorReport] = []
                fallbacks: list[FallbackReport] = []
                if fetch:
                    primaries = _fetch_primaries(
                        conn, settings, ctx, run_id=run_id, now=now, force=force, catalog=catalog
                    )
                    fallbacks = _fetch_fallbacks(
                        conn, settings, ctx, primaries, run_id=run_id, now=now, catalog=catalog
                    )
                live_from = _write_live_from(conn, now)
                due_report, stored, existing, failed = _compute_due(
                    conn, params, sha256, run_id=run_id, now=now, live_from=live_from
                )
                status = _run_status(primaries)
                report = RunReport(
                    run_id=run_id,
                    status=status,
                    started_at=started_text,
                    finished_at=base.utc_text(ctx.now()),
                    connectors=primaries,
                    fallbacks_used=fallbacks,
                    due=due_report,
                    prints_stored=stored,
                    prints_existing=existing,
                    prints_failed=failed,
                    live_from_period=live_from,
                )
                writer.finish_run(
                    conn, run_id, status=status, report_json=report.model_dump_json(), now=report.finished_at
                )
            except Exception:
                with contextlib.suppress(Exception):  # the original fault is the one to report
                    writer.finish_run(conn, run_id, status="failed", report_json=None, now=base.utc_text(ctx.now()))
                raise
        finally:
            conn.close()
        # The report is final and the main connection is closed; the context fetch (default off)
        # runs last, inside the lock, and can change nothing the run reports or stores (K176).
        if fetch and settings.context_enabled:
            _refresh_context(settings, ctx, force=force)
        return report


# ---------------------------------------------------------------------------
# the verb
# ---------------------------------------------------------------------------


def run_arguments(parser) -> None:
    parser.add_argument("--force", action="store_true", help="fetch every source even inside the refetch interval")
    parser.add_argument("--no-fetch", action="store_true", help="do not fetch; only compute the prints that are due")


def _text(report: RunReport) -> str:
    lines = [f"gli run {report.run_id}: {report.status}"]
    for item in report.connectors:
        lines.append(f"  {item.name}: {item.status} ({item.detail})")
    for fallback in report.fallbacks_used:
        lines.append(
            f"  fallback {fallback.connector} for {','.join(fallback.series)}: {fallback.status} ({fallback.detail})"
        )
    for stored in report.prints_stored:
        flag = " degraded" if stored.degraded else ""
        lines.append(f"  stored {stored.kind} {stored.ref_period}{flag}")
    for existing in report.prints_existing:
        lines.append(f"  existing {existing.kind} {existing.ref_period}")
    for failed in report.prints_failed:
        lines.append(f"  not computed {failed.kind} {failed.ref_period}: {failed.reason}")
    lines.append(f"live from {report.live_from_period}")
    lines.append(report.disclaimer)
    return "\n".join(lines) + "\n"


def run_main(args, ctx: Context) -> int:
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return EXIT_FAULT
    # Imported here: gli.webhook imports RunReport from this module.
    from gli import webhook

    try:
        report = run_once(settings, ctx=ctx, force=args.force, fetch=not args.no_fetch)
    except Busy:
        ctx.stderr.write(BUSY_MESSAGE + "\n")  # another run holds the lock: nothing to report
        return EXIT_BUSY
    except Exception as exc:
        webhook.notify_run_fault(type(exc).__name__, settings, ctx)  # the type name only (D-04); cli.main prints it
        raise
    webhook.notify_after_run(report, settings, ctx)  # best effort: never changes the exit code (D-03)
    if args.json:
        ctx.stdout.write(report.model_dump_json(indent=2) + "\n")
    else:
        ctx.stdout.write(_text(report))
    return STATUS_EXIT[report.status]
