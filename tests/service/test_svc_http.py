"""The one HTTP path (D-02, D-12, D-30): recorded bodies replayed offline through `fetch`."""

from __future__ import annotations

import datetime as dt
import email.utils
import inspect
import json
import logging
import traceback
from pathlib import Path

import httpx2
import pytest
import svc_fixtures
from svc_fixtures import FIXTURES, FIXTURES_HISTORY, FixtureWorld, Reply

from gli.connectors import http

pytestmark = pytest.mark.usefixtures("sleeps")

ECB_RECENT = FIXTURES / "ecb" / "ilm_recent"

SENTINEL = "".join(["s3nt"] * 8)  # 32 lower-case alphanumeric characters, built at runtime (no folded constant)
URL = "https://example.test/data.csv?series=A"
URL2 = "https://other.test/data.csv?series=A"


def _recorded_url(base: Path) -> str:
    return str(json.loads(base.with_suffix(".meta.json").read_text(encoding="utf-8"))["url"])


def make(world: FixtureWorld):
    return http.make_client(transport=world.transport())


def reply(status=200, body=b"a,b\n1,2\n", **headers):
    return Reply(status, headers, body)


# -- tracer -----------------------------------------------------------------------------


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


# -- retries and waits ------------------------------------------------------------------


def test_a_429_then_a_200_takes_two_attempts_and_one_wait_of_the_base_backoff(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(429), reply(200)])
    result = http.fetch(make(world), URL)
    assert result.status == 200 and result.attempts == 2
    assert sleeps == [http.BACKOFF_BASE_S]


def test_jitter_adds_up_to_a_quarter_of_the_base_and_waits_grow(sleeps, monkeypatch):
    monkeypatch.setattr(http, "_random", lambda: 1.0)
    world = FixtureWorld()
    world.script(URL, [reply(503), reply(503), reply(200)])
    result = http.fetch(make(world), URL)
    assert result.attempts == 3
    assert sleeps == [2.0 * 1.25, 4.0 * 1.25]
    assert http._backoff(12) == http.MAX_WAIT_S


def test_three_500s_raise_a_status_error_with_the_attempt_count(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(500)] * 3)
    with pytest.raises(http.FetchError) as raised:
        http.fetch(make(world), URL)
    err = raised.value
    assert (err.kind, err.status, err.attempts) == ("status", 500, 3)
    assert err.url_redacted == URL
    assert sleeps == [2.0, 4.0]  # no wait after the last attempt
    assert len(world.requests) == 3


def test_a_connect_error_then_a_200_succeeds(sleeps):
    world = FixtureWorld()
    world.script(URL, [httpx2.ConnectError, reply(200)])
    result = http.fetch(make(world), URL)
    assert result.status == 200 and result.attempts == 2
    assert sleeps == [2.0]


def test_three_timeouts_raise_a_timeout_error(sleeps):
    world = FixtureWorld()
    world.script(URL, [httpx2.ReadTimeout] * 3)
    with pytest.raises(http.FetchError) as raised:
        http.fetch(make(world), URL)
    assert (raised.value.kind, raised.value.attempts) == ("timeout", 3)
    assert "ReadTimeout" not in str(raised.value)
    assert sleeps == [2.0, 4.0]


def test_a_proxy_denial_is_not_retried(sleeps):
    world = FixtureWorld()
    world.script(URL, [httpx2.ProxyError])
    with pytest.raises(http.FetchError) as raised:
        http.fetch(make(world), URL)
    assert (raised.value.kind, raised.value.attempts) == ("proxy", 1)
    assert sleeps == []


def test_retry_after_seconds_is_honoured(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(429, **{"Retry-After": "7"}), reply(200)])
    http.fetch(make(world), URL)
    assert sleeps == [7.0]


def test_retry_after_as_an_http_date_waits_until_that_instant(sleeps):
    when = sleeps.utcnow() + dt.timedelta(seconds=30)
    stamp = email.utils.format_datetime(when, usegmt=True)
    world = FixtureWorld()
    world.script(URL, [reply(503, **{"Retry-After": stamp}), reply(200)])
    http.fetch(make(world), URL)
    assert sleeps == [30.0]


def test_a_hostile_retry_after_is_capped_and_an_unparseable_one_falls_back_to_backoff(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(429, **{"Retry-After": "600"}), reply(429, **{"Retry-After": "soon"}), reply(200)])
    http.fetch(make(world), URL)
    assert sleeps == [http.MAX_WAIT_S, 4.0]


