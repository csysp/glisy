"""The opt-in live canary reports shape only, never touches the store, and the default run is offline (RQ-1, D-07).

Tracer: ``gli canary`` is refused without ``GLI_CANARY=1``; with it, a transport over the recorded
sources answers every connector, and the report holds status, HTTP statuses, unit labels, series
ids, last observation date and row count, never an observation value, and no database file appears.
The last tests prove the default run cannot open a socket: a polite client with no injected
transport fails at the guard. ``test_live_canary_shape`` is the only test that would reach the real
hosts; it is marked ``canary`` and skipped unless ``GLI_CANARY=1``.
"""

from __future__ import annotations

import io
import json
import os
import socket
from pathlib import Path

import httpx2
import pytest
from svc_support import FakeClock, FixtureTransport

from gli import cli
from gli.connectors import KNOWN, PRIMARY_ORDER, nyfed, pboc
from gli.connectors.base import FetchContext
from gli.httpclient import FetchFailed, PoliteClient
from gli.redact import canonical_url

ROOTS = ("tests/fixtures", "tests/fixtures_history")
RECORDED_NYFED_END = "2026-11-17"
CLOCK_NYFED_END = "2026-11-24"
ENV_ON = {"GLI_CANARY": "1", "GLI_FRED_KEYLESS_ROUTE": "1"}
MIN_VALUE_CHARS = 5  # shorter numbers occur inside dates and counts by chance


def _prefer_recorded(old: Path, new: Path) -> Path:
    """Two fixtures with one URL: keep the live recording over the history copy."""
    return old if "fixtures_history" in new.parts else new


@pytest.fixture
def recorded_transport(repo_root):
    """Every recorded source, the NY Fed window end moved to the fake clock's day."""
    probe = FakeClock()
    request_url = next(iter(nyfed.CONNECTOR.requests(FetchContext(now=probe.now(), settings=None)))).url
    alias = {canonical_url(request_url): canonical_url(request_url.replace(CLOCK_NYFED_END, RECORDED_NYFED_END))}
    return FixtureTransport.from_roots([repo_root / root for root in ROOTS], prefer=_prefer_recorded, aliases=alias)


class Out:
    def __init__(self, code: int, out: str, err: str):
        self.code, self.out, self.err = code, out, err


def canary(argv, *, transport, env, clock=None) -> Out:
    clock = clock or FakeClock()
    out, err = io.StringIO(), io.StringIO()
    ctx = cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env=env,
        stdout=out,
        stderr=err,
    )
    return Out(cli.main(["canary", *argv], ctx=ctx), out.getvalue(), err.getvalue())


# -- opt-in ------------------------------------------------------------------------------------


def test_canary_without_the_flag_exits_64_and_makes_no_request(tmp_path):
    transport = FixtureTransport({})
    run = canary(["--json", "--db", str(tmp_path / "gli.db")], transport=transport, env={})
    assert run.code == 64
    assert "opt-in" in run.err and "GLI_CANARY=1" in run.err
    assert run.out == "" and transport.requests == []
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("value", ["0", "", "true", "yes", " 1"])
def test_only_the_exact_value_1_opts_in(tmp_path, value):
    transport = FixtureTransport({})
    run = canary(["--db", str(tmp_path / "gli.db")], transport=transport, env={"GLI_CANARY": value})
    assert run.code == 64 and transport.requests == []


# -- shape only --------------------------------------------------------------------------------


def test_canary_reports_shape_for_every_primary_connector_and_no_value(repo_root, tmp_path, recorded_transport):
    db = tmp_path / "gli.db"
    run = canary(["--json", "--db", str(db)], transport=recorded_transport, env=ENV_ON)
    assert run.code == 0, run.err + run.out
    report = json.loads(run.out)
    assert report["ok"] is True
    shapes = {c["connector"]: c for c in report["connectors"]}
    assert tuple(shapes) == PRIMARY_ORDER
    for shape in shapes.values():
        assert set(shape) == {
            "connector",
            "status",
            "http_statuses",
            "unit_labels",
            "series_ids",
            "last_observation_date",
            "rows",
            "failures",
        }
        assert shape["status"] == "ok" and shape["http_statuses"] == [200] and shape["failures"] == []
        assert shape["rows"] > 0 and shape["series_ids"] and shape["last_observation_date"]
    assert shapes["pboc"]["series_ids"] == ["cn_m2", "cn_pboc_assets"]
    assert any("Yuan" in label for label in shapes["pboc"]["unit_labels"])
    assert shapes["boj"]["last_observation_date"] == "2026-10"
    assert recorded_transport.misses == []
    assert not db.exists() and list(tmp_path.iterdir()) == []


