"""Service settings from the environment (D-07, RO-3, T-4-20).

The FRED key comes only from ``GLI_FRED_API_KEY`` or from a regular file named by
``GLI_FRED_API_KEY_FILE``. It is wrapped in a ``Secret`` at load time. Error messages name
variables, never values or file content.
"""

from __future__ import annotations

import re
import stat
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, field_serializer

from gli.redact import MASK, Secret

KEY_SHAPE = re.compile(r"[a-z0-9]{32}")
KEY_FILE_MAX_BYTES = 256

DEFAULT_DB = "gli.db"
DEFAULT_METHODOLOGY = "methodology/gli-v1.0.toml"


class ConfigError(Exception):
    """A settings problem. The text never contains a key or the content of a key file."""


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    db_path: Path
    methodology_path: Path
    fred_key: Secret | None = None
    fred_keyless_route: bool = False
    allow_old_sqlite: bool = False
    min_refetch_hours: float = 6.0
    pause_s: float = 2.0

    @field_serializer("fred_key")
    def _mask_key(self, value: Secret | None) -> str | None:
        return None if value is None else MASK


def _flag(env: Mapping[str, str], name: str) -> bool:
    return env.get(name, "").strip() == "1"


def _checked_key(raw: str, source: str) -> Secret:
    key = raw.strip()
    if not KEY_SHAPE.fullmatch(key):
        raise ConfigError(f"{source} does not hold a 32-character lower-case alphanumeric key")
    return Secret(key)


def _key_from_file(name: str, path_text: str) -> Secret:
    path = Path(path_text)
    try:
        info = path.stat()
    except OSError:
        raise ConfigError(f"{name} names a file that cannot be read") from None
    if not stat.S_ISREG(info.st_mode):
        raise ConfigError(f"{name} must name a regular file")
    if info.st_size > KEY_FILE_MAX_BYTES:
        raise ConfigError(f"{name} names a file larger than {KEY_FILE_MAX_BYTES} bytes")
    try:
        with path.open("rb") as handle:
            data = handle.read(KEY_FILE_MAX_BYTES + 1)
    except OSError:
        raise ConfigError(f"{name} names a file that cannot be read") from None
    if len(data) > KEY_FILE_MAX_BYTES:
        raise ConfigError(f"{name} names a file larger than {KEY_FILE_MAX_BYTES} bytes")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise ConfigError(f"{name} does not hold a 32-character lower-case alphanumeric key") from None
    return _checked_key(text, name)


def load_key(env: Mapping[str, str]) -> Secret | None:
    """The FRED key as a Secret, or None when neither variable is set."""
    direct = env.get("GLI_FRED_API_KEY", "")
    from_file = env.get("GLI_FRED_API_KEY_FILE", "")
    if direct.strip() and from_file.strip():
        raise ConfigError("set only one of GLI_FRED_API_KEY and GLI_FRED_API_KEY_FILE")
    if direct.strip():
        return _checked_key(direct, "GLI_FRED_API_KEY")
    if from_file.strip():
        return _key_from_file("GLI_FRED_API_KEY_FILE", from_file.strip())
    return None


def _hours(env: Mapping[str, str]) -> float:
    raw = env.get("GLI_MIN_REFETCH_HOURS", "").strip()
    if not raw:
        return 6.0
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError("GLI_MIN_REFETCH_HOURS must be a number") from None
    if not value >= 0.0:
        raise ConfigError("GLI_MIN_REFETCH_HOURS must not be negative")
    return value


def load_settings(env: Mapping[str, str], *, db=None, methodology=None) -> Settings:
    """Build Settings from ``env``. Explicit ``db`` and ``methodology`` (CLI flags) win."""
    return Settings(
        db_path=Path(db if db is not None else (env.get("GLI_DB") or DEFAULT_DB)),
        methodology_path=Path(
            methodology
            if methodology is not None
            else (env.get("GLI_METHODOLOGY") or DEFAULT_METHODOLOGY)
        ),
        fred_key=load_key(env),
        fred_keyless_route=_flag(env, "GLI_FRED_KEYLESS_ROUTE"),
        allow_old_sqlite=_flag(env, "GLI_ALLOW_OLD_SQLITE"),
        min_refetch_hours=_hours(env),
    )
