"""Read operations: ``gli latest`` and ``gli status``, with the regime derived on read (RI-4, RD-4, D-03, D12).

Both verbs open the store read-only (``open_reader``) and never write. Every print shown carries what
a reader needs to judge it (T-4-61): its ``origin`` (``live`` or ``backfill``), the vintage basis text,
``degraded`` with the carried, partial and stale inputs named, the methodology version and hash, the
inputs hash and the standing line; a backfill print also carries the back-test note.

The regime is not stored (D-03): it is derived from stored official prints every time it is read. The
index is a conditions gauge, so a single month in a new band does not change the regime; it changes
only when two consecutive official months fall in the new band, and then from the second of them.
Official means a preliminary or final print, one per month with the final preferred. With two or more
live official months the regime is read from them alone; with fewer it is read from the backfill
finals followed by the live months there are, and the ``basis`` field says so.

"No print yet" is not a fault: an empty store answers with exit 0, the words "no print yet" and the
standing line. A missing store file is a fault (exit 1, ``gli: no store at <path>``).
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from gli import config, disclaimer, methodology_io, planner, prints
from gli.cli import EXIT_FAULT, EXIT_OK
from gli.config import ConfigError, load_settings
from gli.connectors import base
from gli.connectors.catalog import load_catalog
from gli.core import manifest, pipeline, stages
from gli.store import open_reader, reader

KINDS = ("nowcast", "flash", "preliminary", "final")
OFFICIAL_KINDS = ("preliminary", "final")
LIVE_FROM_KEY = "live_from_period"
CONFIRM_MONTHS = 2
NO_PRINT_TEXT = "no print yet"

PILLAR_NAMES = {
    "x1": "central bank liquidity (US net liquidity and foreign central bank assets)",
    "x2": "broad money",
    "x3": "synthetic dollar index, inverted",
}

REGIME_RULE = (
    "The regime is derived on read from stored official prints (preliminary or final, one per month, "
    "the final preferred). It changes only when two consecutive official months fall in the new band, "
    "and then from the second of them."
)

DEADMAN_RULE = (
    "A run counts as alive when it was triggered as a run and finished ok or partial (DECISIONS K149); "
    "overdue when the newest such run started more than the threshold in days before now."
)
DEADMAN_NO_RUN = "no run yet"
DEADMAN_NEVER_SUCCEEDED = "no successful run yet"


# ---------------------------------------------------------------------------
# views
# ---------------------------------------------------------------------------


class PillarView(BaseModel):
    """One pillar of a print: its signal ``x``, normalised ``z``, sub-score and share of the composite.

    ``contribution`` is the weight times ``z``, so the contributions of the three pillars add up to the
    composite in z space (DECISIONS K146). A value that is missing from the stored print is ``None``.
    """

    id: str
    name: str
    x: float | None = None
    z: float | None = None
    sub: float | None = None
    weight: float | None = None
    contribution: float | None = None


class PrintView(BaseModel):
    """One stored print as a reader sees it."""

    print_id: int
    kind: str
    ref_period: str
    revision: int
    origin: str
    vintage_basis: str
    vintage_policy: str
    asof_date: str
    methodology_version: str | None
    methodology_hash: str
    inputs_hash: str
    score: float
    display: str
    band: str
    variants: dict[str, dict[str, Any]] = Field(default_factory=dict)
    weight_sensitive: bool | None = None
    degraded: bool
    carried: list[str] = Field(default_factory=list)
    partial: list[str] = Field(default_factory=list)
    stale: list[str] = Field(default_factory=list)
    fresh_weight_share: float | None = None
    late: bool = False
    created_at: str
    backtest_note: str | None = None
    pillars: list[PillarView] = Field(default_factory=list)
    disclaimer: str = disclaimer.STANDING_LINE


class RegimeView(BaseModel):
    band: str | None
    since_ref_period: str | None
    last_ref_period: str | None
    months_considered: int
    basis: str
    rule: str = REGIME_RULE
    disclaimer: str = disclaimer.STANDING_LINE


class LatestView(BaseModel):
    prints: list[PrintView] = Field(default_factory=list)
    regime: RegimeView
    message: str | None = None
    disclaimer: str = disclaimer.STANDING_LINE


class SeriesStatus(BaseModel):
    series_id: str
    last_obs_date: str | None
    age_days: int | None
    primary_connector: str
    last_fetch_at: str | None
    last_fetch_status: str  # ok, failed, quarantined or none


class RunStatus(BaseModel):
    run_id: int
    trigger: str
    started_at: str
    finished_at: str | None
    status: str | None


class DueView(BaseModel):
    kind: str
    ref_period: str
    asof_date: str
    reason: str
    late: bool = False


class DeadmanView(BaseModel):
    """The dead-man state an outside watcher reads (D-04, RO-2): is the stream of successful runs alive?

    ``days_since_success`` is measured from the newest alive run; when runs exist and none has
    succeeded it is measured from the first run (``reason`` says so); with no run at all nothing is
    overdue (``reason`` "no run yet").
    """

    last_success_run_id: int | None = None
    last_success_at: str | None = None
    days_since_success: float | None = None
    threshold_days: float
    overdue: bool
    reason: str | None = None
    rule: str = DEADMAN_RULE


class StatusView(BaseModel):
    now: str
    series: list[SeriesStatus] = Field(default_factory=list)
    last_run: RunStatus | None = None
    live_from_period: str | None = None
    next_due: list[DueView] = Field(default_factory=list)
    next_due_note: str | None = None
    prints_by_origin: dict[str, int] = Field(default_factory=dict)
    deadman: DeadmanView | None = None
    disclaimer: str = disclaimer.STANDING_LINE


# ---------------------------------------------------------------------------
# latest
# ---------------------------------------------------------------------------


def _result(row: Mapping[str, Any]) -> dict[str, Any]:
    try:
        doc = json.loads(row["result_json"])
    except (TypeError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _names(doc: Mapping[str, Any], key: str) -> list[str]:
    value = doc.get(key)
    return [str(v) for v in value] if isinstance(value, list) else []


_METHODOLOGY_WEIGHTS: dict[str, tuple[list[str], list[float]]] = {}


def methodology_weights(conn: sqlite3.Connection, methodology_hash: str) -> tuple[list[str], list[float]] | None:
    """``(pillar order, base weights)`` of a stored methodology, cached by hash (the hash fixes the content).

    ``None`` when the methodology cannot be read; a caller shows the pillars without weights then.
    """
    cached = _METHODOLOGY_WEIGHTS.get(methodology_hash)
    if cached is not None:
        return cached
    try:
        params = prints.load_params(conn, methodology_hash)
        order = [str(p) for p in params["pillars"]["order"]]
        weights = [float(w) for w in params["weights"]["base"]]
    except Exception:  # noqa: BLE001 - any unreadable methodology means pillars without weights
        return None
    _METHODOLOGY_WEIGHTS[methodology_hash] = (order, weights)
    return order, weights


def _number(values: Any, index: int) -> float | None:
    """``values[index]`` as a float, or ``None`` when the stored list is missing, short or not numeric."""
    if not isinstance(values, list) or index >= len(values):
        return None
    value = values[index]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _pillars(conn: sqlite3.Connection, row: Mapping[str, Any], doc: Mapping[str, Any]) -> list[PillarView]:
    """The pillars of a print: x, z and sub from its stored result, weights from its stored methodology."""
    known = methodology_weights(conn, row["methodology_hash"])
    order, weights = known if known is not None else (list(PILLAR_NAMES), [])
    out: list[PillarView] = []
    for index, pillar in enumerate(order):
        z = _number(doc.get("z"), index)
        weight = weights[index] if index < len(weights) else None
        out.append(
            PillarView(
                id=pillar,
                name=PILLAR_NAMES.get(pillar, pillar),
                x=_number(doc.get("x"), index),
                z=z,
                sub=_number(doc.get("sub"), index),
                weight=weight,
                contribution=None if z is None or weight is None else weight * z,
            )
        )
    return out


def _view(conn: sqlite3.Connection, row: Mapping[str, Any]) -> PrintView:
    doc = _result(row)
    version = conn.execute("SELECT version FROM methodology WHERE sha256 = ?", (row["methodology_hash"],)).fetchone()
    variants = doc.get("variants")
    return PrintView(
        print_id=int(row["print_id"]),
        kind=row["kind"],
        ref_period=row["ref_period"],
        revision=int(row["revision"]),
        origin=row["origin"],
        vintage_basis=row["vintage_basis"],
        vintage_policy=row["vintage_policy"],
        asof_date=row["asof_date"],
        methodology_version=None if version is None else version[0],
        methodology_hash=row["methodology_hash"],
        inputs_hash=row["inputs_hash"],
        score=float(row["score"]),
        display=str(doc.get("display") or stages.display_score(float(row["score"]))),
        band=row["band"],
        variants=variants if isinstance(variants, dict) else {},
        weight_sensitive=doc.get("weight_sensitive") if isinstance(doc.get("weight_sensitive"), bool) else None,
        degraded=bool(row["degraded"]),
        carried=_names(doc, "carried"),
        partial=_names(doc, "partial"),
        stale=_names(doc, "stale"),
        fresh_weight_share=row["fresh_weight_share"],
        late=bool(doc.get("late", False)),
        created_at=row["created_at"],
        backtest_note=disclaimer.BACKFILL_NOTE if row["origin"] == "backfill" else None,
        pillars=_pillars(conn, row, doc),
    )


def _latest_row(conn: sqlite3.Connection, kind: str) -> dict[str, Any] | None:
    rows = reader._dicts(
        conn.execute(
            "SELECT * FROM print WHERE kind = ? ORDER BY ref_period DESC, "
            "CASE origin WHEN 'live' THEN 1 ELSE 0 END DESC, revision DESC, print_id DESC LIMIT 1",
            (kind,),
        )
    )
    return rows[0] if rows else None


def latest(conn: sqlite3.Connection, *, kind: str | None = None) -> LatestView:
    """The newest print of each kind (latest reference month, then the latest revision), or of one kind."""
    if kind is not None and kind not in KINDS:
        raise ValueError(f"unknown print kind {kind!r}")
    shown: list[PrintView] = []
    for name in (kind,) if kind is not None else KINDS:
        row = _latest_row(conn, name)
        if row is not None:
            shown.append(_view(conn, row))
    message = None
    if not shown:
        message = f"{NO_PRINT_TEXT} ({kind})" if kind is not None else NO_PRINT_TEXT
    return LatestView(prints=shown, regime=regime(conn), message=message)


# ---------------------------------------------------------------------------
# regime
# ---------------------------------------------------------------------------


def regime_of(months: Sequence[tuple[str, str]]) -> tuple[str, str]:
    """``(band, since_ref_period)`` from official ``(ref_period, band)`` pairs in month order.

    The regime starts as the first month's band and changes when ``CONFIRM_MONTHS`` consecutive
    calendar months fall in one other band; a month back in the current band, or a gap in the
    months, restarts the count.
    """
    if not months:
        raise ValueError("no official month")
    current, since = months[0][1], months[0][0]
    candidate, run, previous = None, 0, months[0][0]
    for period, band in months[1:]:
        consecutive = period == planner.add_months(previous, 1)
        previous = period
        if band == current:
            candidate, run = None, 0
        elif band == candidate and consecutive:
            run += 1
        else:
            candidate, run = band, 1
        if candidate is not None and run >= CONFIRM_MONTHS:
            current, since = candidate, period
            candidate, run = None, 0
    return current, since


def _official_months(conn: sqlite3.Connection, *, origin: str, kinds: Sequence[str]) -> dict[str, str]:
    """``{ref_period: band}``, one per month: the final of the latest revision, else the preliminary."""
    marks = ", ".join("?" for _ in kinds)
    rows = conn.execute(
        f"SELECT ref_period, kind, band FROM print WHERE origin = ? AND kind IN ({marks}) "
        "ORDER BY ref_period, CASE kind WHEN 'final' THEN 1 ELSE 0 END, revision, print_id",
        (origin, *kinds),
    ).fetchall()
    return {period: band for period, _kind, band in rows}  # later rows (final, higher revision) win


def regime(conn: sqlite3.Connection) -> RegimeView:
    """The regime derived from the stored official prints (D-03)."""
    live = _official_months(conn, origin="live", kinds=OFFICIAL_KINDS)
    if len(live) >= CONFIRM_MONTHS:
        months, basis = live, "live official prints (preliminary or final, the final preferred)"
    else:
        history = _official_months(conn, origin="backfill", kinds=("final",))
        months = {**history, **live}
        if not months:
            return RegimeView(
                band=None,
                since_ref_period=None,
                last_ref_period=None,
                months_considered=0,
                basis="no official print yet",
            )
        basis = (
            "backfill finals (a back-test, not live official prints): "
            f"fewer than two live official months exist ({len(live)})"
        )
    ordered = sorted(months.items())
    band, since = regime_of(ordered)
    return RegimeView(
        band=band,
        since_ref_period=since,
        last_ref_period=ordered[-1][0],
        months_considered=len(ordered),
        basis=basis,
    )


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


def _obs_end(text: str) -> dt.date | None:
    """The last calendar day an observation date stands for (a month text means its last day)."""
    try:
        if len(text) == 7:
            return dt.date.fromisoformat(planner.add_months(text, 1) + "-01") - dt.timedelta(days=1)
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def _fetch_status(row: Mapping[str, Any] | None) -> tuple[str | None, str]:
    if row is None:
        return None, "none"
    if row["parse_ok"]:
        return row["fetched_at"], "ok"
    return row["fetched_at"], "failed" if row["payload_sha256"] is None else "quarantined"


def _series_status(conn: sqlite3.Connection, params: Mapping[str, Any], today: dt.date) -> list[SeriesStatus]:
    catalog = load_catalog()
    newest = dict(
        conn.execute("SELECT series_id, MAX(obs_date) FROM observation WHERE value IS NOT NULL GROUP BY series_id")
    )
    out: list[SeriesStatus] = []
    for series_id in manifest.consumed_ids(params, "nowcast"):
        entry = catalog.get(series_id)
        connector = entry.primary if entry is not None else "unknown"
        last = newest.get(series_id)
        end = None if last is None else _obs_end(last)
        fetched_at, status = _fetch_status(reader.last_fetch(conn, connector))
        out.append(
            SeriesStatus(
                series_id=series_id,
                last_obs_date=last,
                age_days=None if end is None else max(0, (today - end).days),
                primary_connector=connector,
                last_fetch_at=fetched_at,
                last_fetch_status=status,
            )
        )
    return out


def _last_run(conn: sqlite3.Connection) -> RunStatus | None:
    row = conn.execute(
        'SELECT run_id, "trigger", started_at, finished_at, status FROM run ORDER BY run_id DESC LIMIT 1'
    ).fetchone()
    return None if row is None else RunStatus(
        run_id=row[0], trigger=row[1], started_at=row[2], finished_at=row[3], status=row[4]
    )


def _run_time(text: str) -> dt.datetime:
    moment = dt.datetime.fromisoformat(text)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=dt.UTC)


def _deadman(conn: sqlite3.Connection, now: dt.datetime, threshold_days: float) -> DeadmanView:
    """The dead-man state from the run table (D-04): the newest run-trigger run that finished ok or partial."""
    alive = conn.execute(
        'SELECT run_id, started_at FROM run WHERE "trigger" = \'run\' AND status IN (\'ok\', \'partial\') '
        "ORDER BY started_at DESC, run_id DESC LIMIT 1"
    ).fetchone()
    if alive is not None:
        days = round((now - _run_time(alive[1])).total_seconds() / 86400, 2)
        return DeadmanView(
            last_success_run_id=int(alive[0]),
            last_success_at=alive[1],
            days_since_success=days,
            threshold_days=threshold_days,
            overdue=days > threshold_days,
        )
    first = conn.execute("SELECT started_at FROM run ORDER BY started_at, run_id LIMIT 1").fetchone()
    if first is None:
        return DeadmanView(threshold_days=threshold_days, overdue=False, reason=DEADMAN_NO_RUN)
    days = round((now - _run_time(first[0])).total_seconds() / 86400, 2)
    return DeadmanView(
        days_since_success=days,
        threshold_days=threshold_days,
        overdue=days > threshold_days,
        reason=DEADMAN_NEVER_SUCCEEDED,
    )


def _planner_state(conn: sqlite3.Connection, live_from: str) -> planner.PlannerState:
    stored: set[tuple[str, str]] = set()
    weeks: set[tuple[int, int]] = set()
    for kind, ref_period, asof in conn.execute("SELECT kind, ref_period, asof_date FROM print WHERE origin = 'live'"):
        stored.add((kind, ref_period))
        if kind == "nowcast":
            iso = dt.date.fromisoformat(asof).isocalendar()
            weeks.add((iso.year, iso.week))
    return planner.PlannerState(live_from, frozenset(stored), frozenset(weeks))


def _next_due(conn: sqlite3.Connection, params: Mapping[str, Any], now: dt.datetime, live_from: str | None) -> tuple[list[DueView], str | None]:
    if live_from is None:
        return [], "no live_from_period marker yet: run `gli backfill` or `gli run` first"
    frame = reader.snapshot(
        conn,
        hwm=reader.max_obs_id(conn),
        policy="strict",
        asof_date=planner.asof_date(now).isoformat(),
        cutoff=base.utc_text(now),
    )
    known: dict[str, bool] = {}

    def is_complete(month: str) -> bool:
        if month not in known:
            known[month] = len(frame) > 0 and bool(pipeline.is_complete(frame, params, month))
        return known[month]

    items = planner.due(now, _planner_state(conn, live_from), is_complete)
    return [DueView(kind=i.kind, ref_period=i.ref_period, asof_date=i.asof_date, reason=i.reason, late=i.late) for i in items], None


def status(
    conn: sqlite3.Connection,
    params: Mapping[str, Any],
    *,
    now: dt.datetime,
    deadman_days: float = config.DEFAULT_DEADMAN_DAYS,
) -> StatusView:
    """Freshness per consumed series, the last run, the live marker, the dead-man state and the prints due now."""
    if now.tzinfo is None:
        raise ValueError("the status clock must be timezone aware")
    live_from = reader.get_meta(conn, LIVE_FROM_KEY)
    due, note = _next_due(conn, params, now, live_from)
    counts = dict(conn.execute("SELECT origin, COUNT(*) FROM print GROUP BY origin"))
    return StatusView(
        now=base.utc_text(now),
        series=_series_status(conn, params, now.astimezone(dt.UTC).date()),
        last_run=_last_run(conn),
        live_from_period=live_from,
        next_due=due,
        next_due_note=note,
        prints_by_origin=counts,
        deadman=_deadman(conn, now, float(deadman_days)),
    )


# ---------------------------------------------------------------------------
# the verbs
# ---------------------------------------------------------------------------


def latest_arguments(parser) -> None:
    parser.add_argument("--kind", choices=KINDS, default=None, help="show only this kind of print")


def status_arguments(parser) -> None:
    """``gli status`` takes no arguments of its own."""


def _print_lines(view: PrintView) -> list[str]:
    head = f"{view.kind} {view.ref_period} (revision {view.revision}): {view.display} {view.band}"
    lines = [head, f"  origin: {view.origin}", f"  vintage basis: {view.vintage_basis}"]
    if view.degraded:
        named = [f"{label} {', '.join(items)}" for label, items in (("carried", view.carried), ("partial", view.partial), ("stale", view.stale)) if items]
        lines.append(f"  degraded: {'; '.join(named) if named else 'yes'}")
    else:
        lines.append("  degraded: no")
    if view.late:
        lines.append("  late: a flash stored a week or more after its Monday")
    if view.backtest_note:
        lines.append(f"  note: {view.backtest_note}")
    if view.variants:
        parts = ", ".join(f"{name} {v.get('band')}" for name, v in sorted(view.variants.items()))
        lines.append(f"  weight variants: {parts}")
    lines.append(f"  methodology {view.methodology_version} {view.methodology_hash[:12]}, inputs {view.inputs_hash[:12]}")
    return lines


def _latest_text(view: LatestView) -> str:
    lines: list[str] = []
    if view.message:
        lines.append(view.message)
    for item in view.prints:
        lines.extend(_print_lines(item))
    regime_line = view.regime.band or "none yet"
    if view.regime.since_ref_period:
        regime_line += f" since {view.regime.since_ref_period}"
    lines.append(f"regime: {regime_line} ({view.regime.basis})")
    lines.append(view.disclaimer)
    return "\n".join(lines) + "\n"


def _open(args, ctx) -> sqlite3.Connection | None:
    try:
        return open_reader(args.db)
    except FileNotFoundError:
        ctx.stderr.write(f"gli: no store at {args.db}\n")
        return None


def latest_main(args, ctx) -> int:
    conn = _open(args, ctx)
    if conn is None:
        return EXIT_FAULT
    try:
        view = latest(conn, kind=getattr(args, "kind", None))
    finally:
        conn.close()
    ctx.stdout.write((view.model_dump_json(indent=2) + "\n") if args.json else _latest_text(view))
    return EXIT_OK


def _params_for(conn: sqlite3.Connection, methodology_path: Path) -> dict[str, Any]:
    """The methodology the newest stored print used, else the newest stored body, else the file."""
    row = conn.execute("SELECT methodology_hash FROM print ORDER BY print_id DESC LIMIT 1").fetchone()
    if row is None:
        row = conn.execute("SELECT sha256 FROM methodology ORDER BY stored_at DESC, rowid DESC LIMIT 1").fetchone()
    if row is not None:
        return prints.load_params(conn, row[0])
    params, _sha, _body = methodology_io.load_methodology(methodology_path)
    return params


def _deadman_line(view: DeadmanView) -> str:
    if view.last_success_at is None:
        state = "OVERDUE" if view.overdue else "ok"
        since = "" if view.days_since_success is None else f" ({view.days_since_success} days since the first run)"
        return f"dead-man: {state}, {view.reason}{since}"
    state = "OVERDUE" if view.overdue else "ok"
    return (
        f"dead-man: {state}, last successful run {view.last_success_at} "
        f"({view.days_since_success} days ago, threshold {view.threshold_days:g} days)"
    )


def _status_text(view: StatusView) -> str:
    lines = [f"status at {view.now}", f"live from: {view.live_from_period or 'not set'}"]
    if view.last_run is None:
        lines.append("last run: none")
    else:
        run = view.last_run
        lines.append(f"last run: {run.run_id} ({run.trigger}) {run.status or 'unfinished'} started {run.started_at}")
    lines.append("prints: " + (", ".join(f"{k} {v}" for k, v in sorted(view.prints_by_origin.items())) or "none"))
    if view.deadman is not None:
        lines.append(_deadman_line(view.deadman))
    for item in view.series:
        age = "n/a" if item.age_days is None else f"{item.age_days} days"
        lines.append(
            f"  {item.series_id}: last observation {item.last_obs_date or 'none'} ({age}); "
            f"{item.primary_connector} {item.last_fetch_status}"
        )
    if view.next_due_note:
        lines.append(f"next due: {view.next_due_note}")
    elif view.next_due:
        lines.extend(f"next due: {d.kind} {d.ref_period} ({d.reason})" for d in view.next_due)
    else:
        lines.append("next due: nothing")
    lines.append(view.disclaimer)
    return "\n".join(lines) + "\n"


def status_main(args, ctx) -> int:
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return EXIT_FAULT
    conn = _open(args, ctx)
    if conn is None:
        return EXIT_FAULT
    try:
        view = status(
            conn, _params_for(conn, Path(args.methodology)), now=ctx.now(), deadman_days=settings.deadman_days
        )
    finally:
        conn.close()
    ctx.stdout.write((view.model_dump_json(indent=2) + "\n") if args.json else _status_text(view))
    return EXIT_OK


__all__ = [
    "DEADMAN_RULE",
    "PILLAR_NAMES",
    "DeadmanView",
    "DueView",
    "LatestView",
    "PillarView",
    "PrintView",
    "RegimeView",
    "RunStatus",
    "SeriesStatus",
    "StatusView",
    "latest",
    "latest_arguments",
    "latest_main",
    "methodology_weights",
    "regime",
    "regime_of",
    "status",
    "status_arguments",
    "status_main",
]
