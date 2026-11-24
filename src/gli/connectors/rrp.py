"""Overnight reverse repo (ON RRP) as a Wednesday stock, built from NY Fed operations.

Construction rule (D-24, recorded as K40): keep operations whose ``operationType`` is
"Reverse Repo" and whose ``term`` is "Overnight" (Repo rows and Term rows are
dropped). The stock on day ``d`` is the sum of ``totalAmtAccepted`` over the kept
operations with ``operationDate <= d < maturityDate``, in whole US dollars, so a
Friday operation maturing on Monday is outstanding on Saturday and Sunday, two
operations on one date add up, and a day with nothing outstanding is 0. The monthly
value (computed by the formula, not here) is the average of the Wednesday stocks in
the month. The operation-day totals (``opday_totals``) are the "average over
operation days" reading, reported as a variant.

Pure functions: no file or network access. Ported unchanged in behaviour from
``research/phase1/liqio/rrp.py`` (D-06); ``tests/service/test_svc_parsers.py`` proves the two
copies equal on the recorded NY Fed history and that the stocks reproduce the golden input.
"""

from __future__ import annotations

import datetime as dt

REVERSE_REPO = "Reverse Repo"
OVERNIGHT = "Overnight"
WEDNESDAY = 2  # datetime.date.weekday()


def overnight_reverse_repo(ops):
    """Operations with operationType "Reverse Repo" and term "Overnight"."""
    return [
        op
        for op in ops
        if op.get("operationType") == REVERSE_REPO and op.get("term") == OVERNIGHT
    ]


def _amount(op):
    value = op.get("totalAmtAccepted")
    if isinstance(value, bool):
        raise ValueError(f"operation {op.get('operationId')!r}: totalAmtAccepted is a bool")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value == int(value):
        return int(value)
    raise ValueError(
        f"operation {op.get('operationId')!r}: totalAmtAccepted {value!r} is not whole dollars"
    )


def _parsed(ops):
    """``[(operation_date, maturity_date, dollars)]`` for already filtered operations."""
    out = []
    for op in ops:
        try:
            start = dt.date.fromisoformat(op["operationDate"])
            end = dt.date.fromisoformat(op["maturityDate"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"operation {op.get('operationId')!r}: bad dates") from exc
        out.append((start, end, _amount(op)))
    return out


def _day(value):
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(value)


def stock_on(ops, day):
    """Whole dollars outstanding on ``day`` (ISO string or date) from filtered ``ops``."""
    d = _day(day)
    return sum(amount for start, end, amount in _parsed(ops) if start <= d < end)


def wednesday_stocks(ops, start, end):
    """``[(date_iso, int_dollars)]`` for every Wednesday from ``start`` to ``end``.

    From the first Wednesday on or after ``start`` to the last Wednesday on or before
    ``end``; ``ops`` are the already filtered overnight operations.
    """
    first, last = _day(start), _day(end)
    first += dt.timedelta(days=(WEDNESDAY - first.weekday()) % 7)
    parsed = _parsed(ops)
    out = []
    d = first
    while d <= last:
        out.append((d.isoformat(), sum(a for s, e, a in parsed if s <= d < e)))
        d += dt.timedelta(days=7)
    return out


def opday_totals(ops):
    """``{operationDate: dollars}``: overnight ``totalAmtAccepted`` summed per operation date.

    Only dates with at least one overnight operation appear. Accepts unfiltered
    operations and applies the overnight filter itself.
    """
    totals: dict[str, int] = {}
    for op in overnight_reverse_repo(ops):
        date = op["operationDate"]
        totals[date] = totals.get(date, 0) + _amount(op)
    return dict(sorted(totals.items()))
