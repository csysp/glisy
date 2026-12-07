"""``gli backfill``: the history of official prints, stored as back-test values (D-01, D-07, RD-4, RS-1).

A backfill computes the official print of every month from the first print (``calendar.first_print``,
2014-01) up to the last month whose rule Final date has passed, from the observations already in
the store, and stores each as kind ``final``, origin ``backfill``. Two vintage policies:

``latest``  every series at its current stored vintage. The golden files reproduce under this reading.
``us_pit``  the nine FRED-sourced US series (``prints.PIT_SERIES``) only from ALFRED point-in-time rows
            known by the month's as-of date; every other source at its current stored vintage, whose
            vintages begin at the service's first fetch (no source but ALFRED keeps an archive).

Every print and every report states origin ``backfill``, its vintage basis and the back-test note, so
a back-test value is never read as a live official print (T-4-47). The back-test as-of date of a month
is its rule Final date, the 27th of month M+2 (D-01). A re-backfill that sees different inputs stores
revision max + 1; a month with the same inputs is left alone, so a rerun stores nothing. The
``live_from_period`` marker is written once, when a run reaches the last month that can be backfilled
today, and tells later live runs that history months are not theirs to print.

The FRED key (``us_pit`` only) comes from the settings (environment or file) as a ``Secret`` and is
revealed only inside ``base.perform``; it never reaches the store, a log or the output (T-4-46).
One v1 real-time-range request per series per page, never a loop over vintages (T-4-48).
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict

from gli import __version__, disclaimer, history, ingest, methodology_io, prints
from gli.config import ConfigError, Settings, load_settings
from gli.connectors import fred
from gli.connectors.base import FetchContext, FetchFailure, Payload, Skipped, utc_text
from gli.connectors.catalog import load_catalog
from gli.httpclient import PoliteClient
from gli.lock import Busy, single_run_lock
from gli.redact import redact_text
from gli.store import open_writer, reader, writer

POLICIES = ("latest", "us_pit")
ORIGIN = "backfill"
KIND = "final"
LIVE_FROM_KEY = "live_from_period"
BACKFILL_NOTE = disclaimer.BACKFILL_NOTE
NEW_YORK = ZoneInfo("America/New_York")
FINAL_DAY = 27
REASON_CHARS = 200
NEEDS_KEY_TEXT = "backfill --policy us_pit needs a FRED key in GLI_FRED_API_KEY or GLI_FRED_API_KEY_FILE"
PIT_ORDER_TEXT = (
    "us_pit needs the ALFRED vintages stored before any current-vintage row of the same series; "
    "this store already holds current rows without vintages for: "
)

_EXIT_OK, _EXIT_FAULT, _EXIT_PARTIAL, _EXIT_BUSY, _EXIT_USAGE = 0, 1, 2, 4, 64


class BackfillNeedsKey(Exception):
    """The ``us_pit`` policy was asked for without a FRED key. The text names the variables only."""


class BackfillStoreOrder(Exception):
    """The store holds current rows for a point-in-time series that has no ALFRED rows yet."""


class BackfillReport(BaseModel):
    """What a backfill run did, with the labels that make it a back-test (never a live print)."""

    model_config = ConfigDict(frozen=True)

    policy: str
    origin: str = ORIGIN
    vintage_basis: str
    note: str = BACKFILL_NOTE
    disclaimer: str = disclaimer.STANDING_LINE
    first_period: str | None
    last_period: str | None
    months_requested: int
    prints_stored: int
    prints_existing: int
    not_computable: list[dict[str, str]]
    recorded_payloads: int = 0
    source_problems: list[str] = []
    live_from_period: str | None
    run_id: int | None


# ---------------------------------------------------------------------------
# months and dates
# ---------------------------------------------------------------------------


def _month_parts(month: str) -> tuple[int, int]:
    try:
        year_text, month_text = month.split("-")
        year, number = int(year_text), int(month_text)
    except ValueError:
        raise ValueError(f"not a YYYY-MM month: {month!r}") from None
    if len(year_text) != 4 or len(month_text) != 2 or not 1 <= number <= 12:
        raise ValueError(f"not a YYYY-MM month: {month!r}")
    return year, number


def add_months(month: str, count: int) -> str:
    """``month`` shifted by ``count`` calendar months."""
    year, number = _month_parts(month)
    index = year * 12 + (number - 1) + count
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def month_range(start: str, end: str) -> list[str]:
    """Every month from ``start`` to ``end`` inclusive (empty when ``end`` is before ``start``)."""
    _month_parts(start), _month_parts(end)
    out, month = [], start
    while month <= end:
        out.append(month)
        month = add_months(month, 1)
    return out


def rule_final_date(month: str) -> dt.date:
    """The rule Final date of ``month``: the 27th of the month two months later (D-01)."""
    return dt.date.fromisoformat(f"{add_months(month, 2)}-{FINAL_DAY:02d}")


def eligible_end(now: dt.datetime) -> str:
    """The last month whose rule Final date is on or before today's date in New York."""
    today = now.astimezone(NEW_YORK).date()
    month = f"{today.year:04d}-{today.month:02d}"
    return add_months(month, -2 if today.day >= FINAL_DAY else -3)


