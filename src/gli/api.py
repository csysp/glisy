"""The REST projection of the operations layer, plus the MCP mount (D-06, D10, RA-2).

``build_app`` is a factory over an ``Ops``: one FastAPI route per non-privileged operation of
``ops.operations`` with the operation's request model as the query or body model and its response
model as ``response_model``, so the OpenAPI document comes from the same pydantic models as the MCP
tool schemas. Errors use the one ``ErrorBody``: the validation handler names fields only and never
echoes an input value (T-5-04). This module imports fastapi but never ``mcp``; the MCP app comes from
``gli.mcp_server`` and is mounted last, so every route above wins over it.

The privileged ``run`` operation is projected as ``POST /v1/runs`` behind a bearer dependency (D-07); every
request also passes pure ASGI guards installed on the app (so they cover the mounted MCP app too): a Host
allow-list (421), a body cap on REST paths (413), a refusal of tokens in the query string (400) and the
security headers on every response.

The sections of ``build_app`` run in a fixed order so later plans extend them in place: operation
routes, asset routes (health, the chart page ``GET /`` and the per-print SVG), the ``/v1`` fallback, the
error handlers and the MCP mount.
"""

from __future__ import annotations

import asyncio
import contextlib
import gzip
import hashlib
import inspect
import json
import logging
import re
import secrets
import sqlite3
from collections import deque
from collections.abc import Iterable, Sequence
from typing import Annotated, Any
from urllib.parse import parse_qsl

from fastapi import Depends, FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.security import HTTPBearer
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from gli import __version__, auth, chart, disclaimer, mcp_server, pagecache, prints, svg
from gli.context import view as context_view
from gli.errors import HTTP_STATUS, ErrorBody, GliError
from gli.operations import Operation, Ops
from gli.redact import SECRET_PARAMS
from gli.store import print_row

logger = logging.getLogger("gli.api")

API_DESCRIPTION = (
    "Global Liquidity Index (GLI v1.0): one operation set exposed over REST, MCP and the CLI. "
    + disclaimer.STANDING_LINE
)
ERROR_STATUSES = (400, 404, 409, 500)
PRIVILEGED_ERROR_STATUSES = (400, 401, 404, 409, 500)
FALLBACK_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]
MAX_REST_BODY_BYTES = 16384  # REST bodies; the MCP mount has its own 64 KiB cap in the SDK (T-5-31)
MCP_PREFIX = mcp_server.STREAMABLE_HTTP_PATH
MAX_PRINT_ID = 2**63 - 1  # a SQLite integer; a larger id is a bad request, not a fault
SECURITY_HEADERS = (("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"))
HTTP_STATUS_OVERRIDES = {405: "bad_request", 401: "unauthorized", 404: "not_found", 400: "bad_request"}
BEARER_SCHEME = HTTPBearer(
    auto_error=False,
    description="The static run token (GLI_RUN_TOKEN) in an Authorization header; needed by POST /v1/runs only.",
)


def _error_response(error: GliError, *, status: int | None = None, headers: dict[str, str] | None = None) -> JSONResponse:
    out = dict(headers or {})
    if error.code == "unauthorized":
        out["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        status_code=status or HTTP_STATUS[error.code], content=error.body().model_dump(), headers=out or None
    )


def _endpoint(ops: Ops, op: Operation):
    """A synchronous endpoint whose signature is generated from the request model of ``op``."""
    if op.request.model_fields:
        annotation: Any = Annotated[op.request, Query()] if op.method == "GET" else op.request

        def endpoint(req: Any):
            return ops.run_op(op, req)

        parameter = inspect.Parameter("req", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=annotation)
    else:

        def endpoint(req: Any):  # an operation without arguments still refuses any it is given
            if req.query_params:
                raise GliError("bad_request", fields=list(req.query_params.keys()))
            return ops.run_op(op, op.request())

        parameter = inspect.Parameter("req", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=Request)
    endpoint.__signature__ = inspect.Signature([parameter])  # type: ignore[attr-defined]
    endpoint.__name__ = op.name
    return endpoint


def _bearer_dependency(run_token: Any):
    """A dependency that raises ``unauthorized`` unless the request carries the configured bearer token.

    ``HTTPBearer`` is declared so OpenAPI documents the scheme on the routes that use this dependency;
    the check itself reads the raw header through ``auth.token_ok`` (constant time, fails closed).
    """

    def require_bearer(request: Request, _credentials: Annotated[Any, Depends(BEARER_SCHEME)]) -> None:
        if not auth.token_ok(request.headers.get("authorization"), run_token):
            raise GliError("unauthorized")

    return require_bearer


