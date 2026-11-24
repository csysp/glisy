"""Tracer for the gli package: the installed console script and ``python -m gli`` print the version."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import gli


def _project_version(root: Path) -> str:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def test_package_version_equals_the_pyproject_version(pytestconfig):
    assert gli.__version__ == _project_version(pytestconfig.rootpath)


def test_python_dash_m_gli_prints_the_version():
    result = subprocess.run([sys.executable, "-m", "gli", "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"gli {gli.__version__}"


def test_console_script_next_to_the_interpreter_prints_the_version():
    script = Path(sys.executable).parent / "gli"
    assert script.is_file(), f"console script missing: {script}"
    result = subprocess.run([str(script), "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"gli {gli.__version__}"
