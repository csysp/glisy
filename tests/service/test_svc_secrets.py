"""The FRED key and the leak paths (D-07, RO-3, T-4-16, T-4-20), offline.

A planted sentinel key (the ``sentinel_key`` fixture, built at runtime) goes into requests;
no exception, log record, Response, repr or stored URL may contain it, while the mock
transport proves the request itself did carry it.
"""

from __future__ import annotations

import copy
import json
import logging
import os
import pickle
import stat

import httpx2
import pytest
import recorder  # the Phase 0 recorder, kept as the reference for canonical_url
from svc_support import FakeClock, raising, scripted_transport

from gli.config import ConfigError, Settings, load_settings
from gli.httpclient import FetchFailed, PoliteClient
from gli.redact import (
    SECRET_PARAMS,
    RedactingFilter,
    Secret,
    canonical_url,
    install_log_redaction,
    redact_text,
)

FRED = "fred.stlouisfed.org"
URL = f"https://{FRED}/graph/fredgraph.csv"
LOGGERS = ("httpx2", "httpcore2", "httpx", "httpcore")


def key_file(tmp_path, content, mode=0o600, name="fred_key"):
    path = tmp_path / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    path.chmod(mode)
    return path


# -- loading the key -------------------------------------------------------------


def test_key_from_environment_variable(sentinel_key):
    settings = load_settings({"GLI_FRED_API_KEY": sentinel_key})
    assert isinstance(settings.fred_key, Secret)
    assert settings.fred_key.reveal() == sentinel_key


def test_key_from_a_mounted_file_with_trailing_newline(sentinel_key, tmp_path):
    path = key_file(tmp_path, sentinel_key + "\n")
    settings = load_settings({"GLI_FRED_API_KEY_FILE": str(path)})
    assert settings.fred_key.reveal() == sentinel_key


def test_file_readable_by_others_is_accepted_for_container_secrets(sentinel_key, tmp_path):
    path = key_file(tmp_path, sentinel_key, mode=0o444)
    assert load_settings({"GLI_FRED_API_KEY_FILE": str(path)}).fred_key.reveal() == sentinel_key


def test_both_variables_is_a_config_error_without_either_value(sentinel_key, tmp_path):
    path = key_file(tmp_path, sentinel_key)
    env = {"GLI_FRED_API_KEY": sentinel_key, "GLI_FRED_API_KEY_FILE": str(path)}
    with pytest.raises(ConfigError) as info:
        load_settings(env)
    assert sentinel_key not in str(info.value)
    assert str(path) not in str(info.value)


def test_no_variable_means_no_key():
    assert load_settings({}).fred_key is None
    assert load_settings({"GLI_FRED_API_KEY": "", "GLI_FRED_API_KEY_FILE": ""}).fred_key is None


def test_bad_key_files_never_echo_content(tmp_path, sentinel_key):
    marker = "CONTENT-MARKER-xyz"
    cases = {
        "directory": tmp_path,
        "missing": tmp_path / "does-not-exist",
        "too_large": key_file(tmp_path, "a" * 300, name="big"),
        "upper_case": key_file(tmp_path, sentinel_key.upper() + marker, name="upper"),
        "short": key_file(tmp_path, "abc123" + marker, name="short"),
        "non_ascii": key_file(tmp_path, b"\xff\xfe" + marker.encode(), name="binary"),
        "wrong_shape": key_file(tmp_path, marker, name="shape"),
    }
    for label, path in cases.items():
        with pytest.raises(ConfigError) as info:
            load_settings({"GLI_FRED_API_KEY_FILE": str(path)})
        text = str(info.value)
        assert marker not in text, label
        assert "xyz" not in text, label
        assert str(path) not in text, label


def test_bad_key_in_environment_never_echoed():
    value = "Not-A-Valid-Key-Value"
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_FRED_API_KEY": value})
    assert value not in str(info.value)


