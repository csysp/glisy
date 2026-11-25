"""The gli package, its console script and the lazy CLI dispatcher contract.

Covers the tracer (``python -m gli`` and the installed console script print the version),
the offline rule of the service tests (RQ-1), the canary opt-in (D-07), and the
dispatcher: lazy verb modules, exit codes, and never printing an exception message
(T-4-03).
"""

from __future__ import annotations

import importlib
import socket
import subprocess
import sys
import textwrap
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

import gli
from gli import cli

VERB_NAMES = (
    "run",
    "verify",
    "backfill",
    "override",
    "latest",
    "status",
    "canary",
    "history",
    "components",
    "explain",
    "recompute",
    "methodology",
    "serve",
    "mcp",
)


def _project_version(root: Path) -> str:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def _plant(tmp_path, monkeypatch, name: str, source: str, verb: str = "run", prefix: str = "run") -> str:
    """Write a module into tmp_path, put it on sys.path and point ``verb`` at it."""
    (tmp_path / f"{name}.py").write_text(textwrap.dedent(source), encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    monkeypatch.setitem(cli.VERBS, verb, (name, prefix))
    monkeypatch.delitem(sys.modules, name, raising=False)
    return name


# -- tracer ----------------------------------------------------------------------------------


def test_package_version_equals_the_pyproject_version(repo_root):
    assert gli.__version__ == _project_version(repo_root)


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


# -- offline rule and canary opt-in (RQ-1, D-07) ----------------------------------------------


def test_connect_is_refused_without_the_canary_marker():
    with pytest.raises(RuntimeError, match="RQ-1"):
        socket.create_connection(("127.0.0.1", 9))
    with pytest.raises(RuntimeError, match="RQ-1"):
        socket.socket().connect(("127.0.0.1", 9))
    with pytest.raises(RuntimeError, match="RQ-1"):
        socket.socket().connect_ex(("127.0.0.1", 9))


def test_name_lookup_is_refused_without_the_canary_marker():
    with pytest.raises(RuntimeError, match="RQ-1"):
        socket.getaddrinfo("localhost", 80)


@pytest.mark.canary
def test_canary_marked_test_is_skipped_unless_gli_canary_is_set():
    pytest.fail("a canary test ran without GLI_CANARY=1")


def test_sentinel_key_is_a_32_character_lower_case_alphanumeric_token(sentinel_key):
    assert len(sentinel_key) == 32
    assert sentinel_key.isalnum() and sentinel_key == sentinel_key.lower()


# -- dispatcher contract ----------------------------------------------------------------------


def test_help_lists_every_verb_and_returns_zero(capsys):
    assert cli.main(["--help"]) == 0
    out = capsys.readouterr().out
    for verb in VERB_NAMES:
        assert verb in out, f"{verb} missing from --help"


def test_exit_code_constants():
    assert (cli.EXIT_OK, cli.EXIT_FAULT, cli.EXIT_PARTIAL, cli.EXIT_BUSY, cli.EXIT_USAGE) == (0, 1, 2, 4, 64)
    assert tuple(cli.VERBS) == VERB_NAMES


def test_importing_the_dispatcher_does_not_import_the_heavy_libraries():
    code = "import sys, gli.cli; heavy = {'pandas', 'numpy', 'httpx2'} & set(sys.modules); assert not heavy, heavy"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


def test_unknown_verb_returns_usage_not_argparse_two(capsys):
    assert cli.main(["no-such-verb"]) == cli.EXIT_USAGE == 64
    err = capsys.readouterr().err
    assert "usage" in err.lower()


def test_no_arguments_is_a_usage_error(capsys):
    assert cli.main([]) == cli.EXIT_USAGE
    assert "usage" in capsys.readouterr().err.lower()


def test_a_verb_whose_module_is_missing_reports_not_available(tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(cli.VERBS, "run", ("gli_no_such_module_for_tests", "run"))
    assert cli.main(["run"]) == cli.EXIT_FAULT
    assert "run is not available in this build" in capsys.readouterr().err


def test_an_exception_in_a_verb_prints_only_its_type(tmp_path, monkeypatch, capsys, sentinel_key):
    name = _plant(
        tmp_path,
        monkeypatch,
        "svc_planted_raises",
        f"""
        def run_main(args, ctx):
            raise ValueError("contains api_key={sentinel_key}")
        """,
    )
    assert name == "svc_planted_raises"
    assert cli.main(["run"]) == cli.EXIT_FAULT
    err = capsys.readouterr().err
    assert "ValueError" in err
    assert sentinel_key not in err and "api_key" not in err


def test_a_verb_module_failing_to_import_prints_only_its_type(tmp_path, monkeypatch, capsys, sentinel_key):
    _plant(tmp_path, monkeypatch, "svc_planted_bad_import", f'raise RuntimeError("key={sentinel_key}")\n')
    assert cli.main(["run"]) == cli.EXIT_FAULT
    err = capsys.readouterr().err
    assert "RuntimeError" in err and sentinel_key not in err


def test_the_verb_receives_the_injected_context_and_parsed_options(tmp_path, monkeypatch):
    _plant(
        tmp_path,
        monkeypatch,
        "svc_planted_records",
        """
        SEEN = []

        def run_arguments(parser):
            parser.add_argument("--extra", default="none")

        def run_main(args, ctx):
            SEEN.append((args, ctx))
            return 2
        """,
    )
    fixed = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
    naps: list[float] = []
    transport = object()
    ctx = cli.Context(
        now=lambda: fixed,
        sleep=naps.append,
        monotonic=lambda: 7.0,
        transport=transport,
        env={"GLI_DB": "from-env.db"},
    )
    assert cli.main(["run", "--extra", "x", "--json"], ctx=ctx) == cli.EXIT_PARTIAL
    args, seen = sys.modules["svc_planted_records"].SEEN[0]
    assert seen is ctx and seen.now() == fixed and seen.monotonic() == 7.0 and seen.transport is transport
    seen.sleep(1.5)
    assert naps == [1.5]
    assert seen.env["GLI_DB"] == "from-env.db"
    assert (args.verb, args.extra, args.json) == ("run", "x", True)
    assert args.db == "from-env.db"
    assert args.methodology == "methodology/gli-v1.0.toml"


def test_common_option_defaults_without_environment(tmp_path, monkeypatch):
    _plant(
        tmp_path,
        monkeypatch,
        "svc_planted_defaults",
        """
        SEEN = []

        def run_main(args, ctx):
            SEEN.append(args)
            return 0
        """,
    )
    assert cli.main(["run", "--db", "x.db"], ctx=cli.Context(env={})) == 0
    args = sys.modules["svc_planted_defaults"].SEEN[0]
    assert (args.db, args.methodology, args.json) == ("x.db", "methodology/gli-v1.0.toml", False)
