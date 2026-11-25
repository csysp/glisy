"""The Phase 5 settings (D-03, D-04, D-07, D-08, K153, K154), offline.

Run token, webhook URL and webhook secret load like the FRED key: from a variable or from a
mounted regular file, as masked Secrets, with errors that name variables and never values.
Sentinels are built at runtime so no key-shaped literal sits in source.
"""

from __future__ import annotations

import json

import pytest

from gli.config import (
    DEFAULT_ALLOWED_HOSTS,
    ConfigError,
    load_settings,
    validate_webhook_url,
)
from gli.redact import MASK, Secret

TOKEN = "".join(["Kd4_Wz"] * 6)
OTHER = "".join(["Nv8.Tb"] * 6)
URL = "https://hooks.example.test/" + "".join(["Rx2m"] * 6)


def put(tmp_path, content, name="secret_file", mode=0o600):
    path = tmp_path / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    path.chmod(mode)
    return path


def names_not_values(error: ConfigError, *values: str, names: tuple[str, ...] = ()):
    text = str(error)
    for value in values:
        assert value not in text
    for name in names:
        assert name in text


# -- the run token -------------------------------------------------------------------------


def test_run_token_from_the_environment_is_a_secret():
    settings = load_settings({"GLI_RUN_TOKEN": TOKEN})
    assert isinstance(settings.run_token, Secret)
    assert settings.run_token.reveal() == TOKEN


def test_run_token_from_a_file_with_a_trailing_newline(tmp_path):
    path = put(tmp_path, TOKEN + "\n")
    assert load_settings({"GLI_RUN_TOKEN_FILE": str(path)}).run_token.reveal() == TOKEN


def test_run_token_unset_is_none():
    assert load_settings({}).run_token is None


def test_run_token_both_variables_set_names_both(tmp_path):
    path = put(tmp_path, TOKEN)
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN": TOKEN, "GLI_RUN_TOKEN_FILE": str(path)})
    names_not_values(info.value, TOKEN, names=("GLI_RUN_TOKEN", "GLI_RUN_TOKEN_FILE"))


def test_run_token_file_larger_than_the_cap_is_refused(tmp_path):
    path = put(tmp_path, TOKEN + "a" * 300)
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN_FILE": str(path)})
    names_not_values(info.value, TOKEN, names=("GLI_RUN_TOKEN_FILE",))


def test_run_token_file_that_is_not_a_regular_file_is_refused(tmp_path):
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN_FILE": str(tmp_path)})
    assert "GLI_RUN_TOKEN_FILE" in str(info.value)


def test_run_token_file_that_does_not_exist_is_refused(tmp_path):
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN_FILE": str(tmp_path / "missing")})
    assert "GLI_RUN_TOKEN_FILE" in str(info.value)


def test_run_token_non_ascii_file_is_refused_without_its_content(tmp_path):
    path = put(tmp_path, (TOKEN + "é").encode("utf-8"))
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN_FILE": str(path)})
    names_not_values(info.value, TOKEN, names=("GLI_RUN_TOKEN_FILE",))


@pytest.mark.parametrize("bad", ["short", "x" * 257, "has space in the middle of token", "tok;en" + "a" * 24])
def test_run_token_outside_the_shape_is_refused_without_the_value(bad):
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_RUN_TOKEN": bad})
    names_not_values(info.value, bad, names=("GLI_RUN_TOKEN",))


def test_run_token_never_shows_in_repr_or_dump():
    settings = load_settings({"GLI_RUN_TOKEN": TOKEN})
    assert TOKEN not in repr(settings)
    assert TOKEN not in str(settings)
    dumped = settings.model_dump()
    assert dumped["run_token"] == MASK
    assert TOKEN not in json.dumps(dumped, default=str)
    assert TOKEN not in settings.model_dump_json()


# -- the Host allow-list ---------------------------------------------------------------------


def test_allowed_hosts_default_is_loopback_only():
    assert load_settings({}).allowed_hosts == DEFAULT_ALLOWED_HOSTS == ("127.0.0.1:*", "localhost:*", "[::1]:*")


def test_allowed_hosts_are_read_and_stripped():
    settings = load_settings({"GLI_ALLOWED_HOSTS": "gli.example.ts.net, 127.0.0.1:* ,,"})
    assert settings.allowed_hosts == ("gli.example.ts.net", "127.0.0.1:*")


def test_an_empty_allowed_hosts_variable_gives_the_default():
    assert load_settings({"GLI_ALLOWED_HOSTS": " , "}).allowed_hosts == DEFAULT_ALLOWED_HOSTS


@pytest.mark.parametrize("bad", ["gli/evil", "gli evil", "https://gli.example", "a@b", "host:port", "host:123456"])
def test_allowed_hosts_entry_with_a_slash_space_or_scheme_is_refused(bad):
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_ALLOWED_HOSTS": f"127.0.0.1:*,{bad}"})
    assert "GLI_ALLOWED_HOSTS" in str(info.value)


# -- the scheduler tick and the dead-man threshold --------------------------------------------


def test_tick_and_deadman_defaults():
    settings = load_settings({})
    assert settings.tick_minutes == 15.0
    assert settings.deadman_days == 5.0


def test_tick_and_deadman_accept_their_ranges():
    low = load_settings({"GLI_TICK_MINUTES": "1", "GLI_DEADMAN_DAYS": "0.5"})
    high = load_settings({"GLI_TICK_MINUTES": "1440", "GLI_DEADMAN_DAYS": "60"})
    assert (low.tick_minutes, low.deadman_days) == (1.0, 0.5)
    assert (high.tick_minutes, high.deadman_days) == (1440.0, 60.0)