def test_fifo_is_not_a_regular_file(tmp_path):
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(ConfigError):
        load_settings({"GLI_FRED_API_KEY_FILE": str(fifo)})
    assert not stat.S_ISREG(fifo.stat().st_mode)


# -- the Secret and Settings never print the key ---------------------------------


def test_settings_and_secret_forms_never_contain_the_key(sentinel_key):
    settings = load_settings({"GLI_FRED_API_KEY": sentinel_key})
    secret = settings.fred_key
    forms = [
        repr(settings),
        str(settings),
        settings.model_dump_json(),
        json.dumps(settings.model_dump(mode="json")),
        repr(secret),
        str(secret),
        f"{secret}",
        f"{secret!r}",
        f"{secret:>40}",
        "%s" % secret,  # noqa: UP031 - deliberately exercises %-formatting of the secret
        "%r" % (secret,),  # noqa: UP031 - deliberately exercises %-formatting of the secret
        repr([secret]),
        repr({"k": secret}),
    ]
    for form in forms:
        assert sentinel_key not in form
    assert repr(secret) == "Secret('****')"


def test_secret_refuses_pickling_and_survives_copy_masked(sentinel_key):
    secret = Secret(sentinel_key)
    with pytest.raises(TypeError):
        pickle.dumps(secret)
    with pytest.raises(TypeError):
        pickle.dumps(load_settings({"GLI_FRED_API_KEY": sentinel_key}))
    assert copy.deepcopy(secret).reveal() == sentinel_key
    with pytest.raises(AttributeError):
        secret._value = "other"  # immutable


def test_secret_needs_a_non_empty_string():
    for bad in ("", None, 5):
        with pytest.raises(ValueError):
            Secret(bad)


# -- other settings --------------------------------------------------------------


def test_settings_defaults():
    settings = load_settings({})
    assert str(settings.db_path) == "gli.db"
    assert str(settings.methodology_path) == "methodology/gli-v1.0.toml"
    assert settings.fred_keyless_route is False
    assert settings.allow_old_sqlite is False
    assert settings.min_refetch_hours == 6.0
    assert settings.pause_s == 2.0
    assert isinstance(settings, Settings)


def test_settings_from_environment_and_flag_precedence():
    env = {
        "GLI_DB": "/data/gli.db",
        "GLI_METHODOLOGY": "/m/gli.toml",
        "GLI_FRED_KEYLESS_ROUTE": "1",
        "GLI_ALLOW_OLD_SQLITE": "1",
        "GLI_MIN_REFETCH_HOURS": "1.5",
        "GLI_UNKNOWN_THING": "ignored",
    }
    settings = load_settings(env)
    assert str(settings.db_path) == "/data/gli.db"
    assert str(settings.methodology_path) == "/m/gli.toml"
    assert settings.fred_keyless_route is True
    assert settings.allow_old_sqlite is True
    assert settings.min_refetch_hours == 1.5
    flagged = load_settings(env, db="x.db", methodology="y.toml")
    assert (str(flagged.db_path), str(flagged.methodology_path)) == ("x.db", "y.toml")


def test_flags_other_than_one_stay_off():
    env = {"GLI_FRED_KEYLESS_ROUTE": "true", "GLI_ALLOW_OLD_SQLITE": "0"}
    settings = load_settings(env)
    assert settings.fred_keyless_route is False and settings.allow_old_sqlite is False


@pytest.mark.parametrize("value", ["abc", "-1", "nan", "inf", "-inf", "1e30", "8761"])
def test_bad_refetch_hours_is_a_config_error(value):
    with pytest.raises(ConfigError):
        load_settings({"GLI_MIN_REFETCH_HOURS": value})


# -- redaction helpers -----------------------------------------------------------


