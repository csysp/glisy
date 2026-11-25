"""``gli serve`` and ``gli mcp`` (plan 05-14, RO-1, D-01, D-07, D-08, D11).

Offline (RQ-1): ``serve._run_server`` is replaced by a function that captures the ``uvicorn.Config`` and
drives its app through Starlette's ``TestClient`` (or the MCP helper over an ASGI transport), so no
listener is bound. The scheduler class is replaced by a stand-in that counts its loop and stop calls.
Everything runs on a fake clock; nothing waits. Tokens, webhook URLs and secrets are built at runtime.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import io
import json
import logging
import secrets
from pathlib import Path
from typing import ClassVar

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import cli_json, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, world_copy

from gli import cli, serve

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture(autouse=True)
def _own_log_handler():
    """``serve`` installs one stderr handler on the root logger; remove it after each test."""
    yield
    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, "_gli_serve", False):
            root.removeHandler(handler)


class StandIn:
    """A scheduler stand-in with the duck-typed surface the app needs; records how it was built and used."""

    instances: ClassVar[list[StandIn]] = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.enabled = True
        self.loops = 0
        self.stops = 0
        self._stopped = asyncio.Event()
        StandIn.instances.append(self)

    async def loop(self):
        self.loops += 1
        await self._stopped.wait()

    def stop(self):
        self.stops += 1
        self._stopped.set()


@pytest.fixture
def stand_in(monkeypatch):
    StandIn.instances = []
    monkeypatch.setattr(serve, "_scheduler_class", lambda: StandIn)
    return StandIn


class Server:
    """Replaces ``serve._run_server``: keeps the config, optionally drives the app, never binds a socket."""

    def __init__(self, monkeypatch, drive=None):
        self.configs: list = []
        self.results: list = []
        self._drive = drive
        monkeypatch.setattr(serve, "_run_server", self)

    def __call__(self, config):
        self.configs.append(config)
        if self._drive is not None:
            self.results.append(self._drive(config))

    @property
    def config(self):
        assert len(self.configs) == 1, "expected exactly one served config"
        return self.configs[0]


def serve_cli(db: Path, repo_root: Path, *flags: str, clock: FakeClock | None = None, env=None, transport=None):
    ctx = context(clock or FakeClock(AT), env=env, transport=transport)
    args = ["serve", *flags, "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()


# -- the tracer: serve builds and serves the whole app ------------------------------------------------


def test_serve_binds_loopback_port_8080_one_worker_without_access_log(db, repo_root, monkeypatch, stand_in):
    server = Server(monkeypatch)
    code, out, err = serve_cli(db, repo_root)
    assert code == 0, err
    assert out == ""
    config = server.config
    assert config.host == "127.0.0.1"
    assert config.port == 8080
    assert config.workers == 1
    assert config.log_config is None
    assert config.access_log is False
    assert config.server_header is False
    assert config.proxy_headers is False
    assert config.lifespan == "on"


def test_serve_takes_host_and_port_flags(db, repo_root, monkeypatch, stand_in):
    server = Server(monkeypatch)
    code, _out, err = serve_cli(db, repo_root, "--host", "0.0.0.0", "--port", "9123")
    assert code == 0, err
    assert (server.config.host, server.config.port) == ("0.0.0.0", 9123)


@pytest.mark.parametrize("port", ["0", "65536", "-1", "eighty"])
def test_serve_refuses_a_port_outside_1_to_65535_with_the_usage_exit(db, repo_root, monkeypatch, stand_in, capsys, port):
    server = Server(monkeypatch)
    code, _out, _err = serve_cli(db, repo_root, "--port", port)
    assert code == cli.EXIT_USAGE
    assert server.configs == []
    assert "--port" in capsys.readouterr().err  # argparse writes its usage error to the process stderr


def test_healthz_latest_and_the_scheduler_loop_through_the_served_app(db, repo_root, monkeypatch, stand_in):
    def drive(config):
        with rest_client(config.app) as client:
            health = rest_call(client, "GET", "/healthz")
            latest = rest_call(client, "GET", "/v1/latest")
            instance = stand_in.instances[0]
            # the lifespan has started the loop by the first request
            loops_while_serving = instance.loops
        return health, latest, loops_while_serving

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root)
    assert code == 0, err
    (health_status, health, _h), (latest_status, latest, _l), loops_while_serving = server.results[0]
    assert health_status == 200
    assert health["ok"] is True
    assert health["scheduler"] == {"enabled": True}
    assert latest_status == 200
    cli_code, expected, cli_err = cli_json(["latest"], db, repo_root, clock=FakeClock(AT))
    assert cli_code == 0, cli_err
    assert same_json(latest, expected)
    (instance,) = stand_in.instances
    assert loops_while_serving == 1
    assert (instance.loops, instance.stops) == (1, 1)  # started on lifespan entry, stopped on exit


def test_the_mcp_mount_of_the_served_app_answers_gli_latest_like_rest(db, repo_root, monkeypatch, stand_in):
    def drive(config):
        return mcp_http_call(config.app, "gli_latest", {})

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root)
    assert code == 0, err
    outcome = server.results[0]
    cli_code, expected, cli_err = cli_json(["latest"], db, repo_root, clock=FakeClock(AT))
    assert cli_code == 0, cli_err
    assert outcome.is_error is False
    assert same_json(outcome.structured, expected)
    (instance,) = stand_in.instances
    assert (instance.loops, instance.stops) == (1, 1)


def test_the_scheduler_is_built_with_the_settings_tick_and_the_notification_hooks(db, repo_root, monkeypatch, stand_in):
    Server(monkeypatch)
    code, _out, err = serve_cli(db, repo_root)
    assert code == 0, err
    (instance,) = stand_in.instances
    assert instance.kwargs["tick_seconds"] == 15 * 60
    assert callable(instance.kwargs["notify"])
    assert callable(instance.kwargs["notify_fault"])
    assert instance.kwargs["settings"].db_path == db


def test_the_serve_verb_is_listed_with_the_other_verbs():
    assert cli.VERBS["serve"] == ("gli.serve", "serve")
    assert json.dumps(sorted(cli.VERBS)).count("serve") == 1


def test_a_bearer_token_in_the_environment_is_never_written_to_stderr_or_stdout(db, repo_root, monkeypatch, stand_in):
    Server(monkeypatch)
    token = secrets.token_urlsafe(32)
    code, out, err = serve_cli(db, repo_root, env={"GLI_RUN_TOKEN": token})
    assert code == 0, err
    assert token not in out
    assert token not in err


def test_serve_reports_nothing_on_stdout_and_one_listening_line_on_stderr(db, repo_root, monkeypatch, stand_in):
    Server(monkeypatch)
    ctx = context(FakeClock(AT))
    stderr = io.StringIO()
    ctx.stderr = stderr
    code = cli.main(["serve", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)], ctx=ctx)
    assert code == 0
    assert ctx.stdout.getvalue() == ""
    assert "127.0.0.1:8080" in stderr.getvalue()
