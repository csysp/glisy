"""Handlers of the history and components operations (D-06, RA-1, DECISIONS K146, K147, K150).

Both handlers are synchronous functions ``handler(ops, request) -> response`` registered in
``gli.operations``; REST, MCP and the CLI call them through ``Ops`` and never see this module. They
read through the read-only connection ``Ops.reader`` hands out, use parameterised SQL only (every
request value is a bound parameter, and the few identifiers that are formatted into SQL come from
fixed tuples in this file), and raise ``GliError`` with a fixed code: ``bad_request`` names fields,
``no_print_yet`` says an explicit period, range or kind holds no print.

``history`` returns one point per reference month. Official means a preliminary or final print and
the one kept for a month is the final over the preliminary, then a live print over a backfill print,
then the highest revision (the rule text is part of the response). ``asof`` keeps only prints whose
``asof_date`` is on or before it, which is the point-in-time reading (K147). ``components`` returns
one print with its pillars, series digests, input ages and carry detail.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from gli import readops
from gli.core import stages
from gli.errors import GliError
from gli.models import (
    ComponentsRequest,
    ComponentsView,
    HistoryPoint,
    HistoryRequest,
    HistoryView,
    SeriesDigestView,
)
from gli.store import reader

if TYPE_CHECKING:  # operations imports this module for its handlers
    from gli.operations import Ops

OFFICIAL = "official"
# Preference among the kinds of one reference month when ``components`` is given a period and no kind.
KIND_PREFERENCE = ("final", "preliminary", "flash", "nowcast")


def _rank(row: Mapping[str, Any]) -> tuple[int, int, int, int]:
    """Larger is preferred: the final over the preliminary, a live print over a backfill, then the revision."""
    return (
        1 if row["kind"] == "final" else 0,
        1 if row["origin"] == "live" else 0,
        int(row["revision"]),
        int(row["print_id"]),
    )


def _kinds(kind: str) -> tuple[str, ...]:
    return readops.OFFICIAL_KINDS if kind == OFFICIAL else (kind,)


def _point(row: Mapping[str, Any]) -> HistoryPoint:
    doc = readops._result(row)
    return HistoryPoint(
        print_id=int(row["print_id"]),
        kind=row["kind"],
        ref_period=row["ref_period"],
        revision=int(row["revision"]),
        origin=row["origin"],
        asof_date=row["asof_date"],
        score=float(row["score"]),
        display=str(doc.get("display") or stages.display_score(float(row["score"]))),
        band=row["band"],
        degraded=bool(row["degraded"]),
        inputs_hash=row["inputs_hash"],
        methodology_hash=row["methodology_hash"],
        backtest=row["origin"] == "backfill",
    )


def history(ops: Ops, req: HistoryRequest) -> HistoryView:
    """One point per reference month, oldest first, with the point-in-time rule applied (K147, D-06)."""
    if req.from_ is not None and req.to is not None and req.from_ > req.to:
        raise GliError("bad_request", fields=["from", "to"])
    kinds = _kinds(req.kind)
    where = [f"kind IN ({', '.join('?' for _ in kinds)})"]
    params: list[Any] = list(kinds)
    if req.from_ is not None:
        where.append("ref_period >= ?")
        params.append(req.from_)
    if req.to is not None:
        where.append("ref_period <= ?")
        params.append(req.to)
    if req.asof is not None:
        where.append("asof_date <= ?")
        params.append(req.asof.isoformat())
    with ops.reader() as conn:
        rows = reader._dicts(conn.execute("SELECT * FROM print WHERE " + " AND ".join(where), params))
    best: dict[str, dict[str, Any]] = {}
    for row in rows:
        kept = best.get(row["ref_period"])
        if kept is None or _rank(row) > _rank(kept):
            best[row["ref_period"]] = row
    periods = sorted(best)
    truncated = len(periods) > req.limit
    points = [_point(best[period]) for period in periods[-req.limit :]]
    message = None
    if not points:
        if req.from_ is not None or req.to is not None:
            raise GliError("no_print_yet")
        message = readops.NO_PRINT_TEXT
    return HistoryView(
        from_period=req.from_,
        to_period=req.to,
        asof=None if req.asof is None else req.asof.isoformat(),
        kind=req.kind,
        count=len(points),
        truncated=truncated,
        points=points,
        message=message,
    )


# ---------------------------------------------------------------------------
# components
# ---------------------------------------------------------------------------


def _newest(conn: sqlite3.Connection, kinds: tuple[str, ...], period: str | None) -> dict[str, Any] | None:
    """The preferred row among ``kinds`` (optionally of one period): newest month, then live, then revision."""
    where = [f"kind IN ({', '.join('?' for _ in kinds)})"]
    params: list[Any] = list(kinds)
    if period is not None:
        where.append("ref_period = ?")
        params.append(period)
    rows = reader._dicts(
        conn.execute(
            "SELECT * FROM print WHERE " + " AND ".join(where) + " ORDER BY ref_period DESC, "
            "CASE kind WHEN 'final' THEN 1 ELSE 0 END DESC, "
            "CASE origin WHEN 'live' THEN 1 ELSE 0 END DESC, revision DESC, print_id DESC LIMIT 1",
            params,
        )
    )
    return rows[0] if rows else None


def _select(conn: sqlite3.Connection, req: ComponentsRequest) -> dict[str, Any] | None:
    if req.kind is not None:
        return _newest(conn, (req.kind,), req.period)
    if req.period is None:
        return _newest(conn, readops.OFFICIAL_KINDS, None)
    for kind in KIND_PREFERENCE:
        row = _newest(conn, (kind,), req.period)
        if row is not None:
            return row
    return None


def _keys(text: Any) -> list[str]:
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return []
    return [str(v) for v in value] if isinstance(value, list) else []


def _digest(row: Mapping[str, Any]) -> SeriesDigestView:
    return SeriesDigestView(
        series_id=row["series_id"],
        n_rows=int(row["n_rows"]),
        first_obs=row["first_obs"],
        last_obs=row["last_obs"],
        max_known_at=row["max_known_at"],
        series_digest=row["series_digest"],
        source_keys=_keys(row["source_keys"]),
    )


def _ages(doc: Mapping[str, Any]) -> dict[str, int | None]:
    value = doc.get("ages")
    if not isinstance(value, dict):
        return {}
    return {str(k): (None if v is None or isinstance(v, bool) else int(v)) for k, v in value.items()}


def components(ops: Ops, req: ComponentsRequest) -> ComponentsView:
    """One print with its pillars, series digests, input ages, carry detail and base weights (D-06)."""
    with ops.reader() as conn:
        row = _select(conn, req)
        if row is None:
            raise GliError("no_print_yet")
        view = readops._view(conn, row)
        digests = [_digest(item) for item in reader.print_series_rows(conn, int(row["print_id"]))]
        known = readops.methodology_weights(conn, row["methodology_hash"])
    doc = readops._result(row)
    carry = doc.get("carry_detail")
    yardstick = doc.get("yardstick_month")
    return ComponentsView(
        print=view,
        weights_base=[] if known is None else known[1],
        yardstick_month=None if yardstick is None else str(yardstick),
        ages=_ages(doc),
        carry_detail=carry if isinstance(carry, dict) else {},
        fresh_units=doc.get("fresh_units"),
        series=digests,
    )


__all__ = ["components", "history"]
