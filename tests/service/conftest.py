"""Service tests: offline by default (RQ-1), canary tests opt-in (D-07).

Registers no command-line option, because ``--families``, ``--history-families`` and
``--returns-families`` belong to the research conftests and a duplicate registration
would fail collection.
"""

from __future__ import annotations

import os
import socket

import pytest

NETWORK_OFF = "network disabled in offline tests (RQ-1)"


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture(autouse=True)
def _offline_sockets(request, monkeypatch):
    """Refuse every outbound connection and name lookup unless the test is a canary."""
    if request.node.get_closest_marker("canary") is not None:
        return

    def refuse(*_args, **_kwargs):
        raise RuntimeError(NETWORK_OFF)

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def pytest_collection_modifyitems(config, items):
    if os.environ.get("GLI_CANARY") == "1":
        return
    skip = pytest.mark.skip(reason="canary tests make live calls; set GLI_CANARY=1 to run them")
    for item in items:
        if item.get_closest_marker("canary") is not None:
            item.add_marker(skip)


@pytest.fixture
def sentinel_key():
    """A 32-character lower-case alphanumeric stand-in for an API key, built at runtime.

    Never a 32-character literal in source, so the scrub token scan stays clean. Tests
    plant it in a URL or an exception message and assert it never reaches output or storage.
    """
    return "ab12cd34" * 4