def test_the_output_holds_none_of_the_parsed_values(repo_root, tmp_path, recorded_transport):
    run = canary(["--json", "--db", str(tmp_path / "gli.db")], transport=recorded_transport, env=ENV_ON)
    assert run.code == 0, run.err
    # parse the same recorded sources again and collect every value's text
    from gli import connectors
    from gli.connectors.base import Payload

    checked = 0
    clock = FakeClock()
    for name in PRIMARY_ORDER:
        connector = connectors.load(name)
        fresh = FixtureTransport.from_roots(
            [repo_root / root for root in ROOTS],
            prefer=_prefer_recorded,
            aliases=recorded_transport._aliases,
        )
        with PoliteClient(
            fresh,
            allowed_hosts=connector.allowed_hosts,
            pause_s=0.0,
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            now=clock.now,
            max_bytes=20_000_000,
        ) as client:
            from gli.config import load_settings

            results = connector.fetch(client, FetchContext(now=clock.now(), settings=load_settings(ENV_ON), purpose="canary"))
        for item in results:
            assert isinstance(item, Payload)
            for obs in connector.parse(item).observations:
                for text in {str(obs.value), repr(obs.value), f"{obs.value:g}"}:
                    if len(text) >= MIN_VALUE_CHARS:
                        checked += 1
                        assert text not in run.out, f"a parsed value appears in the canary output ({name})"
    assert checked > 10_000


def test_the_plain_text_report_names_each_connector_without_values(tmp_path, recorded_transport):
    run = canary(["--db", str(tmp_path / "gli.db")], transport=recorded_transport, env=ENV_ON)
    assert run.code == 0, run.err
    lines = run.out.splitlines()
    assert [line.split(":")[0] for line in lines] == list(PRIMARY_ORDER)
    assert all("ok" in line and "rows" in line for line in lines)


def test_connectors_option_limits_the_run_to_those_two(tmp_path, recorded_transport):
    run = canary(["--json", "--connectors", "ecb,boj", "--db", str(tmp_path / "gli.db")], transport=recorded_transport, env=ENV_ON)
    assert run.code == 0, run.err
    assert [c["connector"] for c in json.loads(run.out)["connectors"]] == ["ecb", "boj"]
    hosts = {url.split("/")[2] for _method, url in recorded_transport.requests}
    assert hosts == {"data-api.ecb.europa.eu", "www.stat-search.boj.or.jp"}


def test_a_fallback_only_connector_is_asked_for_the_series_it_backs_up(tmp_path, recorded_transport):
    run = canary(["--json", "--connectors", "bis", "--db", str(tmp_path / "gli.db")], transport=recorded_transport, env=ENV_ON)
    assert run.code == 0, run.err
    (shape,) = json.loads(run.out)["connectors"]
    assert shape["connector"] == "bis" and shape["rows"] > 0 and shape["series_ids"]


def test_fred_without_a_key_is_reported_skipped_and_not_failed(tmp_path):
    transport = FixtureTransport({})
    run = canary(["--json", "--connectors", "fred", "--db", str(tmp_path / "gli.db")], transport=transport, env={"GLI_CANARY": "1"})
    assert run.code == 0, run.err
    (shape,) = json.loads(run.out)["connectors"]
    assert shape["status"] == "skipped" and shape["rows"] == 0 and transport.requests == []


def test_an_unknown_connector_name_is_a_usage_error(tmp_path):
    transport = FixtureTransport({})
    for names in ("ice", "ecb,ice", ",", "../etc"):
        run = canary(["--connectors", names, "--db", str(tmp_path / "gli.db")], transport=transport, env=ENV_ON)
        assert run.code == 64, names
    assert transport.requests == [] and "ice" not in KNOWN


# -- failures ----------------------------------------------------------------------------------


def test_a_connector_failure_is_reported_with_its_code_and_exits_2(tmp_path, recorded_transport):
    db = tmp_path / "gli.db"
    empty = FixtureTransport({})  # every request answers 599: the source looks broken
    run = canary(["--json", "--connectors", "ecb,boj", "--db", str(db)], transport=empty, env=ENV_ON)
    assert run.code == 2
    report = json.loads(run.out)
    assert report["ok"] is False
    for shape in report["connectors"]:
        assert shape["status"] == "failed" and shape["http_statuses"] == [599] and shape["failures"]
        assert shape["rows"] == 0
    assert not db.exists() and list(tmp_path.iterdir()) == []


