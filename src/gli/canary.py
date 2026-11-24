"""``gli canary``: an opt-in live check that each source still has the shape the parsers expect (D-07, RQ-1).

The canary is built now and is never part of the default run. It refuses to start (exit 64) unless
``GLI_CANARY=1`` is in the environment. It makes the same requests a run makes, one pass, through
the polite client (2 s between calls to one host, host allow-list), parses every response in
memory and reports **shape only**: per connector the status, the HTTP statuses seen, the unit
labels, the series ids, the last observation date and the row count. It never prints, stores or
returns an observation value, and it never opens the store, so nothing is written anywhere.

Exit codes: 0 every connector looked right, 2 at least one connector failed (the report names the
failure codes), 64 not opted in or a usage error. ICE is never contacted: it has no connector.
Text in a response is data: it is parsed, never evaluated, and error text is never echoed.
"""

from __future__ import annotations

import importlib
import json
from typing import Any

from pydantic import BaseModel

from gli.cli import EXIT_FAULT, EXIT_PARTIAL, EXIT_USAGE
from gli.config import ConfigError, load_settings
from gli.connectors import KNOWN, PRIMARY_ORDER, load
from gli.connectors.base import (
    FetchContext,
    FetchFailure,
    ParseError,
    Payload,
    Skipped,
    _is_fetch_failed,
    perform,
)
from gli.connectors.catalog import load_catalog
from gli.httpclient import MAX_BYTES, PoliteClient
from gli.redact import redact_text

ENV_FLAG = "GLI_CANARY"
LABEL_CHARS = 80
STATUS_OK = "ok"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"


class ConnectorShape(BaseModel):
    """What one connector looked like. No field can hold an observation value."""

    connector: str
    status: str
    http_statuses: list[int]
    unit_labels: list[str]
    series_ids: list[str]
    last_observation_date: str | None
    rows: int
    failures: list[str]


class CanaryReport(BaseModel):
    ok: bool
    connectors: list[ConnectorShape]


def canary_arguments(parser) -> None:
    parser.add_argument(
        "--connectors",
        default=None,
        metavar="NAMES",
        help="comma-separated connector names (default: the primary connectors)",
    )


def _selected(text: str | None) -> list[str] | None:
    """The connector names asked for, or None when a name is unknown or the list is empty."""
    if text is None:
        return list(PRIMARY_ORDER)
    names = [n.strip() for n in text.split(",") if n.strip()]
    if not names or any(n not in KNOWN for n in names):
        return None
    return list(dict.fromkeys(names))


def _client_for(connector: Any, name: str, ctx: Any, settings: Any) -> PoliteClient:
    module = importlib.import_module(f"gli.connectors.{name}")
    return PoliteClient(
        ctx.transport,
        allowed_hosts=connector.allowed_hosts,
        pause_s=settings.pause_s,
        sleep=ctx.sleep,
        monotonic=ctx.monotonic,
        now=ctx.now,
        max_bytes=max(MAX_BYTES, int(getattr(module, "MAX_BYTES", 0))),
    )


def _gather(connector: Any, client: Any, fctx: FetchContext, series_ids: list[str]) -> list[Any]:
    """The responses of one pass. A fallback-only connector is asked for the series it backs up."""
    out = list(connector.fetch(client, fctx))
    if out:
        return out
    for request in connector.fallback_requests(fctx, series_ids):
        try:
            out.append(perform(client, request, connector=connector, now=fctx.now))
        except Exception as exc:
            if not _is_fetch_failed(exc):
                raise
            out.append(FetchFailure(request.source_key, request.route, exc.code, exc.url_redacted))  # type: ignore[attr-defined]
    return out


def _label(text: str) -> str:
    return redact_text(" ".join(str(text).split()))[:LABEL_CHARS]


def _shape(name: str, connector: Any, results: list[Any]) -> ConnectorShape:
    statuses: set[int] = set()
    labels: set[str] = set()
    series: set[str] = set()
    last: str | None = None
    rows = 0
    failures: list[str] = []
    skipped = 0
    for item in results:
        if isinstance(item, Skipped):
            skipped += 1
            continue
        if isinstance(item, FetchFailure):
            failures.append(f"{item.route}:{item.code}")
            continue
        if not isinstance(item, Payload):
            failures.append("unexpected:result")
            continue
        statuses.add(int(item.status))
        try:
            parsed = connector.parse(item)
        except Exception as exc:  # noqa: BLE001 - the text of a parse error is never echoed
            code = exc.code if isinstance(exc, ParseError) else ("parse" if isinstance(exc, ValueError) else "fault")
            failures.append(f"{item.route}:{code}")
            continue
        for obs in parsed.observations:
            rows += 1
            series.add(obs.series_id)
            if last is None or obs.obs_date > last:
                last = obs.obs_date
        labels.update(_label(v) for v in parsed.unit_labels.values() if v)
    if failures:
        status = STATUS_FAILED
    elif skipped and not statuses:
        status = STATUS_SKIPPED
    elif rows == 0:
        status = STATUS_FAILED
        failures.append("shape:no_rows")
    else:
        status = STATUS_OK
    return ConnectorShape(
        connector=name,
        status=status,
        http_statuses=sorted(statuses),
        unit_labels=sorted(labels),
        series_ids=sorted(series),
        last_observation_date=last,
        rows=rows,
        failures=failures,
    )


def canary_main(args, ctx) -> int:
    if ctx.env.get(ENV_FLAG) != "1":
        ctx.stderr.write(f"gli: canary is opt-in: it contacts the live sources only when {ENV_FLAG}=1 is set\n")
        return EXIT_USAGE
    names = _selected(args.connectors)
    if names is None:
        ctx.stderr.write(f"gli: canary: --connectors must name some of: {', '.join(KNOWN)}\n")
        return EXIT_USAGE
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:
        ctx.stderr.write(f"gli: canary: {exc}\n")
        return EXIT_FAULT

    series_ids = sorted(load_catalog())
    shapes: list[ConnectorShape] = []
    for name in names:
        connector = load(name)
        fctx = FetchContext(now=ctx.now(), settings=settings, purpose="canary")
        try:
            with _client_for(connector, name, ctx, settings) as client:
                results = _gather(connector, client, fctx, series_ids)
            shapes.append(_shape(name, connector, results))
        except Exception as exc:  # noqa: BLE001 - a fault in one connector is reported, never its text
            shapes.append(
                ConnectorShape(
                    connector=name,
                    status=STATUS_FAILED,
                    http_statuses=[],
                    unit_labels=[],
                    series_ids=[],
                    last_observation_date=None,
                    rows=0,
                    failures=[f"fault:{type(exc).__name__}"],
                )
            )
    report = CanaryReport(ok=all(s.status != STATUS_FAILED for s in shapes), connectors=shapes)
    if args.json:
        ctx.stdout.write(json.dumps(report.model_dump(), sort_keys=True) + "\n")
    else:
        for shape in shapes:
            ctx.stdout.write(
                f"{shape.connector}: {shape.status}; http {shape.http_statuses}; rows {shape.rows}; "
                f"series {len(shape.series_ids)}; last {shape.last_observation_date}; "
                f"units {shape.unit_labels}; failures {shape.failures}\n"
            )
    return 0 if report.ok else EXIT_PARTIAL


__all__ = ["CanaryReport", "ConnectorShape", "canary_arguments", "canary_main"]
