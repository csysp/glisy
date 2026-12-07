"""``gli serve`` and ``gli mcp`` (plan 05-14, RO-1, D-01, D-07, D-08, D11).

Offline (RQ-1): ``serve._run_server`` is replaced by a function that captures the ``uvicorn.Config`` and
drives its app through Starlette's ``TestClient`` (or the MCP helper over an ASGI transport), so no
listener is bound. The scheduler class is replaced by a stand-in that counts its loop and stop calls.
Everything runs on a fake clock; nothing waits. Tokens, webhook URLs and secrets are built at runtime.
"""

from __future__ import annotations

import asyncio
import contextlib
import datetime as dt
import io
import json
import logging
import secrets
import sqlite3
from pathlib import Path
from typing import ClassVar

import httpx2
import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import cli_json, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, world_copy

from gli import cli, mcp_server, runner, serve
from gli.config import load_settings
from gli.lock import single_run_lock
from gli.operations import Ops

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


# -- start-up: SQLite floor, store creation under the lock ---------------------------------------------


def _user_version(db: Path) -> int:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def test_serve_creates_and_migrates_the_store_in_an_empty_directory_before_serving(
    tmp_path, repo_root, monkeypatch, stand_in
):
    from gli.store import SCHEMA_VERSION

    target = tmp_path / "data"
    target.mkdir()
    db = target / "gli.db"
    assert not db.exists()
    seen = {}

    def drive(config):
        seen["exists_when_served"] = db.is_file()
        seen["version"] = _user_version(db)

    Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root)
    assert code == 0, err
    assert seen == {"exists_when_served": True, "version": SCHEMA_VERSION}
    assert (db.stat().st_mode & 0o777) == 0o600
    assert Path(f"{db}.lock").exists()


def test_serve_below_the_sqlite_floor_exits_1_naming_the_version_and_serves_nothing(
    tmp_path, repo_root, monkeypatch, stand_in
):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 46, 1))
    server = Server(monkeypatch)
    db = tmp_path / "gli.db"
    code, out, err = serve_cli(db, repo_root)
    assert code == cli.EXIT_FAULT
    assert out == ""
    assert "SQLite 3.46.1 is older than the required 3.51.3" in err
    assert server.configs == []
    assert not db.exists()
    assert stand_in.instances == []


def test_the_development_override_lets_serve_continue_below_the_floor(tmp_path, repo_root, monkeypatch, stand_in):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 46, 1))
    server = Server(monkeypatch)
    db = tmp_path / "gli.db"
    code, _out, err = serve_cli(db, repo_root, env={"GLI_ALLOW_OLD_SQLITE": "1"})
    assert code == 0, err
    assert len(server.configs) == 1
    assert db.is_file()


def _held_lock_context(db: Path, release_after: int | None):
    """A context whose clock sleeps release the lock the test holds after ``release_after`` sleeps."""
    stack = contextlib.ExitStack()
    stack.enter_context(single_run_lock(db))
    clock = FakeClock(AT)
    ctx = context(clock)

    def sleep(seconds: float) -> None:
        clock.sleep(seconds)
        if release_after is not None and len(clock.sleeps) == release_after:
            stack.close()

    ctx.sleep = sleep
    return ctx, clock, stack