def test_a_retry_after_date_in_the_past_waits_zero(sleeps):
    stamp = email.utils.format_datetime(sleeps.utcnow() - dt.timedelta(seconds=90), usegmt=True)
    world = FixtureWorld()
    world.script(URL, [reply(429, **{"Retry-After": stamp}), reply(200)])
    http.fetch(make(world), URL)
    # no extra backoff, but the per-host pause still spaces the two request starts
    assert sleeps == [0.0, http.HOST_PAUSE_S]


def test_400_and_404_are_returned_after_one_attempt(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(400, body=b"bad"), reply(404, body=b"gone")])
    client = make(world)
    first = http.fetch(client, URL)
    second = http.fetch(client, URL)
    assert (first.status, first.attempts, first.body) == (400, 1, b"bad")
    assert (second.status, second.attempts, second.body) == (404, 1, b"gone")
    assert 429 in http.RETRY_STATUS and 400 not in http.RETRY_STATUS and 404 not in http.RETRY_STATUS


def test_retry_404_retries_a_404_and_returns_the_later_200(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(404), reply(200, body=b"table")])
    result = http.fetch(make(world), URL, retry_404=True)
    assert (result.status, result.body, result.attempts) == (200, b"table", 2)


def test_retry_404_returns_the_last_404_when_every_attempt_is_a_404(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(404)] * 3)
    result = http.fetch(make(world), URL, retry_404=True)
    assert (result.status, result.attempts) == (404, 3)


def test_a_redirect_is_returned_not_followed(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(302, body=b"", Location="https://elsewhere.test/")])
    result = http.fetch(make(world), URL)
    assert result.status == 302 and result.headers["location"] == "https://elsewhere.test/"
    assert len(world.requests) == 1


# -- pacing -----------------------------------------------------------------------------


def test_two_requests_to_one_host_wait_the_pause_and_two_hosts_do_not(sleeps):
    world = FixtureWorld()
    world.add(URL, b"x")
    world.add("https://example.test/second.csv", b"y")
    world.add(URL2, b"z")
    client = make(world)
    http.fetch(client, URL)
    assert sleeps == []
    http.fetch(client, URL2)  # another host: no wait
    assert sleeps == []
    http.fetch(client, "https://example.test/second.csv")  # same host as the first
    assert sleeps == [http.HOST_PAUSE_S]


# -- size cap ---------------------------------------------------------------------------


def test_a_body_over_the_cap_raises_too_large(sleeps):
    world = FixtureWorld()
    world.add(URL, b"x" * 11)
    with pytest.raises(http.FetchError) as raised:
        http.fetch(make(world), URL, max_bytes=10)
    assert (raised.value.kind, raised.value.attempts) == ("too_large", 1)
    assert http.fetch(make(world), URL, max_bytes=11).body == b"x" * 11


def test_the_cap_stops_reading_at_the_chunk_that_crosses_it(sleeps):
    pulled: list[int] = []

    def chunks():
        for index in range(1000):
            pulled.append(index)
            yield b"x" * 5

    client = http.make_client(
        transport=httpx2.MockTransport(lambda request: httpx2.Response(200, content=chunks()))
    )
    with pytest.raises(http.FetchError) as raised:
        http.fetch(client, URL, max_bytes=12)
    assert raised.value.kind == "too_large"
    assert len(pulled) == 3  # 5, 10, then 15 crosses the cap


def test_the_default_cap_covers_the_largest_recorded_body():
    history = FIXTURES_HISTORY / "nyfed" / "rp_results_2003_onward.json"
    assert history.stat().st_size < http.MAX_BYTES
    assert http.MAX_BYTES == 32 * 1024 * 1024


# -- secrets in a body ------------------------------------------------------------------


@pytest.mark.parametrize("status", [200, 400])
def test_a_body_that_echoes_the_key_is_refused_and_no_copy_is_kept(sleeps, status):
    world = FixtureWorld()
    page = f"<html>You asked for https://example.test/data.csv?api_key={SENTINEL}</html>"
    world.add("https://example.test/data.csv", page, status=status)
    with pytest.raises(http.FetchError) as raised:
        http.fetch(
            make(world), "https://example.test/data.csv", params={"api_key": SENTINEL}, secrets=(SENTINEL,)
        )
    err = raised.value
    assert (err.kind, err.status) == ("secret_in_body", status)
    assert err.args == (str(err),)
    assert SENTINEL not in str(err) and SENTINEL not in repr(err)
    assert not [name for name in vars(err) if "body" in name]


def test_without_a_declared_secret_the_same_body_is_returned(sleeps):
    world = FixtureWorld()
    world.add(URL, b"plain")
    assert http.fetch(make(world), URL).body == b"plain"