def test_canonical_url_matches_the_recorder_on_every_recorded_sidecar(repo_root):
    sidecars = [
        *repo_root.glob("tests/fixtures/**/*.meta.json"),
        *repo_root.glob("tests/fixtures_history/**/*.meta.json"),
        *repo_root.glob("tests/fixtures_returns/**/*.meta.json"),
    ]
    assert len(sidecars) > 50
    for path in sidecars:
        url = json.loads(path.read_text(encoding="utf-8"))["url"]
        assert canonical_url(url) == recorder.canonical_url(url), path.name


def test_canonical_url_merges_params_and_drops_secrets(sentinel_key):
    url = f"https://u:p@{FRED}/graph?id=WALCL&API_KEY={sentinel_key}#frag"
    out = canonical_url(url, {"cosd": "2020-01-01", "apikey": Secret(sentinel_key), "x": "a,b"})
    assert out == f"https://{FRED}/graph?id=WALCL&cosd=2020-01-01&x=a,b"
    assert SECRET_PARAMS == {"api_key", "apikey", "access_token", "token"}
    # a Secret under an unlisted parameter name is dropped as well
    assert canonical_url(URL, {"other": Secret(sentinel_key), "k": "keep"}) == f"{URL}?k=keep"


def test_redact_text_masks_registered_values_params_and_authorization(sentinel_key):
    Secret(sentinel_key)
    text = (
        f"GET {URL}?id=W&api_key={sentinel_key} raw {sentinel_key} "
        "Authorization: Bearer abcdef123456 token=zzz"
    )
    out = redact_text(text)
    assert sentinel_key not in out
    assert "abcdef123456" not in out and "zzz" not in out
    assert "id=W" in out


# -- leak paths with a planted key -----------------------------------------------


def make(transport, **kwargs):
    clock = FakeClock()
    kwargs.setdefault("allowed_hosts", {FRED})
    client = PoliteClient(
        transport, sleep=clock.sleep, monotonic=clock.monotonic, now=clock.now, **kwargs
    )
    return client, clock


def assert_clean(sentinel, *texts):
    for text in texts:
        assert sentinel not in text
        assert sentinel.upper() not in text


def exception_texts(exc):
    seen, texts = set(), []
    stack = [exc]
    while stack:
        current = stack.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        texts += [str(current), repr(current), *map(str, current.args)]
        stack += [current.__cause__, current.__context__]
    return texts


@pytest.fixture
def loud_logs(caplog):
    """Debug-level capture on root and every HTTP library logger, after the pin is set."""
    caplog.set_level(logging.DEBUG)
    return caplog


def run_leak_case(case, sentinel, loud_logs):
    """Run one failure shape; returns (response_or_none, exception_or_none, transport)."""
    params = {"id": "WALCL", "api_key": Secret(sentinel)}
    if case == "http_500":
        transport = scripted_transport([httpx2.Response(500, content=b"err")] * 3)
    elif case == "timeout":
        transport = scripted_transport([raising(httpx2.ReadTimeout)] * 3)
    elif case == "transport_error":
        transport = scripted_transport([raising(httpx2.ConnectError)] * 3)
    elif case == "host_refusal":
        transport = scripted_transport([])
    else:  # 302 whose Location echoes the key
        location = f"https://elsewhere.example.org/x?api_key={sentinel}"
        transport = scripted_transport([httpx2.Response(302, headers={"Location": location})])
    client, _ = make(transport)
    for name in LOGGERS:
        logging.getLogger(name).setLevel(logging.DEBUG)  # try to defeat the pin
    url = "https://evil.example.org/x" if case == "host_refusal" else URL
    try:
        return client.get(url, params=params), None, transport
    except FetchFailed as exc:
        return None, exc, transport


