"""Service tests (brief phase 3): offline, from recorded or synthetic fixtures.

Registers no research option: `--families` and `--history-families` belong to the
research conftests and a duplicate registration breaks the whole-suite run.
"""

from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture
def tmp_data_dir(tmp_path):
    """A created, empty data volume directory."""
    data = tmp_path / "data"
    data.mkdir()
    return data
