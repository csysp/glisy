"""Offline tests of the redacting recorder (D-10, D-11, D-12).

All HTTP is simulated with each library's own ``MockTransport``. Planted secrets
are built at runtime so no 32-character token sits in this source file.
"""

from __future__ import annotations

import gzip
import json

import httpx
import httpx2
import pytest

import clients
import recorder

MODS = {"httpx": httpx, "httpx2": httpx2}
CLIENT_NAMES = list(MODS)

pytestmark = pytest.mark.usefixtures("sleeps")

FAKE_KEY = "k3y9" * 8  # 32 lower-case alphanumeric characters, built at runtime


def make_recorder(tmp_roots, script, family="t", **kwargs):
    """Recorder whose two clients answer through ``script(mod, request)``."""
    transports = {
        name: mod.MockTransport(lambda request, mod=mod: script(mod, request))
        for name, mod in MODS.items()
    }
    kwargs.setdefault("pause_s", 0.0)
    return recorder.Recorder(
        family,
        fixtures_root=tmp_roots.fixtures,
        evidence_root=tmp_roots.evidence,
        transports=transports,
        **kwargs,
    )


def ok(mod, content=b"a,b\n1,2\n", status=200, headers=None):
    return mod.Response(status, content=content, headers=headers or {})


def all_text(base):
    return "\n".join(
        p.read_bytes().decode("utf-8", "replace") for p in base.rglob("*") if p.is_file()
    )


# -- canonical URL and names ---------------------------------------------------


def test_canonical_url_drops_api_key_and_keeps_other_parameters():
    url = f"https://u:p@example.org/path?series_id=WALCL&API_KEY={FAKE_KEY}&file_type=json#frag"
    out = recorder.canonical_url(url)
    assert FAKE_KEY not in out and "u:p" not in out and "#" not in out
    assert out == "https://example.org/path?series_id=WALCL&file_type=json"


def test_safe_name_rules():
    assert recorder.safe_name("v2_rel20_walcl_recent") == "v2_rel20_walcl_recent"
    for bad in ("../x", "x/y", "A", "", "x..y", "-x"):
        with pytest.raises(ValueError):
            recorder.safe_name(bad)


# -- redaction -----------------------------------------------------------------


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_secret_param_never_reaches_disk(tmp_roots, client_name):
    seen = []

    def script(mod, request):
        seen.append(str(request.url))
        return ok(mod)

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        result = rec.fetch(
            "keyed", f"https://example.org/x?api_key={FAKE_KEY}&a=1", "csv", parity=True
        )
    assert any(FAKE_KEY in url for url in seen)  # the request itself carried the key
    assert FAKE_KEY not in all_text(tmp_roots.base)
    assert "api_key" not in all_text(tmp_roots.base)
    assert result.url == "https://example.org/x?a=1"
    sidecar = json.loads((tmp_roots.fixtures / "t" / "keyed.meta.json").read_text())
    assert sidecar["url"] == "https://example.org/x?a=1"


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_sensitive_headers_are_not_stored(tmp_roots, client_name):
    def script(mod, request):
        return ok(
            mod,
            headers={
                "Set-Cookie": "sid=abc123; Path=/",
                "Authorization": "Bearer should-not-be-stored",
                "Content-Type": "text/csv",
            },
        )

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        rec.fetch(
            "hdr", "https://example.org/x", "csv", headers={"Authorization": "Bearer sent-only"}
        )
    sidecar = json.loads((tmp_roots.fixtures / "t" / "hdr.meta.json").read_text())
    assert set(sidecar["headers"]) <= set(recorder.KEEP_HEADERS)
    assert sidecar["headers"]["content-type"] == "text/csv"
    text = all_text(tmp_roots.base).lower()
    for word in ("set-cookie", "sid=abc123", "authorization", "bearer", "sent-only"):
        assert word not in text


def test_user_agent_is_the_generic_one(tmp_roots):
    seen = []

    def script(mod, request):
        seen.append(request.headers["user-agent"])
        return ok(mod)

    with make_recorder(tmp_roots, script) as rec:
        rec.fetch("ua", "https://example.org/x", "csv", parity=True)
    assert seen == [clients.USER_AGENT, clients.USER_AGENT]


# -- bodies --------------------------------------------------------------------


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_gzip_body_is_stored_decoded(tmp_roots, client_name):
    plain = b"KEY,VALUE\nA,1\n"

    def script(mod, request):
        return ok(
            mod,
            content=gzip.compress(plain),
            headers={"Content-Encoding": "gzip", "Content-Type": "text/csv"},
        )

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        result = rec.fetch("gz", "https://example.org/x", "csv")
    stored = (tmp_roots.fixtures / "t" / "gz.csv").read_bytes()
    assert stored == plain and not stored.startswith(b"\x1f\x8b")
    assert result.body == plain
    sidecar = json.loads((tmp_roots.fixtures / "t" / "gz.meta.json").read_text())
    assert sidecar["wire_content_encoding"] == "gzip"
    assert sidecar["body_encoding"] == "decoded"
    assert sidecar["bytes"] == len(plain)


