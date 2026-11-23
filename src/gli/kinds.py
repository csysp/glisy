"""Stored print kinds, print keys and the backfill basis, defined once (D-07, D-09, D-27, D-31).

The four stored kinds are the brief's words. The compute kinds are the three the ported core knows
(``gli.core.modes.KINDS``); the mapping between them lives here and nowhere else. A print key is the
idempotency key of a print: the canonical bytes of an official print include the as-of date, so the
inputs hash changes from day to day and cannot stand in for it (K62, D-27).
"""

from __future__ import annotations

from collections.abc import Sequence

STORED_KINDS = ("nowcast", "flash", "preliminary", "final")
OFFICIAL_KINDS = ("preliminary", "final")
COMPUTE_KIND = {
    "nowcast": "nowcast",
    "flash": "flash",
    "preliminary": "official",
    "final": "official",
}
ORIGINS = ("live", "backfill")

# One constant for the vintage basis of the backfilled history, as text and as the stored code (D-07).
BACKFILL_BASIS_TEXT = "US history from ALFRED vintages; other sources start vintages at first fetch"
BACKFILL_BASIS_CODE = "us_pit+others_first_fetch"


def print_key(kind: str, ref_period: str, *, iso_week: str | None = None, revision: int = 0) -> str:
    """The unique key of a print.

    ``nowcast:<ISO week>``, ``flash:<M>``, ``preliminary:<M>:<revision>`` and ``final:<M>:<revision>``.
    A nowcast needs its ISO week (``"YYYY-Www"``) and ignores ``ref_period``; only the official kinds
    carry a revision, and a non-zero revision on a nowcast or Flash is refused.
    """
    if kind not in STORED_KINDS:
        raise ValueError(f"unknown stored kind {kind!r} (expected one of {', '.join(STORED_KINDS)})")
    if kind in OFFICIAL_KINDS:
        return f"{kind}:{ref_period}:{revision}"
    if revision != 0:
        raise ValueError(f"{kind} prints have no revision (got {revision})")
    if kind == "nowcast":
        if not iso_week:
            raise ValueError("a nowcast key needs its ISO week")
        return f"nowcast:{iso_week}"
    return f"flash:{ref_period}"


def confirmed_regime(official_bands: Sequence[str]) -> str | None:
    """The band the index is confirmed in, derived on read (D6, D-09); never stored in a print.

    ``official_bands`` holds the band of each official print in order of reference month, oldest first.
    A regime needs two consecutive official prints in the same band: the band of the latest print is
    returned when the two latest prints share it, otherwise None (the latest band is still unconfirmed,
    or there are fewer than two official prints).
    """
    if len(official_bands) < 2:
        return None
    latest, previous = official_bands[-1], official_bands[-2]
    return latest if latest == previous else None
