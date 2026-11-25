"""The CLI verbs generated from the operations registry (plan 05-13, D-06, RA-1, DECISIONS K150).

``gli history``, ``components``, ``explain``, ``recompute`` and ``methodology`` take their flags from the
request models and call the same ``Ops.call`` as REST and MCP, so ``--json`` prints the JSON the other
surfaces return. Everything is offline (RQ-1): the CLI runs through ``gli.cli.main`` with an injected
context and a fixed clock; REST uses Starlette's ``TestClient`` and MCP ``httpx2.ASGITransport``.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import cli_call, cli_json, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, empty_store, world_copy

from gli import cli, disclaimer, errors
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def empty_db(tmp_path, repo_root):
    return empty_store(tmp_path / "empty.db", repo_root)


def make_app(db: Path, repo_root: Path, *, env=None):
    settings = load_settings(env or {}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return build_app(Ops(settings, context(FakeClock(AT), env=env)), allowed_hosts=HOSTS)


def rest_get(db, repo_root, path, params=None, *, env=None):
    with rest_client(make_app(db, repo_root, env=env)) as client:
        return rest_call(client, "GET", path, params=params)


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


# -- tracer: gli history --json equals REST and MCP ----------------------------------------------

HISTORY_CASES = [
    pytest.param([], None, {}, id="default"),
    pytest.param(["--asof", "2026-11-24"], {"asof": "2026-11-24"}, {"asof": "2026-11-24"}, id="asof"),
    pytest.param(["--kind", "flash"], {"kind": "flash"}, {"kind": "flash"}, id="kind-flash"),
    pytest.param(["--from", "2026-08", "--to", "2026-09"], {"from": "2026-08", "to": "2026-09"}, {"from": "2026-08", "to": "2026-09"}, id="range"),
    pytest.param(["--limit", "2"], {"limit": "2"}, {"limit": 2}, id="limit"),
]


@pytest.mark.parametrize(("cli_args", "rest_params", "mcp_args"), HISTORY_CASES)
def test_history_json_is_what_rest_and_mcp_return(db, repo_root, cli_args, rest_params, mcp_args):
    before = file_digest(db)
    code, cli_doc, err = cli_json(["history", *cli_args], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/history", rest_params)
    assert status == 200
    bodies = {"cli": cli_doc, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_http_call(make_app(db, repo_root), "gli_history", mcp_args, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    assert cli_doc["disclaimer"] == disclaimer.STANDING_LINE
    assert cli_doc["points"], "the world holds official points"
    assert file_digest(db) == before


def test_history_flags_are_derived_from_the_request_model(db, repo_root):
    code, doc, err = cli_json(["history", "--kind", "flash"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert doc["kind"] == "flash"
    assert {p["kind"] for p in doc["points"]} == {"flash"}


def test_help_lists_the_twelve_verbs(capsys):
    assert cli.main(["--help"]) == 0
    out = capsys.readouterr().out
    assert len(cli.VERBS) == 12
    for verb in cli.VERBS:
        assert verb in out, verb
    for verb in ("history", "components", "explain", "recompute", "methodology"):
        assert cli.VERBS[verb] == ("gli.opscli", verb)


def test_the_dispatcher_and_the_verb_module_import_no_server_library():
    code = (
        "import sys, gli.cli, gli.opscli; "
        "bad = {'fastapi', 'starlette', 'uvicorn', 'mcp'} & set(sys.modules); assert not bad, bad"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


# -- exit codes ------------------------------------------------------------------------------------

NO_PRINT_CASES = [
    pytest.param(["components", "--period", "2030-01"], id="components"),
    pytest.param(["explain", "--period", "2030-01"], id="explain"),
    pytest.param(["recompute", "--period", "2030-01", "--weights", "0.5,0.3,0.2"], id="recompute"),
    pytest.param(["history", "--from", "2030-01", "--to", "2030-06"], id="history-range"),
]


def test_the_no_print_exit_code_constant_is_three_everywhere():
    assert errors.EXIT_CODE["no_print_yet"] == cli.EXIT_NO_PRINT == 3


@pytest.mark.parametrize("argv", NO_PRINT_CASES)
def test_no_print_for_an_explicit_period_exits_3_with_the_error_body(db, repo_root, argv):
    code, out, err = cli_call([*argv, "--json"], db, repo_root, clock=FakeClock(AT))
    assert code == cli.EXIT_NO_PRINT
    assert json.loads(out) == error_body("no_print_yet")
    assert err == ""


def test_the_text_form_of_no_print_names_the_fixed_message_on_stderr_only(db, repo_root):
    code, out, err = cli_call(["components", "--period", "2030-01"], db, repo_root, clock=FakeClock(AT))
    assert code == 3
    assert out == ""
    assert err == "gli: no print yet for this period\n"


def test_latest_on_an_empty_store_keeps_exit_0_with_its_message(empty_db, repo_root):
    code, doc, err = cli_json(["latest"], empty_db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert doc["message"] == "no print yet"
    assert doc["prints"] == []


BAD_CASES = [
    pytest.param(["components", "--period", "2026-13"], ["period"], "2026-13", id="components-period"),
    pytest.param(["recompute", "--weights", "1,2"], ["weights"], "1,2", id="recompute-two-weights"),
    pytest.param(["recompute", "--weights", "0,0,0"], ["weights"], "0,0,0", id="recompute-all-zero"),
    pytest.param(["recompute", "--weights", "abcsecret,1,1"], ["weights.0"], "abcsecret", id="recompute-not-a-number"),
    pytest.param(["recompute", "--period", "2026-09"], ["weights"], "2026-09", id="recompute-weights-missing"),
    pytest.param(["explain"], ["period"], "", id="explain-period-missing"),
    pytest.param(["history", "--from", "2026-09", "--to", "2026-08"], ["from", "to"], "2026-09", id="history-reversed"),
    pytest.param(["history", "--limit", "0"], ["limit"], "", id="history-limit"),
    pytest.param(["history", "--kind", "bogusvalue"], ["kind"], "bogusvalue", id="history-kind"),
]


@pytest.mark.parametrize(("argv", "fields", "value"), BAD_CASES)
def test_a_bad_request_exits_64_names_the_field_and_never_echoes_the_value(db, repo_root, argv, fields, value):
    code, out, err = cli_call([*argv, "--json"], db, repo_root, clock=FakeClock(AT))
    assert code == 64
    assert json.loads(out) == error_body("bad_request", fields)
    if value:
        assert value not in out and value not in err


def test_the_text_form_of_a_bad_request_names_the_field_on_stderr(db, repo_root):
    code, out, err = cli_call(["components", "--period", "2026-13"], db, repo_root, clock=FakeClock(AT))
    assert code == 64 and out == ""
    assert err == "gli: the request is not valid (period)\n"


def test_an_unknown_flag_exits_64_through_the_parser(db, repo_root, capsys):
    code, out, _err = cli_call(["components", "--bogus", "1", "--json"], db, repo_root, clock=FakeClock(AT))
    assert code == 64
    assert out == ""
    assert "unrecognized arguments" in capsys.readouterr().err


def test_a_missing_store_exits_1_with_the_path_on_stderr_and_nothing_on_stdout(tmp_path, repo_root):
    missing = tmp_path / "nowhere" / "gli.db"
    for argv in (["history"], ["components"], ["explain", "--period", "2026-09"], ["methodology"], ["history", "--json"]):
        code, out, err = cli_call(argv, missing, repo_root, clock=FakeClock(AT))
        assert code == 1, argv
        assert out == "", argv
        assert err == f"gli: no store at {missing}\n", argv


def test_a_store_that_is_not_a_database_is_a_fault_with_no_exception_text_or_path(tmp_path, repo_root):
    broken = tmp_path / "secret-dir-name.db"
    broken.write_bytes(b"this is not an sqlite file at all" * 200)
    code, out, err = cli_call(["components", "--json"], broken, repo_root, clock=FakeClock(AT))
    assert code == 1
    assert json.loads(out) == error_body("fault")
    assert "secret-dir-name" not in out
    assert "secret-dir-name" not in err


def test_a_held_run_lock_does_not_block_reads(db, repo_root):
    from gli.lock import single_run_lock

    with single_run_lock(db):
        code, doc, err = cli_json(["history"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert doc["points"]


# -- stdout discipline and the text form -----------------------------------------------------------

OK_CASES = [
    pytest.param(["history"], id="history"),
    pytest.param(["components"], id="components"),
    pytest.param(["components", "--period", "2026-09"], id="components-period"),
    pytest.param(["explain", "--period", "2026-10"], id="explain"),
    pytest.param(["recompute", "--period", "2026-09", "--weights", "0.5,0.3,0.2"], id="recompute"),
    pytest.param(["methodology"], id="methodology"),
]


@pytest.mark.parametrize("argv", OK_CASES)
def test_with_json_stdout_holds_exactly_one_json_document_and_stderr_is_empty(db, repo_root, argv):
    code, out, err = cli_call([*argv, "--json"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    doc = json.loads(out)  # raises when anything else is on stdout
    assert out.endswith("}\n")
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert err == ""


@pytest.mark.parametrize("argv", OK_CASES)
def test_without_json_the_output_is_text_that_ends_with_the_standing_line(db, repo_root, argv):
    code, out, err = cli_call(argv, db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert not out.lstrip().startswith("{")
    assert out.endswith(disclaimer.STANDING_LINE + "\n")
    assert len(out.splitlines()) >= 3
    assert err == ""


def test_the_text_forms_show_the_key_facts(db, repo_root):
    _c, history, _e = cli_call(["history"], db, repo_root, clock=FakeClock(AT))
    assert "history (official)" in history and "2026-09" in history
    _c, explain, _e = cli_call(["explain", "--period", "2026-10"], db, repo_root, clock=FakeClock(AT))
    assert "explain" in explain and "data effect" in explain and "revision effect" in explain
    _c, recompute, _e = cli_call(
        ["recompute", "--period", "2026-09", "--weights", "0.5,0.3,0.2"], db, repo_root, clock=FakeClock(AT)
    )
    assert "never stored" in recompute and "recomputed:" in recompute
    _c, meth, _e = cli_call(["methodology"], db, repo_root, clock=FakeClock(AT))
    assert "methodology 1.0" in meth and "base weights: 0.4, 0.35, 0.25" in meth


def test_methodology_with_include_params_carries_params_and_without_it_params_is_null(db, repo_root):
    code, plain, err = cli_json(["methodology"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert plain["params"] is None
    code, full, err = cli_json(["methodology", "--include-params"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert full["params"]["meta"]["version"] == "1.0"
    assert {k: v for k, v in full.items() if k != "params"} == {k: v for k, v in plain.items() if k != "params"}


def test_a_flag_is_taken_from_the_model_alias(db, repo_root):
    code, doc, err = cli_json(["history", "--from", "2026-08", "--to", "2026-08"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert [p["ref_period"] for p in doc["points"]] == ["2026-08"]
    assert doc["from_period"] == "2026-08"


def test_the_exit_code_of_a_verb_never_depends_on_the_output_format(db, repo_root):
    for argv in (["components", "--period", "2030-01"], ["components", "--period", "2026-13"]):
        with_json = cli_call([*argv, "--json"], db, repo_root, clock=FakeClock(AT))[0]
        without = cli_call(argv, db, repo_root, clock=FakeClock(AT))[0]
        assert with_json == without


# -- one dead-man threshold on every surface -------------------------------------------------------


def deadman_blocks(db, repo_root, env):
    code, cli_doc, err = cli_json(["status"], db, repo_root, clock=FakeClock(AT), env=env)
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/freshness", env=env)
    assert status == 200
    outcome = mcp_http_call(make_app(db, repo_root, env=env), "gli_status", {})
    assert outcome.is_error is False, outcome.text
    return cli_doc, rest_doc, outcome.structured


def test_gli_deadman_days_is_honoured_by_the_cli_rest_and_mcp_alike(db, repo_root):
    cli_doc, rest_doc, mcp_doc = deadman_blocks(db, repo_root, {"GLI_DEADMAN_DAYS": "7"})
    assert cli_doc["deadman"]["threshold_days"] == 7
    assert same_json(cli_doc["deadman"], rest_doc["deadman"], mcp_doc["deadman"])
    assert same_json(cli_doc, rest_doc, mcp_doc)


def test_the_default_threshold_is_still_five_days_on_every_surface(db, repo_root):
    cli_doc, rest_doc, mcp_doc = deadman_blocks(db, repo_root, {})
    assert cli_doc["deadman"]["threshold_days"] == 5
    assert same_json(cli_doc["deadman"], rest_doc["deadman"], mcp_doc["deadman"])


def test_a_threshold_below_the_age_of_the_last_run_marks_every_surface_overdue(db, repo_root):
    # the last successful run of the world is 0.92 days before AT; a threshold of 0.5 days is exceeded
    cli_doc, rest_doc, mcp_doc = deadman_blocks(db, repo_root, {"GLI_DEADMAN_DAYS": "0.5"})
    for doc in (cli_doc, rest_doc, mcp_doc):
        assert doc["deadman"]["threshold_days"] == 0.5
        assert doc["deadman"]["overdue"] is True
    assert same_json(cli_doc["deadman"], rest_doc["deadman"], mcp_doc["deadman"])