def default_end(now: dt.datetime, live_from: str | None) -> str:
    """``eligible_end`` and, once ``live_from_period`` is set, never at or after it."""
    end = eligible_end(now)
    if live_from is not None:
        end = min(end, add_months(live_from, -1))
    return end


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


def _first_fetch_date(conn) -> str | None:
    """Date of the earliest successful fetch of a source that has no point-in-time archive."""
    row = conn.execute(
        "SELECT MIN(substr(fetched_at, 1, 10)) FROM source_fetch WHERE parse_ok = 1 AND connector <> 'fred'"
    ).fetchone()
    return None if row is None else row[0]


def _check_pit_order(conn) -> None:
    """Refuse ``us_pit`` on a store with current rows for a PIT series but no ALFRED rows for it.

    The store keeps a row only when its value differs from the latest visible one (RS-1), and a
    current row is newer than any vintage; point-in-time rows added afterwards with equal values
    would be dropped as duplicates and the policy would read nothing.
    """
    marks = ", ".join("?" for _ in prints.PIT_SERIES)
    rows = conn.execute(
        f"SELECT series_id FROM observation WHERE series_id IN ({marks}) "
        "GROUP BY series_id HAVING SUM(vintage_kind = 'pit') = 0",
        prints.PIT_SERIES,
    ).fetchall()
    if rows:
        raise BackfillStoreOrder(PIT_ORDER_TEXT + ", ".join(sorted(r[0] for r in rows)))


def _ingest_alfred(conn, settings: Settings, client: Any, *, run_id: int, now: dt.datetime, catalog) -> tuple[int, list[str]]:
    """Fetch the nine v1 real-time series and ingest each page; returns (payloads, problems)."""
    ctx = FetchContext(now=now, settings=settings, purpose="backfill")
    payloads, problems = 0, []
    for item in fred.fetch(client, ctx):
        if isinstance(item, Skipped):
            raise BackfillNeedsKey(NEEDS_KEY_TEXT)
        if isinstance(item, FetchFailure):
            ingest.record_failure(
                conn, fred.NAME, item, run_id=run_id, now=now, connector_version=fred.VERSION
            )
            problems.append(redact_text(f"{item.source_key}: {item.code}"))
            continue
        assert isinstance(item, Payload)
        outcome = ingest.ingest_payload(conn, fred.CONNECTOR, item, run_id=run_id, now=now, catalog=catalog)
        payloads += 1
        if not outcome.parse_ok:
            problems.append(redact_text(f"{item.source_key}: {outcome.error_code}"))
    return payloads, problems


def _store_month(conn, result: prints.PrintResult, *, basis: str, run_id: int, now: dt.datetime) -> bool:
    """Store one backfill print; False when the same inputs are already stored for the month."""
    rows = conn.execute(
        "SELECT revision, methodology_hash, inputs_hash FROM print WHERE kind = ? AND ref_period = ? AND origin = ?",
        (KIND, result.ref_period, ORIGIN),
    ).fetchall()
    if any(r[1] == result.methodology_sha256 and r[2] == result.inputs_hash for r in rows):
        return False
    revision = 0 if not rows else max(int(r[0]) for r in rows) + 1
    print_id = prints.store(
        conn,
        result,
        kind=KIND,
        origin=ORIGIN,
        vintage_basis=basis,
        revision=revision,
        run_id=run_id,
        code_version=f"gli {__version__}",
        now=now,
    )
    return print_id is not None


