"""Service settings from the environment (D-07, RO-3, T-4-20, D-03, D-04, D-08).

Secrets come only from an environment variable or from a regular file named by the matching
``..._FILE`` variable, and are wrapped in a ``Secret`` at load time. Error messages name
variables, never values or file content.

Variables: ``GLI_DB``, ``GLI_METHODOLOGY``, ``GLI_FRED_API_KEY`` / ``GLI_FRED_API_KEY_FILE``,
``GLI_FRED_KEYLESS_ROUTE``, ``GLI_ALLOW_OLD_SQLITE``, ``GLI_MIN_REFETCH_HOURS``,
``GLI_RUN_TOKEN`` / ``GLI_RUN_TOKEN_FILE`` (bearer token of the run route),
``GLI_WEBHOOK_URL`` / ``GLI_WEBHOOK_URL_FILE`` (the outbound webhook target, itself secret),
``GLI_WEBHOOK_SECRET`` / ``GLI_WEBHOOK_SECRET_FILE`` and ``GLI_WEBHOOK_AUTH`` (none, bearer or
hmac), ``GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK`` (admit http to a loopback receiver),
``GLI_ALLOWED_HOSTS`` (Host header allow-list, default loopback only), ``GLI_TICK_MINUTES``
(scheduler tick, default 15), ``GLI_DEADMAN_DAYS`` (dead-man threshold, default 5) and
``GLI_CONTEXT`` (``1`` fetches the chart page's context series into a separate store; default off).
"""

from __future__ import annotations

import re
import stat
from collections.abc import Callable, Mapping
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, field_serializer

from gli.redact import MASK, Secret

KEY_SHAPE = re.compile(r"[a-z0-9]{32}")
KEY_FILE_MAX_BYTES = 256
TOKEN_SHAPE = re.compile(r"[A-Za-z0-9._~+/=-]{24,256}")
URL_FILE_MAX_BYTES = 2048
DEFAULT_ALLOWED_HOSTS = ("127.0.0.1:*", "localhost:*", "[::1]:*")
HOST_ENTRY = re.compile(r"^(\[[0-9A-Fa-f:]+\]|[A-Za-z0-9.-]+)(:(\*|[0-9]{1,5}))?$")
DEFAULT_TICK_MINUTES = 15.0
DEFAULT_DEADMAN_DAYS = 5.0
MAX_REFETCH_HOURS = 8760.0  # one year; keeps timedelta(hours=...) finite everywhere (inf crashed the scheduler)
WEBHOOK_AUTH_MODES = ("none", "bearer", "hmac")
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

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
    webhook_url: Secret | None = None
    webhook_secret: Secret | None = None
    webhook_auth: str = "none"
    webhook_allow_http_loopback: bool = False
    run_token: Secret | None = None
    allowed_hosts: tuple[str, ...] = DEFAULT_ALLOWED_HOSTS
    tick_minutes: float = DEFAULT_TICK_MINUTES
    deadman_days: float = DEFAULT_DEADMAN_DAYS
    context_enabled: bool = False

    @field_serializer("fred_key", "webhook_url", "webhook_secret", "run_token")
    def _mask_secret(self, value: Secret | None) -> str | None:
        return None if value is None else MASK


def _flag(env: Mapping[str, str], name: str) -> bool:
    return env.get(name, "").strip() == "1"


def _key_text(raw: str, source: str) -> str:
    key = raw.strip()
    if not KEY_SHAPE.fullmatch(key):
        raise ConfigError(f"{source} does not hold a 32-character lower-case alphanumeric key")
    return key


def _read_ascii_file(name: str, path_text: str, max_bytes: int, check: Callable[[str, str], str]) -> str:
    """The checked text of a regular ASCII file of at most ``max_bytes`` bytes.

    Messages name ``name`` only. Non-ASCII content is reported through ``check("", name)``,
    which every checker rejects, so the wording stays the checker's own.
    """
    path = Path(path_text)
    try:
        info = path.stat()
    except OSError:
        raise ConfigError(f"{name} names a file that cannot be read") from None
    if not stat.S_ISREG(info.st_mode):
        raise ConfigError(f"{name} must name a regular file")
    if info.st_size > max_bytes:
        raise ConfigError(f"{name} names a file larger than {max_bytes} bytes")
    try:
        with path.open("rb") as handle:
            data = handle.read(max_bytes + 1)
    except OSError:
        raise ConfigError(f"{name} names a file that cannot be read") from None
    if len(data) > max_bytes:
        raise ConfigError(f"{name} names a file larger than {max_bytes} bytes")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        return check("", name)
    return check(text, name)


def load_secret(
    env: Mapping[str, str],
    name: str,
    *,
    check: Callable[[str, str], str],
    max_bytes: int = KEY_FILE_MAX_BYTES,
) -> Secret | None:
    """The secret in ``name`` or in the file named by ``name_FILE``, as a Secret; None when unset.

    Setting both is an error. ``check(raw, source)`` returns the cleaned value or raises
    ConfigError naming ``source`` (a variable name), never the value.
    """
    file_name = f"{name}_FILE"
    direct = env.get(name, "")
    from_file = env.get(file_name, "")
    if direct.strip() and from_file.strip():
        raise ConfigError(f"set only one of {name} and {file_name}")
    if direct.strip():
        return Secret(check(direct, name))
    if from_file.strip():
        return Secret(_read_ascii_file(file_name, from_file.strip(), max_bytes, check))
    return None


