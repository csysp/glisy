"""MCP smoke test for the GLI service, over Streamable HTTP or stdio, in both protocol eras.

Run with the repository environment (``uv run python scripts/mcp_smoke.py ...``). It is the exit test's
first half (the MCP surface answers correctly on both transports) and is reused at G4 against the image
on the chosen host. It prints one ``mcp smoke: ok (<transport>, <mode>)`` line per clean combination
and exits 0; otherwise it lists the problems on stderr and exits 1. It never prints a URL, a token or
a response body, only what failed.

    scripts/mcp_smoke.py --url http://127.0.0.1:8080/mcp [--mode auto|legacy|both]
    scripts/mcp_smoke.py --stdio -- COMMAND [ARGS...]

What is checked, per transport and protocol era (``auto`` negotiates the 2026-07-28 revision, ``legacy``
the 2025-11-25 one):

* the server lists exactly the eight ``gli_*`` tools;
* its instructions are present, under 2,000 characters and carry the standing line;
* seven tools are annotated read-only and ``gli_run`` is not;
* ``gli_latest`` and ``gli_status`` answer without an error and carry the standing line as ``disclaimer``;
* over HTTP, ``gli_run`` without a token is refused as ``unauthorized`` (over stdio it is not called: it
  would start a real run);
* with ``--url`` the structured ``gli_latest`` result equals ``GET /v1/latest`` of the same server.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Callable, Sequence
from typing import Any

EXPECTED_TOOLS = (
    "gli_latest",
    "gli_history",
    "gli_components",
    "gli_explain",
    "gli_recompute",
    "gli_status",
    "gli_methodology",
    "gli_run",
)
PRIVILEGED = "gli_run"
INSTRUCTIONS_LIMIT = 2000
MODES = ("auto", "legacy")
DEFAULT_TIMEOUT_S = 90.0


def _canonical(doc: Any) -> str:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False)


def _standing_line() -> str:
    from gli import disclaimer

    return disclaimer.STANDING_LINE


async def smoke(client: Any, *, check_run: bool = True, expected_latest: Any = None) -> list[str]:
    """Run the checks on an entered MCP ``Client``; the list of problems, empty when clean.

    ``check_run`` calls ``gli_run`` with no token and expects ``unauthorized`` (HTTP only).
    ``expected_latest``, when given, is the JSON ``GET /v1/latest`` answered for the same store.
    """
    problems: list[str] = []
    line = _standing_line()

    listed = await client.list_tools()
    tools = {tool.name: tool for tool in listed.tools}
    if sorted(tools) != sorted(EXPECTED_TOOLS):
        missing = sorted(set(EXPECTED_TOOLS) - set(tools))
        extra = sorted(set(tools) - set(EXPECTED_TOOLS))
        problems.append(f"tool list differs: missing {missing}, unexpected {extra}")

    instructions = client.instructions or ""
    if not instructions:
        problems.append("the server sent no instructions")
    else:
        if len(instructions) >= INSTRUCTIONS_LIMIT:
            problems.append(f"instructions are {len(instructions)} characters, the limit is under {INSTRUCTIONS_LIMIT}")
        if line not in instructions:
            problems.append("instructions do not carry the standing line")

    for name in EXPECTED_TOOLS:
        tool = tools.get(name)
        if tool is None:
            continue
        read_only = bool(tool.annotations is not None and tool.annotations.read_only_hint)
        if read_only != (name != PRIVILEGED):
            problems.append(f"{name}: read-only annotation is {read_only}, expected {name != PRIVILEGED}")

    latest_structured: Any = None
    for name in ("gli_latest", "gli_status"):
        result = await client.call_tool(name, {})
        if result.is_error:
            problems.append(f"{name}: answered with an error")
            continue
        structured = result.structured_content
        if not isinstance(structured, dict):
            problems.append(f"{name}: no structured content")
            continue
        if structured.get("disclaimer") != line:
            problems.append(f"{name}: the disclaimer is not the standing line")
        if name == "gli_latest":
            latest_structured = structured
    if expected_latest is not None and latest_structured is not None and _canonical(latest_structured) != _canonical(expected_latest):
        problems.append("gli_latest differs from GET /v1/latest")

    if check_run:
        result = await client.call_tool(PRIVILEGED, {})
        structured = result.structured_content if isinstance(result.structured_content, dict) else {}
        if not (result.is_error and structured.get("code") == "unauthorized"):
            problems.append("gli_run without a token was not refused as unauthorized")
    return problems


async def run_checks(
    make_transport: Callable[[], Any], mode: str, *, check_run: bool, expected_latest: Any = None, timeout: float
) -> list[str]:
    """One client in ``mode`` over a fresh transport; connection trouble is a problem, not a traceback."""
    from mcp import Client

    async def work() -> list[str]:
        async with Client(make_transport(), mode=mode) as client:
            return await smoke(client, check_run=check_run, expected_latest=expected_latest)

    try:
        return await asyncio.wait_for(work(), timeout)
    except TimeoutError:
        return [f"no answer within {timeout:g} seconds"]
    except Exception as exc:  # noqa: BLE001 - reported by type only: the text may carry a URL or a path
        return [f"could not complete the exchange ({type(exc).__name__})"]


def _latest_over_rest(url: str, timeout: float) -> Any:
    """``GET /v1/latest`` on the origin of the MCP URL; None when it cannot be read (the check is then skipped)."""
    from urllib.parse import urlsplit

    import httpx2

    parts = urlsplit(url)
    target = f"{parts.scheme}://{parts.netloc}/v1/latest"
    try:
        with httpx2.Client(timeout=timeout, follow_redirects=False) as http:
            response = http.get(target)
        return response.json() if response.status_code == 200 else None
    except Exception:  # noqa: BLE001 - optional comparison; the MCP checks stand on their own
        return None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mcp_smoke", description="MCP smoke test of the GLI service.")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--url", help="Streamable HTTP endpoint, for example http://127.0.0.1:8080/mcp")
    where.add_argument("--stdio", action="store_true", help="spawn COMMAND (after --) and speak stdio to it")
    parser.add_argument("--mode", choices=(*MODES, "both"), default="both", help="protocol era (default both)")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="seconds per combination")
    parser.add_argument("command", nargs="*", help="with --stdio: the command that starts `gli mcp`")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.stdio and not args.command:
        print("mcp smoke: --stdio needs a command after --", file=sys.stderr)
        return 64
    if args.url and args.command:
        print("mcp smoke: a command is only for --stdio", file=sys.stderr)
        return 64
    modes = MODES if args.mode == "both" else (args.mode,)

    if args.url:
        from mcp.client.streamable_http import streamable_http_client

        transport_name = "streamable-http"
        expected = _latest_over_rest(args.url, args.timeout)

        def make_transport() -> Any:
            return streamable_http_client(args.url)

        check_run = True
    else:
        from mcp.client.stdio import StdioServerParameters, stdio_client

        transport_name = "stdio"
        expected = None
        params = StdioServerParameters(command=args.command[0], args=list(args.command[1:]))

        def make_transport() -> Any:
            return stdio_client(params)

        check_run = False

    failed = False
    for mode in modes:
        problems = asyncio.run(
            run_checks(make_transport, mode, check_run=check_run, expected_latest=expected, timeout=args.timeout)
        )
        if problems:
            failed = True
            print(f"mcp smoke: FAILED ({transport_name}, {mode})", file=sys.stderr)
            for problem in problems:
                print(f"  - {problem}", file=sys.stderr)
        else:
            print(f"mcp smoke: ok ({transport_name}, {mode})")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
