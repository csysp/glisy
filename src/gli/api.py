"""The REST projection of the operations layer, plus the MCP mount (D-06, D10, RA-2).

``build_app`` is a factory over an ``Ops``: one FastAPI route per non-privileged operation of
``ops.operations`` with the operation's request model as the query or body model and its response
model as ``response_model``, so the OpenAPI document comes from the same pydantic models as the MCP
tool schemas. Errors use the one ``ErrorBody``: the validation handler names fields only and never
echoes an input value (T-5-04). This module imports fastapi but never ``mcp``; the MCP app comes from
``gli.mcp_server`` and is mounted last, so every route above wins over it.

The sections of ``build_app`` run in a fixed order so later plans extend them in place: operation
routes, asset routes (health now, the chart page and the stored SVG later), the ``/v1`` fallback, the
error handlers and the MCP mount.
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
from collections.abc import Iterable
from typing import Annotated, Any

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from gli import __version__, disclaimer, mcp_server
from gli.errors import HTTP_STATUS, ErrorBody, GliError
from gli.operations import Operation, Ops

API_DESCRIPTION = (
    "Global Liquidity Index (GLI v1.0): one operation set exposed over REST, MCP and the CLI. "
    + disclaimer.STANDING_LINE
)
ERROR_STATUSES = (400, 404, 409, 500)
FALLBACK_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]


def _error_response(error: GliError) -> JSONResponse:
    return JSONResponse(status_code=HTTP_STATUS[error.code], content=error.body().model_dump())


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


def _add_operation_routes(app: FastAPI, ops: Ops) -> None:
    responses: dict[int | str, dict[str, Any]] = {status: {"model": ErrorBody} for status in ERROR_STATUSES}
    for op in ops.operations:
        if op.privileged:  # projected with the bearer check by plan 05-09; no unauthenticated run path
            continue
        app.add_api_route(
            op.path,
            _endpoint(ops, op),
            methods=[op.method],
            response_model=op.response,
            operation_id=op.name,
            name=op.name,
            summary=op.description,
            responses=responses,
        )


def _add_asset_routes(app: FastAPI, scheduler: Any) -> None:
    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, Any]:
        return {
            "ok": True,
            "scheduler": {"enabled": scheduler is not None},
            "disclaimer": disclaimer.STANDING_LINE,
        }


def _add_fallback_routes(app: FastAPI) -> None:
    @app.api_route("/v1", methods=FALLBACK_METHODS, include_in_schema=False)
    @app.api_route("/v1/{path:path}", methods=FALLBACK_METHODS, include_in_schema=False)
    def v1_fallback(path: str = "") -> None:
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
        code = {404: "not_found", 405: "bad_request", 401: "unauthorized"}.get(exc.status_code, "fault")
        return _error_response(GliError(code))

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


def build_app(ops: Ops, *, allowed_hosts: Iterable[str], scheduler: Any = None) -> FastAPI:
    """The FastAPI app over ``ops``; ``scheduler`` is duck-typed (``loop()`` coroutine, ``stop()``)."""
    server = mcp_server.build_server(ops, require_token=True)
    mcp_app = mcp_server.http_app(server, allowed_hosts=allowed_hosts)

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
    _add_operation_routes(app, ops)
    _add_asset_routes(app, scheduler)
    _add_fallback_routes(app)
    _add_error_handlers(app)
    _document_the_error_taxonomy(app)
    app.mount("/", mcp_app)  # last: only paths no route above matched reach the MCP app
    return app


__all__ = ["build_app"]