def _serve_in(ctx, db: Path, repo_root: Path):
    args = ["serve", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    return cli.main(args, ctx=ctx), ctx.stderr.getvalue()


def test_a_held_lock_is_waited_out_three_times_then_serving_goes_on(tmp_path, repo_root, monkeypatch, stand_in):
    db = tmp_path / "gli.db"
    ctx, clock, stack = _held_lock_context(db, release_after=3)
    server = Server(monkeypatch)
    try:
        code, err = _serve_in(ctx, db, repo_root)
    finally:
        stack.close()
    assert code == 0, err
    assert clock.sleeps == [2.0, 2.0, 2.0]
    assert len(server.configs) == 1
    assert db.is_file()


def test_a_lock_held_throughout_with_no_store_file_exits_4_after_the_attempts(
    tmp_path, repo_root, monkeypatch, stand_in
):
    db = tmp_path / "gli.db"
    ctx, clock, stack = _held_lock_context(db, release_after=None)
    server = Server(monkeypatch)
    try:
        code, err = _serve_in(ctx, db, repo_root)
    finally:
        stack.close()
    assert code == cli.EXIT_BUSY
    assert clock.sleeps == [2.0] * 29  # 30 attempts, a sleep between each
    assert server.configs == []
    assert "single-run lock" in err
    assert not db.exists()


def test_a_lock_held_throughout_but_a_store_present_serves_after_the_attempts(db, repo_root, monkeypatch, stand_in):
    ctx, clock, stack = _held_lock_context(db, release_after=None)
    server = Server(monkeypatch)
    try:
        code, err = _serve_in(ctx, db, repo_root)
    finally:
        stack.close()
    assert code == 0, err
    assert clock.sleeps == [2.0] * 29
    assert len(server.configs) == 1


# -- scheduler wiring ---------------------------------------------------------------------------------


def test_no_scheduler_gives_enabled_false_and_builds_no_scheduler(db, repo_root, monkeypatch, stand_in):
    def drive(config):
        with rest_client(config.app) as client:
            return rest_call(client, "GET", "/healthz")

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root, "--no-scheduler")
    assert code == 0, err
    status, health, _headers = server.results[0]
    assert status == 200
    assert health["ok"] is True
    assert health["scheduler"] == {"enabled": False}
    assert stand_in.instances == []


def test_tick_minutes_flag_sets_the_tick_and_the_environment_is_the_default(db, repo_root, monkeypatch, stand_in):
    Server(monkeypatch)
    code, _out, err = serve_cli(db, repo_root, "--tick-minutes", "5")
    assert code == 0, err
    assert stand_in.instances[-1].kwargs["tick_seconds"] == 300
    code, _out, err = serve_cli(db, repo_root, env={"GLI_TICK_MINUTES": "30"})
    assert code == 0, err
    assert stand_in.instances[-1].kwargs["tick_seconds"] == 1800
    code, _out, err = serve_cli(db, repo_root, "--tick-minutes", "2", env={"GLI_TICK_MINUTES": "30"})
    assert code == 0, err
    assert stand_in.instances[-1].kwargs["tick_seconds"] == 120


@pytest.mark.parametrize("minutes", ["0", "0.5", "1441", "soon"])
def test_a_tick_outside_the_settings_range_is_a_usage_error(db, repo_root, monkeypatch, stand_in, capsys, minutes):
    server = Server(monkeypatch)
    code, _out, _err = serve_cli(db, repo_root, "--tick-minutes", minutes)
    assert code == cli.EXIT_USAGE
    assert server.configs == []
    assert "--tick-minutes" in capsys.readouterr().err


# -- notifications from the served process ------------------------------------------------------------