# -- the key never leaks, under every failure shape -------------------------------------

SHAPES = {
    "429_500_500": [reply(429), reply(500), reply(500)],
    "timeout": [httpx2.ReadTimeout] * 3,
    "connect_error": [httpx2.ConnectError] * 3,
    "429_then_ok": [reply(429), reply(200)],
    "ok": [reply(200)],
    "bad_request": [reply(400, body=b"Bad Request")],
}


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_the_sentinel_never_reaches_an_error_a_log_line_or_the_returned_url(sleeps, caplog, shape):
    caplog.set_level(logging.DEBUG)
    world = FixtureWorld()
    world.script("https://example.test/fred?series_id=WALCL", SHAPES[shape])
    client = make(world)
    seen: list[str] = []
    try:
        result = http.fetch(
            client,
            "https://example.test/fred",
            params={"series_id": "WALCL", "api_key": SENTINEL},
            headers={"Authorization": f"Bearer {SENTINEL}"},
            secrets=(SENTINEL,),
        )
    except http.FetchError as err:
        seen += [str(err), repr(err), err.url_redacted, "".join(traceback.format_exception(err))]
        # a transport error is raised `from None`: no cause, and the context is suppressed
        assert err.__cause__ is None
        assert err.__context__ is None or err.__suppress_context__
    else:
        seen += [result.url_redacted, repr(result)]
    # the key really was on the wire, in the URL and in the header
    assert all(SENTINEL in url for url in world.request_urls)
    assert all(SENTINEL in request.headers["authorization"] for request in world.requests)
    seen += [record.getMessage() for record in caplog.records] + [caplog.text]
    assert SENTINEL not in "\n".join(seen)
    if shape not in {"ok", "bad_request"}:
        # the check is not vacuous: the wrapper did log its retries, redacted
        assert any(record.name == "gli.connectors.http" for record in caplog.records)


def test_redact_and_canonical_url_drop_every_secret_form():
    url = f"https://user:pw@example.test/p?a=1&API_KEY={SENTINEL}&token=zz&b=%5B#frag"
    assert http.canonical_url(url) == "https://example.test/p?a=1&b=["
    text = f"see https://example.test/p?a=1&api_key={SENTINEL} and {SENTINEL} again"
    redacted = http.redact(text, (SENTINEL,))
    assert SENTINEL not in redacted and "api_key=***" in redacted
    assert http.redact("nothing here", ("",)) == "nothing here"


def test_a_fetch_error_is_built_from_its_fields_only():
    err = http.FetchError("status", "https://example.test/x?a=1", status=503, attempts=3)
    assert str(err) == "status for https://example.test/x?a=1, status 503, after 3 attempts"
    assert (err.kind, err.status, err.attempts) == ("status", 503, 3)


def test_an_unparseable_url_raises_a_fetch_error_without_echoing_it(sleeps):
    with pytest.raises(http.FetchError) as raised:
        http.fetch(make(FixtureWorld()), f"https://example.test:{SENTINEL}/x")
    assert raised.value.kind == "invalid_request"
    assert SENTINEL not in str(raised.value)


def test_an_unmapped_request_fails_the_test_naming_the_redacted_url(sleeps):
    world = FixtureWorld()
    with pytest.raises(AssertionError) as raised:
        http.fetch(make(world), "https://example.test/nope", params={"api_key": SENTINEL, "a": "1"})
    assert "unmapped request" in str(raised.value) and "a=1" in str(raised.value)
    assert SENTINEL not in str(raised.value)


# -- the client -------------------------------------------------------------------------


