"""Handlers of the explain and recompute operations (D-06, RA-1, DECISIONS K150, semantics S15).

Both are synchronous functions ``handler(ops, request) -> response`` registered in ``gli.operations``
(heavy operations: a recomputation takes about half a second, so ``Ops`` lets two run at once). Every
number comes from the one formula, ``prints.compute``, on a stored snapshot; nothing here re-implements
it and nothing is written: the connection is the read-only one ``Ops.reader`` hands out
(``query_only``) and ``prints.store`` is never called. A request value that cannot be used answers
``bad_request`` naming the field; an explicit period or print id with no print answers ``no_print_yet``.

``recompute`` applies what-if pillar weights to a stored print's own snapshot and methodology. With the
stored base weights it reproduces the stored print. The answer says it is not stored.
"""

from __future__ import annotations

import copy
import math
import sqlite3
from typing import TYPE_CHECKING, Any

from gli import prints, readops
from gli.errors import GliError
from gli.models import RecomputeOutcome, RecomputeRequest, RecomputeView
from gli.opsread import KIND_PREFERENCE, _newest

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


__all__ = ["recompute"]
