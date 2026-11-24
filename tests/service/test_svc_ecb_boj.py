"""ECB and BOJ connectors reproduce the golden inputs from the recorded history (RD-1, RD-2).

Every body is a recorded fixture read from disk; no socket is opened (the offline guard in
conftest is active). A golden comparison counts the rows missing from the parse, the extra rows
and the rows whose value differs, and each count must be zero.
"""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import pytest
from svc_support import load_sidecar

from gli.connectors import base, ecb
from gli.redact import canonical_url

HISTORY = "tests/fixtures_history"
FIXTURES = "tests/fixtures"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
NOW = dt.datetime(2026, 11, 17, 21, 0, 0, tzinfo=dt.UTC)
CTX = base.FetchContext(now=NOW, settings=None)


def _payload(repo_root: Path, rel: str, connector, route: str, *, status: int | None = None, body: bytes | None = None):
    """A stored payload built from a recorded body and its sidecar (url, status, content type)."""
    path = repo_root / rel
    info = load_sidecar(path)
    return base.Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=connector.source_key_for(info["url"]),
        route=route,
        url_redacted=canonical_url(info["url"]),
        status=int(info["status"]) if status is None else status,
        content_type=info["headers"].get("content-type", ""),
        body=path.read_bytes() if body is None else body,
        fetched_at="2026-11-24T12:00:00Z",
    )


def _golden(repo_root: Path, series_id: str) -> dict[str, str]:
    with (repo_root / GOLDEN).open(encoding="utf-8", newline="") as handle:
        return {r["obs_date"]: r["value"] for r in csv.DictReader(handle) if r["series_id"] == series_id}


def _research_input(repo_root: Path, name: str) -> dict[str, str]:
    path = repo_root / f"research/phase1/inputs/{name}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["obs_date"]: r["value"] for r in csv.DictReader(handle)}


def _diff(parsed: dict[str, float], golden: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
    """(missing from the parse, extra in the parse, differing values) against golden text values."""
    missing = sorted(set(golden) - set(parsed))
    extra = sorted(set(parsed) - set(golden))
    differing = sorted(d for d in set(parsed) & set(golden) if parsed[d] != float(golden[d]))
    return missing, extra, differing


def _series(result: base.ParseResult, series_id: str) -> dict[str, float]:
    return {o.obs_date: o.value for o in result.observations if o.series_id == series_id}


# ---------------------------------------------------------------------------
# Task 1 tracer: ILM
# ---------------------------------------------------------------------------


def test_ilm_history_through_the_connector_equals_golden_eurosystem_assets(repo_root):
    payload = _payload(repo_root, f"{HISTORY}/ecb/ilm_eurosystem_assets_full.csv", ecb.CONNECTOR, "ILM")
    assert payload.source_key == "ecb:ILM:W.U2.C.T000000.Z5.Z01"
    result = ecb.CONNECTOR.parse(payload)
    parsed = _series(result, "ea_eurosystem_assets")
    golden = _golden(repo_root, "ea_eurosystem_assets")
    assert _diff(parsed, golden) == ([], [], [])
    assert len(parsed) == len(golden) == 1298
    # from 2002-12 the research count is 1,250 weekly rows
    assert sum(1 for d in parsed if d >= "2002-12") == 1250
    assert {o.series_id for o in result.observations} == {"ea_eurosystem_assets"}
    assert all(o.role == "primary" and o.source_key == payload.source_key for o in result.observations)
    assert result.unit_labels == {"ea_eurosystem_assets": "EUR 6"}


def test_ecb_live_request_urls_equal_the_three_recorded_sidecar_urls(repo_root):
    recorded = {
        "ILM": f"{HISTORY}/ecb/ilm_eurosystem_assets_full.meta.json",
        "BSI": f"{HISTORY}/ecb/bsi_m2_full.meta.json",
        "EXR": f"{HISTORY}/ecb/exr_reference_rates_2013_onward.meta.json",
    }
    requests = {r.route: r for r in ecb.CONNECTOR.requests(CTX)}
    assert set(requests) == set(recorded)
    for route, sidecar in recorded.items():
        expected = canonical_url(load_sidecar(repo_root / sidecar)["url"])
        assert canonical_url(requests[route].url) == expected
        assert requests[route].source_key == ecb.CONNECTOR.source_key_for(expected)
        assert requests[route].params is None and requests[route].headers is None
