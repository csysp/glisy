"""The MCP projection of the operations layer (D10): the only module that imports ``mcp``.

``build_server`` adds one tool ``gli_<name>`` per non-privileged operation. Each tool function gets a
signature generated from the operation's request model, so the tool's input schema comes from the same
pydantic model as the OpenAPI document (RA-2); the return annotation is the response model, so the
output schema does too. The body only calls ``Ops.call``; a failure comes back as a tool result with
``isError`` and the same ``ErrorBody`` JSON REST returns, with field names and fixed messages only
(T-5-04, the rejected values are never echoed).

``http_app`` is the Streamable HTTP app (stateless, plain JSON replies, a request size cap and an
explicit Host allow-list). A mounted sub-app's own lifespan never runs, so the caller enters
``session_lifespan(server)`` in its lifespan. stdio entry points are added by a later plan.
"""

from __future__ import annotations

import inspect
from collections.abc import Iterable, Mapping
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import ValidationError

from gli import disclaimer
from gli.errors import GliError
from gli.operations import Operation, Ops, tool_name, validation_fields

SERVER_NAME = "gli"
STREAMABLE_HTTP_PATH = "/mcp"
MAX_REQUEST_BYTES = 65536

INSTRUCTIONS = (
    "Global Liquidity Index (GLI v1.0): a monthly conditions gauge of global liquidity growth "
    "against the last ten years, computed from a fixed published formula and stored data vintages. "
    "Every result carries the standing line: "
    + disclaimer.STANDING_LINE
    + " "
    "All tools are read-only except gli_run, which fetches and computes new prints; it needs the "
    "bearer token over HTTP and should be approved by the person in the client before it runs. "
    "A kind is nowcast (weekly, partial data), flash (first Monday of the next month), "
    "preliminary (once the last input arrives) or final (one cycle later). A print marked degraded "
    "carried or lacked some inputs; the response names them. Errors come back as isError results "
    "with a code (no_print_yet, bad_request, not_found, unauthorized, busy, fault) and a fixed "
    "message. If these tools are not reachable, the command `gli latest --json` gives the same JSON."
)


def _error_result(error: GliError) -> CallToolResult:
    body = error.body()
    return CallToolResult(
        content=[TextContent(type="text", text=body.model_dump_json())],
        structured_content=body.model_dump(),
        is_error=True,
    )


class _GliServer(MCPServer):
    """An ``MCPServer`` whose argument errors use the service's ``ErrorBody`` and never echo a value."""

    def __init__(self, *args: Any, known_arguments: Mapping[str, frozenset[str]], **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._known_arguments = dict(known_arguments)

    async def list_tools(self) -> list[Any]:
        """The tools with ``additionalProperties: false`` on each input schema, as the request models say.

        The server refuses unknown arguments (see ``call_tool``), so the schema it advertises says so too.
        """
        tools = await super().list_tools()
        for tool in tools:
            if tool.name in self._known_arguments:
                tool.input_schema = {**tool.input_schema, "additionalProperties": False}
        return tools

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        known = self._known_arguments.get(name)
        if known is not None:
            unknown = [key for key in arguments if key not in known]
            if unknown:  # the SDK drops unknown arguments; the request models refuse them
                return _error_result(GliError("bad_request", fields=unknown))
        try:
            return await super().call_tool(name, arguments, context)
        except UnexpectedToolError:
            raise
        except ToolError as exc:
            if isinstance(exc.__cause__, ValidationError):
                return _error_result(GliError("bad_request", fields=validation_fields(exc.__cause__)))
            raise


def _tool_function(ops: Ops, op: Operation):
    """A function whose signature is generated from the request model of ``op`` (research Pattern 1)."""
    params = []
    for field_name, info in op.request.model_fields.items():
        default = inspect.Parameter.empty if info.is_required() else info.default
        params.append(
            inspect.Parameter(
                field_name,
                inspect.Parameter.KEYWORD_ONLY,
                annotation=Annotated[info.annotation, info],  # the alias survives through the FieldInfo
                default=default,
            )
        )

    def tool(**kwargs: Any):
        try:
            return ops.call(op.name, kwargs)
        except GliError as exc:
            return _error_result(exc)

    tool.__signature__ = inspect.Signature(params, return_annotation=op.response)  # type: ignore[attr-defined]
    tool.__annotations__ = {p.name: p.annotation for p in params} | {"return": op.response}
    tool.__name__ = tool_name(op)
    tool.__doc__ = op.description
    return tool


def build_server(ops: Ops, *, require_token: bool, token: Any = None) -> MCPServer:
    """One MCP server with a tool per non-privileged operation of ``ops.operations``.

    ``require_token`` and ``token`` are for the privileged ``gli_run`` tool, added with the bearer
    check by plan 05-09; nothing privileged is projected here, so no unauthenticated run path exists.
    """
    projected = [op for op in ops.operations if not op.privileged]  # privileged: bearer check, plan 05-09
    known = {
        tool_name(op): frozenset(info.alias or name for name, info in op.request.model_fields.items())
        | frozenset(op.request.model_fields)
        for op in projected
    }
    server = _GliServer(
        SERVER_NAME,
        instructions=INSTRUCTIONS,
        log_level="WARNING",
        known_arguments=known,
    )
    for op in projected:
        server.add_tool(
            _tool_function(ops, op),
            name=tool_name(op),
            description=op.description,
            annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False),
        )
    return server


def http_app(server: MCPServer, *, allowed_hosts: Iterable[str]):
    """The Streamable HTTP app of ``server``: stateless, JSON replies, capped body, Host allow-list."""
    return server.streamable_http_app(
        streamable_http_path=STREAMABLE_HTTP_PATH,
        stateless_http=True,
        json_response=True,
        max_request_body_size=MAX_REQUEST_BYTES,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(allowed_hosts),
            allowed_origins=[],
        ),
    )


def session_lifespan(server: MCPServer):
    """The context manager the host app enters in its lifespan (once per server instance)."""
    return server.session_manager.run()


__all__ = ["INSTRUCTIONS", "build_server", "http_app", "session_lifespan"]
