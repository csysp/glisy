"""The recompute operation: what-if weights on a stored snapshot, never stored (plan 05-10, D-06, K150).

Everything is offline (RQ-1). The store is a private copy of the combined world (backfill finals
2026-07 to 2026-09; live flash 2026-10, nowcast 2026-11 and preliminary 2026-10). The expected numbers
come from an independent call of ``prints.compute`` with the same modified parameters, so a test fails
if the handler drifts from the one formula. One handler serves REST and MCP, so their JSON is equal;
the store file digest and every table's row count never change.
"""

from __future__ import annotations

import copy
import datetime as dt
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, world_copy

from gli import disclaimer, opsanalysis, prints
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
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