@pytest.mark.parametrize(
    "case", ["http_500", "timeout", "transport_error", "host_refusal", "redirect_echo"]
)
def test_sentinel_key_never_leaks(case, sentinel_key, loud_logs):
    response, exc, transport = run_leak_case(case, sentinel_key, loud_logs)
    if case in ("timeout", "transport_error", "host_refusal"):
        assert exc is not None and response is None
        assert_clean(sentinel_key, *exception_texts(exc))
        assert exc.__cause__ is None and exc.__context__ is None
    else:
        assert response is not None
        assert_clean(sentinel_key, repr(response), response.url_redacted, str(response.headers))
    # records the library emitted, exception text in them, and the formatted capture
    assert_clean(sentinel_key, loud_logs.text)
    for record in loud_logs.records:
        assert_clean(sentinel_key, record.getMessage(), record.exc_text or "")
    if case == "host_refusal":
        assert transport.calls == []
    else:
        # the request itself did carry the key in its query
        assert sentinel_key in str(transport.calls[0].url)


def test_library_info_log_is_pinned_and_redacted_even_if_forced_open(sentinel_key, loud_logs):
    """httpx2 logs the full URL at INFO. The pin keeps it out; the filter masks it if reopened."""
    client, _ = make(scripted_transport([httpx2.Response(200, content=b"ok")]))
    assert logging.getLogger("httpx2").level == logging.WARNING
    logging.getLogger("httpx2").setLevel(logging.INFO)
    client.get(URL, params={"id": "WALCL", "api_key": Secret(sentinel_key)})
    records = [r for r in loud_logs.records if r.name.startswith("httpx2")]
    assert records, "httpx2 should have logged the request at INFO once reopened"
    assert_clean(sentinel_key, loud_logs.text)
    assert any("****" in r.getMessage() for r in records)


def test_logger_pin_without_forcing_produces_no_httpx2_records(sentinel_key, loud_logs):
    client, _ = make(scripted_transport([httpx2.Response(200, content=b"ok")]))
    client.get(URL, params={"id": "WALCL", "api_key": Secret(sentinel_key)})
    assert [r for r in loud_logs.records if r.name.startswith(("httpx", "httpcore"))] == []


def test_filter_masks_exception_text_in_log_records(sentinel_key, loud_logs):
    install_log_redaction()
    Secret(sentinel_key)
    logger = logging.getLogger("gli.test.leak")
    try:
        raise RuntimeError(f"failed for {URL}?api_key={sentinel_key}")
    except RuntimeError:
        logger.error("request failed: %s", f"{URL}?api_key={sentinel_key}", exc_info=True)
    assert_clean(sentinel_key, loud_logs.text)
    assert "****" in loud_logs.text


def test_install_log_redaction_is_idempotent():
    install_log_redaction()
    install_log_redaction()
    for name in LOGGERS:
        logger = logging.getLogger(name)
        assert len([f for f in logger.filters if isinstance(f, RedactingFilter)]) == 1
    for handler in logging.getLogger().handlers:
        assert len([f for f in handler.filters if isinstance(f, RedactingFilter)]) == 1


def test_stored_url_form_has_no_key(sentinel_key):
    """What a connector stores is Response.url_redacted: params merged, key absent."""
    transport = scripted_transport([httpx2.Response(200, content=b"ok")])
    client, _ = make(transport)
    response = client.get(f"{URL}?id=WALCL", params={"cosd": "2020-01-01", "api_key": Secret(sentinel_key)})
    assert response.url_redacted == f"{URL}?id=WALCL&cosd=2020-01-01"
    assert "api_key" not in response.url_redacted
    assert "api_key=" + sentinel_key in str(transport.calls[0].url)
    assert str(transport.calls[0].url).startswith(f"{URL}?id=WALCL&cosd=2020-01-01&api_key=")


def test_the_largest_allowed_refetch_interval_is_a_finite_timedelta():
    import datetime as dt

    from gli.config import MAX_REFETCH_HOURS

    settings = load_settings({"GLI_MIN_REFETCH_HOURS": str(MAX_REFETCH_HOURS)})
    assert dt.timedelta(hours=settings.min_refetch_hours).days == 365