def test_oversized_body_raises_and_writes_nothing(tmp_roots):
    def script(mod, request):
        return ok(mod, content=b"x" * 200)

    with make_recorder(tmp_roots, script, max_bytes=100) as rec:
        with pytest.raises(recorder.ResponseTooLarge):
            rec.fetch("big", "https://example.org/x", "csv")
    assert not (tmp_roots.fixtures / "t").exists() or not list((tmp_roots.fixtures / "t").iterdir())
    evidence = recorder.load_evidence("t", root=tmp_roots.evidence)
    record = evidence[("t", "not_run", "big")]
    assert record["reason"] == "response larger than max_bytes"


def test_withheld_body_writes_only_a_sidecar(tmp_roots):
    def script(mod, request):
        return ok(mod, content=b"<html>do not keep</html>")

    with make_recorder(tmp_roots, script) as rec:
        result = rec.fetch(
            "page",
            "https://example.org/x",
            "html",
            withhold_body=True,
            withheld_reason="validation-target page: body must not be stored",
        )
    directory = tmp_roots.fixtures / "t"
    assert [p.name for p in directory.iterdir()] == ["page.meta.json"]
    sidecar = json.loads((directory / "page.meta.json").read_text())
    assert sidecar["body_withheld"] is True
    assert sidecar["withheld_reason"].startswith("validation-target")
    assert result.fixture is None and result.body == b"<html>do not keep</html>"
    call = recorder.load_evidence("t", root=tmp_roots.evidence)[("t", "call", "page")]
    assert call["fixture"] is None


def test_post_records_form_field_names_only(tmp_roots):
    bodies = []
    secret_value = "form-value-" + "z" * 5

    def script(mod, request):
        assert request.method == "POST"
        bodies.append(request.content.decode())
        return ok(mod)

    with make_recorder(tmp_roots, script) as rec:
        rec.fetch(
            "post",
            "https://example.org/form",
            "html",
            method="POST",
            data={"form[units]": secret_value, "other": "1"},
        )
    assert secret_value in bodies[0]
    sidecar = json.loads((tmp_roots.fixtures / "t" / "post.meta.json").read_text())
    assert sidecar["method"] == "POST"
    assert sidecar["request_form_keys"] == ["form[units]", "other"]
    assert secret_value not in all_text(tmp_roots.base)


# -- attempts, backoff, politeness ----------------------------------------------


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_503_503_200_succeeds_on_third_attempt(tmp_roots, sleeps, client_name):
    statuses = iter([503, 503, 200])
    calls = []

    def script(mod, request):
        calls.append(1)
        return ok(mod, status=next(statuses))

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        result = rec.fetch("retry", "https://example.org/x", "csv")
    assert result.status == 200 and len(calls) == 3
    assert sleeps == [2.0, 4.0]


def test_four_503s_stop_after_three_attempts(tmp_roots):
    calls = []

    def script(mod, request):
        calls.append(1)
        return ok(mod, status=503, content=b"busy")

    with make_recorder(tmp_roots, script) as rec:
        result = rec.fetch("busy", "https://example.org/x", "txt")
    assert len(calls) == 3
    assert result.status == 503  # the failure shape is recorded, not hidden
    sidecar = json.loads((tmp_roots.fixtures / "t" / "busy.meta.json").read_text())
    assert sidecar["status"] == 503


def test_429_honours_retry_after(tmp_roots, sleeps):
    statuses = iter([429, 200])

    def script(mod, request):
        status = next(statuses)
        headers = {"Retry-After": "1"} if status == 429 else {}
        return ok(mod, status=status, headers=headers)

    with make_recorder(tmp_roots, script) as rec:
        result = rec.fetch("rl", "https://example.org/x", "csv")
    assert result.status == 200
    assert sleeps and sleeps[0] >= 1.0


def test_retry_after_is_capped(tmp_roots, sleeps):
    statuses = iter([429, 200])

    def script(mod, request):
        status = next(statuses)
        headers = {"Retry-After": "86400"} if status == 429 else {}
        return ok(mod, status=status, headers=headers)

    with make_recorder(tmp_roots, script) as rec:
        rec.fetch("cap", "https://example.org/x", "csv")
    assert sleeps == [60.0]


