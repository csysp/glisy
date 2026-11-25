"""Handlers of the explain and recompute operations (D-06, RA-1, DECISIONS K150, semantics S15).

Both are synchronous functions ``handler(ops, request) -> response`` registered in ``gli.operations``
(heavy operations: a recomputation takes about half a second, so ``Ops`` lets two run at once). Every
number comes from the one formula, ``prints.compute``, on a stored snapshot; nothing here re-implements
it and nothing is written: the connection is the read-only one ``Ops.reader`` hands out
(``query_only``) and ``prints.store`` is never called. A request value that cannot be used answers
``bad_request`` naming the field; an explicit period or print id with no print answers ``no_print_yet``.

``recompute`` applies what-if pillar weights to a stored print's own snapshot and methodology. With the
stored base weights it reproduces the stored print. The answer says it is not stored.

``explain`` splits the move from a comparison print (``vs``, default the previous month) to the print
of a period into a data effect and a revision effect (S15). With A the stored print of the period, C
the stored comparison print and B the comparison print recomputed on A's snapshot with A's
methodology: data effect = A - B, revision effect = B - C, total = A - C. The three are compared in
score, in Z and, per pillar, in z and in weight-times-z contribution, so the two effects add up to the
total by construction.
"""

from __future__ import annotations

import copy
import math
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from gli import prints, readops
from gli.errors import GliError
from gli.models import (
    EXPLAIN_NOT_COMPUTABLE,
    Effect,
    ExplainRequest,
    ExplainView,
    PillarEffect,
    RecomputeOutcome,
    RecomputeRequest,
    RecomputeView,
)
from gli.opsread import KIND_PREFERENCE, _newest
from gli.store import reader

if TYPE_CHECKING:  # operations imports this module for its handlers
    from gli.operations import Ops

# A weight vector within this distance of summing to one is used as given, so the stored base weights
# reproduce the stored print exactly (``[weights] sum_tolerance`` of the methodology is 1e-12).
SUM_TOLERANCE = 1e-12


def _pick(conn: sqlite3.Connection, period: str | None, kind: str | None) -> dict[str, Any] | None:
    """The print for ``period`` and ``kind``: the selection rule of ``components`` (plan 05-07).

    No period: the newest official print (or the newest of ``kind``). A period without a kind: final,
    then preliminary, flash, nowcast. A kind: that kind.
    """
    if kind is not None:
        return _newest(conn, (kind,), period)
    if period is None:
        return _newest(conn, readops.OFFICIAL_KINDS, None)
    for candidate in KIND_PREFERENCE:
        row = _newest(conn, (candidate,), period)
        if row is not None:
            return row
    return None


def _normalised(weights: list[float]) -> list[float]:
    total = math.fsum(weights)
    if abs(total - 1.0) <= SUM_TOLERANCE:
        return [float(w) for w in weights]
    return [float(w) / total for w in weights]


def _outcome_of_row(row: Any) -> RecomputeOutcome:
    doc = readops._result(row)
    z = doc.get("Z")
    display = doc.get("display")
    return RecomputeOutcome(
        score=float(row["score"]),
        display=None if display is None else str(display),
        band=row["band"],
        Z=float(z) if isinstance(z, (int, float)) and not isinstance(z, bool) else None,
    )


def _outcome_of_core(core: Any) -> RecomputeOutcome:
    display = core.get("display")
    return RecomputeOutcome(
        score=float(core["score"]),
        display=None if display is None else str(display),
        band=core.get("band"),
        Z=float(core["Z"]),
    )


def recompute(ops: Ops, req: RecomputeRequest) -> RecomputeView:
    """What-if weights on a stored print's own snapshot, through the one formula; never stored (D-06)."""
    weights = _normalised(req.weights)
    with ops.reader() as conn:
        row = _pick(conn, req.period, req.kind)
        if row is None:
            raise GliError("no_print_yet")
        params = copy.deepcopy(prints.load_params(conn, row["methodology_hash"]))
        base = [float(w) for w in params["weights"]["base"]]
        params["weights"]["base"] = weights
        try:
            result = prints.compute(
                conn,
                params,
                row["methodology_hash"],
                kind=row["kind"],
                ref_period=row["ref_period"],
                spec=prints.spec_of(row),
            )
        except ValueError:
            raise GliError("bad_request", fields=["weights"]) from None
        return RecomputeView(
            print_id=int(row["print_id"]),
            period=row["ref_period"],
            kind=row["kind"],
            origin=row["origin"],
            weights=weights,
            base_weights=base,
            stored=_outcome_of_row(row),
            recomputed=_outcome_of_core(result.core),
        )


# ---------------------------------------------------------------------------
# explain
# ---------------------------------------------------------------------------

