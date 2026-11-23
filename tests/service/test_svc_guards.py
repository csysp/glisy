"""Service guards (D8, D-28, D-29, D-30) and the CLI entry point."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from gli.cli import main


def test_cli_version_in_process_and_console_script(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["--version"])
    assert raised.value.code == 0
    assert capsys.readouterr().out.strip() == "gli 1.0.0"

    assert main([]) == 2
    assert "usage" in capsys.readouterr().err.lower()

    script = Path(sys.executable).parent / "gli"
    assert script.exists(), script
    done = subprocess.run([str(script), "--version"], capture_output=True, text=True, check=False)
    assert done.returncode == 0
    assert done.stdout.strip() == "gli 1.0.0"
