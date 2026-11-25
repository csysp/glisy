"""The dead-man state on the freshness surface, with runs that stop (D-04, RO-2, T-5-41).

Everything is offline (RQ-1) on a fake clock. The webhook receiver is an ``httpx2.MockTransport`` handed
to the CLI through ``cli.Context.transport``; the URL and secret are built at runtime. The tracer is the
scenario in which runs stop: a run sends a heartbeat, the dead-man state stays clear inside the
threshold, turns overdue past it while the heartbeat stream is silent, and a new run clears it.
"""

from __future__ import annotations

import datetime as dt
import json
import secrets
from pathlib import Path

import httpx2
import pytest
from svc_stores import METHODOLOGY, context, damage
from svc_support import FakeClock
from svc_surfaces import cli_call, cli_json, rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli.api import build_app
from gli.config import load_settings
from gli.operations import Ops

T0 = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)


class Receiver:
    """A fake webhook receiver: answers 200 and records the decoded events."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.transport = httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.events.append(json.loads(request.content))
        return httpx2.Response(200)

    def named(self, name: str) -> list[dict]:
        return [e for e in self.events if e["event"] == name]


def webhook_env(**extra) -> dict[str, str]:
    """A runtime-built URL and secret: no key-shaped literal sits in source."""
    env = {
        "GLI_WEBHOOK_URL": f"https://hooks.{secrets.token_hex(4)}.test/{secrets.token_urlsafe(18)}",
        "GLI_WEBHOOK_SECRET": secrets.token_urlsafe(24),
    }
    env.update(extra)
    return env


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def at(days: float) -> FakeClock:
    return FakeClock(T0 + dt.timedelta(days=days))


def deadman(db, repo_root, days, env=None):
    code, doc, err = cli_json(["status"], db, repo_root, clock=at(days), env=env)
    assert code == 0, err
    return doc["deadman"]


def freshness(db, repo_root, days, env=None):
    settings = load_settings(env or {}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    app = build_app(Ops(settings, context(at(days), env=env)), allowed_hosts=HOSTS)
    with rest_client(app) as client:
        status, doc, _headers = rest_call(client, "GET", "/v1/freshness")
    assert status == 200
    return doc["deadman"]


def insert_runs(db, rows):
    """Append run rows (trigger, started_at, status) through the same guard-free path the tests use to damage a copy."""
    statements = [
        (
            'INSERT INTO run ("trigger", started_at, finished_at, status, code_version) VALUES (?, ?, ?, ?, ?)',
            (trigger, started, started, status, "test"),
        )
        for trigger, started, status in rows
    ]
    damage(db, statements)


# -- the tracer: runs stop on a fake clock ----------------------------------------------------


def test_runs_that_stop_turn_the_freshness_view_overdue_while_the_heartbeats_stop(db, repo_root):
    receiver = Receiver()
    env = webhook_env()

    # a run at T0 stores nothing new and sends exactly one heartbeat
    code, _out, err = cli_call(
        ["run", "--json", "--no-fetch"], db, repo_root, clock=FakeClock(T0), env=env, transport=receiver.transport
    )
    assert code == 0, err
    assert [e["event"] for e in receiver.events] == ["heartbeat"]

    # day 4: inside the threshold of five days
    inside = deadman(db, repo_root, 4)
    assert inside["overdue"] is False
    assert inside["days_since_success"] == 4.0
    assert inside["threshold_days"] == 5.0
    assert inside["last_success_at"] == "2026-12-09T12:00:00Z"
    assert inside["reason"] is None

    # day 6: runs have stopped; the CLI and /v1/freshness both say overdue and the receiver is silent
    late = deadman(db, repo_root, 6)
    assert late["overdue"] is True
    assert late["days_since_success"] == 6.0
    assert freshness(db, repo_root, 6)["overdue"] is True
    assert freshness(db, repo_root, 4)["overdue"] is False
    assert len(receiver.events) == 1

    # a new run at day 6 clears it and sends a second heartbeat
    code, _out, err = cli_call(
        ["run", "--json", "--no-fetch"], db, repo_root, clock=at(6), env=env, transport=receiver.transport
    )
    assert code == 0, err
    assert [e["event"] for e in receiver.events] == ["heartbeat", "heartbeat"]
    assert receiver.events[0]["run_id"] != receiver.events[1]["run_id"]
    cleared = deadman(db, repo_root, 6)
    assert cleared["overdue"] is False
    assert cleared["days_since_success"] == 0.0
    assert freshness(db, repo_root, 6)["overdue"] is False