class Receiver(httpx2.MockTransport):
    """Answers every request 200 and keeps the JSON events it was sent; one runtime-built host."""

    def __init__(self) -> None:
        self.host = f"hooks.{secrets.token_hex(4)}.test"
        self.path = secrets.token_urlsafe(18)
        self.secret = secrets.token_urlsafe(24)
        self.token = secrets.token_urlsafe(32)
        self.events: list[dict] = []
        super().__init__(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        assert request.url.host == self.host, "only the webhook receiver may be called"
        self.events.append(json.loads(request.content))
        return httpx2.Response(200)

    def env(self) -> dict[str, str]:
        return {
            "GLI_WEBHOOK_URL": f"https://{self.host}/{self.path}",
            "GLI_WEBHOOK_SECRET": self.secret,
            "GLI_RUN_TOKEN": self.token,
        }

    def names(self) -> list[str]:
        return [event["event"] for event in self.events]

    def bearer(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


@pytest.fixture
def receiver() -> Receiver:
    return Receiver()


def test_post_runs_through_the_served_app_delivers_a_heartbeat(db, repo_root, monkeypatch, stand_in, receiver):
    def drive(config):
        with rest_client(config.app) as client:
            return rest_call(client, "POST", "/v1/runs", body={"fetch": False}, headers=receiver.bearer())

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root, env=receiver.env(), transport=receiver)
    assert code == 0, err
    status, report, _headers = server.results[0]
    assert status == 200, report
    assert report["status"] == "ok"
    assert receiver.names().count("heartbeat") == 1
    heartbeat = next(e for e in receiver.events if e["event"] == "heartbeat")
    assert heartbeat["run_id"] == report["run_id"]
    assert heartbeat["run_status"] == "ok"
    # the secrets of this test appear nowhere in the process output
    assert receiver.secret not in err
    assert receiver.token not in err


def test_post_runs_that_raises_sends_one_failure_notice_with_the_type_name_only(
    db, repo_root, monkeypatch, stand_in, receiver
):
    def boom(*_args, **_kwargs):
        raise RuntimeError("detail that must not reach the receiver " + receiver.secret)

    monkeypatch.setattr(runner, "run_once", boom)

    def drive(config):
        with rest_client(config.app) as client:
            return rest_call(client, "POST", "/v1/runs", body={"fetch": False}, headers=receiver.bearer())

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root, env=receiver.env(), transport=receiver)
    assert code == 0, err
    status, body, _headers = server.results[0]
    assert status == 500
    assert body["code"] == "fault"
    assert receiver.names() == ["failure"]
    assert receiver.events[0]["failure_codes"] == ["run:RuntimeError"]
    assert receiver.secret not in json.dumps(receiver.events)
    assert receiver.secret not in err


def test_post_runs_refused_for_a_busy_lock_or_a_missing_token_sends_nothing(
    db, repo_root, monkeypatch, stand_in, receiver
):
    def drive(config):
        with rest_client(config.app) as client:
            no_token = rest_call(client, "POST", "/v1/runs", body={"fetch": False})
            with single_run_lock(db):
                busy = rest_call(client, "POST", "/v1/runs", body={"fetch": False}, headers=receiver.bearer())
        return no_token, busy

    server = Server(monkeypatch, drive)
    code, _out, err = serve_cli(db, repo_root, env=receiver.env(), transport=receiver)
    assert code == 0, err
    (no_token_status, _b1, _h1), (busy_status, busy_body, _h2) = server.results[0]
    assert no_token_status == 401
    assert busy_body["code"] == "busy"
    assert busy_status in (409, 503)
    assert receiver.events == []


class Recording:
    """The real scheduler class, remembered, so a test can run its tick without a loop or a clock."""

    instances: ClassVar[list] = []

    @classmethod
    def factory(cls):
        from gli.scheduler import Scheduler

        class _Recording(Scheduler):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                cls.instances.append(self)

        return _Recording


@pytest.fixture
def real_scheduler(monkeypatch):
    Recording.instances = []
    monkeypatch.setattr(serve, "_scheduler_class", Recording.factory)
    return Recording


def ok_report(run_id: int = 99):
    return runner.RunReport(
        run_id=run_id, status="ok", started_at="2026-12-09T12:00:00Z", finished_at="2026-12-09T12:00:01Z"
    )


def test_a_scheduler_run_sends_a_heartbeat_through_the_same_hooks(db, repo_root, monkeypatch, real_scheduler, receiver):
    monkeypatch.setattr(runner, "run_once", lambda *_a, **_k: ok_report())
    Server(monkeypatch)
    code, _out, err = serve_cli(db, repo_root, env=receiver.env(), transport=receiver)
    assert code == 0, err
    (scheduler,) = real_scheduler.instances
    outcome = asyncio.run(scheduler.tick())
    assert outcome.result == "ran:ok"
    assert receiver.names() == ["heartbeat"]
    assert receiver.events[0]["run_id"] == 99


