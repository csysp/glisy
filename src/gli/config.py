"""Settings and the FRED key (D-13, RO-3).

The key comes from exactly two places: the environment variable `GLI_FRED_API_KEY`,
or a regular file named by `GLI_FRED_API_KEY_FILE` (the Docker-secrets pattern).
It is held in a `Secret` whose `str`, `repr` and `format` never show the value;
only `reveal()` does. A missing or unreadable key file is reported by path, never by
content. Nothing here reads, logs or stores a literal key.

Other variables: `GLI_DATA_DIR` (default `data`), `GLI_METHODOLOGY` (default
`methodology/gli-v1.0.toml`) and `GLI_ALLOW_OLD_SQLITE` (true only when exactly `1`).
"""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

ENV_KEY = "GLI_FRED_API_KEY"
ENV_KEY_FILE = "GLI_FRED_API_KEY_FILE"
ENV_DATA_DIR = "GLI_DATA_DIR"
ENV_METHODOLOGY = "GLI_METHODOLOGY"
ENV_ALLOW_OLD_SQLITE = "GLI_ALLOW_OLD_SQLITE"

DEFAULT_DATA_DIR = "data"
DEFAULT_METHODOLOGY = "methodology/gli-v1.0.toml"
DB_NAME = "gli.sqlite3"
LOCK_NAME = "gli.lock"
MAX_KEY_FILE_BYTES = 1024
REDACTED = "***"


class ConfigError(Exception):
    """A configuration problem. The message names a variable or a path, never a value."""


@dataclass(frozen=True, repr=False)
class Secret:
    """A secret string whose text form is always redacted."""

    _value: str

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return f"Secret({REDACTED})"

    def __str__(self) -> str:
        return REDACTED

    def __format__(self, format_spec: str) -> str:
        return REDACTED

    def __bool__(self) -> bool:
        return bool(self._value)


def _read_key_file(path_text: str) -> Secret:
    path = Path(path_text)
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        raise ConfigError(f"{ENV_KEY_FILE}: file not found: {path_text}") from None
    except OSError:
        raise ConfigError(f"{ENV_KEY_FILE}: cannot read: {path_text}") from None
    if not stat.S_ISREG(mode):
        raise ConfigError(f"{ENV_KEY_FILE}: not a regular file: {path_text}")
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_KEY_FILE_BYTES + 1)
    except OSError:
        raise ConfigError(f"{ENV_KEY_FILE}: cannot read: {path_text}") from None
    if len(raw) > MAX_KEY_FILE_BYTES:
        raise ConfigError(f"{ENV_KEY_FILE}: larger than {MAX_KEY_FILE_BYTES} bytes: {path_text}")
    try:
        text = raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise ConfigError(f"{ENV_KEY_FILE}: not text: {path_text}") from None
    if not text:
        raise ConfigError(f"{ENV_KEY_FILE}: file is empty: {path_text}")
    return Secret(text)


def fred_api_key(environ: Mapping[str, str] | None = None) -> Secret | None:
    """The FRED key from `GLI_FRED_API_KEY`, else the file named by `GLI_FRED_API_KEY_FILE`, else None."""
    env = os.environ if environ is None else environ
    direct = env.get(ENV_KEY, "").strip()
    if direct:
        return Secret(direct)
    file_name = env.get(ENV_KEY_FILE, "").strip()
    if file_name:
        return _read_key_file(file_name)
    return None


@dataclass(frozen=True)
class Settings:
    """Where things live. `repr` shows the key only as `Secret(***)`."""

    data_dir: Path
    db_path: Path
    lock_path: Path
    methodology_path: Path
    allow_old_sqlite: bool
    fred_api_key: Secret | None = None


def load_settings(environ: Mapping[str, str] | None = None, *, with_key: bool = True) -> Settings:
    """Settings from the environment. With `with_key=False` the key is not read, so a
    read-only command never fails on a missing key file."""
    env = os.environ if environ is None else environ
    data_dir = Path(env.get(ENV_DATA_DIR, "").strip() or DEFAULT_DATA_DIR)
    return Settings(
        data_dir=data_dir,
        db_path=data_dir / DB_NAME,
        lock_path=data_dir / LOCK_NAME,
        methodology_path=Path(env.get(ENV_METHODOLOGY, "").strip() or DEFAULT_METHODOLOGY),
        allow_old_sqlite=env.get(ENV_ALLOW_OLD_SQLITE) == "1",
        fred_api_key=fred_api_key(env) if with_key else None,
    )
