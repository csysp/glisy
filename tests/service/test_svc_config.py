"""Settings, the FRED key and the connector interface (D-12, D-13, RO-3)."""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Any

import pytest

from gli import config
from gli.connectors import base

KEY = "".join(["c0nf"] * 8)  # 32 lower-case alphanumeric characters, built at runtime (no folded constant)
OTHER_KEY = "".join(["f1le"] * 8)
NOW = dt.datetime(2026, 11, 23, 12, 0, tzinfo=dt.UTC)


# -- the key ----------------------------------------------------------------------------


def test_the_key_comes_from_the_environment_variable():
    secret = config.fred_api_key({"GLI_FRED_API_KEY": f"  {KEY}\n"})
    assert secret is not None and secret.reveal() == KEY


def test_the_key_comes_from_a_regular_file_with_whitespace_stripped(tmp_path):
    key_file = tmp_path / "fred_key"
    key_file.write_text(f"{OTHER_KEY}\n", encoding="utf-8")
    secret = config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(key_file)})
    assert secret is not None and secret.reveal() == OTHER_KEY


def test_the_variable_wins_over_the_file(tmp_path):
    key_file = tmp_path / "fred_key"
    key_file.write_text(OTHER_KEY, encoding="utf-8")
    secret = config.fred_api_key({"GLI_FRED_API_KEY": KEY, "GLI_FRED_API_KEY_FILE": str(key_file)})
    assert secret is not None and secret.reveal() == KEY


def test_no_key_is_none_and_blank_values_count_as_unset():
    assert config.fred_api_key({}) is None
    assert config.fred_api_key({"GLI_FRED_API_KEY": "  ", "GLI_FRED_API_KEY_FILE": ""}) is None


def test_a_file_through_a_symlink_is_read(tmp_path):
    target = tmp_path / "real"
    target.write_text(KEY, encoding="utf-8")
    link = tmp_path / "link"
    link.symlink_to(target)
    secret = config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(link)})
    assert secret is not None and secret.reveal() == KEY


def test_a_missing_key_file_is_reported_by_path_only(tmp_path):
    missing = tmp_path / "absent"
    with pytest.raises(config.ConfigError) as raised:
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(missing)})
    assert str(missing) in str(raised.value)


def test_a_directory_is_not_a_key_file(tmp_path):
    with pytest.raises(config.ConfigError, match="not a regular file"):
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(tmp_path)})


def test_a_fifo_is_not_a_key_file_and_is_not_opened(tmp_path):
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(config.ConfigError, match="not a regular file"):
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(fifo)})


def test_an_oversized_key_file_is_refused_without_echoing_its_content(tmp_path):
    big = tmp_path / "big"
    big.write_text(KEY + "x" * 2000, encoding="utf-8")
    with pytest.raises(config.ConfigError) as raised:
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(big)})
    assert KEY not in str(raised.value) and str(big) in str(raised.value)


def test_an_empty_or_binary_key_file_is_refused(tmp_path):
    empty = tmp_path / "empty"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(config.ConfigError, match="empty"):
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(empty)})
    binary = tmp_path / "binary"
    binary.write_bytes(b"\xff\xfe\x00\x80")
    with pytest.raises(config.ConfigError, match="not text"):
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(binary)})


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_an_unreadable_key_file_is_reported_by_path_not_content(tmp_path):
    locked = tmp_path / "locked"
    locked.write_text(KEY, encoding="utf-8")
    locked.chmod(0)
    with pytest.raises(config.ConfigError) as raised:
        config.fred_api_key({"GLI_FRED_API_KEY_FILE": str(locked)})
    assert KEY not in str(raised.value) and str(locked) in str(raised.value)


def test_a_secret_never_shows_its_value_except_through_reveal():
    secret = config.Secret(KEY)
    for text in (str(secret), repr(secret), f"{secret}", f"{secret!r}", f"{secret:>40}", format(secret, ">40")):
        assert KEY not in text
    assert secret.reveal() == KEY
    assert repr(secret) == "Secret(***)"
    assert config.Secret(KEY) == secret  # equality still works for the caller


# -- settings ---------------------------------------------------------------------------


def test_settings_defaults():
    settings = config.load_settings({})
    assert settings.data_dir == Path("data")
    assert settings.db_path == Path("data/gli.sqlite3")
    assert settings.lock_path == Path("data/gli.lock")
    assert settings.methodology_path == Path("methodology/gli-v1.0.toml")
    assert settings.allow_old_sqlite is False
    assert settings.fred_api_key is None