def _add_operation_routes(app: FastAPI, ops: Ops, run_token: Any) -> None:
    for op in ops.operations:
        statuses = PRIVILEGED_ERROR_STATUSES if op.privileged else ERROR_STATUSES
        responses: dict[int | str, dict[str, Any]] = {status: {"model": ErrorBody} for status in statuses}
        app.add_api_route(
            op.path,
            _endpoint(ops, op),
            methods=[op.method],
            response_model=op.response,
            operation_id=op.name,
            name=op.name,
            summary=op.description,
            responses=responses,
            dependencies=[Depends(_bearer_dependency(run_token))] if op.privileged else None,
        )


def _stored_chart(ops: Ops, print_id: int) -> tuple[str, str]:
    """``(svg text, source)`` of an official print: the stored chart, else the same renderer on demand."""
    with ops.reader() as conn:
        row = print_row(conn, print_id)
        if row is None or row["kind"] not in svg.OFFICIAL_KINDS:
            raise GliError("not_found")
        try:
            stored = json.loads(row["result_json"]).get("chart_svg")
        except (TypeError, ValueError, AttributeError):
            stored = None
        if isinstance(stored, str) and stored:
            return stored, "stored"
        bands = prints.load_params(conn, row["methodology_hash"])["bands"]
        text = svg.chart_for_stored_print(
            conn,
            row,
            edges=[float(edge) for edge in bands["edges"]],
            names=[str(name) for name in bands["names"]],
            standing_line=disclaimer.STANDING_LINE,
        )
        return text, "rendered"


GZIP_OFFER = re.compile(r"(?:^|,)\s*gzip\s*(?:;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?\s*(?:,|$)", re.IGNORECASE)


def _accepts_gzip(header: str | None) -> bool:
    """True when an ``Accept-Encoding`` value offers gzip with a quality above zero; anything unclear is no."""
    found = GZIP_OFFER.search(header or "")
    return found is not None and float(found[1] or 1) > 0


WINDOW_CACHE_CONTROL = "private, no-cache"
WINDOW_PARAMS = {"span": chart.SPAN_KEY, "from": chart.START_KEY, "ctx": chart.SERIES_KEY}


def _window_query(request: Request) -> tuple[str, str | None, str | None]:
    """``(span, start, series)`` of a window request; a repeated, unknown or malformed parameter is a bad request.

    Only the names ``span`` (required), ``from`` and ``ctx`` are read, each once, each against a fixed pattern of
    ASCII letters and digits; ``ctx=none`` is no series. The error names the fixed fields that failed (an unknown
    name is a bad request with no field), never a value and never a name the caller chose.
    """
    items = request.query_params.multi_items()
    names = [name for name, _value in items]
    repeated = [name for name in WINDOW_PARAMS if names.count(name) > 1]
    if repeated or "span" not in names or not set(names) <= set(WINDOW_PARAMS):
        raise GliError("bad_request", fields=repeated or [name for name in ("span",) if name not in names])
    values = dict(items)
    bad = [name for name, pattern in WINDOW_PARAMS.items() if name in values and not pattern.fullmatch(values[name])]
    if bad:
        raise GliError("bad_request", fields=bad)
    series = values.get("ctx")
    return values["span"], values.get("from"), None if series in (None, "none") else series


def _etag_matches(header: str | None, etag: str) -> bool:
    """True when an ``If-None-Match`` value lists ``etag`` (weak comparison); ``*`` and anything unclear is no."""
    wanted = etag.removeprefix("W/")
    return any(item.strip().removeprefix("W/") == wanted for item in (header or "").split(","))


