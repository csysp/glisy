"""Constant-FX ``k`` values for the GLI v1.0 methodology file (D-11, D-29, K38 S4).

Run with:  uv run --group research python -I research/phase1/compute_k.py

``k`` is the arithmetic mean over calendar 2025 of the daily US-dollar value of one
unit of the currency, from the committed H.10 inputs files:

* EUR: ``DEXUSEU`` (``usd_per_foreign``), the rate as published;
* JPY: ``DEXJPUS`` (``foreign_per_usd``), the value is ``1 / rate``;
* CNY: ``DEXCHUS`` (``foreign_per_usd``), the value is ``1 / rate``.

Empty days are not in the inputs files (they were skipped, never filled), so every
observation dated 2025-01-01 to 2025-12-31 counts once. The sum is ``math.fsum`` so the
result does not depend on summation order. ``reciprocal_of_mean`` is the alternative of
D-29 (one over the mean rate for the two ``foreign_per_usd`` series; equal to the value
for EUR): a note in the methodology file, not a variant.

The numbers are printed with ``repr`` and nothing is rounded. Research tooling, not the
``gli`` package (K36); no network.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from liqio import inputs  # noqa: E402

REPO = _HERE.parent.parent
INPUTS_DIR = "research/phase1/inputs"
YEAR_FIRST = "2025-01-01"
YEAR_LAST = "2025-12-31"

# currency -> (series id, quote). The quote says how the published rate becomes a
# US-dollar value of one unit of the currency.
K_SERIES = {
    "EUR": ("DEXUSEU", "usd_per_foreign"),
    "JPY": ("DEXJPUS", "foreign_per_usd"),
    "CNY": ("DEXCHUS", "foreign_per_usd"),
}


def _directory(directory) -> Path:
    path = Path(directory)
    return path if path.is_absolute() else REPO / path


def compute_k(directory=INPUTS_DIR) -> dict:
    """Return ``{currency: {value, series, quote, first_date, last_date, count, reciprocal_of_mean}}``."""
    base = _directory(directory)
    result = {}
    for currency, (series_id, quote) in K_SERIES.items():
        rows = [
            (obs_date, float(text))
            for obs_date, text in inputs.read_series(series_id, directory=base)
            if YEAR_FIRST <= obs_date <= YEAR_LAST
        ]
        if not rows:
            raise ValueError(f"{series_id}: no observation in calendar 2025")
        rates = [rate for _, rate in rows]
        if any(not math.isfinite(rate) or rate <= 0.0 for rate in rates):
            raise ValueError(f"{series_id}: a 2025 rate is not a positive finite number")
        count = len(rates)
        if quote == "usd_per_foreign":
            values = rates
            reciprocal_of_mean = math.fsum(rates) / count
        elif quote == "foreign_per_usd":
            values = [1.0 / rate for rate in rates]
            reciprocal_of_mean = 1.0 / (math.fsum(rates) / count)
        else:  # pragma: no cover - the table above is closed
            raise ValueError(f"unknown quote {quote!r}")
        result[currency] = {
            "value": math.fsum(values) / count,
            "series": series_id,
            "quote": quote,
            "first_date": rows[0][0],
            "last_date": rows[-1][0],
            "count": count,
            "reciprocal_of_mean": reciprocal_of_mean,
        }
    return result


def main() -> int:
    for currency, entry in compute_k().items():
        print(
            f"{currency} k={entry['value']!r} series={entry['series']} quote={entry['quote']} "
            f"first={entry['first_date']} last={entry['last_date']} count={entry['count']} "
            f"reciprocal_of_mean={entry['reciprocal_of_mean']!r}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
