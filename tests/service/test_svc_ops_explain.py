"""The explain operation: data effect and revision effect per S15 (plan 05-10, D-06, K150).

Everything is offline (RQ-1). The store is a private copy of the combined world (backfill finals
2026-07 to 2026-09; live flash 2026-10, nowcast 2026-11 and preliminary 2026-10). The data effect is
the stored print minus the comparison print recomputed on the print's snapshot; the revision effect is
that recomputation minus the comparison print as stored. The tests check that the two add up to the
total in score, Z and per pillar, that the recomputation is the one formula (an independent
``prints.compute`` call), and that REST and MCP return the same JSON as the operations layer while the
store file never changes.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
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
from gli.models import EXPLAIN_NOT_COMPUTABLE
from gli.operations import OPERATIONS, Ops, by_name
from gli.store import open_reader

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)
PATH = "/v1/explain"
TOOL = "gli_explain"
BASE_WEIGHTS = [0.40, 0.35, 0.25]
TOLERANCE = 1e-9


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


def rest_get(db, repo_root, params=None):
    with rest_client(make_app(db, repo_root)) as client:
        return rest_call(client, "GET", PATH, params=params)


def mcp_call(db, repo_root, arguments, *, mode="auto"):
    return mcp_http_call(make_app(db, repo_root), TOOL, arguments, mode=mode)


def explain_everywhere(db, repo_root, arguments):
    """The explain JSON from the operations layer, REST and MCP (both protocol eras); all must be equal."""
    expected = make_ops(db, repo_root).call("explain", arguments).model_dump(mode="json")
    status, rest_doc, _headers = rest_get(db, repo_root, arguments or None)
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


def stored_row(db: Path, period: str, kind: str) -> dict:
    conn = open_reader(db)
    try:
        cursor = conn.execute(
            "SELECT * FROM print WHERE ref_period = ? AND kind = ? ORDER BY print_id DESC LIMIT 1", (period, kind)
        )
        names = [c[0] for c in cursor.description]
        return dict(zip(names, cursor.fetchone(), strict=True))
    finally:
        conn.close()


def doc_of(row: dict) -> dict:
    return json.loads(row["result_json"])


def assert_adds_up(doc: dict) -> None:
    """Data effect plus revision effect equal the total change in score, Z and per pillar."""
    data, revision = doc["data_effect"], doc["revision_effect"]
    assert data is not None and revision is not None
    assert data["score_change"] + revision["score_change"] == pytest.approx(doc["score_change"], abs=TOLERANCE)
    assert doc["score_change"] == pytest.approx(doc["score"] - doc["vs_score"], abs=TOLERANCE)
    assert [p["id"] for p in data["pillars"]] == [p["id"] for p in revision["pillars"]] == ["x1", "x2", "x3"]
    for d, r in zip(data["pillars"], revision["pillars"], strict=True):
        assert d["z_change"] is not None and r["z_change"] is not None
        assert d["contribution_change"] is not None and r["contribution_change"] is not None


def assert_pillar_totals(doc: dict, row: dict, vs_row: dict) -> None:
    """Per pillar, z and contribution changes add up to the stored print minus the stored comparison print."""
    a, c = doc_of(row), doc_of(vs_row)
    for index, (d, r) in enumerate(zip(doc["data_effect"]["pillars"], doc["revision_effect"]["pillars"], strict=True)):
        assert d["z_change"] + r["z_change"] == pytest.approx(a["z"][index] - c["z"][index], abs=TOLERANCE)
        total = BASE_WEIGHTS[index] * (a["z"][index] - c["z"][index])
        assert d["contribution_change"] + r["contribution_change"] == pytest.approx(total, abs=TOLERANCE)
    assert doc["data_effect"]["Z_change"] + doc["revision_effect"]["Z_change"] == pytest.approx(
        a["Z"] - c["Z"], abs=TOLERANCE
    )


# -- the decomposition ------------------------------------------------------------------------------


def test_the_registry_holds_all_eight_operations_in_table_order():
    names = [op.name for op in OPERATIONS]
    assert names == ["latest", "history", "components", "explain", "recompute", "status", "methodology", "run"]
    op = by_name("explain")
    assert (op.method, op.path, op.heavy, op.privileged) == ("GET", "/v1/explain", True, False)
    assert op.handler is opsanalysis.explain


def test_the_default_comparison_is_the_previous_month_and_the_two_effects_add_up(db, repo_root):
    before = file_digest(db)
    doc = explain_everywhere(db, repo_root, {"period": "2026-10"})
    row, vs_row = stored_row(db, "2026-10", "preliminary"), stored_row(db, "2026-09", "final")
    assert (doc["period"], doc["kind"], doc["print_id"]) == ("2026-10", "preliminary", row["print_id"])
    assert (doc["vs_period"], doc["vs_kind"], doc["vs_print_id"]) == ("2026-09", "final", vs_row["print_id"])
    assert doc["score"] == row["score"] and doc["vs_score"] == vs_row["score"]
    assert doc["methodology_changed"] is False
    assert doc["decomposition_note"] is None
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert "data effect" in doc["method"] and "revision effect" in doc["method"]
    assert_adds_up(doc)
    assert_pillar_totals(doc, row, vs_row)
    assert file_digest(db) == before


def test_the_revision_effect_is_the_recomputation_minus_the_stored_comparison_print(db, repo_root, capsys):
    doc = make_ops(db, repo_root).call("explain", {"period": "2026-10"}).model_dump(mode="json")
    row, vs_row = stored_row(db, "2026-10", "preliminary"), stored_row(db, "2026-09", "final")
    conn = open_reader(db)
    try:
        params = copy.deepcopy(prints.load_params(conn, row["methodology_hash"]))
        oracle = prints.compute(
            conn,
            params,
            row["methodology_hash"],
            kind="final",
            ref_period="2026-09",
            spec=prints.spec_of(row),
        )
    finally:
        conn.close()
    assert doc["revision_effect"]["score_change"] == pytest.approx(oracle.score - vs_row["score"], abs=TOLERANCE)
    assert doc["data_effect"]["score_change"] == pytest.approx(row["score"] - oracle.score, abs=TOLERANCE)
    assert doc["revision_effect"]["Z_change"] == pytest.approx(float(oracle.core["Z"]) - doc_of(vs_row)["Z"], abs=TOLERANCE)
    print(
        "explain 2026-10 vs 2026-09: total",
        doc["score_change"],
        "data",
        doc["data_effect"]["score_change"],
        "revision",
        doc["revision_effect"]["score_change"],
    )


def test_vs_as_a_print_id_gives_the_same_body_as_vs_as_a_period(db, repo_root):
    vs_row = stored_row(db, "2026-09", "final")
    ops = make_ops(db, repo_root)
    by_period = ops.call("explain", {"period": "2026-10", "vs": "2026-09"}).model_dump(mode="json")
    by_id = ops.call("explain", {"period": "2026-10", "vs": str(vs_row["print_id"])}).model_dump(mode="json")
    default = ops.call("explain", {"period": "2026-10"}).model_dump(mode="json")
    assert same_json(by_period, by_id, default)
    assert same_json(by_id, explain_everywhere(db, repo_root, {"period": "2026-10", "vs": str(vs_row["print_id"])}))


def test_a_flash_print_is_explained_or_both_effects_are_null_with_a_reason(db, repo_root):
    doc = explain_everywhere(db, repo_root, {"period": "2026-10", "kind": "flash"})
    assert (doc["kind"], doc["vs_period"]) == ("flash", "2026-09")
    print("explain flash 2026-10:", doc["decomposition_note"], doc["score_change"])
    if doc["data_effect"] is None:
        assert doc["revision_effect"] is None and doc["decomposition_note"] == EXPLAIN_NOT_COMPUTABLE
    else:
        assert_adds_up(doc)
    assert doc["score_change"] == pytest.approx(doc["score"] - doc["vs_score"], abs=TOLERANCE)


def test_a_comparison_print_that_cannot_be_recomputed_gives_null_effects_and_the_total(db, repo_root, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise ValueError("not computable at this snapshot")

    monkeypatch.setattr(prints, "compute", refuse)
    doc = make_ops(db, repo_root).call("explain", {"period": "2026-10"}).model_dump(mode="json")
    assert doc["data_effect"] is None and doc["revision_effect"] is None
    assert doc["decomposition_note"] == "the comparison print is not computable on this snapshot"
    assert doc["score_change"] == pytest.approx(doc["score"] - doc["vs_score"], abs=TOLERANCE)
    assert doc["methodology_changed"] is False


def test_different_methodology_hashes_are_reported(db, repo_root, monkeypatch):
    real = opsanalysis._comparison_row

    def other_methodology(conn, req, row):
        return {**real(conn, req, row), "methodology_hash": "0" * 64}

    monkeypatch.setattr(opsanalysis, "_comparison_row", other_methodology)
    doc = make_ops(db, repo_root).call("explain", {"period": "2026-10"}).model_dump(mode="json")
    assert doc["methodology_changed"] is True
    assert doc["data_effect"] is not None and doc["revision_effect"] is not None
    assert "different methodology" in doc["decomposition_note"]
    assert (doc["data_effect"]["score_change"] + doc["revision_effect"]["score_change"]) == pytest.approx(
        doc["score_change"], abs=TOLERANCE
    )


def test_a_stored_print_without_pillar_values_gives_null_effects_and_never_an_exception(db, repo_root, monkeypatch):
    real = opsanalysis._comparison_row

    def broken(conn, req, row):
        return {**real(conn, req, row), "result_json": "{}"}

    monkeypatch.setattr(opsanalysis, "_comparison_row", broken)
    doc = make_ops(db, repo_root).call("explain", {"period": "2026-10"}).model_dump(mode="json")
    assert doc["data_effect"] is None and doc["revision_effect"] is None
    assert doc["decomposition_note"] == opsanalysis.MISSING_VALUES_NOTE


# -- errors -------------------------------------------------------------------------------------------


def test_a_period_with_no_print_answers_no_print_yet_on_every_surface(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, {"period": "2030-01"})
    assert (status, doc) == (404, error_body("no_print_yet"))
    outcome = mcp_call(db, repo_root, {"period": "2030-01"})
    assert outcome.is_error is True and same_json(outcome.structured, doc)


def test_a_comparison_that_does_not_exist_answers_no_print_yet(db, repo_root):
    ops = make_ops(db, repo_root)
    for arguments in ({"period": "2026-10", "vs": "2025-01"}, {"period": "2026-10", "vs": "999999"}):
        with pytest.raises(GliError) as caught:
            ops.call("explain", arguments)
        assert caught.value.code == "no_print_yet", arguments
    with pytest.raises(GliError) as caught:  # the first print has no previous month in the store
        ops.call("explain", {"period": "2026-07"})
    assert caught.value.code == "no_print_yet"


@pytest.mark.parametrize(
    ("arguments", "field"),
    [
        ({"period": "2026-13"}, "period"),
        ({"period": "2026-10", "vs": "abc"}, "vs"),
        ({"period": "2026-10", "vs": "0"}, "vs"),
        ({"period": "2026-10", "vs": "2026-13"}, "vs"),
        ({"period": "2026-10", "kind": "weekly"}, "kind"),
        ({}, "period"),
    ],
)
def test_bad_arguments_answer_bad_request_naming_the_field_without_echoing_the_value(db, repo_root, arguments, field):
    status, doc, _headers = rest_get(db, repo_root, arguments or None)
    assert (status, doc) == (400, error_body("bad_request", [field]))
    outcome = mcp_call(db, repo_root, arguments)
    assert outcome.is_error is True
    assert same_json(outcome.structured, doc)
    for value in arguments.values():
        if value not in ("2026-10", "0"):
            assert value not in json.dumps(doc)