def test_settings_from_the_environment(tmp_path):
    env = {
        "GLI_DATA_DIR": str(tmp_path / "vol"),
        "GLI_METHODOLOGY": str(tmp_path / "m.toml"),
        "GLI_ALLOW_OLD_SQLITE": "1",
        "GLI_FRED_API_KEY": KEY,
    }
    settings = config.load_settings(env)
    assert settings.db_path == tmp_path / "vol" / "gli.sqlite3"
    assert settings.lock_path == tmp_path / "vol" / "gli.lock"
    assert settings.methodology_path == tmp_path / "m.toml"
    assert settings.allow_old_sqlite is True
    assert settings.fred_api_key is not None and settings.fred_api_key.reveal() == KEY


@pytest.mark.parametrize("value", ["", "0", "true", "yes", "01", " 1"])
def test_old_sqlite_is_allowed_only_by_exactly_one(value):
    assert config.load_settings({"GLI_ALLOW_OLD_SQLITE": value}).allow_old_sqlite is False


def test_settings_repr_never_holds_the_key(tmp_path):
    key_file = tmp_path / "k"
    key_file.write_text(KEY, encoding="utf-8")
    for env in ({"GLI_FRED_API_KEY": KEY}, {"GLI_FRED_API_KEY_FILE": str(key_file)}):
        settings = config.load_settings(env)
        assert settings.fred_api_key is not None
        assert KEY not in repr(settings) and KEY not in str(settings)
        assert "Secret(***)" in repr(settings)


def test_a_read_only_command_can_skip_the_key(tmp_path):
    env = {"GLI_FRED_API_KEY_FILE": str(tmp_path / "absent")}
    with pytest.raises(config.ConfigError):
        config.load_settings(env)
    assert config.load_settings(env, with_key=False).fred_api_key is None


def test_the_default_environment_is_read_at_call_time(monkeypatch):
    monkeypatch.setenv("GLI_FRED_API_KEY", KEY)
    secret = config.fred_api_key()
    assert secret is not None and secret.reveal() == KEY
    monkeypatch.delenv("GLI_FRED_API_KEY")
    assert config.fred_api_key() is None


# -- Observation, Batch and the error family ---------------------------------------------


def _observation(value: float = 1.0) -> base.Observation:
    return base.Observation("x", dt.date(2026, 11, 4), str(value), value)


def _batch(series_id: str = "x", **overrides) -> base.Batch:
    fields: dict[str, Any] = {
        "series_id": series_id,
        "unit": "millions of USD",
        "observations": (_observation(),),
        "body": b"payload",
        "content_type": "text/csv",
        "url_redacted": "https://example.test/x",
        "fetched_at": "2026-11-23T12:00:00Z",
        "source": "fake",
    }
    fields.update(overrides)
    return base.Batch(**fields)


def test_observation_and_batch_are_frozen_and_hold_the_documented_fields():
    obs = _observation(2.5)
    assert (obs.series_id, obs.obs_date, obs.value_text, obs.value, obs.flags) == (
        "x",
        dt.date(2026, 11, 4),
        "2.5",
        2.5,
        (),
    )
    batch = _batch()
    assert (batch.origin, batch.vintage_kind) == ("live", "snapshot")
    for target, name in ((obs, "value"), (batch, "unit")):
        with pytest.raises(AttributeError):
            setattr(target, name, 0)
    assert "payload" not in repr(batch)


def test_a_batch_refuses_an_unknown_origin_or_vintage_kind():
    with pytest.raises(ValueError):
        _batch(origin="rumour")
    with pytest.raises(ValueError):
        _batch(vintage_kind="guess")


def test_connector_errors_carry_series_and_layer_in_both_call_forms():
    three = base.ConnectorError("us_tga", "level", "value out of band")
    assert (three.series_id, three.layer, three.detail) == ("us_tga", "level", "value out of band")
    assert str(three) == "us_tga: level: value out of band"
    one = base.SourceUnavailable("no FRED key", series_id="us_m2")
    assert (one.series_id, one.layer) == ("us_m2", "source")
    assert base.ParseError("bad header").layer == "parse"
    assert base.UnitError("scale", series_id="a").layer == "unit"
    assert base.BandError("high", layer="step").layer == "step"
    assert base.BandError("high").layer == "level"
    for cls in (base.ParseError, base.UnitError, base.BandError, base.SourceUnavailable):
        assert issubclass(cls, base.ConnectorError)
    with pytest.raises(TypeError):
        base.ConnectorError("a", "b")  # type: ignore[call-overload]


# -- chains -----------------------------------------------------------------------------