def test_a_scheduler_run_fault_sends_a_failure_notice_once_per_interval_and_again_after_a_recovery(
    db, repo_root, monkeypatch, real_scheduler, receiver
):
    attempts = {"n": 0}
    outcomes = ["raise", "raise", "raise", "ok", "raise"]

    def run_once(*_args, **_kwargs):
        attempts["n"] += 1
        if outcomes[attempts["n"] - 1] == "raise":
            raise RuntimeError("detail that must not reach the receiver " + receiver.secret)
        return ok_report()

    monkeypatch.setattr(runner, "run_once", run_once)
    clock = FakeClock(AT)
    Server(monkeypatch)
    code, _out, err = serve_cli(db, repo_root, clock=clock, env=receiver.env(), transport=receiver)
    assert code == 0, err
    (scheduler,) = real_scheduler.instances

    def tick(advance_hours: float):
        clock.advance(hours=advance_hours)
        return asyncio.run(scheduler.tick())

    first = tick(0)
    assert first.result == "fault:RuntimeError"
    assert receiver.names() == ["failure"]
    assert receiver.events[0]["failure_codes"] == ["run:RuntimeError"]
    assert receiver.events[0]["run_id"] is None
    # seven hours later the refetch interval (6 h) has passed: the persistent fault is announced again
    second = tick(7)
    assert second.result == "fault:RuntimeError"
    assert receiver.names() == ["failure", "failure"]
    # one hour after that: still the same fault inside the interval, recorded but not announced
    third = tick(1)
    assert third.result == "fault:RuntimeError"
    assert receiver.names() == ["failure", "failure"]
    # a run that finishes clears the memory; the next fault is announced at once
    recovered = tick(7)
    assert recovered.result == "ran:ok"
    assert receiver.names() == ["failure", "failure", "heartbeat"]
    again = tick(7)
    assert again.result == "fault:RuntimeError"
    assert receiver.names() == ["failure", "failure", "heartbeat", "failure"]
    assert receiver.secret not in json.dumps(receiver.events)
    assert receiver.secret not in err


def test_without_a_webhook_url_the_hooks_send_nothing_and_nothing_fails(db, repo_root, monkeypatch, real_scheduler):
    monkeypatch.setattr(runner, "run_once", lambda *_a, **_k: ok_report())
    Server(monkeypatch)
    transport = httpx2.MockTransport(lambda request: pytest.fail("no request may be made without a webhook URL"))
    code, _out, err = serve_cli(db, repo_root, transport=transport)
    assert code == 0, err
    (scheduler,) = real_scheduler.instances
    assert asyncio.run(scheduler.tick()).result == "ran:ok"


# -- settings problems --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("variable", "value"),
    [("GLI_ALLOWED_HOSTS", "bad host!"), ("GLI_RUN_TOKEN", "too short"), ("GLI_TICK_MINUTES", "never")],
)
def test_a_malformed_setting_exits_1_naming_the_variable_and_never_the_value(
    db, repo_root, monkeypatch, stand_in, variable, value
):
    server = Server(monkeypatch)
    code, out, err = serve_cli(db, repo_root, env={variable: value})
    assert code == cli.EXIT_FAULT
    assert out == ""
    assert variable in err
    assert value not in err
    assert server.configs == []


# -- gli mcp ------------------------------------------------------------------------------------------


class FakeStdio:
    """Replaces ``mcp_server.run_stdio``: remembers the operations and never starts a protocol loop."""

    def __init__(self, monkeypatch):
        self.calls: list = []
        monkeypatch.setattr(mcp_server, "run_stdio", self.calls.append)


