"""Service tests (brief phase 3): offline, from recorded or synthetic fixtures.

Registers no research option: `--families` and `--history-families` belong to the
research conftests and a duplicate registration breaks the whole-suite run. The only
option added here is `--run-canary`.

Canary gate (RQ-1, D-18): tests marked `canary` call the live data hosts. They are
skipped by a collection hook unless `--run-canary` or `GLI_RUN_CANARY=1` is given. An
`addopts = -m "not canary"` entry would not work because the project's own
`-m "not slow"` replaces it (research section 7). Every other test runs with internet
sockets refused.
"""

from __future__ import annotations

import os
import socket

import pytest

CANARY_SKIP_REASON = "canary: opt-in, pass --run-canary or set GLI_RUN_CANARY=1"
NETWORK_DISABLED = "network disabled in service tests (RQ-1)"
_INTERNET_FAMILIES = {socket.AF_INET, socket.AF_INET6}


def pytest_addoption(parser):
    parser.addoption(
        "--run-canary",
        action="store_true",
        default=False,
        help="run tests marked canary (live calls to the data hosts)",
    )


def _canary_requested(config) -> bool:
    return bool(config.getoption("--run-canary")) or os.environ.get("GLI_RUN_CANARY") == "1"


def pytest_collection_modifyitems(config, items):
    if _canary_requested(config):
        return
    skip = pytest.mark.skip(reason=CANARY_SKIP_REASON)
    for item in items:
        if "canary" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _offline_sockets(request, monkeypatch):
    """Refuse AF_INET and AF_INET6 connections in every test that is not a canary.

    AF_UNIX stays allowed. Subprocesses are unaffected: a test that starts one must
    give it a dead proxy itself when it could reach the network.
    """
    if request.node.get_closest_marker("canary") is not None:
        return
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex

    def connect(self, address):
        if self.family in _INTERNET_FAMILIES:
            raise RuntimeError(NETWORK_DISABLED)
        return real_connect(self, address)

    def connect_ex(self, address):
        if self.family in _INTERNET_FAMILIES:
            raise RuntimeError(NETWORK_DISABLED)
        return real_connect_ex(self, address)

    def create_connection(*args, **kwargs):
        raise RuntimeError(NETWORK_DISABLED)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture
def tmp_data_dir(tmp_path):
    """A created, empty data volume directory."""
    data = tmp_path / "data"
    data.mkdir()
    return data
