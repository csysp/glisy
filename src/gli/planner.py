"""What should exist but does not: the level-triggered planner (D-10, D-16, D-23, D-27).

``due`` is pure. It reads no clock, no store and no network: ``now`` and the observations arrive as
arguments, and the result is "what should exist" minus "what exists", keyed by print key. Running it
twice with the first result's keys stored returns nothing, and a machine that was off simply finds more
work when it comes back (catch-up on boot is this function, not a separate mechanism).

Rules (research section 2, CONTEXT D-10, D-23):

* Preliminary(M) is due when M is complete as of now under the publication rules, or once the backstop
  (the first Monday of M+2) is reached, when it is published degraded with the missing inputs carried;
* Final(M) is due when Preliminary(M) is stored (or planned in this same call) and Preliminary(M+1) is
  too, or once the Final backstop (the first Monday of M+3, assumption A4) is reached;
* Flash(M) is due from the first Monday of M+1 while Preliminary(M) is absent, M is not complete and the
  New York date is still in M+1;
* one nowcast for the current ISO week from Monday 08:25 New York time, with its true as-of date and a
  ``late`` flag when it is not Monday; a past week is never back-filled.

The date tests for the Flash and the backstops compare New York calendar dates; only the nowcast waits
for 08:25.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd

from gli import kinds
from gli.core import calendar, modes

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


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


class _Observed:
    """The per-series dates of an observation frame, read once, for the completeness test of any month."""

    def __init__(self, obs: pd.DataFrame, params: dict[str, Any]) -> None:
        by_series = {sid: group for sid, group in obs[["series_id", "obs_date"]].groupby("series_id")}

        def dates(series_id: str) -> list[str]:
            sub = by_series.get(series_id)
            return [] if sub is None else sorted(sub["obs_date"].tolist())

        self.start: str = params["calendar"]["inputs_start"]
        self.native_months: dict[str, set[str]] = {}
        self.avg: dict[str, tuple[set[str], str, str]] = {}
        for name, spec in params["inputs"].items():
            listed = dates(spec["series_id"])
            if spec["agg"] == "native":
                self.native_months[name] = {d[:7] for d in listed}
            else:
                self.avg[name] = (set(listed), listed[-1] if listed else "", spec["observation_weekday"])
        self.member_latest: dict[str, str] = {}
        for member in params["dollar_index"]["members"]:
            listed = dates(member["series_id"])
            self.member_latest[member["series_id"]] = listed[-1] if listed else ""

    def complete(self, month: str) -> bool:
        """The per-month predicate of ``pipeline.last_complete_month`` (months before inputs_start are not complete)."""
        if month < self.start:
            return False
        if not all(month in months for months in self.native_months.values()):
            return False
        last = calendar.last_day(month)
        for have, newest, weekday in self.avg.values():
            target = _WEEKDAYS[weekday]
            day = last
            while day.weekday() != target:
                day -= timedelta(days=1)
            if not (newest > last.isoformat() or day.isoformat() in have):
                return False
        return all(newest > last.isoformat() for newest in self.member_latest.values())


def is_complete(obs: pd.DataFrame, params: dict[str, Any], month: str) -> bool:
    """Whether ``month`` is complete in ``obs`` (the long frame the store snapshot returns).

    Every native input has a value in the month, every avg input has an observation dated after the month
    or on the month's last occurrence of its observation weekday, and every dollar-index member has an
    observation dated after the month. This is the loop body of ``gli.core.pipeline.last_complete_month``
    lifted to one month; the greatest month it accepts is the one that function returns.
    """
    return _Observed(obs, params).complete(month)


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
    reference month the service publishes live (never earlier than the month after the backfill).
    Nothing before ``first_ref`` is planned. Every item carries the New York date of ``now`` as its
    as-of date.
    """
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be an aware datetime")
    asof = now.astimezone(calendar.NEW_YORK).date()
    asof_month = calendar.month_of(asof)
    seen = _Observed(modes.pseudo_real_time(obs, params, asof), params)
    planned: set[str] = set()
    official: list[WorkItem] = []

    def have(key: str) -> bool:
        return key in existing_keys or key in planned

    def item(kind: str, ref: str, key: str, reason: str, *, late: bool = False) -> WorkItem:
        return WorkItem(kind, kinds.COMPUTE_KIND[kind], ref, asof, key, late, reason)

    # Preliminary and Final, ascending by reference month; an official print needs its month to have ended.
    month = first_ref
    last_official = calendar.month_add(asof_month, -1)
    while month <= last_official:
        p_key = kinds.print_key("preliminary", month)
        if not have(p_key):
            if seen.complete(month):
                planned.add(p_key)
                official.append(item("preliminary", month, p_key, "complete"))
            elif asof >= calendar.preliminary_backstop(month):
                planned.add(p_key)
                official.append(item("preliminary", month, p_key, "backstop"))
        month = calendar.month_add(month, 1)

    # Final(M) needs Preliminary(M) and then Preliminary(M+1) or the backstop; M+1 is looked up in the same set,
    # so a catch-up that plans both Preliminaries plans the Final of the earlier month too.
    finals: list[WorkItem] = []
    month = first_ref
    while month <= last_official:
        f_key = kinds.print_key("final", month)
        if not have(f_key) and have(kinds.print_key("preliminary", month)):
            if asof >= calendar.final_backstop(month):
                finals.append(item("final", month, f_key, "backstop"))
            elif have(kinds.print_key("preliminary", calendar.month_add(month, 1))):
                finals.append(item("final", month, f_key, "next_preliminary"))
        month = calendar.month_add(month, 1)

    ordered = sorted(official + finals, key=lambda w: (w.ref_period, kinds.OFFICIAL_KINDS.index(w.kind)))
    items: list[WorkItem] = list(ordered)

    # Flash(M): only for the month before the as-of month, from the first Monday of the as-of month.
    flash_ref = calendar.month_add(asof_month, -1)
    flash_key = kinds.print_key("flash", flash_ref)
    if (
        flash_ref >= first_ref
        and asof >= calendar.first_monday(asof_month)
        and not have(flash_key)
        and not have(kinds.print_key("preliminary", flash_ref))
        and not seen.complete(flash_ref)
    ):
        items.append(item("flash", flash_ref, flash_key, "flash"))

    # The nowcast of the current ISO week, from its Monday 08:25 New York time.
    monday = calendar.week_monday(asof)
    nowcast_key = kinds.print_key("nowcast", asof_month, iso_week=calendar.iso_week_key(asof))
    if now >= calendar.nowcast_release(monday) and not have(nowcast_key) and asof_month >= first_ref:
        items.append(item("nowcast", asof_month, nowcast_key, "weekly", late=asof != monday))
    return items


__all__ = ["WorkItem", "due", "is_complete"]