def backfill(
    conn,
    params: dict,
    methodology_sha256: str,
    methodology_body: bytes,
    *,
    policy: str,
    now: dt.datetime,
    catalog,
    start: str | None = None,
    end: str | None = None,
    months: Sequence[str] | None = None,
    recorded_root: Path | str | None = None,
    client: Any = None,
    settings: Settings | None = None,
) -> BackfillReport:
    """Compute and store the backfill prints of ``policy``; returns the labelled report.

    ``months`` (a list of ``YYYY-MM``) replaces the ``start``..``end`` range. ``recorded_root`` seeds
    the store from the recorded history first (see :mod:`gli.history`). ``us_pit`` needs ``settings``
    with a FRED key and an HTTP ``client``; without the key nothing is requested or written.
    """
    if policy not in POLICIES:
        raise ValueError(f"unknown backfill policy {policy!r}")
    if now.tzinfo is None:
        raise ValueError("backfill time must be timezone aware")
    if policy == "us_pit":
        if settings is None or getattr(settings, "fred_key", None) is None:
            raise BackfillNeedsKey(NEEDS_KEY_TEXT)
        if client is None:
            raise ValueError("the us_pit policy needs an HTTP client")
        _check_pit_order(conn)

    stamp = utc_text(now)
    live_from = reader.get_meta(conn, LIVE_FROM_KEY)
    top = eligible_end(now)
    if months is not None:
        wanted = list(months)
        for month in wanted:
            _month_parts(month)
    else:
        first = start if start is not None else params["calendar"]["first_print"]
        last = end if end is not None else default_end(now, live_from)
        wanted = month_range(first, last)

    run_id = writer.begin_run(conn, trigger="backfill", now=stamp, code_version=f"gli {__version__}")
    try:
        writer.store_methodology(
            conn,
            version=params["meta"]["version"],
            sha256=methodology_sha256,
            body=methodology_body,
            now=stamp,
        )
        problems: list[str] = []
        if policy == "us_pit":
            # settings is not None here: the us_pit check above already raised BackfillNeedsKey (type narrowing only)
            _count, alfred = _ingest_alfred(conn, cast(Settings, settings), client, run_id=run_id, now=now, catalog=catalog)
            problems.extend(alfred)
        recorded = 0
        if recorded_root is not None:
            seeded = history.ingest_recorded(conn, recorded_root, run_id=run_id, now=now, catalog=catalog)
            recorded = seeded.payloads
            problems.extend(seeded.problems)

        hwm = reader.max_obs_id(conn)
        basis = disclaimer.vintage_basis_text(policy, first_fetch=_first_fetch_date(conn))
        stored = existing = 0
        not_computable: list[dict[str, str]] = []
        for month in wanted:
            asof = rule_final_date(month).isoformat()
            spec = prints.SnapshotSpec(
                hwm=hwm,
                policy=policy,
                asof_date=asof,
                cutoff=f"{asof}T23:59:59Z" if policy == "us_pit" else None,
                pit_series=prints.PIT_SERIES if policy == "us_pit" else (),
            )
            try:
                result = prints.compute(conn, params, methodology_sha256, kind=KIND, ref_period=month, spec=spec)
            except ValueError as exc:
                not_computable.append({"ref_period": month, "reason": redact_text(str(exc))[:REASON_CHARS]})
                continue
            if _store_month(conn, result, basis=basis, run_id=run_id, now=now):
                stored += 1
            else:
                existing += 1

        reached_top = bool(wanted) and wanted[-1] == top and months is None
        if reached_top and stored + existing > 0:
            writer.set_meta_once(conn, LIVE_FROM_KEY, add_months(wanted[-1], 1), now=stamp)
        report = BackfillReport(
            policy=policy,
            vintage_basis=basis,
            first_period=wanted[0] if wanted else None,
            last_period=wanted[-1] if wanted else None,
            months_requested=len(wanted),
            prints_stored=stored,
            prints_existing=existing,
            not_computable=not_computable,
            recorded_payloads=recorded,
            source_problems=problems,
            live_from_period=reader.get_meta(conn, LIVE_FROM_KEY),
            run_id=run_id,
        )
        status = "ok" if not problems and not not_computable else "partial"
        writer.finish_run(conn, run_id, status=status, report_json=report.model_dump_json(), now=stamp)
        return report
    except Exception:
        try:
            writer.finish_run(conn, run_id, status="failed", report_json=None, now=stamp)
        except Exception:  # the original fault is the one to show
            pass
        raise