@pytest.mark.parametrize("name", ["GLI_TICK_MINUTES", "GLI_DEADMAN_DAYS"])
@pytest.mark.parametrize("bad", ["abc", "0", "-1", "nan", "inf", "100000"])
def test_tick_and_deadman_out_of_range_name_the_variable(name, bad):
    with pytest.raises(ConfigError) as info:
        load_settings({name: bad})
    assert name in str(info.value)


def test_tick_zero_and_deadman_above_sixty_are_refused():
    with pytest.raises(ConfigError):
        load_settings({"GLI_TICK_MINUTES": "0.5"})
    with pytest.raises(ConfigError):
        load_settings({"GLI_DEADMAN_DAYS": "60.5"})


# -- the webhook target and its secret --------------------------------------------------------


def test_http_loopback_is_admitted_only_with_the_opt_in():
    url = "http://127.0.0.1:9000/hook"
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_URL": url})
    assert "GLI_WEBHOOK_URL" in str(info.value)
    settings = load_settings({"GLI_WEBHOOK_URL": url, "GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK": "1"})
    assert settings.webhook_url.reveal() == url
    assert settings.webhook_allow_http_loopback is True
    assert load_settings({}).webhook_allow_http_loopback is False


def test_http_to_a_remote_host_is_refused_even_with_the_opt_in():
    with pytest.raises(ConfigError):
        load_settings({"GLI_WEBHOOK_URL": "http://hooks.example.test/x", "GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK": "1"})


@pytest.mark.parametrize(
    "bad",
    [
        "https://user:pw@hooks.example.test/x",
        "https://user@hooks.example.test/x",
        "https://hooks.example.test/x#frag",
        "ftp://hooks.example.test/x",
        "https:///path",
        "https://",
        "hooks.example.test/x",
        "https://hooks.example.test/x y",
        "https://hooks.example.test/x\x01",
        "https://hooks.example.test:notaport/x",
    ],
)
def test_malformed_webhook_urls_are_refused_without_echoing_them(bad):
    with pytest.raises(ConfigError) as info:
        validate_webhook_url(bad, allow_http_loopback=True)
    assert "GLI_WEBHOOK_URL" in str(info.value)
    assert bad.strip() not in str(info.value)


def test_webhook_url_and_secret_from_files(tmp_path):
    url_file = put(tmp_path, URL + "\n", name="url")
    secret_file = put(tmp_path, TOKEN, name="secret")
    settings = load_settings({"GLI_WEBHOOK_URL_FILE": str(url_file), "GLI_WEBHOOK_SECRET_FILE": str(secret_file)})
    assert settings.webhook_url.reveal() == URL
    assert settings.webhook_secret.reveal() == TOKEN
    assert settings.webhook_auth == "hmac"


def test_webhook_url_file_over_two_kilobytes_is_refused(tmp_path):
    path = put(tmp_path, "https://hooks.example.test/" + "a" * 2100)
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_URL_FILE": str(path)})
    assert "GLI_WEBHOOK_URL_FILE" in str(info.value)


def test_webhook_url_and_secret_both_forms_set_is_refused(tmp_path):
    path = put(tmp_path, URL)
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_URL_FILE": str(path)})
    names_not_values(info.value, URL, names=("GLI_WEBHOOK_URL", "GLI_WEBHOOK_URL_FILE"))
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_SECRET": TOKEN, "GLI_WEBHOOK_SECRET_FILE": str(path)})
    names_not_values(info.value, TOKEN, names=("GLI_WEBHOOK_SECRET", "GLI_WEBHOOK_SECRET_FILE"))


def test_webhook_secret_shape_is_checked_without_echo():
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_SECRET": "too short"})
    names_not_values(info.value, "too short", names=("GLI_WEBHOOK_SECRET",))


def test_webhook_url_and_secret_are_masked_everywhere():
    settings = load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": TOKEN})
    for text in (repr(settings), str(settings), settings.model_dump_json(), json.dumps(settings.model_dump(), default=str)):
        assert URL not in text
        assert TOKEN not in text
        assert "hooks.example.test" not in text
    assert settings.model_dump()["webhook_url"] == MASK
    assert settings.model_dump()["webhook_secret"] == MASK


def test_webhook_auth_defaults_and_modes():
    assert load_settings({}).webhook_auth == "none"
    assert load_settings({"GLI_WEBHOOK_URL": URL}).webhook_auth == "none"
    assert load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": TOKEN}).webhook_auth == "hmac"
    assert load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": TOKEN, "GLI_WEBHOOK_AUTH": "bearer"}).webhook_auth == "bearer"
    assert load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": TOKEN, "GLI_WEBHOOK_AUTH": "none"}).webhook_auth == "none"


@pytest.mark.parametrize("mode", ["bearer", "hmac"])
def test_signed_modes_without_a_secret_are_refused(mode):
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_AUTH": mode})
    assert "GLI_WEBHOOK_AUTH" in str(info.value)


def test_unknown_webhook_auth_mode_is_refused():
    with pytest.raises(ConfigError) as info:
        load_settings({"GLI_WEBHOOK_URL": URL, "GLI_WEBHOOK_SECRET": TOKEN, "GLI_WEBHOOK_AUTH": "basic"})
    assert "GLI_WEBHOOK_AUTH" in str(info.value)


def test_a_different_token_and_secret_stay_separate():
    settings = load_settings({"GLI_RUN_TOKEN": TOKEN, "GLI_WEBHOOK_SECRET": OTHER})
    assert settings.run_token.reveal() == TOKEN
    assert settings.webhook_secret.reveal() == OTHER
