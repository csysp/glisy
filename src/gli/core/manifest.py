"""Consumed series and per-series digests of a print's canonical inputs (D-02, pure).

A print's inputs hash covers the whole canonical text (``modes.inputs_canonical``). The store
links a print to its inputs one series at a time: for every consumed series, the number of rows,
the first and last observation date and a digest of that series' ``[[date, repr(value)]]`` list.
A print for GLI v1.0 consumes 16 series when official (the 10 inputs and the 6 H.10 members of the
synthetic dollar index that are not inputs) and 22 when flash or nowcast (plus the 6 ECB reference
rates); the counts come from the methodology, never from this module.
"""

from __future__ import annotations

import hashlib
import json

from . import modes


def consumed_ids(params, kind) -> list[str]:
    """The sorted series ids a print of ``kind`` consumes (the keys of the canonical text's ``series``)."""
    if kind not in modes.KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    return modes._consumed_ids(params, kind)


def _series_digest(pairs) -> str:
    text = json.dumps(pairs, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def series_digests(canonical: str) -> list[dict]:
    """One row per consumed series of ``canonical``, sorted by series id.

    Keys: ``series_id``, ``n_rows``, ``first_obs``, ``last_obs`` (None for an empty series) and
    ``digest``, the SHA-256 of the compact JSON of the series' ``[[date, repr]]`` list. Changing
    any one value changes that series' digest and no other.
    """
    series = json.loads(canonical)["series"]
    rows = []
    for series_id in sorted(series):
        pairs = series[series_id]
        rows.append(
            {
                "series_id": series_id,
                "n_rows": len(pairs),
                "first_obs": pairs[0][0] if pairs else None,
                "last_obs": pairs[-1][0] if pairs else None,
                "digest": _series_digest(pairs),
            }
        )
    return rows
