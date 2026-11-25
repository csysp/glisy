"""Bearer token and Host allow-list checks shared by REST and MCP (D-07, D11, T-5-28 to T-5-30).

Standard library only. ``token_ok`` is the one place the static run token is compared: the presented
``Authorization`` header value against the configured ``Secret``, in constant time on bytes, failing
closed when nothing is configured. ``host_allowed`` is the one Host matcher, with the semantics of the
MCP SDK's transport security so the REST middleware and the MCP mount agree: ``name:*`` matches any port,
``name:port`` that port only and a bare ``name`` a Host header without a port (a TLS terminator on 443
sends none). Names compare case-insensitively; a bracketed IPv6 literal is one name.
"""

from __future__ import annotations

import hmac
from collections.abc import Iterable, Sequence

from gli.redact import Secret

BEARER_PREFIX = "Bearer "

# Always allowed in addition to the configured list, so the container healthcheck on /healthz and local
# use never turn unhealthy under a list that names only the tailnet host.
LOOPBACK_HOSTS = (
    "127.0.0.1:*",
    "127.0.0.1",
    "localhost:*",
    "localhost",
    "[::1]:*",
    "[::1]",
)


def token_ok(presented: str | None, expected: Secret | None) -> bool:
    """True only when ``presented`` is ``Bearer <token>`` and the token equals the configured one.

    False when no token is configured (fail closed), when the header is missing or has another scheme.
    With a configured token the comparison always runs once, so a missing header costs the same.
    """
    if expected is None:
        return False
    token = presented[len(BEARER_PREFIX) :] if isinstance(presented, str) and presented.startswith(BEARER_PREFIX) else ""
    matches = hmac.compare_digest(token.encode("utf-8"), expected.reveal().encode("utf-8"))
    well_formed = isinstance(presented, str) and presented.startswith(BEARER_PREFIX)
    return matches and well_formed


def _split(text: str) -> tuple[str, str | None] | None:
    """``(lower-case name, port or None)`` of a Host header value or an allow-list entry; None if malformed."""
    value = text.strip().lower()
    if not value:
        return None
    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            return None
        name, rest = value[: end + 1], value[end + 1 :]
        if not rest:
            return name, None
        if not rest.startswith(":"):
            return None
        port = rest[1:]
    elif value.count(":") > 1:
        return None  # an unbracketed IPv6 literal is not a valid Host value
    elif ":" in value:
        name, _sep, port = value.partition(":")
    else:
        return value, None
    if not name or not (port == "*" or port.isdigit()):
        return None
    return name, port


def host_allowed(host_header: str | None, allowed: Sequence[str]) -> bool:
    """Whether the Host header value is covered by the allow-list ``allowed`` (see the module text)."""
    if not host_header:
        return False
    host = _split(host_header)
    if host is None or host[1] == "*":
        return False
    name, port = host
    for entry in allowed:
        parsed = _split(entry)
        if parsed is None:
            continue
        entry_name, entry_port = parsed
        if entry_name != name:
            continue
        if entry_port == "*":
            if port is not None:
                return True
        elif entry_port == port:
            return True
    return False


def effective_hosts(configured: Iterable[str]) -> tuple[str, ...]:
    """The configured entries plus the loopback hosts, without duplicates, in a stable order."""
    return tuple(dict.fromkeys([*configured, *LOOPBACK_HOSTS]))


__all__ = ["LOOPBACK_HOSTS", "effective_hosts", "host_allowed", "token_ok"]