def test_a_timeout_is_reported_by_code_and_nothing_is_written(tmp_path):
    def handler(request):
        raise httpx2.ConnectTimeout("simulated", request=request)

    clock = FakeClock()
    run = canary(
        ["--json", "--connectors", "nyfed", "--db", str(tmp_path / "gli.db")],
        transport=httpx2.MockTransport(handler),
        env=ENV_ON,
        clock=clock,
    )
    assert run.code == 2
    (shape,) = json.loads(run.out)["connectors"]
    assert shape["status"] == "failed" and shape["failures"] == ["rp:timeout"]
    assert list(tmp_path.iterdir()) == []
    assert clock.sleeps, "retries wait through the injected sleep, not the wall clock"


def test_the_pause_between_calls_to_one_host_is_two_seconds(tmp_path, recorded_transport):
    clock = FakeClock()
    run = canary(["--json", "--connectors", "ecb", "--db", str(tmp_path / "gli.db")], transport=recorded_transport, env=ENV_ON, clock=clock)
    assert run.code == 0, run.err
    assert len(recorded_transport.requests) == 3 and clock.sleeps and all(s <= 2.0 for s in clock.sleeps)
    assert sum(clock.sleeps) >= 4.0 - 1e-6  # three requests to one host, two pauses


def test_the_canary_never_opens_the_store():
    source = (Path(__file__).parents[2] / "src" / "gli" / "canary.py").read_text(encoding="utf-8")
    for forbidden in ("open_writer", "open_reader", "sqlite3", "single_run_lock"):
        assert forbidden not in source


def test_the_key_never_reaches_the_output(tmp_path, recorded_transport, sentinel_key):
    env = {"GLI_CANARY": "1", "GLI_FRED_API_KEY": sentinel_key}
    run = canary(["--json", "--connectors", "fred", "--db", str(tmp_path / "gli.db")], transport=FixtureTransport({}), env=env)
    assert sentinel_key not in run.out and sentinel_key not in run.err
    assert run.code == 2  # the keyed v1 route has no recording; every request answered 599


# -- the default run is offline ---------------------------------------------------------------


def test_a_real_transport_request_fails_at_the_socket_guard():
    client = PoliteClient(None, allowed_hosts=pboc.ALLOWED_HOSTS, pause_s=0.0, sleep=lambda _s: None)
    with client, pytest.raises(FetchFailed) as caught:
        client.get(pboc.INDEX_URL)
    assert caught.value.code == "transport"


def test_the_socket_guard_names_the_rule():
    with pytest.raises(RuntimeError, match=r"RQ-1"):
        socket.create_connection(("www.pbc.gov.cn", 443))
    with pytest.raises(RuntimeError, match=r"RQ-1"):
        socket.getaddrinfo("www.pbc.gov.cn", 443)
    with pytest.raises(RuntimeError, match=r"RQ-1"):
        socket.socket().connect(("127.0.0.1", 9))


def test_the_canary_with_no_transport_in_the_default_run_cannot_reach_a_host(tmp_path):
    """Opted in but with the real transport: the guard turns every request into a transport failure."""
    run = canary(["--json", "--connectors", "pboc", "--db", str(tmp_path / "gli.db")], transport=None, env=ENV_ON)
    assert run.code == 2
    (shape,) = json.loads(run.out)["connectors"]
    assert shape["status"] == "failed" and shape["failures"] == ["index:transport"]


# -- the live canary (never in the default run) ----------------------------------------------


@pytest.mark.canary
@pytest.mark.skipif(
    os.environ.get("GLI_CANARY") != "1",
    reason="test_live_canary_shape makes live calls to the publishers; set GLI_CANARY=1 to run it",
)
def test_live_canary_shape():
    """Against the real hosts, only when GLI_CANARY=1: the report keeps its shape and holds no value."""
    out, err = io.StringIO(), io.StringIO()
    ctx = cli.Context(env=dict(os.environ), stdout=out, stderr=err)
    code = cli.main(["canary", "--json", "--db", os.devnull], ctx=ctx)
    assert code in (0, 2), err.getvalue()
    report = json.loads(out.getvalue())
    assert [c["connector"] for c in report["connectors"]] == list(PRIMARY_ORDER)
    for shape in report["connectors"]:
        assert shape["status"] in ("ok", "failed", "skipped")
        assert set(shape) >= {"http_statuses", "unit_labels", "series_ids", "last_observation_date", "rows"}