def load_key(env: Mapping[str, str]) -> Secret | None:
    """The FRED key as a Secret, or None when neither variable is set."""
    return load_secret(env, "GLI_FRED_API_KEY", check=_key_text)


def _token_text(raw: str, source: str) -> str:
    value = raw.strip()
    if not TOKEN_SHAPE.fullmatch(value):
        raise ConfigError(f"{source} does not hold a token of 24 to 256 characters from A-Z a-z 0-9 . _ ~ + / = -")
    return value


def validate_webhook_url(text: str, *, allow_http_loopback: bool, source: str = "GLI_WEBHOOK_URL") -> str:
    """The stripped URL when it is a safe webhook target; ConfigError naming ``source`` otherwise.

    https only; http only for a loopback host and only with the explicit opt-in (T-5-10). No
    userinfo, no fragment, no whitespace or control characters, a host is required.
    """
    url = text.strip()
    if not url:
        raise ConfigError(f"{source} does not hold a URL")
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url):
        raise ConfigError(f"{source} must not contain whitespace or control characters")
    try:
        parts = urlsplit(url)
        host = parts.hostname
        parts.port  # noqa: B018 - raises ValueError on a malformed port
    except ValueError:
        raise ConfigError(f"{source} is not a valid URL") from None
    if not host:
        raise ConfigError(f"{source} must name a host")
    if "@" in parts.netloc or parts.username is not None or parts.password is not None:
        raise ConfigError(f"{source} must not carry credentials in the URL")
    if parts.fragment or "#" in url:
        raise ConfigError(f"{source} must not carry a fragment")
    scheme = parts.scheme.lower()
    if scheme == "https":
        return url
    if scheme == "http":
        if host.lower() in LOOPBACK_HOSTS and allow_http_loopback:
            return url
        raise ConfigError(
            f"{source} must use https (http is admitted only for a loopback host with GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK=1)"
        )
    raise ConfigError(f"{source} must use https")


def _webhook_url(env: Mapping[str, str], *, allow_http_loopback: bool) -> Secret | None:
    def check(raw: str, source: str) -> str:
        return validate_webhook_url(raw, allow_http_loopback=allow_http_loopback, source=source)

    return load_secret(env, "GLI_WEBHOOK_URL", check=check, max_bytes=URL_FILE_MAX_BYTES)


def _webhook_auth(env: Mapping[str, str], secret: Secret | None) -> str:
    raw = env.get("GLI_WEBHOOK_AUTH", "").strip().lower()
    if not raw:
        return "hmac" if secret is not None else "none"
    if raw not in WEBHOOK_AUTH_MODES:
        raise ConfigError("GLI_WEBHOOK_AUTH must be none, bearer or hmac")
    if raw != "none" and secret is None:
        raise ConfigError(f"GLI_WEBHOOK_AUTH={raw} needs GLI_WEBHOOK_SECRET or GLI_WEBHOOK_SECRET_FILE")
    return raw


def _hours(env: Mapping[str, str]) -> float:
    raw = env.get("GLI_MIN_REFETCH_HOURS", "").strip()
    if not raw:
        return 6.0
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError("GLI_MIN_REFETCH_HOURS must be a number") from None
    if not 0.0 <= value <= MAX_REFETCH_HOURS:
        raise ConfigError(f"GLI_MIN_REFETCH_HOURS must be between 0 and {MAX_REFETCH_HOURS:g} hours")
    return value


def _allowed_hosts(env: Mapping[str, str]) -> tuple[str, ...]:
    raw = env.get("GLI_ALLOWED_HOSTS", "")
    entries = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not entries:
        return DEFAULT_ALLOWED_HOSTS
    for entry in entries:
        if not HOST_ENTRY.fullmatch(entry):
            raise ConfigError("GLI_ALLOWED_HOSTS entries must be host names or addresses with an optional :port or :*")
    return entries


def _bounded(env: Mapping[str, str], name: str, default: float, *, low: float, high: float, low_open: bool) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a number") from None
    above = value > low if low_open else value >= low
    if not (above and value <= high):
        bound = f"more than {low:g}" if low_open else f"at least {low:g}"
        raise ConfigError(f"{name} must be {bound} and at most {high:g}")
    return value


def load_settings(env: Mapping[str, str], *, db=None, methodology=None) -> Settings:
    """Build Settings from ``env``. Explicit ``db`` and ``methodology`` (CLI flags) win."""
    allow_http = _flag(env, "GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK")
    webhook_url = _webhook_url(env, allow_http_loopback=allow_http)
    webhook_secret = load_secret(env, "GLI_WEBHOOK_SECRET", check=_token_text)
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
        webhook_url=webhook_url,
        webhook_secret=webhook_secret,
        webhook_auth=_webhook_auth(env, webhook_secret),
        webhook_allow_http_loopback=allow_http,
        run_token=load_secret(env, "GLI_RUN_TOKEN", check=_token_text),
        allowed_hosts=_allowed_hosts(env),
        tick_minutes=_bounded(env, "GLI_TICK_MINUTES", DEFAULT_TICK_MINUTES, low=1, high=1440, low_open=False),
        deadman_days=_bounded(env, "GLI_DEADMAN_DAYS", DEFAULT_DEADMAN_DAYS, low=0, high=60, low_open=True),
        context_enabled=_flag(env, "GLI_CONTEXT"),
    )
