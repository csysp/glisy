"""The MCP smoke on both transports and in both protocol eras: the exit test's first half, offline (plan 05-14).

The second half of the exit test, the image on the chosen host, is a G4 step with the owner's host and is
NOT claimed here. What runs here: Streamable HTTP through the app ``gli serve`` builds (captured the way
``test_svc_serve_cli`` captures it) over an ASGI transport, and stdio through a real ``python -m gli mcp``
subprocess (pipes only, no socket), each in mode ``auto`` (negotiates 2026-07-28) and ``legacy``
(2025-11-25). The checks are written out here independently of ``scripts/mcp_smoke.py`` and then the script
itself is run on both transports, so the script that G4 reuses is the thing proven. Everything is
offline (RQ-1); the socket guard stays on.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import importlib.util
import json
import sqlite3
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import httpx2
import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import BASE_URL, MCP_URL, cli_json, mcp_http_tools
from svc_worlds import combined_world, world_copy

from gli import cli, disclaimer, serve

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
EIGHT = {
    "gli_latest",
    "gli_history",
    "gli_components",
    "gli_explain",
    "gli_recompute",
    "gli_status",
    "gli_methodology",
    "gli_run",
}
MODES = ("auto", "legacy")
TIMEOUT_S = 90.0
TIMINGS: dict[str, float] = {}


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture(scope="module")
def script(repo_root):
    path = Path(repo_root) / "scripts" / "mcp_smoke.py"
    spec = importlib.util.spec_from_file_location("mcp_smoke_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def timed(name: str):
    class _Timer:
        def __enter__(self):
            self.start = time.monotonic()

        def __exit__(self, *_exc):
            TIMINGS[name] = round(time.monotonic() - self.start, 2)

    return _Timer()


@pytest.fixture(scope="module", autouse=True)
def _report_timings():
    yield
    print("mcp smoke timings (s):", json.dumps(TIMINGS, sort_keys=True))


def served_app(db: Path, repo_root: Path, monkeypatch, *flags: str):
    """The app ``gli serve`` builds for ``db`` (uvicorn replaced: nothing binds); a new one each call."""
    captured = []
    monkeypatch.setattr(serve, "_run_server", captured.append)
    ctx = context(FakeClock(AT))
    args = ["serve", "--no-scheduler", *flags, "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    assert cli.main(args, ctx=ctx) == 0, ctx.stderr.getvalue()
    (config,) = captured
    return config.app


async def over_asgi(app, work):
    """Enter the app's lifespan and hand ``work`` an HTTP client over an ASGI transport (no socket)."""
    async with (
        app.router.lifespan_context(app),
        httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url=BASE_URL) as http,
    ):
        return await work(http)


def stdio_params(db: Path, repo_root: Path):
    from mcp.client.stdio import StdioServerParameters

    return StdioServerParameters(
        command=sys.executable,
        args=["-I", "-m", "gli", "mcp", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)],
        env={},
    )


# -- Streamable HTTP, through the app gli serve builds --------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_streamable_http_lists_exactly_the_eight_tools_with_instructions_under_the_cap(
    db, repo_root, monkeypatch, mode
):
    app = served_app(db, repo_root, monkeypatch)
    with timed(f"streamable-http list ({mode})"):
        tools, instructions = mcp_http_tools(app, mode=mode)
    assert set(tools) == EIGHT
    assert len(tools) == 8
    assert instructions
    assert len(instructions) < 2000
    assert disclaimer.STANDING_LINE in instructions
    read_only = {name for name, tool in tools.items() if tool.annotations and tool.annotations.read_only_hint}
    assert read_only == EIGHT - {"gli_run"}
    assert tools["gli_run"].annotations is not None
    assert not tools["gli_run"].annotations.read_only_hint