def _add_asset_routes(app: FastAPI, ops: Ops, scheduler: Any) -> None:
    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, Any]:
        return {
            "ok": True,
            "scheduler": {"enabled": scheduler is not None},
            "disclaimer": disclaimer.STANDING_LINE,
        }

    pages = pagecache.ChartPageCache(ops)  # one cache per app: the page is rendered once per data version

    @app.get("/", include_in_schema=False, response_class=HTMLResponse)
    def chart_page(request: Request) -> HTMLResponse:
        nonce = secrets.token_urlsafe(16)  # fresh per response; the cache stamps it into the cached page
        packed = _accepts_gzip(request.headers.get("accept-encoding"))
        return HTMLResponse(
            pages.render(nonce, packed=packed),
            headers={
                "Content-Security-Policy": chart.page_csp(nonce),
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
                "Vary": "Accept-Encoding",
                **({"Content-Encoding": "gzip"} if packed else {}),
            },
        )

    @app.get("/v1/prints/{print_id}/chart.svg", include_in_schema=False)
    def print_chart(print_id: Annotated[int, Path(ge=1, le=MAX_PRINT_ID)]) -> Response:
        try:
            text, source = _stored_chart(ops, print_id)
        except (sqlite3.Error, LookupError, ValueError, TypeError, OSError) as exc:
            logger.error("chart route failed (%s)", type(exc).__name__)
            raise GliError("fault") from None  # a GliError (not_found, fault) passes through untouched
        return Response(
            text.encode("utf-8"),
            media_type="image/svg+xml",
            headers={
                "Content-Security-Policy": chart.SVG_CSP,
                "X-Content-Type-Options": "nosniff",
                "X-GLI-Chart-Source": source,
            },
        )

    @app.get(chart.WINDOW_PATH, include_in_schema=False)
    def chart_window(request: Request) -> Response:
        span, start, series = _window_query(request)
        try:  # the key is read before the data, so a change in between can only make the ETag older, never newer
            version = pagecache.data_version(ops, ops.ctx.now())
        except (sqlite3.Error, OSError) as exc:
            logger.error("window route failed (%s)", type(exc).__name__)
            raise GliError("fault") from None
        history = pagecache._try_call(ops, "history")
        methodology = pagecache._try_call(ops, "methodology")
        if history is None or methodology is None:
            raise GliError("not_found")
        context = context_view.page_series(ops.settings)
        etag = (
            'W/"'
            + hashlib.sha256(
                f"{chart.WINDOW_FORMAT}|{__version__}|{version}|{span}|{start}|{series}".encode()
            ).hexdigest()[:32]
            + '"'
        )
        headers = {
            "Content-Security-Policy": chart.SVG_CSP,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": WINDOW_CACHE_CONTROL,
            "ETag": etag,
            "Vary": "Accept-Encoding",
        }
        if _etag_matches(request.headers.get("if-none-match"), etag):
            return Response(status_code=304, headers=headers)
        points = [
            svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
            for p in history.points
        ]
        window = chart.window_for(
            points,
            methodology.band_edges,
            methodology.band_names,
            disclaimer.STANDING_LINE,
            context,
            span,
            start,
            series,
        )
        if window is None:
            raise GliError("not_found")
        body = chart.window_xml(window).encode("utf-8")
        packed = _accepts_gzip(request.headers.get("accept-encoding"))
        return Response(
            gzip.compress(body, compresslevel=9, mtime=0) if packed else body,
            media_type="image/svg+xml",
            headers={**headers, **({"Content-Encoding": "gzip"} if packed else {})},
        )


def _add_fallback_routes(app: FastAPI, ops: Ops) -> None:
    methods_by_path = {op.path: op.method for op in ops.operations}

    @app.api_route("/v1", methods=FALLBACK_METHODS, include_in_schema=False)
    @app.api_route("/v1/{path:path}", methods=FALLBACK_METHODS, include_in_schema=False)
    def v1_fallback(request: Request, path: str = "") -> None:
        allowed = methods_by_path.get(request.url.path)
        if allowed is not None and request.method != allowed:  # a known path, another method
            raise StarletteHTTPException(405, headers={"Allow": allowed})
        raise GliError("not_found")


def _body_fields(exc: RequestValidationError) -> list[str]:
    fields: list[str] = []
    for err in exc.errors():
        loc = [str(part) for part in err.get("loc", ())]
        if loc and loc[0] in ("query", "body", "path", "header", "cookie"):
            loc = loc[1:]
        if loc:
            fields.append(".".join(loc))
    return list(dict.fromkeys(fields))


def _add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(GliError)
    async def on_gli_error(_request: Request, exc: GliError) -> JSONResponse:
        return _error_response(exc)

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(GliError("bad_request", fields=_body_fields(exc)))

    @app.exception_handler(StarletteHTTPException)
    async def on_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_STATUS_OVERRIDES.get(exc.status_code, "fault")
        status = exc.status_code if exc.status_code == 405 else None  # the one status that differs from the code's own
        return _error_response(GliError(code), status=status, headers=dict(exc.headers) if exc.headers else None)

    @app.exception_handler(Exception)
    async def on_unexpected(_request: Request, _exc: Exception) -> JSONResponse:
        return _error_response(GliError("fault"))


def _document_the_error_taxonomy(app: FastAPI) -> None:
    """Drop FastAPI's default 422 entries: a bad request answers 400 with ``ErrorBody`` here."""
    original = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = original()
            for item in schema.get("paths", {}).values():
                for operation in item.values():
                    operation.get("responses", {}).pop("422", None)
            for name in ("HTTPValidationError", "ValidationError"):
                schema.get("components", {}).get("schemas", {}).pop(name, None)
        return app.openapi_schema or {}

    app.openapi = openapi  # type: ignore[method-assign]


# ---------------------------------------------------------------------------
# pure ASGI guards: every path, REST and the mounted MCP app alike (T-5-30, T-5-31, T-5-33)
# ---------------------------------------------------------------------------


def _is_mcp_path(path: str) -> bool:
    return path == MCP_PREFIX or path.startswith(MCP_PREFIX + "/")


