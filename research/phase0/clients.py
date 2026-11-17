"""HTTP client factory for the brief phase 0 smoke tests.

Both ``httpx`` (0.28.x) and ``httpx2`` (2.16.x) are built here with identical
settings so that the parity evidence compares the libraries, not the settings
(CONTEXT D-09).

Rules kept by this module:

* The User-Agent is generic and carries no personal details (D-10).
* TLS and proxy behaviour stay at the library defaults: no ``verify`` and no
  ``trust_env`` argument is ever passed, so the environment proxy and CA bundle
  are honoured and verification is never disabled (T-1-03).
* Redirects are not followed; a redirect is recorded as the result.
* The libraries' loggers are held at WARNING so request lines (which may carry
  a URL) are never logged (T-1-02).

This is research tooling, not the ``gli`` service package (D-08).
"""

from __future__ import annotations

import importlib
import logging

USER_AGENT = "gli-research-smoke/0.1 (public statistics smoke test)"

CLIENT_NAMES = ("httpx", "httpx2")

for _logger_name in ("httpx", "httpcore", "httpx2", "httpcore2"):
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


def _module(name: str):
    if name not in CLIENT_NAMES:
        raise ValueError(f"unknown client {name!r}; expected one of {CLIENT_NAMES}")
    return importlib.import_module(name)


def make_client(name: str, *, transport=None, timeout: float = 60.0):
    """Return a synchronous client from the library called ``name``.

    ``transport`` is only used by offline tests (a ``MockTransport``); with
    ``None`` the library default transport is used, which reads the proxy and
    CA settings from the environment.
    """
    mod = _module(name)
    return mod.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
        follow_redirects=False,
        transport=transport,
    )


def client_version(name: str) -> str:
    """Return e.g. ``httpx 0.28.1``."""
    mod = _module(name)
    return f"{name} {mod.__version__}"