@pytest.mark.parametrize("mode", MODES)
def test_streamable_http_gli_latest_equals_rest_and_gli_run_without_a_token_is_refused(
    db, repo_root, monkeypatch, mode
):
    app = served_app(db, repo_root, monkeypatch)

    async def work(http):
        from mcp import Client
        from mcp.client.streamable_http import streamable_http_client

        rest = await http.get("/v1/latest")
        async with Client(streamable_http_client(MCP_URL, http_client=http), mode=mode) as client:
            latest = await client.call_tool("gli_latest", {})
            run = await client.call_tool("gli_run", {})
        return rest, latest, run

    with timed(f"streamable-http calls ({mode})"):
        rest, latest, run = asyncio.run(over_asgi(app, work))
    assert rest.status_code == 200
    assert not latest.is_error
    assert json.dumps(latest.structured_content, sort_keys=True) == json.dumps(rest.json(), sort_keys=True)
    assert latest.structured_content["disclaimer"] == disclaimer.STANDING_LINE
    assert run.is_error
    assert run.structured_content["code"] == "unauthorized"
    code, expected, err = cli_json(["latest"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert latest.structured_content == expected


def test_a_wrong_host_header_on_the_mcp_mount_is_refused_with_421(db, repo_root, monkeypatch):
    app = served_app(db, repo_root, monkeypatch)

    async def work(http):
        return await http.post("/mcp", headers={"Host": "evil.example"}, json={})

    response = asyncio.run(over_asgi(app, work))
    assert response.status_code == 421


@pytest.mark.parametrize("mode", MODES)
def test_the_smoke_script_passes_over_streamable_http_through_the_served_app(
    db, repo_root, monkeypatch, script, mode
):
    app = served_app(db, repo_root, monkeypatch)

    async def work(http):
        from mcp.client.streamable_http import streamable_http_client

        expected = (await http.get("/v1/latest")).json()
        return await script.run_checks(
            lambda: streamable_http_client(MCP_URL, http_client=http),
            mode,
            check_run=True,
            expected_latest=expected,
            timeout=TIMEOUT_S,
        )

    with timed(f"smoke script streamable-http ({mode})"):
        problems = asyncio.run(over_asgi(app, work))
    assert problems == []


# -- stdio, through a python -m gli mcp subprocess -------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_stdio_lists_the_eight_tools_and_gli_latest_equals_the_rest_json(db, repo_root, tmp_path, mode):
    from mcp import Client
    from mcp.client.stdio import stdio_client

    errlog_path = tmp_path / "stderr.txt"

    async def work():
        with errlog_path.open("w+") as errlog:
            async with Client(stdio_client(stdio_params(db, repo_root), errlog=errlog), mode=mode) as client:
                listed = await client.list_tools()
                latest = await client.call_tool("gli_latest", {})
                return {t.name: t for t in listed.tools}, client.instructions, latest

    with timed(f"stdio ({mode})"):
        tools, instructions, latest = asyncio.run(asyncio.wait_for(work(), TIMEOUT_S))
    assert set(tools) == EIGHT
    assert len(tools) == 8
    assert instructions and len(instructions) < 2000
    assert disclaimer.STANDING_LINE in instructions
    read_only = {name for name, tool in tools.items() if tool.annotations and tool.annotations.read_only_hint}
    assert read_only == EIGHT - {"gli_run"}
    # the REST JSON of the same store: the CLI's JSON is what REST answers (three-surface contract test)
    code, expected, err = cli_json(["latest"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert not latest.is_error
    assert latest.structured_content == expected
    stderr_text = errlog_path.read_text(encoding="utf-8")
    assert "Traceback" not in stderr_text, stderr_text


def test_stdio_gli_run_needs_no_token_and_runs_like_gli_run(db, repo_root, tmp_path):
    """stdio is local (D-07): gli_run with no token and no fetch stores a run row in the store it was given."""
    from mcp import Client
    from mcp.client.stdio import stdio_client

    def run_rows() -> int:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            return conn.execute("SELECT COUNT(*) FROM run").fetchone()[0]
        finally:
            conn.close()

    before = run_rows()

    async def work():
        with (tmp_path / "stderr.txt").open("w+") as errlog:
            async with Client(stdio_client(stdio_params(db, repo_root), errlog=errlog)) as client:
                return await client.call_tool("gli_run", {"fetch": False})

    result = asyncio.run(asyncio.wait_for(work(), TIMEOUT_S))
    assert not result.is_error, result.structured_content
    assert result.structured_content["status"] == "ok"
    assert run_rows() == before + 1


@pytest.mark.parametrize("mode", MODES)
def test_the_smoke_script_passes_over_stdio_through_a_subprocess(db, repo_root, script, mode):
    from mcp.client.stdio import stdio_client

    _code, expected, _err = cli_json(["latest"], db, repo_root, clock=FakeClock(AT))
    params = stdio_params(db, repo_root)
    with timed(f"smoke script stdio ({mode})"):
        problems = asyncio.run(
            script.run_checks(
                lambda: stdio_client(params),
                mode,
                check_run=False,
                expected_latest=expected,
                timeout=TIMEOUT_S,
            )
        )
    assert problems == []


def test_the_smoke_script_main_runs_both_eras_over_stdio_and_prints_ok_lines(db, repo_root, script, capsys):
    command = [sys.executable, "-I", "-m", "gli", "mcp", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = script.main(["--stdio", "--", *command])
    out = capsys.readouterr()
    assert code == 0, out.err
    assert out.out.splitlines() == ["mcp smoke: ok (stdio, auto)", "mcp smoke: ok (stdio, legacy)"]


def test_the_smoke_script_main_fails_with_a_listed_problem_for_a_command_that_is_not_a_server(script, capsys):
    code = script.main(["--stdio", "--mode", "auto", "--timeout", "20", "--", sys.executable, "-I", "-c", "pass"])
    out = capsys.readouterr()
    assert code == 1
    assert out.out == ""
    assert "mcp smoke: FAILED (stdio, auto)" in out.err
    assert "  - " in out.err
    assert "Traceback" not in out.err


def test_the_smoke_script_main_reports_an_unreachable_url_as_a_failure_not_a_traceback(script, capsys):
    code = script.main(["--url", "http://127.0.0.1:9/mcp", "--mode", "auto", "--timeout", "20"])
    out = capsys.readouterr()
    assert code == 1
    assert "mcp smoke: FAILED (streamable-http, auto)" in out.err
    assert "Traceback" not in out.err
    assert "127.0.0.1" not in out.err  # the URL is never echoed


def test_the_smoke_script_main_checks_its_arguments(script, capsys):
    assert script.main(["--stdio"]) == 64
    assert script.main(["--url", "http://127.0.0.1:8080/mcp", "--", "echo"]) == 64
    with pytest.raises(SystemExit):
        script.main([])
    capsys.readouterr()


# -- the checks of the script have teeth -----------------------------------------------------------------


class FakeClient:
    """An entered-client stand-in whose server can be made wrong one way at a time."""

    def __init__(self, **overrides):
        self.tools = {name: self._tool(name) for name in sorted(EIGHT)}
        self.instructions = "Standing line: " + disclaimer.STANDING_LINE
        self.latest = {"disclaimer": disclaimer.STANDING_LINE, "prints": []}
        self.status = {"disclaimer": disclaimer.STANDING_LINE}
        self.run = SimpleNamespace(is_error=True, structured_content={"code": "unauthorized"})
        self.latest_error = False
        self.__dict__.update(overrides)

    @staticmethod
    def _tool(name: str, *, read_only: bool | None = None):
        flag = name != "gli_run" if read_only is None else read_only
        return SimpleNamespace(name=name, annotations=SimpleNamespace(read_only_hint=flag))

    async def list_tools(self):
        return SimpleNamespace(tools=list(self.tools.values()))

    async def call_tool(self, name, arguments):
        if name == "gli_run":
            return self.run
        if name == "gli_latest":
            return SimpleNamespace(is_error=self.latest_error, structured_content=self.latest)
        return SimpleNamespace(is_error=False, structured_content=self.status)


def smoke_problems(script, **overrides):
    check_run = overrides.pop("check_run", True)
    expected = overrides.pop("expected_latest", None)
    return asyncio.run(script.smoke(FakeClient(**overrides), check_run=check_run, expected_latest=expected))


def test_a_correct_stand_in_server_has_no_problems(script):
    assert smoke_problems(script) == []


def test_a_missing_or_an_extra_tool_is_reported(script):
    tools = {k: v for k, v in FakeClient().tools.items() if k != "gli_explain"}
    assert any("gli_explain" in p for p in smoke_problems(script, tools=tools))
    extra = dict(FakeClient().tools)
    extra["gli_other"] = FakeClient._tool("gli_other")
    assert any("gli_other" in p for p in smoke_problems(script, tools=extra))


def test_instructions_that_are_missing_long_or_without_the_standing_line_are_reported(script):
    assert any("no instructions" in p for p in smoke_problems(script, instructions=""))
    assert any("limit" in p for p in smoke_problems(script, instructions=disclaimer.STANDING_LINE + "x" * 2000))
    assert any("standing line" in p for p in smoke_problems(script, instructions="short and wrong"))


def test_a_wrong_read_only_annotation_is_reported_either_way(script):
    tools = dict(FakeClient().tools)
    tools["gli_run"] = FakeClient._tool("gli_run", read_only=True)
    assert any("gli_run" in p and "read-only" in p for p in smoke_problems(script, tools=tools))
    tools = dict(FakeClient().tools)
    tools["gli_latest"] = FakeClient._tool("gli_latest", read_only=False)
    assert any("gli_latest" in p and "read-only" in p for p in smoke_problems(script, tools=tools))


def test_an_error_a_missing_or_wrong_disclaimer_and_a_differing_rest_json_are_reported(script):
    assert any("gli_latest" in p and "error" in p for p in smoke_problems(script, latest_error=True))
    assert any("gli_status" in p and "standing line" in p for p in smoke_problems(script, status={"disclaimer": "x"}))
    assert any("gli_latest" in p and "standing line" in p for p in smoke_problems(script, latest={"prints": []}))
    other = {"disclaimer": disclaimer.STANDING_LINE, "prints": [1]}
    assert any("differs from GET /v1/latest" in p for p in smoke_problems(script, expected_latest=other))
    assert smoke_problems(script, expected_latest=FakeClient().latest) == []


def test_gli_run_that_is_not_refused_over_http_is_reported_and_stdio_skips_the_call(script):
    allowed = SimpleNamespace(is_error=False, structured_content={"status": "ok"})
    assert any("unauthorized" in p for p in smoke_problems(script, run=allowed))
    assert smoke_problems(script, run=allowed, check_run=False) == []


def test_the_script_holds_no_token_and_sends_no_authorization_header(repo_root):
    text = (Path(repo_root) / "scripts" / "mcp_smoke.py").read_text(encoding="utf-8")
    assert "GLI_RUN_TOKEN" not in text
    assert "Authorization" not in text