async def _refuse(scope: Scope, receive: Receive, send: Send, error: GliError, status: int) -> None:
    await _error_response(error, status=status)(scope, receive, send)


class _HostGuard:
    """421 with a ``bad_request`` body for a Host header the allow-list does not cover (DNS rebinding)."""

    def __init__(self, app: ASGIApp, *, allowed: Sequence[str]) -> None:
        self.app = app
        self.allowed = tuple(allowed)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not auth.host_allowed(Headers(scope=scope).get("host"), self.allowed):
            await _refuse(scope, receive, send, GliError("bad_request"), 421)
            return
        await self.app(scope, receive, send)


class _BodyCap:
    """413 for a REST body over ``limit`` bytes, by Content-Length or by counting the streamed chunks.

    The body is read to the cap and replayed to the app; the MCP paths are left to the SDK's own cap.
    """

    def __init__(self, app: ASGIApp, *, limit: int) -> None:
        self.app = app
        self.limit = limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or _is_mcp_path(scope["path"]):
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length")
        if declared is not None and declared.isdigit() and int(declared) > self.limit:
            await _refuse(scope, receive, send, GliError("bad_request"), 413)
            return
        chunks: list[bytes] = []
        total = 0
        trailing: Message | None = None
        while True:
            message = await receive()
            if message["type"] != "http.request":
                trailing = message
                break
            body = message.get("body", b"")
            total += len(body)
            if total > self.limit:
                await _refuse(scope, receive, send, GliError("bad_request"), 413)
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break
        replay: deque[Message] = deque([{"type": "http.request", "body": b"".join(chunks), "more_body": False}])
        if trailing is not None:
            replay.append(trailing)

        async def receive_again() -> Message:
            return replay.popleft() if replay else await receive()

        await self.app(scope, receive_again, send)


class _QueryTokenGuard:
    """400 for a secret in the query string (``token``, ``access_token``, ``api_key``): a header only (D-07)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            query = scope.get("query_string", b"").decode("latin-1")
            names = [name.lower() for name, _value in parse_qsl(query, keep_blank_values=True)]
            hits = [name for name in names if name in SECRET_PARAMS]
            if hits:
                await _refuse(scope, receive, send, GliError("bad_request", fields=hits), 400)
                return
        await self.app(scope, receive, send)


class _SecurityHeaders:
    """``X-Content-Type-Options: nosniff`` and ``Referrer-Policy: no-referrer`` on every response."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS:
                    headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)


def build_app(
    ops: Ops,
    *,
    allowed_hosts: Iterable[str] | None = None,
    run_token: Any = None,
    scheduler: Any = None,
) -> FastAPI:
    """The FastAPI app over ``ops``; ``scheduler`` is duck-typed (``loop()`` coroutine, ``stop()``).

    ``allowed_hosts`` and ``run_token`` default to ``ops.settings``. The loopback hosts are always allowed
    in addition to ``allowed_hosts`` (the container healthcheck), on REST and on the MCP mount alike. The
    MCP instance built here always requires the token for ``gli_run``; the stdio instance is a separate
    server built by ``gli mcp``.
    """
    hosts = auth.effective_hosts(ops.settings.allowed_hosts if allowed_hosts is None else allowed_hosts)
    token = ops.settings.run_token if run_token is None else run_token
    server = mcp_server.build_server(ops, require_token=True, token=token)
    mcp_app = mcp_server.http_app(server, allowed_hosts=hosts)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        # a mounted sub-app's own lifespan never runs, so the session manager is entered here
        async with mcp_server.session_lifespan(server):
            task = asyncio.create_task(scheduler.loop()) if scheduler is not None else None
            try:
                yield
            finally:
                if task is not None:
                    stopped = scheduler.stop()
                    if inspect.isawaitable(stopped):
                        await stopped
                    await task

    app = FastAPI(
        title="GLI",
        description=API_DESCRIPTION,
        version=__version__,
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
        separate_input_output_schemas=False,  # one schema per model, equal to the MCP tool schemas
    )
    _add_operation_routes(app, ops, token)
    _add_asset_routes(app, ops, scheduler)
    _add_fallback_routes(app, ops)
    _add_error_handlers(app)
    _document_the_error_taxonomy(app)
    app.mount("/", mcp_app)  # last: only paths no route above matched reach the MCP app
    # the last one added is the outermost: headers, then Host, then body cap, then the query-token refusal
    app.add_middleware(_QueryTokenGuard)
    app.add_middleware(_BodyCap, limit=MAX_REST_BODY_BYTES)
    app.add_middleware(_HostGuard, allowed=hosts)
    app.add_middleware(_SecurityHeaders)
    return app


__all__ = ["build_app"]