def mcp_cli(db: Path, repo_root: Path, *, env=None):
    ctx = context(FakeClock(AT), env=env)
    args = ["mcp", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()


def test_the_serve_and_mcp_verbs_point_at_the_serve_module():
    assert cli.VERBS["serve"] == ("gli.serve", "serve")
    assert cli.VERBS["mcp"] == ("gli.serve", "mcp")


def test_mcp_with_a_missing_store_exits_1_with_the_message_on_stderr_and_nothing_on_stdout(
    tmp_path, repo_root, monkeypatch
):
    stdio = FakeStdio(monkeypatch)
    missing = tmp_path / "nowhere.db"
    code, out, err = mcp_cli(missing, repo_root)
    assert code == cli.EXIT_FAULT
    assert out == ""
    assert err == f"gli: no store at {missing}\n"
    assert stdio.calls == []
    assert not missing.exists()  # never created: stdio does not open the writer


def test_mcp_hands_read_only_operations_to_the_stdio_server_and_writes_nothing(db, repo_root, monkeypatch):
    stdio = FakeStdio(monkeypatch)
    before = file_digest(db)
    code, out, err = mcp_cli(db, repo_root)
    assert code == 0, err
    assert out == ""
    (ops,) = stdio.calls
    assert ops.settings.db_path == db
    assert ops.after_run is None  # gli_run over stdio runs like `gli run`; the notices are the HTTP process's
    assert file_digest(db) == before
    assert not Path(f"{db}.lock").exists()


def test_run_stdio_builds_the_server_without_a_token_requirement_and_runs_stdio(db, repo_root, monkeypatch):
    built = {}

    class Fake:
        def run(self, transport):
            built["transport"] = transport

    def build_server(ops, *, require_token, token=None):
        built.update(ops=ops, require_token=require_token, token=token)
        return Fake()

    monkeypatch.setattr(mcp_server, "build_server", build_server)
    ops = Ops(load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY), context(FakeClock(AT)))
    mcp_server.run_stdio(ops)
    assert built == {"ops": ops, "require_token": False, "token": None, "transport": "stdio"}


def test_mcp_logging_goes_to_stderr_and_a_token_in_the_environment_never_appears(db, repo_root, monkeypatch):
    FakeStdio(monkeypatch)
    token = secrets.token_urlsafe(32)
    ctx = context(FakeClock(AT), env={"GLI_RUN_TOKEN": token})
    args = ["mcp", "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    assert cli.main(args, ctx=ctx) == 0
    marked = [h for h in logging.getLogger().handlers if getattr(h, "_gli_serve", False)]
    assert len(marked) == 1
    assert marked[0].stream is ctx.stderr
    logging.getLogger("gli.test").error("token %s", token)
    assert token not in ctx.stderr.getvalue()
    assert ctx.stdout.getvalue() == ""


@pytest.mark.parametrize(("variable", "value"), [("GLI_RUN_TOKEN", "too short"), ("GLI_DEADMAN_DAYS", "never")])
def test_mcp_with_a_malformed_setting_exits_1_naming_the_variable(db, repo_root, monkeypatch, variable, value):
    stdio = FakeStdio(monkeypatch)
    code, out, err = mcp_cli(db, repo_root, env={variable: value})
    assert code == cli.EXIT_FAULT
    assert out == ""
    assert variable in err
    assert value not in err
    assert stdio.calls == []


def test_mcp_names_the_resolved_store_path_when_it_came_from_the_environment(tmp_path, repo_root, monkeypatch):
    FakeStdio(monkeypatch)
    missing = tmp_path / "from-env.db"
    ctx = context(FakeClock(AT), env={"GLI_DB": str(missing)})
    code = cli.main(["mcp", "--methodology", str(Path(repo_root) / METHODOLOGY)], ctx=ctx)
    assert code == cli.EXIT_FAULT
    assert ctx.stderr.getvalue() == f"gli: no store at {missing}\n"
    assert ctx.stdout.getvalue() == ""