MISSING_VALUES_NOTE = "a stored value needed for the decomposition is missing"
METHODOLOGY_CHANGED_NOTE = (
    "the two prints use different methodology hashes; the revision effect includes the methodology change"
)


@dataclass(frozen=True)
class _Point:
    """One print as the decomposition sees it: score, Z, and per pillar z and weight-times-z."""

    score: float
    Z: float
    z: tuple[float, ...]
    contribution: tuple[float | None, ...]


def _finite(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _point(score: Any, big_z: Any, z: Any, weights: list[float], count: int) -> _Point | None:
    """A ``_Point`` from raw values, or ``None`` when a value the decomposition needs is missing."""
    s, bz = _finite(score), _finite(big_z)
    if s is None or bz is None or not isinstance(z, (list, tuple)) or len(z) != count:
        return None
    zs = [_finite(v) for v in z]
    if any(v is None for v in zs):
        return None
    values = tuple(v for v in zs if v is not None)
    contribution = tuple(weights[i] * values[i] if i < len(weights) else None for i in range(count))
    return _Point(s, bz, values, contribution)


def _stored_point(conn: sqlite3.Connection, row: Mapping[str, Any], count: int) -> _Point | None:
    doc = readops._result(row)
    known = readops.methodology_weights(conn, row["methodology_hash"])
    return _point(row["score"], doc.get("Z"), doc.get("z"), [] if known is None else known[1], count)


def _difference(left: _Point, right: _Point, ids: list[str]) -> Effect:
    pillars = []
    for index, pid in enumerate(ids):
        a, b = left.contribution[index], right.contribution[index]
        pillars.append(
            PillarEffect(
                id=pid,
                z_change=left.z[index] - right.z[index],
                contribution_change=None if a is None or b is None else a - b,
            )
        )
    return Effect(score_change=left.score - right.score, Z_change=left.Z - right.Z, pillars=pillars)


def _previous_month(period: str) -> str:
    year, month = int(period[:4]), int(period[5:7])
    year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return f"{year:04d}-{month:02d}"


def _comparison_row(conn: sqlite3.Connection, req: ExplainRequest, row: Mapping[str, Any]) -> dict[str, Any]:
    """The print to compare with: a print id, a period, or by default the previous month (K150)."""
    vs = req.vs
    if vs is not None and "-" not in vs:  # a print id
        rows = reader._dicts(conn.execute("SELECT * FROM print WHERE print_id = ?", (int(vs),)))
        found = rows[0] if rows else None
    else:
        found = _pick(conn, _previous_month(row["ref_period"]) if vs is None else vs, None)
    if found is None:
        raise GliError("no_print_yet")
    return found


def explain(ops: Ops, req: ExplainRequest) -> ExplainView:
    """Why a print moved: the data effect and the revision effect against a comparison print (S15, D-06)."""
    with ops.reader() as conn:
        row = _pick(conn, req.period, req.kind)
        if row is None:
            raise GliError("no_print_yet")
        vs_row = _comparison_row(conn, req, row)
        known = readops.methodology_weights(conn, row["methodology_hash"])
        ids = [str(p) for p in readops.PILLAR_NAMES] if known is None else list(known[0])
        weights = [] if known is None else known[1]
        a = _stored_point(conn, row, len(ids))
        c = _stored_point(conn, vs_row, len(ids))
        changed = row["methodology_hash"] != vs_row["methodology_hash"]
        data_effect = revision_effect = None
        note: str | None = None
        if a is None or c is None:
            note = MISSING_VALUES_NOTE
        else:
            params = prints.load_params(conn, row["methodology_hash"])
            try:
                result = prints.compute(
                    conn,
                    params,
                    row["methodology_hash"],
                    kind=vs_row["kind"],
                    ref_period=vs_row["ref_period"],
                    spec=prints.spec_of(row),
                )
            except ValueError:
                result = None
                note = EXPLAIN_NOT_COMPUTABLE
            if result is not None:
                core = result.core
                b = _point(core.get("score"), core.get("Z"), core.get("z"), weights, len(ids))
                if b is None:
                    note = MISSING_VALUES_NOTE
                else:
                    data_effect = _difference(a, b, ids)
                    revision_effect = _difference(b, c, ids)
                    if changed:
                        note = METHODOLOGY_CHANGED_NOTE
        return ExplainView(
            period=row["ref_period"],
            kind=row["kind"],
            print_id=int(row["print_id"]),
            vs_period=vs_row["ref_period"],
            vs_kind=vs_row["kind"],
            vs_print_id=int(vs_row["print_id"]),
            score=float(row["score"]),
            vs_score=float(vs_row["score"]),
            score_change=float(row["score"]) - float(vs_row["score"]),
            data_effect=data_effect,
            revision_effect=revision_effect,
            decomposition_note=note,
            methodology_changed=changed,
        )


__all__ = ["explain", "recompute"]
