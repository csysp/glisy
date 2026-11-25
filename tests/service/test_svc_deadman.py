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
from svc_worlds import combined_world, empty_store, world_copy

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


# -- edge cases (D-04, DECISIONS K149) ----------------------------------------------------------


def test_an_empty_store_is_not_overdue_and_says_no_run_yet(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    view = deadman(store, repo_root, 30)
    assert view["overdue"] is False
    assert view["reason"] == "no run yet"
    assert view["last_success_run_id"] is None
    assert view["last_success_at"] is None
    assert view["days_since_success"] is None


def test_runs_that_never_succeeded_are_measured_from_the_first_run(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    insert_runs(
        store,
        [
            ("run", "2026-12-01T12:00:00Z", "failed"),
            ("run", "2026-12-03T12:00:00Z", "failed"),
            ("run", "2026-12-05T12:00:00Z", None),  # unfinished
        ],
    )
    soon = deadman(store, repo_root, -5)  # 2026-12-04: three days after the first run
    assert soon["overdue"] is False
    assert soon["reason"] == "no successful run yet"
    assert soon["days_since_success"] == 3.0
    assert soon["last_success_at"] is None
    later = deadman(store, repo_root, 0)  # 2026-12-09: eight days after the first run
    assert later["overdue"] is True
    assert later["days_since_success"] == 8.0
    assert later["reason"] == "no successful run yet"


def test_a_partial_run_counts_as_alive(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    insert_runs(store, [("run", "2026-12-08T12:00:00Z", "partial")])
    view = deadman(store, repo_root, 0)
    assert view["overdue"] is False
    assert view["days_since_success"] == 1.0
    assert view["last_success_at"] == "2026-12-08T12:00:00Z"
    assert view["reason"] is None


def test_backfill_and_override_runs_do_not_count_as_alive(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    insert_runs(
        store,
        [
            ("run", "2026-11-20T12:00:00Z", "ok"),
            ("backfill", "2026-12-08T12:00:00Z", "ok"),
            ("override", "2026-12-08T13:00:00Z", "ok"),
        ],
    )
    view = deadman(store, repo_root, 0)
    assert view["last_success_at"] == "2026-11-20T12:00:00Z"
    assert view["days_since_success"] == 19.0
    assert view["overdue"] is True


def test_an_alive_run_older_than_a_failed_newer_one_still_counts(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    insert_runs(store, [("run", "2026-12-07T12:00:00Z", "ok"), ("run", "2026-12-08T12:00:00Z", "failed")])
    view = deadman(store, repo_root, 0)
    assert view["last_success_at"] == "2026-12-07T12:00:00Z"
    assert view["overdue"] is False


def test_the_world_store_reads_its_newest_run_trigger_ok_run(db, repo_root):
    view = deadman(db, repo_root, 0)  # world runs: 2026-11-24T15:00Z and 2026-12-08T14:00Z, both ok
    assert view["last_success_at"] == "2026-12-08T14:00:00Z"
    assert view["days_since_success"] == 0.92
    assert view["overdue"] is False
    assert "K149" in view["rule"]


# -- the configurable threshold (GLI_DEADMAN_DAYS) ------------------------------------------------


def test_gli_deadman_days_moves_the_threshold(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    insert_runs(store, [("run", "2026-12-03T12:00:00Z", "ok")])  # 2026-12-09T12:00 is day 6
    env = {"GLI_DEADMAN_DAYS": "7"}
    inside = deadman(store, repo_root, 0, env)
    assert inside["overdue"] is False and inside["threshold_days"] == 7.0
    assert deadman(store, repo_root, 2, env)["overdue"] is True  # day 8
    assert deadman(store, repo_root, 0)["overdue"] is True  # the default five days


@pytest.mark.parametrize("value", ["0", "x", "-1", "nan"])
def test_a_bad_gli_deadman_days_exits_one_naming_the_variable(db, repo_root, value):
    code, out, err = cli_call(["status", "--json"], db, repo_root, clock=at(0), env={"GLI_DEADMAN_DAYS": value})
    assert code == 1
    assert out == ""
    assert "GLI_DEADMAN_DAYS" in err


# -- the text form ---------------------------------------------------------------------------------


def test_the_text_form_shows_the_deadman_line_and_the_standing_line(db, repo_root):
    from gli import disclaimer

    code, out, err = cli_call(["status"], db, repo_root, clock=at(0))
    assert code == 0, err
    assert "dead-man: ok, last successful run 2026-12-08T14:00:00Z (0.92 days ago" in out
    assert out.rstrip().endswith(disclaimer.STANDING_LINE)
    code, out, err = cli_call(["status"], db, repo_root, clock=at(20))
    assert code == 0, err
    assert "dead-man: OVERDUE, last successful run 2026-12-08T14:00:00Z" in out


def test_the_text_form_names_the_no_run_reason(tmp_path, repo_root):
    store = empty_store(tmp_path / "gli.db", repo_root)
    code, out, err = cli_call(["status"], store, repo_root, clock=at(0))
    assert code == 0, err
    assert "dead-man: ok, no run yet" in out