# ---------------------------------------------------------------------------
# the verb
# ---------------------------------------------------------------------------


def backfill_arguments(parser) -> None:
    parser.add_argument("--policy", required=True, choices=POLICIES, help="vintage policy: latest or us_pit")
    parser.add_argument(
        "--recorded-history",
        dest="recorded_history",
        metavar="ROOT",
        default=None,
        help="seed the store first from the recorded history under ROOT (the repository root)",
    )
    parser.add_argument("--from", dest="start", metavar="YYYY-MM", default=None, help="first month (default: first print)")
    parser.add_argument("--to", dest="end", metavar="YYYY-MM", default=None, help="last month (default: last month whose Final date passed)")


def _render(report: BackfillReport) -> str:
    lines = [
        f"policy: {report.policy}",
        f"origin: {report.origin}",
        f"vintage basis: {report.vintage_basis}",
        f"note: {report.note}",
        report.disclaimer,
        f"months: {report.first_period} to {report.last_period} ({report.months_requested})",
        f"prints stored: {report.prints_stored}",
        f"prints existing: {report.prints_existing}",
        f"live from period: {report.live_from_period}",
    ]
    lines += [f"not computable {item['ref_period']}: {item['reason']}" for item in report.not_computable]
    lines += [f"source problem: {item}" for item in report.source_problems]
    return "\n".join(lines) + "\n"


def backfill_main(args, ctx) -> int:
    """Run the backfill under the single-run lock; exit 0 ok, 1 fault, 2 source problems, 4 busy, 64 usage."""
    for name in ("start", "end"):
        value = getattr(args, name, None)
        if value is not None:
            try:
                _month_parts(value)
            except ValueError:
                ctx.stderr.write(f"gli: --{'from' if name == 'start' else 'to'} must be YYYY-MM\n")
                return _EXIT_USAGE
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return _EXIT_FAULT
    if args.policy == "us_pit" and settings.fred_key is None:
        ctx.stderr.write(f"gli: {NEEDS_KEY_TEXT}\n")
        return _EXIT_FAULT
    try:
        with single_run_lock(settings.db_path):
            conn = open_writer(settings.db_path, allow_below_floor=settings.allow_old_sqlite)
            client = None
            try:
                params, sha, body = methodology_io.load_methodology(settings.methodology_path)
                if args.policy == "us_pit":
                    client = PoliteClient(
                        ctx.transport,
                        allowed_hosts=fred.ALLOWED_HOSTS,
                        pause_s=settings.pause_s,
                        sleep=ctx.sleep,
                        monotonic=ctx.monotonic,
                        now=ctx.now,
                    )
                report = backfill(
                    conn,
                    params,
                    sha,
                    body,
                    policy=args.policy,
                    now=ctx.now(),
                    catalog=load_catalog(),
                    start=args.start,
                    end=args.end,
                    recorded_root=args.recorded_history,
                    client=client,
                    settings=settings,
                )
            except (BackfillNeedsKey, BackfillStoreOrder) as exc:
                ctx.stderr.write(f"gli: {exc}\n")
                return _EXIT_FAULT
            finally:
                if client is not None and hasattr(client, "close"):
                    client.close()
                conn.close()
    except Busy:
        ctx.stderr.write("gli: another run holds the lock\n")
        return _EXIT_BUSY
    if args.json:
        ctx.stdout.write(json.dumps(report.model_dump(), sort_keys=True, indent=2) + "\n")
    else:
        ctx.stdout.write(_render(report))
    return _EXIT_PARTIAL if report.source_problems else _EXIT_OK


__all__ = [
    "BACKFILL_NOTE",
    "BackfillNeedsKey",
    "BackfillReport",
    "BackfillStoreOrder",
    "add_months",
    "backfill",
    "backfill_arguments",
    "backfill_main",
    "default_end",
    "eligible_end",
    "month_range",
    "rule_final_date",
]
