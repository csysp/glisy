"""The one outbound webhook: generic JSON events with an optional signature (D-03, D-04, RO-2).

Events are ``monday_update`` (one per live print a run newly stored, K155), ``failure`` and
``heartbeat``. The mapping from run status follows DECISIONS K149: ok gives a heartbeat, partial
gives a failure carrying the failed connector codes and a heartbeat, failed gives a failure.
A run that raised is reported by :func:`notify_run_fault`, carrying only the exception type.

The target URL and the secret are ``Secret`` values read from the environment (see
``gli.config``); neither is ever logged, returned or placed in a body. Delivery is best effort:
at most three attempts (2 s, then 4 s, ``Retry-After`` capped at 60 s), no retry of other 4xx,
no redirect followed, response bodies never read, and nothing ever raises out of this module.
Exceptions become codes outside the request call because their text embeds the URL.

The body holds structured fields only. Connector ``detail`` strings and any other text that
came from a data source are never copied into an event (T-5-13).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import logging
import re
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

import httpx2
from pydantic import BaseModel, Field

from gli import disclaimer, httpclient
from gli.cli import Context
from gli.config import Settings
from gli.redact import Secret, install_log_redaction
from gli.runner import RunReport
from gli.store import open_reader

EVENTS = ("monday_update", "failure", "heartbeat")
TIMEOUT_S = 10.0
SIGNATURE_PREFIX = "sha256="

log = logging.getLogger("gli.webhook")

_CODE_SAFE = re.compile(r"[A-Za-z0-9_]{1,64}")


class Freshness(BaseModel):
    fresh_weight_share: float | None = None
    stale: list[str] = Field(default_factory=list)
    carried: list[str] = Field(default_factory=list)
    max_input_age_days: int | None = None


class WebhookEvent(BaseModel):
    event: str
    event_id: str
    sent_at: str
    run_id: int | None = None
    run_status: str | None = None
    period: str | None = None
    status: str | None = None  # the print kind: nowcast, flash, preliminary or final
    print_id: int | None = None
    score: float | None = None
    display: str | None = None
    band: str | None = None
    degraded: bool | None = None
    freshness: Freshness | None = None
    failure_codes: list[str] = Field(default_factory=list)
    methodology_hash: str | None = None
    inputs_hash: str | None = None
    disclaimer: str = disclaimer.STANDING_LINE


def _stamp(now: dt.datetime) -> str:
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.UTC)
    return now.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def event_id(event: str, run_id: int | None, status: str | None, period: str | None, *, sent_at: str = "") -> str:
    """SHA-256 hex of ``event|run_id|status|period``; receivers de-duplicate on it.

    An event with no run id (a fault) also carries its timestamp, so two faults never collide.
    """
    parts = [event, "" if run_id is None else str(run_id), status or "", period or ""]
    if run_id is None:
        parts.append(sent_at)
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def _freshness(row: Mapping[str, Any], doc: Mapping[str, Any]) -> Freshness:
    def names(key: str) -> list[str]:
        value = doc.get(key)
        return [str(v) for v in value] if isinstance(value, list) else []

    share = row.get("fresh_weight_share")
    ages = doc.get("ages")
    numbers = [int(v) for v in ages.values() if isinstance(v, (int, float)) and not isinstance(v, bool)] if isinstance(ages, dict) else []
    return Freshness(
        fresh_weight_share=None if share is None else float(share),
        stale=names("stale"),
        carried=names("carried"),
        max_input_age_days=max(numbers) if numbers else None,
    )


def _result_doc(row: Mapping[str, Any]) -> dict[str, Any]:
    try:
        doc = json.loads(row["result_json"])
    except (KeyError, TypeError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _monday_update(report: RunReport, stored, row: Mapping[str, Any] | None, sent_at: str) -> WebhookEvent:
    base = {
        "event": "monday_update",
        "event_id": event_id("monday_update", report.run_id, stored.kind, stored.ref_period),
        "sent_at": sent_at,
        "run_id": report.run_id,
        "run_status": report.status,
        "period": stored.ref_period,
        "status": stored.kind,
        "print_id": stored.print_id,
        "degraded": stored.degraded,
    }
    if row is None:
        return WebhookEvent(**base)
    doc = _result_doc(row)
    display = doc.get("display")
    base.update(
        {
            "score": float(row["score"]),
            "display": display if isinstance(display, str) else None,
            "band": row["band"],
            "degraded": bool(row["degraded"]),
            "freshness": _freshness(row, doc),
            "methodology_hash": row["methodology_hash"],
            "inputs_hash": row["inputs_hash"],
        }
    )
    return WebhookEvent(**base)


def events_for(report: RunReport, rows: Mapping[int, Mapping[str, Any]], *, now: dt.datetime) -> list[WebhookEvent]:
    """The events for one run report (pure). ``rows`` maps print_id to the stored print row.

    One ``monday_update`` per stored print, then ``failure`` when the run is partial or failed
    (codes are ``<connector>:<status>``, never connector detail text), then ``heartbeat`` when
    the run is ok or partial (K149).
    """
    sent_at = _stamp(now)
    events = [_monday_update(report, stored, rows.get(stored.print_id), sent_at) for stored in report.prints_stored]
    if report.status in ("partial", "failed"):
        codes = [f"{c.name}:{c.status}" for c in report.connectors if c.status == "failed"]
        if not codes:
            codes = [f"run:{report.status}"]
        events.append(
            WebhookEvent(
                event="failure",
                event_id=event_id("failure", report.run_id, None, None),
                sent_at=sent_at,
                run_id=report.run_id,
                run_status=report.status,
                failure_codes=codes,
            )
        )
    if report.status in ("ok", "partial"):
        events.append(
            WebhookEvent(
                event="heartbeat",
                event_id=event_id("heartbeat", report.run_id, None, None),
                sent_at=sent_at,
                run_id=report.run_id,
                run_status=report.status,
            )
        )
    return events


def sign(secret: Secret | str, timestamp: str, body: bytes) -> str:
    """``sha256=`` plus the HMAC-SHA256 of ``timestamp``, a dot and the raw body."""
    key = secret.reveal() if isinstance(secret, Secret) else secret
    digest = hmac.new(key.encode("utf-8"), timestamp.encode("utf-8") + b"." + body, hashlib.sha256)
    return SIGNATURE_PREFIX + digest.hexdigest()


def _headers(event: WebhookEvent, body: bytes, settings: Settings) -> dict[str, str] | None:
    headers = {
        "Content-Type": "application/json",
        "User-Agent": httpclient.USER_AGENT,
        "X-GLI-Event": event.event,
        "X-GLI-Timestamp": event.sent_at,
    }
    if settings.webhook_auth == "bearer":
        if settings.webhook_secret is None:
            return None
        headers["Authorization"] = "Bearer " + settings.webhook_secret.reveal()
    elif settings.webhook_auth == "hmac":
        if settings.webhook_secret is None:
            return None
        headers["X-GLI-Signature"] = sign(settings.webhook_secret, event.sent_at, body)
    return headers


def _attempt(client: httpx2.Client, url: str, body: bytes, headers: Mapping[str, str]) -> tuple[str, Any, str | None]:
    """One POST. Returns ("status", code, retry_after) or ("error", type name, None).

    The exception is caught here and reduced to its type name: its text embeds the URL.
    """
    try:
        request = client.build_request("POST", url, content=body, headers=dict(headers))
        response = client.send(request, stream=True)
        try:
            return "status", int(response.status_code), response.headers.get("retry-after")
        finally:
            response.close()
    except (httpx2.TimeoutException, httpx2.TransportError) as exc:
        return "error", type(exc).__name__, None
    except Exception as exc:  # noqa: BLE001 - anything else is a code, never raised or logged with text
        return "fatal", type(exc).__name__, None


def send(event: WebhookEvent, settings: Settings, ctx: Context) -> str:
    """Deliver one event; returns a code and never raises.

    Codes: ``delivered``, ``redirect_refused``, ``rejected_<status>``, ``gave_up_<status>``,
    ``failed_<ExceptionType>``, ``not_configured``.
    """
    if settings.webhook_url is None:
        return "not_configured"
    install_log_redaction()
    try:
        body = event.model_dump_json().encode("utf-8")
        headers = _headers(event, body, settings)
        if headers is None:
            return "not_configured"
        url = settings.webhook_url.reveal()
        code = "failed_Unknown"
        with httpx2.Client(transport=ctx.transport, follow_redirects=False, timeout=TIMEOUT_S) as client:
            for attempt in range(1, httpclient.ATTEMPTS + 1):
                kind, value, retry_after = _attempt(client, url, body, headers)
                if kind == "fatal":
                    return f"failed_{value}"
                if kind == "status":
                    status = value
                    if 200 <= status < 300:
                        return "delivered"
                    if 300 <= status < 400:
                        return "redirect_refused"
                    if status not in httpclient.RETRY_STATUS:
                        return f"rejected_{status}"
                    code = f"gave_up_{status}"
                else:
                    code = f"failed_{value}"
                if attempt < httpclient.ATTEMPTS:
                    ctx.sleep(httpclient.wait_seconds(attempt, retry_after))
        return code
    except Exception as exc:  # noqa: BLE001 - the sender never raises
        return f"failed_{type(exc).__name__}"


def _log_code(event: WebhookEvent, code: str) -> None:
    log.info("webhook %s: %s", event.event, code)


def _rows_for(report: RunReport, settings: Settings) -> dict[int, dict[str, Any]]:
    """The stored print rows named by the report; empty when the store cannot be read."""
    if not report.prints_stored:
        return {}
    rows: dict[int, dict[str, Any]] = {}
    try:
        conn = open_reader(settings.db_path)
    except (OSError, sqlite3.Error):
        return {}
    try:
        conn.row_factory = sqlite3.Row
        for stored in report.prints_stored:
            found = conn.execute("SELECT * FROM print WHERE print_id = ?", (stored.print_id,)).fetchone()
            if found is not None:
                rows[stored.print_id] = dict(found)
    except sqlite3.Error:
        return {}
    finally:
        conn.close()
    return rows


def _deliver(events: Sequence[WebhookEvent], settings: Settings, ctx: Context) -> list[str]:
    codes: list[str] = []
    for event in events:
        code = send(event, settings, ctx)
        _log_code(event, code)
        codes.append(code)
    return codes


def notify_after_run(report: RunReport, settings: Settings, ctx: Context) -> list[str]:
    """Send the events of one finished run; ``[]`` and no client when no URL is configured."""
    if settings.webhook_url is None:
        return []
    try:
        events = events_for(report, _rows_for(report, settings), now=ctx.now())
        return _deliver(events, settings, ctx)
    except Exception as exc:  # noqa: BLE001 - notification must never fail a run
        code = f"failed_{type(exc).__name__}"
        log.info("webhook: %s", code)
        return [code]


def notify_run_fault(code: str, settings: Settings, ctx: Context) -> list[str]:
    """One ``failure`` event for a run that raised; ``code`` is the exception type name only."""
    if settings.webhook_url is None:
        return []
    try:
        safe = code if _CODE_SAFE.fullmatch(code or "") else "Error"
        sent_at = _stamp(ctx.now())
        event = WebhookEvent(
            event="failure",
            event_id=event_id("failure", None, None, None, sent_at=sent_at),
            sent_at=sent_at,
            failure_codes=[f"run:{safe}"],
        )
        return _deliver([event], settings, ctx)
    except Exception as exc:  # noqa: BLE001
        failed = f"failed_{type(exc).__name__}"
        log.info("webhook: %s", failed)
        return [failed]
