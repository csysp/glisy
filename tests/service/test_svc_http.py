"""The one HTTP path (D-02, D-12, D-30): recorded bodies replayed offline through `fetch`."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from svc_fixtures import FIXTURES, FixtureWorld

from gli.connectors import http

pytestmark = pytest.mark.usefixtures("sleeps")

ECB_RECENT = FIXTURES / "ecb" / "ilm_recent"


def _recorded_url(base: Path) -> str:
    return str(json.loads(base.with_suffix(".meta.json").read_text(encoding="utf-8"))["url"])


def test_tracer_a_recorded_ecb_body_is_fetched_with_a_redacted_url_and_one_attempt():
    world = FixtureWorld()
    world.add_recorded(ECB_RECENT.with_suffix(".csv"))
    url = _recorded_url(ECB_RECENT)
    client = http.make_client(transport=world.transport())

    result = http.fetch(client, url)

    assert result.body == ECB_RECENT.with_suffix(".csv").read_bytes()
    assert result.status == 200
    assert result.attempts == 1
    assert result.url_redacted == url
    assert "content-encoding" not in result.headers
    assert len(world.requests) == 1
