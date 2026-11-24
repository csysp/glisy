"""The one tolerant comparator for every golden and test comparison (D-19, V-12).

Ported unchanged from the frozen research copy (research/phase1/liqindex) per D-06; the
research copy and tests/oracle are the independent checks of this code.

Floats compare with ``abs(a - b) <= ABS_TOL + REL_TOL * abs(b)`` (``b`` is the reference
value); two missing values are equal, one missing is not. Bands and flags compare exactly.
The one-decimal headline compares exactly except within ``BOUNDARY_TOL`` of a rounding
boundary, where another architecture may round to the other side.

Pure: no file, network or clock access.
"""

from __future__ import annotations

from decimal import ROUND_FLOOR, Decimal

import numpy as np
import pandas as pd

from .stages import display_score

REL_TOL = 1e-9
ABS_TOL = 1e-12
BOUNDARY_TOL = 1e-9

_MISSING = object()
_TENTH = Decimal("0.1")


def _is_missing(value) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return True
    return isinstance(value, (float, np.floating)) and bool(np.isnan(value))


def close(a, b, *, rel=REL_TOL, abs_=ABS_TOL) -> bool:
    """``a`` equals ``b`` within ``abs_ + rel * abs(b)``; both missing is equal, one missing is not."""
    a_missing, b_missing = _is_missing(a), _is_missing(b)
    if a_missing or b_missing:
        return a_missing and b_missing
    return abs(a - b) <= abs_ + rel * abs(b)


def _exact(a, b) -> bool:
    a_missing, b_missing = _is_missing(a), _is_missing(b)
    if a_missing or b_missing:
        return a_missing and b_missing
    return bool(a == b)


def compare_rows(expected, actual, *, exact_keys, float_keys):
    """Differences between two mappings as ``"<key>: expected <e> got <a>"`` strings.

    ``exact_keys`` (bands, flags, display text) must be equal; ``float_keys`` must be
    ``close``. A key absent from ``actual`` counts as missing.
    """
    problems = []
    for keys, same in ((exact_keys, _exact), (float_keys, close)):
        for key in keys:
            e = expected.get(key, _MISSING)
            a = actual.get(key, _MISSING)
            e = None if e is _MISSING else e
            if a is _MISSING:
                problems.append(f"{key}: expected {e} got <missing>")
            elif not same(e, a):
                problems.append(f"{key}: expected {e} got {a}")
    return problems


def display_equal(expected_display, actual_score) -> bool:
    """The one-decimal headline text equals the display of ``actual_score``.

    Exact, except that within ``BOUNDARY_TOL`` of a rounding boundary (``xx.x5``) either
    side's text is accepted.
    """
    if _is_missing(actual_score):
        return expected_display is None
    if expected_display is None:
        return False
    if display_score(actual_score) == expected_display:
        return True
    value = Decimal(repr(float(actual_score)))
    tenths = int((value * 10).to_integral_value(rounding=ROUND_FLOOR))
    for k in (tenths - 1, tenths):  # boundary (k + 0.5) / 10 sits between k / 10 and (k + 1) / 10
        boundary = (Decimal(k) + Decimal("0.5")) / 10
        if abs(value - boundary) <= Decimal(repr(BOUNDARY_TOL)):
            sides = {str((Decimal(k) / 10).quantize(_TENTH)), str((Decimal(k + 1) / 10).quantize(_TENTH))}
            return expected_display in sides
    return False