def test_client_error_is_not_retried(tmp_roots, sleeps):
    calls = []

    def script(mod, request):
        calls.append(1)
        return ok(mod, status=404, content=b'{"code":404}')

    with make_recorder(tmp_roots, script) as rec:
        result = rec.fetch("nf", "https://example.org/x", "json")
    assert result.status == 404 and len(calls) == 1 and sleeps == []


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_timeout_is_retried(tmp_roots, sleeps, client_name):
    state = {"n": 0}

    def script(mod, request):
        state["n"] += 1
        if state["n"] == 1:
            raise mod.ReadTimeout("timed out")
        return ok(mod)

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        result = rec.fetch("to", "https://example.org/x", "csv")
    assert result.status == 200 and state["n"] == 2 and sleeps == [2.0]


def test_same_host_is_paused_other_host_is_not(tmp_roots, sleeps):
    def script(mod, request):
        return ok(mod)

    with make_recorder(tmp_roots, script, pause_s=2.0) as rec:
        rec.fetch("a1", "https://one.example.org/a", "csv")
        rec.fetch("a2", "https://one.example.org/b", "csv")
        same_host = list(sleeps)
        rec.fetch("b1", "https://two.example.org/a", "csv")
    assert len(same_host) == 1 and 1.5 < same_host[0] <= 2.0
    assert sleeps == same_host


# -- proxy denial ----------------------------------------------------------------


@pytest.mark.parametrize("client_name", CLIENT_NAMES)
def test_proxy_error_is_host_denied_and_not_retried(tmp_roots, sleeps, client_name):
    calls = []

    def script(mod, request):
        calls.append(1)
        raise mod.ProxyError("403 Forbidden")

    with make_recorder(tmp_roots, script, client_name=client_name) as rec:
        with pytest.raises(recorder.HostDenied):
            rec.fetch("denied", "https://blocked.example.org/x?api_key=" + FAKE_KEY, "html")
    assert len(calls) == 1 and sleeps == []
    record = recorder.load_evidence("t", root=tmp_roots.evidence)[("t", "host_denied", "denied")]
    assert record["host"] == "blocked.example.org"
    assert record["client"].startswith(client_name)
    assert record["exception_class"] == "ProxyError"
    assert FAKE_KEY not in all_text(tmp_roots.base)


def test_connect_tunnel_403_connect_error_is_host_denied(tmp_roots):
    def script(mod, request):
        raise mod.ConnectError("CONNECT tunnel failed, response 403")

    with make_recorder(tmp_roots, script) as rec:
        with pytest.raises(recorder.HostDenied):
            rec.fetch("tunnel", "https://blocked.example.org/x", "html")


# -- parity ----------------------------------------------------------------------


def test_parity_identical_responses_match(tmp_roots):
    def script(mod, request):
        return ok(mod, content=b"same", headers={"Content-Type": "text/plain"})

    with make_recorder(tmp_roots, script) as rec:
        rec.fetch("par", "https://example.org/x", "txt", parity=True)
    parity = recorder.load_evidence("t", root=tmp_roots.evidence)[("t", "parity", "par")]
    assert parity["match_body"] and parity["match_status"] and parity["match_headers"]
    assert parity["differences"] == []
    assert parity["clients"] == ["httpx", "httpx2"]
    assert (tmp_roots.fixtures / "t" / "par.txt").read_bytes() == b"same"


def test_parity_different_bodies_are_reported_and_fixture_not_overwritten(tmp_roots):
    def script(mod, request):
        return ok(mod, content=b"from-" + mod.__name__.encode())

    with make_recorder(tmp_roots, script) as rec:
        rec.fetch("diff", "https://example.org/x", "txt", parity=True)
    parity = recorder.load_evidence("t", root=tmp_roots.evidence)[("t", "parity", "diff")]
    assert parity["match_body"] is False
    assert "sha256" in parity["differences"]
    assert (tmp_roots.fixtures / "t" / "diff.txt").read_bytes() == b"from-httpx"


# -- evidence --------------------------------------------------------------------


def test_load_evidence_returns_latest_record_per_key(tmp_roots):
    with make_recorder(tmp_roots, lambda mod, request: ok(mod)) as rec:
        rec.fact("f1", statement="first", value_as_published="1")
        rec.fact("f1", statement="second", value_as_published="2")
        rec.fact("f2", statement="other")
    evidence = recorder.load_evidence("t", root=tmp_roots.evidence)
    assert evidence[("t", "fact", "f1")]["statement"] == "second"
    assert ("t", "fact", "f2") in evidence and len(evidence) == 2


def test_load_evidence_family_reads_only_its_own_file(tmp_roots):
    with make_recorder(tmp_roots, lambda mod, request: ok(mod), family="fred") as rec:
        rec.fact("f1", statement="mine")
    (tmp_roots.evidence / "ecb.jsonl").write_text('{"family": "ecb", "kind": "fa')  # partial line
    evidence = recorder.load_evidence("fred", root=tmp_roots.evidence)
    assert list(evidence) == [("fred", "fact", "f1")]
    with pytest.raises(ValueError):
        recorder.load_evidence(root=tmp_roots.evidence)  # reading everything does see it
