"""Refresh every context series in one go: one store, one polite client (K176, K180).

The caller holds the single-run lock (this function takes none), and nothing here is read by
the index: the S&P 500 and Nasdaq Composite daily closes (FRED) and the EURO STOXX 50 monthly
average (ECB data API) go to the context store only. The one client is allowed exactly the two
hosts of those sources. A series that fails or is quarantined does not stop the others, and an
unexpected exception for one series becomes a failed ``Outcome`` with code
``fault:<ExceptionType>`` (the type name only).
"""

from __future__ import annotations

from typing import Any

from gli.config import Settings
from gli.context import ecb_context, fred_context, store
from gli.context.fred_context import SERIES, Outcome
from gli.httpclient import PoliteClient

ALLOWED_HOSTS = fred_context.ALLOWED_HOSTS | ecb_context.ALLOWED_HOSTS


def refresh_all(settings: Settings, ctx: Any, *, force: bool = False) -> list[Outcome]:
    """One ``Outcome`` per series key, in registry order; at most one fetch per UTC day unless ``force``."""
    now = ctx.now()
    conn = store.open_writer(
        store.context_path(settings.db_path), allow_below_floor=settings.allow_old_sqlite
    )
    outcomes: list[Outcome] = []
    try:
        with PoliteClient(
            ctx.transport,
            allowed_hosts=ALLOWED_HOSTS,
            pause_s=settings.pause_s,
            sleep=ctx.sleep,
            monotonic=ctx.monotonic,
            now=ctx.now,
        ) as client:
            for key in SERIES:
                try:
                    outcomes.append(fred_context.refresh_series(conn, client, key, now=now, force=force))
                except Exception as exc:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    outcomes.append(Outcome(key, "failed", code=f"fault:{type(exc).__name__}"))
            for key in ecb_context.SERIES:
                try:
                    outcomes.append(ecb_context.refresh_series(conn, client, key, now=now, force=force))
                except Exception as exc:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    outcomes.append(Outcome(key, "failed", code=f"fault:{type(exc).__name__}"))
    finally:
        conn.close()
    return outcomes