class FakeReader:
    def __init__(self, name: str, series_id: str = "x", *, fail: Exception | None = None, value: float = 1.0):
        self.name = name
        self.series_id = series_id
        self.fail = fail
        self.value = value
        self.calls: list[dict[str, Any]] = []

    def fetch(self, client, *, since, now, secret):
        self.calls.append({"since": since, "now": now, "secret": secret})
        if self.fail is not None:
            raise self.fail
        return _batch(self.series_id, source=self.name, observations=(_observation(self.value),))


def run(chain: base.SourceChain) -> base.ChainResult:
    return chain.fetch_with_fallback(None, since=None, now=NOW, secret=None)  # type: ignore[arg-type]


def test_a_working_primary_is_used_and_fallbacks_are_not_called():
    primary, fallback = FakeReader("primary"), FakeReader("fallback")
    result = run(base.SourceChain("x", primary, [fallback]))
    assert result.used == "primary" and result.attempts == (("primary", "ok"),)
    assert result.fell_back is False
    assert fallback.calls == []


def test_a_failing_primary_with_a_working_fallback_names_the_fallback():
    primary = FakeReader("primary", fail=base.SourceUnavailable("503", series_id="x"))
    fallback = FakeReader("fallback_a")
    result = run(base.SourceChain("x", primary, [fallback]))
    assert result.used == "fallback_a"
    assert result.attempts == (("primary", "error:SourceUnavailable"), ("fallback_a", "ok"))
    assert result.fell_back is True
    assert result.batch.source == "fallback_a"


def test_fallbacks_are_tried_in_order_and_an_unexpected_exception_is_isolated():
    readers = [
        FakeReader("one", fail=KeyError("boom")),
        FakeReader("two", fail=base.ParseError("bad")),
        FakeReader("three"),
        FakeReader("four"),
    ]
    result = run(base.SourceChain("x", readers[0], readers[1:]))
    assert result.used == "three"
    assert [name for name, _ in result.attempts] == ["one", "two", "three"]
    assert readers[3].calls == []


def test_a_validate_rejection_counts_as_a_failure_and_moves_on():
    seen: list[str] = []

    def validate(batch: base.Batch) -> None:
        seen.append(batch.source)
        if batch.observations[0].value > 100:
            raise base.BandError("too high", series_id="x")

    primary, fallback = FakeReader("primary", value=1000.0), FakeReader("fallback", value=5.0)
    result = run(base.SourceChain("x", primary, [fallback], validate))
    assert result.used == "fallback"
    assert result.attempts == (("primary", "rejected:BandError"), ("fallback", "ok"))
    assert seen == ["primary", "fallback"]


def test_all_readers_failing_raises_chain_failed_listing_names_and_class_names_only():
    secret_text = "do-not-repeat-" + KEY
    chain = base.SourceChain(
        "x",
        FakeReader("a", fail=base.SourceUnavailable(secret_text)),
        [FakeReader("b", fail=RuntimeError(secret_text)), FakeReader("c", value=1e9)],
        validate=lambda batch: (_ for _ in ()).throw(base.BandError(secret_text)),
    )
    with pytest.raises(base.ChainFailed) as raised:
        run(chain)
    err = raised.value
    assert err.attempts == (
        ("a", "error:SourceUnavailable"),
        ("b", "error:RuntimeError"),
        ("c", "rejected:BandError"),
    )
    assert str(err) == "x: every reader failed: a=error:SourceUnavailable, b=error:RuntimeError, c=rejected:BandError"
    assert secret_text not in str(err) and err.__cause__ is None and err.__suppress_context__
    assert err.series_id == "x"


def test_the_reader_receives_since_now_and_secret_unchanged():
    reader = FakeReader("only")
    secret = config.Secret(KEY)
    chain = base.SourceChain("x", reader)
    chain.fetch_with_fallback(None, since=dt.date(2026, 1, 1), now=NOW, secret=secret)  # type: ignore[arg-type]
    assert reader.calls == [{"since": dt.date(2026, 1, 1), "now": NOW, "secret": secret}]


def test_a_chain_refuses_mismatched_or_duplicate_readers():
    with pytest.raises(ValueError, match="serves"):
        base.SourceChain("x", FakeReader("a"), [FakeReader("b", series_id="y")])
    with pytest.raises(ValueError, match="unique"):
        base.SourceChain("x", FakeReader("a"), [FakeReader("a")])
    assert base.SourceChain("x", FakeReader("a"), [FakeReader("b")]).names == ("a", "b")


def test_base_imports_no_store_plausibility_or_connector_module():
    source = (Path(base.__file__)).read_text(encoding="utf-8")
    for forbidden in ("gli.plausibility", "gli.store", "gli.connectors."):
        assert f"import {forbidden}" not in source and f"from {forbidden}" not in source
