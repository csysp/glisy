"""The recompute operation: what-if weights on a stored snapshot, never stored (plan 05-10, D-06, K150).

Everything is offline (RQ-1). The store is a private copy of the combined world (backfill finals
2026-07 to 2026-09; live flash 2026-10, nowcast 2026-11 and preliminary 2026-10). The expected numbers
come from an independent call of ``prints.compute`` with the same modified parameters, so a test fails
if the handler drifts from the one formula. One handler serves REST and MCP, so their JSON is equal;
the store file digest and every table's row count never change.
"""

from __future__ import annotations

import ast
import copy
import datetime as dt
import json
import sqlite3
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, world_copy

from gli import disclaimer, opsanalysis, prints
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES, GliError
from gli.models import RECOMPUTE_NOTE, RecomputeRequest
from gli.operations import Ops, by_name
from gli.store import open_reader

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)
PATH = "/v1/recompute"
TOOL = "gli_recompute"
BASE_WEIGHTS = [0.40, 0.35, 0.25]
WHAT_IF = [0.5, 0.3, 0.2]


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    """A private copy of the world: a test never writes the shared original."""
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)))


def make_app(db: Path, repo_root: Path):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root), allowed_hosts=HOSTS)


def rest_post(db, repo_root, body):
    with rest_client(make_app(db, repo_root)) as client:
        return rest_call(client, "POST", PATH, body=body)


def mcp_call(db, repo_root, arguments, *, mode="auto"):
    return mcp_http_call(make_app(db, repo_root), TOOL, arguments, mode=mode)