def test_make_client_defaults(monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:9")
    client = http.make_client()
    assert client.follow_redirects is False
    assert client.headers["user-agent"] == http.USER_AGENT
    assert http.USER_AGENT.startswith("gli/")
    # the default transport is the one with no connection retries ...
    assert inspect.signature(httpx2.HTTPTransport.__init__).parameters["retries"].default == 0
    # ... and, unlike an explicit transport, it still honours the environment proxy
    assert client._mounts
    assert not httpx2.Client(transport=httpx2.HTTPTransport(retries=0))._mounts
    client.close()


@pytest.mark.parametrize("name", ["httpx", "httpcore", "httpx2", "httpcore2"])
def test_the_library_loggers_are_held_at_warning(name):
    assert logging.getLogger(name).level == logging.WARNING


# -- the four httpx2 behaviours that matter (why the wrapper exists, D-30, D-32) ---------


def _plain_client(handler):
    return httpx2.Client(transport=httpx2.MockTransport(handler))


def test_httpx2_puts_the_full_url_in_the_status_error_message():
    client = _plain_client(lambda request: httpx2.Response(429, content=b"slow"))
    response = client.get(f"https://example.test/a?api_key={SENTINEL}")
    with pytest.raises(httpx2.HTTPStatusError) as raised:
        response.raise_for_status()
    assert SENTINEL in str(raised.value)


def test_httpx2_connect_error_message_is_clean_but_its_request_holds_the_key():
    def handler(request):
        raise httpx2.ConnectError("refused", request=request)

    client = _plain_client(handler)
    with pytest.raises(httpx2.ConnectError) as raised:
        client.get(f"https://example.test/a?api_key={SENTINEL}")
    assert SENTINEL not in str(raised.value)
    assert SENTINEL in repr(raised.value.request)


def test_httpx2_info_log_line_holds_the_full_url_when_its_logger_is_at_info(caplog):
    client = _plain_client(lambda request: httpx2.Response(200, content=b"ok"))
    with caplog.at_level(logging.INFO, logger="httpx2"):
        client.get(f"https://example.test/a?api_key={SENTINEL}")
    assert SENTINEL in caplog.text
    # at the level the wrapper holds the logger, the same request logs nothing
    caplog.clear()
    client.get(f"https://example.test/a?api_key={SENTINEL}")
    assert SENTINEL not in caplog.text


def test_a_decoded_body_replayed_with_content_encoding_gzip_raises_decoding_error():
    def handler(request):
        return httpx2.Response(200, headers={"content-encoding": "gzip"}, content=b"plain body")

    with pytest.raises(httpx2.DecodingError):
        _plain_client(handler).get("https://example.test/x")
    # the harness drops the encoding header, so the recorded decoded body replays
    world = FixtureWorld()
    world.add(
        "https://example.test/x",
        b"plain body",
        headers={"content-encoding": "gzip", "content-length": "99"},
    )
    assert http.fetch(make(world), "https://example.test/x").body == b"plain body"


def test_a_decoding_error_in_the_wrapper_is_a_fetch_error_not_a_retry(sleeps):
    def handler(request):
        return httpx2.Response(200, headers={"content-encoding": "gzip"}, content=b"plain body")

    client = http.make_client(transport=httpx2.MockTransport(handler))
    with pytest.raises(http.FetchError) as raised:
        http.fetch(client, "https://example.test/x")
    assert (raised.value.kind, raised.value.attempts) == ("decoding", 1)


def test_a_plus_in_a_path_is_kept_and_a_bracket_in_a_query_key_is_percent_encoded():
    client = httpx2.Client()
    request = client.build_request("GET", "https://example.test/a+b/c", params={"page[size]": "20"})
    assert str(request.url) == "https://example.test/a+b/c?page%5Bsize%5D=20"
    # the harness normalises both spellings to one route key
    assert svc_fixtures.route_key("GET", "https://example.test/a+b/c?page[size]=20") == svc_fixtures.route_key(
        "GET", "https://example.test/a+b/c?page%5Bsize%5D=20"
    )
    # request params replace a query already present in the URL (documented on `fetch`)
    merged = client.build_request("GET", "https://example.test/q?old=1", params={"new": "2"})
    assert str(merged.url) == "https://example.test/q?new=2"
    client.close()


# -- the harness ------------------------------------------------------------------------


def test_the_harness_normalises_query_order_and_replays_status_and_headers(sleeps):
    world = FixtureWorld()
    world.add("https://example.test/q?b=2&a=1", b"body", status=203, headers={"X-Thing": "y"})
    result = http.fetch(make(world), "https://example.test/q?a=1&b=2")
    assert (result.status, result.body, result.headers["x-thing"]) == (203, b"body", "y")


def test_every_recorded_family_root_replays_through_fetch(sleeps):
    world = FixtureWorld()
    assert world.add_family(FIXTURES, "ecb") > 10
    assert world.add_family("tests/fixtures_history", "nyfed") == 1
    nyfed = json.loads(
        (FIXTURES_HISTORY / "nyfed" / "rp_results_2003_onward.meta.json").read_text(encoding="utf-8")
    )
    big = http.fetch(make(world), nyfed["url"])
    assert len(big.body) == nyfed["bytes"] == 6_758_962


def test_a_script_past_its_end_fails_the_test(sleeps):
    world = FixtureWorld()
    world.script(URL, [reply(200)])
    client = make(world)
    http.fetch(client, URL)
    with pytest.raises(AssertionError, match="script exhausted"):
        http.fetch(client, URL)
