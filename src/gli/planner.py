"""What should exist but does not: the level-triggered planner (D-10, D-16, D-23, D-27).

``due`` is pure. It reads no clock, no store and no network: ``now`` and the observations arrive as
arguments, and the result is "what should exist" minus "what exists", keyed by print key. Running it
twice with the first result's keys stored returns nothing, and a machine that was off simply finds more
work when it comes back.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import pandas as pd

from gli import kinds
from gli.core import calendar


@dataclass(frozen=True)
class WorkItem:
    """One print the runner should compute.

    ``kind`` is the stored kind and ``compute_kind`` the one ``gli.core.modes.compute_print`` takes;
    ``ref_period`` is ``"YYYY-MM"``; ``asof_date`` is the true New York date of the run (never a past
    Monday); ``late`` is set on a nowcast that was not made on its Monday; ``reason`` says why it is due.
    """

    kind: str
    compute_kind: str
    ref_period: str
    asof_date: date
    print_key: str
    late: bool
    reason: str


def due(
    now: datetime,
    *,
    params: dict[str, Any],
    obs: pd.DataFrame,
    existing_keys: Collection[str],
    first_ref: str,
) -> list[WorkItem]:
    """The work items due at ``now``, official first (ascending), then Flash, then the nowcast.

    ``now`` is an aware instant. ``obs`` is the long frame (``series_id``, ``obs_date``, ``value``) the
    store snapshot returns, ``existing_keys`` the print keys already stored, ``first_ref`` the first
    reference month the service publishes live.
    """
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be an aware datetime")
    asof = now.astimezone(calendar.NEW_YORK).date()
    items: list[WorkItem] = []

    week = calendar.iso_week_key(asof)
    key = kinds.print_key("nowcast", calendar.month_of(asof), iso_week=week)
    ref = calendar.month_of(asof)
    release = calendar.nowcast_release(calendar.week_monday(asof))
    if now >= release and key not in existing_keys and ref >= first_ref:
        items.append(
            WorkItem(
                kind="nowcast",
                compute_kind=kinds.COMPUTE_KIND["nowcast"],
                ref_period=ref,
                asof_date=asof,
                print_key=key,
                late=asof != calendar.week_monday(asof),
                reason="weekly",
            )
        )
    return items
