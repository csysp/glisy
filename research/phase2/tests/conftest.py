"""Shared pytest support for the brief phase 2 (validation) research tests.

Research tooling for brief phase 2, not the ``gli`` package (K36).

Registers no command-line option on purpose: the Phase 0 and Phase 1 conftests own
``--families`` and ``--history-families``, and a duplicate option breaks the whole-suite run.
"""

from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath
