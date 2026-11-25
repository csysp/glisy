"""The outbound webhook (D-03, D-04, K149, T-5-10 to T-5-14), proven against a fake receiver only.

Every test passes an ``httpx2.MockTransport`` through ``cli.Context.transport``; no socket is
opened (the autouse guard in ``conftest.py`` refuses one). The URL, secret and token values are
built at runtime so no key-shaped literal sits in source.
"""

from __future__ import annotations

import hashlib
import hmac
import io

import httpx2
from svc_support import FakeClock, scripted_transport

from gli import cli, disclaimer
from gli.config import load_settings
from gli.runner import RunReport
from gli.webhook import WebhookEvent, notify_after_run

HOST = "hooks.example.test"
PATH = "/".join(["", "".join(["Pq3x"] * 6), "deliver"])
SECRET = "".join(["Zq7_Lm"] * 6)
URL = f"https://{HOST}{PATH}"


def webhook_env(**extra):
    env = {"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": SECRET}
    env.update(extra)
    return env


def context(transport, clock=None, env=None):
    clock = clock or FakeClock()
    return cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env=env or {},
        stdout=io.StringIO(),
        stderr=io.StringIO(),
    )


def settings_for(tmp_path, env=None):
    return load_settings(env if env is not None else webhook_env(), db=tmp_path / "none.db")


def report(status="ok", connectors=(), run_id=7):
    return RunReport(
        run_id=run_id,
        status=status,
        started_at="2026-11-24T15:00:00Z",
        finished_at="2026-11-24T15:01:00Z",
        connectors=list(connectors),
    )


# -- the tracer: a run report becomes a signed heartbeat that a receiver accepts ---------------


def test_an_ok_run_report_becomes_one_signed_heartbeat_post(tmp_path):
    transport = scripted_transport([httpx2.Response(200)])
    clock = FakeClock()
    codes = notify_after_run(report("ok"), settings_for(tmp_path), context(transport, clock))
    assert codes == ["delivered"]
    assert len(transport.calls) == 1
    request = transport.calls[0]
    assert request.method == "POST"
    assert str(request.url) == URL
    body = request.content
    event = WebhookEvent.model_validate_json(body)
    assert event.event == "heartbeat"
    assert event.run_id == 7
    assert event.run_status == "ok"
    assert event.disclaimer == disclaimer.STANDING_LINE
    assert event.sent_at == "2026-11-24T12:00:00Z"
    assert request.headers["x-gli-event"] == "heartbeat"
    timestamp = request.headers["x-gli-timestamp"]
    assert timestamp == event.sent_at
    expected = "sha256=" + hmac.new(SECRET.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    assert request.headers["x-gli-signature"] == expected
    assert request.headers["content-type"] == "application/json"
    assert "authorization" not in request.headers