def recompute_everywhere(db, repo_root, arguments):
    """The recompute JSON from the operations layer, REST and MCP (both protocol eras); all must be equal."""
    expected = make_ops(db, repo_root).call("recompute", arguments).model_dump(mode="json")
    status, rest_doc, _headers = rest_post(db, repo_root, arguments)
    assert status == 200, rest_doc
    bodies = {"ops": expected, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, arguments, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    return rest_doc


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


def stored_row(db: Path, period: str, kind: str, origin: str | None = None) -> dict:
    conn = open_reader(db)
    try:
        sql = "SELECT * FROM print WHERE ref_period = ? AND kind = ?"
        args: list = [period, kind]
        if origin is not None:
            sql += " AND origin = ?"
            args.append(origin)
        cursor = conn.execute(sql + " ORDER BY print_id DESC LIMIT 1", args)
        names = [c[0] for c in cursor.description]
        return dict(zip(names, cursor.fetchone(), strict=True))
    finally:
        conn.close()


def independent_compute(db: Path, row: dict, weights: list[float]):
    """``prints.compute`` called directly with the base weights replaced: the oracle for the handler."""
    conn = open_reader(db)
    try:
        params = copy.deepcopy(prints.load_params(conn, row["methodology_hash"]))
        params["weights"]["base"] = list(weights)
        return prints.compute(
            conn,
            params,
            row["methodology_hash"],
            kind=row["kind"],
            ref_period=row["ref_period"],
            spec=prints.spec_of(row),
        )
    finally:
        conn.close()


def table_counts(db: Path) -> dict[str, int]:
    conn = open_reader(db)
    try:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        return {n: conn.execute(f'SELECT count(*) FROM "{n}"').fetchone()[0] for n in sorted(names)}
    finally:
        conn.close()


# -- tracer: base weights reproduce the stored print, other weights give a what-if --------------------


def test_base_weights_reproduce_the_stored_print_on_every_surface(db, repo_root):
    before, counts = file_digest(db), table_counts(db)
    doc = recompute_everywhere(db, repo_root, {"period": "2026-09", "weights": BASE_WEIGHTS})
    row = stored_row(db, "2026-09", "final")
    assert (doc["print_id"], doc["period"], doc["kind"], doc["origin"]) == (row["print_id"], "2026-09", "final", "backfill")
    assert doc["recomputed"]["score"] == pytest.approx(row["score"], abs=1e-9)
    assert doc["recomputed"]["band"] == row["band"] == doc["stored"]["band"]
    assert doc["stored"]["score"] == row["score"]
    assert doc["weights"] == BASE_WEIGHTS and doc["base_weights"] == BASE_WEIGHTS
    assert doc["stored_in_store"] is False
    assert doc["note"] == RECOMPUTE_NOTE
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert file_digest(db) == before
    assert table_counts(db) == counts


def test_other_weights_equal_an_independent_call_of_the_one_formula(db, repo_root, record_property):
    doc = recompute_everywhere(db, repo_root, {"period": "2026-09", "weights": WHAT_IF})
    row = stored_row(db, "2026-09", "final")
    oracle = independent_compute(db, row, WHAT_IF)
    assert doc["recomputed"]["score"] == oracle.score
    assert doc["recomputed"]["Z"] == pytest.approx(float(oracle.core["Z"]), abs=1e-12)
    assert doc["recomputed"]["band"] == oracle.band
    assert doc["recomputed"]["score"] != pytest.approx(doc["stored"]["score"], abs=1e-6)
    assert doc["stored"]["score"] == row["score"]
    record_property("what_if_0.5_0.3_0.2", f"{doc['recomputed']['score']} {doc['recomputed']['band']}")
    print("what-if 0.5/0.3/0.2 on 2026-09 final:", doc["recomputed"]["score"], doc["recomputed"]["band"])


def test_recompute_is_an_operation_with_a_post_route_marked_heavy():
    op = by_name("recompute")
    assert (op.method, op.path, op.heavy, op.privileged) == ("POST", "/v1/recompute", True, False)
    assert "never stored" in op.description
    assert opsanalysis.recompute is op.handler
    assert RecomputeRequest.model_fields["weights"].is_required()


# -- weights: normalisation and bounds -----------------------------------------------------------------


def doc_stored_score(db: Path) -> float:
    return stored_row(db, "2026-09", "final")["score"]


def test_weights_are_normalised_to_sum_one_and_echoed(db, repo_root):
    doc = recompute_everywhere(db, repo_root, {"period": "2026-09", "weights": [2, 1, 1]})
    assert doc["weights"] == [0.5, 0.25, 0.25]
    assert sum(doc["weights"]) == pytest.approx(1.0, abs=1e-15)
    same = recompute_everywhere(db, repo_root, {"period": "2026-09", "weights": [0.5, 0.25, 0.25]})
    assert doc["recomputed"] == same["recomputed"]
    # weights proportional to the base weights, but not summing to one, reproduce the stored print too
    scaled = make_ops(db, repo_root).call("recompute", {"period": "2026-09", "weights": [4, 3.5, 2.5]})
    assert scaled.recomputed.score == pytest.approx(doc_stored_score(db), abs=1e-9)
    assert scaled.weights == pytest.approx(BASE_WEIGHTS, abs=1e-15)


@pytest.mark.parametrize(
    "weights",
    [[0.5, 0.5], [0.25, 0.25, 0.25, 0.25], [0.6, -0.1, 0.5], [0, 0, 0], [0.0, 0.0, 0.0], [1, "a", 1], []],
)
def test_unusable_weights_answer_bad_request_naming_weights_on_every_surface(db, repo_root, weights):
    body = {"period": "2026-09", "weights": weights}
    status, doc, _headers = rest_post(db, repo_root, body)
    assert status == 400
    assert doc["code"] == "bad_request" and doc["fields"] and doc["fields"][0].split(".")[0] == "weights"
    assert doc["message"] == MESSAGES["bad_request"] and doc["disclaimer"] == disclaimer.STANDING_LINE
    outcome = mcp_call(db, repo_root, body)
    assert outcome.is_error is True and same_json(outcome.structured, doc)
    assert "-0.1" not in json.dumps(doc)  # a rejected value is never echoed


def test_a_non_finite_weight_is_refused_by_the_operation_and_over_mcp(db, repo_root):
    ops = make_ops(db, repo_root)
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(GliError) as caught:
            ops.call("recompute", {"period": "2026-09", "weights": [value, 0.5, 0.5]})
        assert (caught.value.code, list(caught.value.fields)) == ("bad_request", ["weights"])
    outcome = mcp_call(db, repo_root, {"period": "2026-09", "weights": [float("nan"), 0.5, 0.5]})
    assert outcome.is_error is True
    assert outcome.structured["code"] == "bad_request"
    assert outcome.structured["fields"] and outcome.structured["fields"][0].split(".")[0] == "weights"


def test_a_missing_weights_field_a_bad_period_and_an_unknown_field_answer_bad_request(db, repo_root):
    cases = [
        ({"period": "2026-09"}, ["weights"]),
        ({"period": "2026-13", "weights": BASE_WEIGHTS}, ["period"]),
        ({"period": "2026-09", "weights": BASE_WEIGHTS, "extra": 1}, ["extra"]),
        ({"period": "2026-09", "weights": BASE_WEIGHTS, "kind": "weekly"}, ["kind"]),
    ]
    for body, fields in cases:
        status, doc, _headers = rest_post(db, repo_root, body)
        assert (status, doc) == (400, error_body("bad_request", fields)), body
        outcome = mcp_call(db, repo_root, body)
        assert outcome.is_error is True and same_json(outcome.structured, doc), body


# -- selection -----------------------------------------------------------------------------------------


def test_without_a_period_the_newest_official_print_is_used(db, repo_root):
    doc = recompute_everywhere(db, repo_root, {"weights": BASE_WEIGHTS})
    assert (doc["kind"], doc["period"], doc["origin"]) == ("preliminary", "2026-10", "live")
    row = stored_row(db, "2026-10", "preliminary")
    assert doc["print_id"] == row["print_id"]
    assert doc["recomputed"]["score"] == pytest.approx(row["score"], abs=1e-9)


def test_a_period_without_a_kind_prefers_the_final_and_a_kind_selects_that_kind(db, repo_root):
    final = make_ops(db, repo_root).call("recompute", {"period": "2026-09", "weights": BASE_WEIGHTS})
    assert final.kind == "final"
    flash = make_ops(db, repo_root).call("recompute", {"period": "2026-10", "kind": "flash", "weights": BASE_WEIGHTS})
    assert flash.kind == "flash"
    assert flash.recomputed.score == pytest.approx(stored_row(db, "2026-10", "flash")["score"], abs=1e-9)


def test_a_period_with_no_print_answers_no_print_yet_on_every_surface(db, repo_root):
    body = {"period": "2030-01", "weights": BASE_WEIGHTS}
    status, doc, _headers = rest_post(db, repo_root, body)
    assert (status, doc) == (404, error_body("no_print_yet"))
    outcome = mcp_call(db, repo_root, body)
    assert outcome.is_error is True and same_json(outcome.structured, doc)


# -- never stored --------------------------------------------------------------------------------------


def wal_state(db: Path) -> tuple[bool, str | None]:
    wal = db.with_name(db.name + "-wal")
    return (True, file_digest(wal)) if wal.exists() else (False, None)


def test_twenty_recomputations_leave_the_store_untouched_on_a_read_only_connection(db, repo_root, monkeypatch):
    seen: list[tuple[int, bool]] = []
    real = prints.compute

    def spy(conn, *args, **kwargs):
        writable = True
        try:
            conn.execute("CREATE TABLE gli_probe (x INTEGER)")
        except sqlite3.OperationalError:
            writable = False
        seen.append((conn.execute("PRAGMA query_only").fetchone()[0], writable))
        return real(conn, *args, **kwargs)

    monkeypatch.setattr(prints, "compute", spy)
    digest, counts = file_digest(db), table_counts(db)
    ops = make_ops(db, repo_root)
    ops.call("recompute", {"period": "2026-09", "weights": BASE_WEIGHTS})
    wal = wal_state(db)
    weights = [[0.4, 0.35, 0.25], [0.5, 0.3, 0.2], [1, 1, 1], [2, 1, 1]]
    for index in range(19):
        ops.call("recompute", {"period": "2026-09" if index % 2 else None, "weights": weights[index % 4]})
    assert len(seen) == 20
    assert all(flag == 1 and not writable for flag, writable in seen), seen
    assert file_digest(db) == digest
    assert wal_state(db) == wal
    assert table_counts(db) == counts


def test_nothing_in_the_handler_can_store_a_print():
    tree = ast.parse(Path(opsanalysis.__file__).read_text())
    names = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    names |= {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) for alias in node.names}
    assert not ({"store", "insert_print", "writer", "commit", "executemany", "executescript"} & (names | imported))


# -- the heavy-operation limit -------------------------------------------------------------------------


def test_three_recomputations_started_together_never_run_more_than_two_handlers_at_once(db, repo_root):
    real = by_name("recompute")
    lock = threading.Lock()
    state = {"running": 0, "peak": 0}

    def instrumented(ops, request):
        with lock:
            state["running"] += 1
            state["peak"] = max(state["peak"], state["running"])
        try:
            time.sleep(0.4)
            return real.handler(ops, request)
        finally:
            with lock:
                state["running"] -= 1

    op = replace(real, handler=instrumented)  # a copy of the entry: the module global is never touched
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    ops = Ops(settings, context(FakeClock(AT)), operations=[op])
    request = RecomputeRequest(period="2026-09", weights=BASE_WEIGHTS)
    results: list = []
    errors: list = []

    def work():
        try:
            results.append(ops.run_op(op, request))
        except Exception as exc:  # noqa: BLE001 - collected and asserted empty below
            errors.append(exc)

    threads = [threading.Thread(target=work) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert errors == []
    assert len(results) == 3
    assert state["peak"] == 2
    assert by_name("recompute").handler is opsanalysis.recompute
