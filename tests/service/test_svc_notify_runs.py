"""Failure notice, heartbeat and Monday update from ``gli run`` for every outcome (D-03, D-04, RO-1, RO-2, T-5-42).

Everything is offline (RQ-1) on a fake clock. One ``httpx2.MockTransport`` serves both the sources and
the receiver: requests to the runtime-built receiver host are recorded and answered, everything else
goes to the recorded fixtures (or to a fixed failure status for one broken host). The webhook URL and
secret are built at runtime, so no key-shaped literal sits in source. Notification never changes a
run's exit code or what the store holds, and the URL and secret appear nowhere in any output.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import secrets
import sqlite3
from pathlib import Path

import httpx2
import pytest
from svc_stores import backfill_store, copy_store
from svc_support import FakeClock, FixtureTransport
from svc_surfaces import cli_call
from svc_worlds import RUN1_AT, combined_world, recorded_transport, world_copy

from gli import runner
from gli.lock import single_run_lock

T0 = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
KEYLESS = {"GLI_FRED_KEYLESS_ROUTE": "1"}


class Routed(httpx2.MockTransport):
    """The receiver host is recorded and answered; one source host may be broken; the rest go to ``inner``."""

    def __init__(self, host: str, inner, *, broken: dict[str, int] | None = None, receiver=None) -> None:
        self.host = host
        self.inner = inner
        self.broken = dict(broken or {})
        self.receiver = receiver  # None: answer 200; an int: that status; an exception class: raise it
        self.events: list[dict] = []
        self.received: list[httpx2.Request] = []
        self.source_hosts: list[str] = []
        super().__init__(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == self.host:
            self.received.append(request)
            self.events.append(json.loads(request.content))
            if isinstance(self.receiver, type) and issubclass(self.receiver, Exception):
                raise self.receiver("receiver unreachable", request=request)
            return httpx2.Response(200 if self.receiver is None else int(self.receiver))
        self.source_hosts.append(request.url.host)
        status = self.broken.get(request.url.host)
        if status is not None:
            return httpx2.Response(status, content=b"unavailable")
        return self.inner.handle_request(request)

    def names(self) -> list[str]:
        return [e["event"] for e in self.events]


class Hook:
    """A runtime-built webhook URL and secret, and the environment that carries them."""

    def __init__(self) -> None:
        self.host = f"hooks.{secrets.token_hex(4)}.test"
        self.path = secrets.token_urlsafe(18)
        self.secret = secrets.token_urlsafe(24)
        self.url = f"https://{self.host}/{self.path}"

    def env(self, **extra) -> dict[str, str]:
        return {"GLI_WEBHOOK_URL": self.url, "GLI_WEBHOOK_SECRET": self.secret, **KEYLESS, **extra}

    def values(self) -> tuple[str, ...]:
        return (self.url, self.host, self.path, self.secret)


@pytest.fixture
def hook() -> Hook:
    return Hook()


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def run(db, repo_root, clock, transport, env, *flags):
    return cli_call(["run", "--json", *flags], db, repo_root, clock=clock, env=env, transport=transport)


def db_bytes(db: Path) -> bytes:
    data = Path(db).read_bytes()
    for suffix in ("-wal", "-shm"):
        side = Path(f"{db}{suffix}")
        if side.exists():
            data += side.read_bytes()
    return data


def table_counts(db: Path, tables) -> dict[str, int]:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
    finally:
        conn.close()


# -- every primary connector fails ------------------------------------------------------------------


def test_a_failed_run_sends_one_failure_event_naming_each_failed_connector_and_no_heartbeat(db, repo_root, hook):
    transport = Routed(hook.host, FixtureTransport({}))
    code, out, err = run(db, repo_root, FakeClock(T0), transport, hook.env(), "--force")
    assert code == 1, err
    report = json.loads(out)
    assert report["status"] == "failed"
    failed = sorted(f"{c['name']}:failed" for c in report["connectors"] if c["status"] == "failed")
    assert failed, report["connectors"]
    assert transport.names() == ["failure"]
    event = transport.events[0]
    assert sorted(event["failure_codes"]) == failed
    assert event["run_status"] == "failed"
    assert event["run_id"] == report["run_id"]


# -- one connector fails (partial) --------------------------------------------------------------------


def test_a_partial_run_sends_failure_then_heartbeat(db, repo_root, hook):
    inner = recorded_transport(repo_root, today=T0.date().isoformat())
    transport = Routed(hook.host, inner, broken={"data-api.ecb.europa.eu": 500})
    code, out, err = run(db, repo_root, FakeClock(T0), transport, hook.env(), "--force")
    assert code == 2, err
    report = json.loads(out)
    assert report["status"] == "partial"
    names = transport.names()
    assert names[-2:] == ["failure", "heartbeat"]
    assert set(names[:-2]) <= {"monday_update"}
    failure = transport.events[-2]
    # the codes are connector names with their status, never detail text; ecb is the broken host. The recorded
    # BOJ files do not parse at this clock either (recorded fact), so the codes come from the report itself.
    expected = [f"{c['name']}:failed" for c in report["connectors"] if c["status"] == "failed"]
    assert "ecb:failed" in expected and len(expected) < len(report["connectors"])
    assert failure["failure_codes"] == expected
    assert failure["run_status"] == "partial"
    assert transport.events[-1]["run_status"] == "partial"
    assert hook.host not in transport.source_hosts


# -- a run that stores live prints -----------------------------------------------------------------------


def test_a_run_that_stores_live_prints_sends_one_monday_update_per_print_before_the_heartbeat(
    tmp_path_factory, tmp_path, repo_root, hook
):
    db = copy_store(backfill_store(tmp_path_factory, repo_root), tmp_path / "gli.db")
    inner = recorded_transport(repo_root, today=RUN1_AT.date().isoformat())
    transport = Routed(hook.host, inner)
    code, out, err = run(db, repo_root, FakeClock(RUN1_AT), transport, hook.env(), "--force")
    assert code == 0, err
    report = json.loads(out)
    stored = [(p["kind"], p["ref_period"]) for p in report["prints_stored"]]
    assert sorted(stored) == [("flash", "2026-10"), ("nowcast", "2026-11")]
    assert transport.names() == ["monday_update", "monday_update", "heartbeat"]
    updates = transport.events[:2]
    assert [(e["status"], e["period"]) for e in updates] == stored
    for event, printed in zip(updates, report["prints_stored"], strict=True):
        assert event["print_id"] == printed["print_id"]
        assert isinstance(event["score"], float)
        assert event["band"] and event["display"]
        assert event["run_id"] == report["run_id"]
    assert transport.events[-1]["run_status"] == "ok"
    for event in transport.received:
        assert event.method == "POST" and str(event.url) == hook.url


# -- the run raises -----------------------------------------------------------------------------------------


def test_a_run_that_raises_exits_one_and_sends_one_failure_carrying_the_exception_type(
    db, repo_root, hook, monkeypatch
):
    def boom(*_args, **_kwargs):
        raise RuntimeError(f"upstream said {hook.url} with {hook.secret}")

    monkeypatch.setattr(runner, "_compute_due", boom)
    transport = Routed(hook.host, FixtureTransport({}))
    code, out, err = run(db, repo_root, FakeClock(T0), transport, hook.env(), "--no-fetch")
    assert code == 1
    assert out == ""
    assert err == "gli: failed (RuntimeError)\n"
    assert transport.names() == ["failure"]
    assert transport.events[0]["failure_codes"] == ["run:RuntimeError"]
    assert transport.events[0]["run_id"] is None
    body = json.dumps(transport.events[0])
    assert "upstream said" not in body and hook.secret not in body and hook.url not in body


# -- the lock is held ---------------------------------------------------------------------------------------


def test_a_busy_run_sends_nothing(db, repo_root, hook):
    transport = Routed(hook.host, FixtureTransport({}))
    with single_run_lock(db):
        code, _out, err = run(db, repo_root, FakeClock(T0), transport, hook.env(), "--force")
    assert code == 4
    assert err.strip() == "gli: another run holds the lock"
    assert transport.events == [] and transport.source_hosts == []


# -- no webhook configured ----------------------------------------------------------------------------------


def test_with_no_webhook_url_nothing_is_sent_and_the_exit_codes_are_unchanged(db, repo_root):
    def never(request):
        raise AssertionError("no call is expected")

    transport = httpx2.MockTransport(never)
    code, out, err = run(db, repo_root, FakeClock(T0), transport, KEYLESS, "--no-fetch")
    assert code == 0, err
    assert json.loads(out)["status"] == "ok"


def test_a_failed_run_without_a_webhook_url_still_exits_one_and_sends_nothing(db, repo_root, hook):
    transport = Routed(hook.host, FixtureTransport({}))
    env = {k: v for k, v in hook.env().items() if not k.startswith("GLI_WEBHOOK")}
    code, _out, err = run(db, repo_root, FakeClock(T0), transport, env, "--force")
    assert code == 1, err
    assert transport.events == []


# -- notification never changes the run ------------------------------------------------------------------------


@pytest.mark.parametrize("receiver", [500, 410, httpx2.ConnectError])
def test_a_failing_receiver_changes_neither_the_exit_code_nor_the_store(db, tmp_path, repo_root, hook, receiver):
    twin = copy_store(db, tmp_path / "twin.db")
    inner = recorded_transport(repo_root, today=T0.date().isoformat())
    quiet = Routed(hook.host, inner, broken={"data-api.ecb.europa.eu": 500})
    code_quiet, out_quiet, _ = run(twin, repo_root, FakeClock(T0), quiet, KEYLESS, "--force")
    loud = Routed(hook.host, recorded_transport(repo_root, today=T0.date().isoformat()),
                  broken={"data-api.ecb.europa.eu": 500}, receiver=receiver)
    clock = FakeClock(T0)
    code, out, err = run(db, repo_root, clock, loud, hook.env(), "--force")
    assert (code_quiet, code) == (2, 2), err
    assert json.loads(out)["status"] == json.loads(out_quiet)["status"] == "partial"
    tables = ("observation", "print", "run", "run_connector", "source_fetch", "raw_payload")
    assert table_counts(db, tables) == table_counts(twin, tables)
    assert loud.events  # the receiver was tried
    assert err == ""


# -- no leak -----------------------------------------------------------------------------------------------------


def test_the_webhook_url_and_secret_appear_nowhere_in_output_logs_or_the_database(
    db, repo_root, hook, monkeypatch, caplog
):
    caplog.set_level(logging.DEBUG)
    seen: list[str] = []

    # a failing receiver exercises the error paths of the sender
    inner = recorded_transport(repo_root, today=T0.date().isoformat())
    transport = Routed(hook.host, inner, broken={"data-api.ecb.europa.eu": 500}, receiver=httpx2.ConnectError)
    code, out, err = run(db, repo_root, FakeClock(T0), transport, hook.env(), "--force")
    assert code == 2
    seen += [out, err]

    # a raising run whose exception text carries the values
    def boom(*_args, **_kwargs):
        raise RuntimeError(f"{hook.url} {hook.secret}")

    monkeypatch.setattr(runner, "_compute_due", boom)
    code, out, err = run(db, repo_root, FakeClock(T0 + dt.timedelta(days=1)), Routed(hook.host, FixtureTransport({})), hook.env(), "--no-fetch")
    assert code == 1
    seen += [out, err]

    text = "\n".join(seen) + "\n" + caplog.text
    data = db_bytes(db)
    for value in hook.values():
        assert value not in text, "a webhook value reached output or a log"
        assert value.encode() not in data, "a webhook value reached the database"
