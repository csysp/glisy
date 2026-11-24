"""The six golden mode cases reproduce through the store (RI-3, RI-4, D-04, D-02).

For each case a fresh store is seeded with exactly the observations the case's as-of date had
published (``modes.pseudo_real_time`` over the tier observations, the case's cut applied first),
and the print is computed by ``prints.compute`` from a store snapshot with the ``snapshot``
availability. Every key of the committed ``expected`` block, the inputs hash and the canonical
input text must come back, so the store, the snapshot query and the print path add nothing and
lose nothing. The case reference values are read from the files, never typed here.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import cases as research_cases  # research/phase1/cases.py: reference loaders of the case inputs
import pytest
import svc_seed

from gli import disclaimer, methodology_io, prints
from gli.core import compare, manifest, modes
from gli.store import max_obs_id, open_writer, print_row, print_series_rows

TIERS = "tests/golden/gli-v1.0"
METHODOLOGY = "methodology/gli-v1.0.toml"
NOW = "2026-11-24T12:00:00Z"
SERVICE_KIND = {"flash": "flash", "nowcast": "nowcast", "official": "final"}


def _mode_cases():
    with open(f"{TIERS}/manifest.json", encoding="utf-8") as fh:
        listed = json.load(fh)["cases"]
    return [c for c in listed if "/edge-" not in c]


MODE_CASES = _mode_cases()


def leaves(where, want, got, problems):
    """Leaf-wise comparison: floats within the comparator tolerance, everything else exact."""
    if isinstance(want, dict) and isinstance(got, dict):
        for key in sorted(set(want) | set(got)):
            if key not in want or key not in got:
                problems.append(f"{where}.{key}: present in only one side")
            else:
                leaves(f"{where}.{key}", want[key], got[key], problems)
    elif isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            problems.append(f"{where}: length {len(want)} vs {len(got)}")
            return
        for i, (a, b) in enumerate(zip(want, got, strict=True)):
            leaves(f"{where}[{i}]", a, b, problems)
    elif isinstance(want, (bool, str)) or isinstance(got, (bool, str)) or want is None or got is None:
        if want != got or type(want) is not type(got):
            problems.append(f"{where}: {want!r} vs {got!r}")
    elif not compare.close(got, want):
        problems.append(f"{where}: {want!r} vs {got!r}")


class Runs:
    """Builds and memoises one seeded store and one stored print per mode case."""

    def __init__(self, root, workdir):
        self.root, self.workdir = root, workdir
        self.params, self.sha, _ = methodology_io.load_methodology(root / METHODOLOGY)
        self.tiers = {t: research_cases.load_tier_observations(t) for t in ("synthetic", "real")}
        self._runs: dict[str, SimpleNamespace] = {}

    def get(self, case_path: str) -> SimpleNamespace:
        if case_path not in self._runs:
            self._runs[case_path] = self._build(case_path)
        return self._runs[case_path]

    def _build(self, case_path: str) -> SimpleNamespace:
        tier = case_path.split("/")[0]
        committed = json.loads((self.root / TIERS / case_path).read_text(encoding="utf-8"))
        defs = research_cases.SYNTHETIC_CASES if tier == "synthetic" else research_cases.REAL_CASES
        definition = next(c for c in defs if c["case_id"] == committed["case_id"])
        obs = research_cases._apply_cut(self.tiers[tier], definition.get("cut"))
        published = modes.pseudo_real_time(obs, self.params, definition["asof_date"])
        conn = open_writer(self.workdir / f"{tier}-{committed['case_id']}.db")
        _params, sha = svc_seed.seed_methodology(conn, self.root, now=NOW)
        seeded = svc_seed.seed_observations(conn, published, now=NOW)
        kind = SERVICE_KIND[definition["kind"]]
        spec = prints.SnapshotSpec(hwm=max_obs_id(conn), policy="latest", asof_date=definition["asof_date"])
        result = prints.compute(
            conn, self.params, sha, kind=kind, ref_period=definition["ref_period"], spec=spec
        )
        print_id = prints.store(
            conn,
            result,
            origin="live",
            vintage_basis=disclaimer.vintage_basis_text("latest"),
            revision=1,
            run_id=None,
            code_version="test",
            now=NOW,
        )
        return SimpleNamespace(
            tier=tier,
            committed=committed,
            definition=definition,
            conn=conn,
            seeded=seeded,
            spec=spec,
            result=result,
            print_id=print_id,
            row=print_row(conn, print_id),
            kind=kind,
        )

    def close(self):
        for run in self._runs.values():
            run.conn.close()


@pytest.fixture(scope="module")
def runs(repo_root, tmp_path_factory):
    holder = Runs(repo_root, tmp_path_factory.mktemp("modes"))
    yield holder
    holder.close()


def by_id(runs, case_id):
    return runs.get(next(c for c in MODE_CASES if c.endswith(f"/{case_id}.json")))


def test_the_manifest_lists_six_mode_cases():
    assert len(MODE_CASES) == 6
    assert {c.split("/")[0] for c in MODE_CASES} == {"synthetic", "real"}


@pytest.mark.parametrize("case_path", MODE_CASES)
def test_each_case_reproduces_through_the_store_with_its_exact_inputs_hash(case_path, runs):
    run = runs.get(case_path)
    committed, result = run.committed, run.result
    assert run.seeded > 0 and run.print_id is not None
    assert result.inputs_hash == committed["inputs_hash"]
    assert result.core["inputs_canonical"] == committed["inputs_canonical"]
    assert result.methodology_sha256 == committed["methodology_sha256"]
    assert result.core["label"] == modes.SNAPSHOT_LABEL
    assert set(committed["expected"]) == set(research_cases.EXPECTED_KEYS)
    problems: list[str] = []
    leaves("expected", committed["expected"], {k: result.core[k] for k in committed["expected"]}, problems)
    assert problems == []


@pytest.mark.parametrize("case_path", MODE_CASES)
def test_each_stored_print_carries_its_link_digests_and_the_standing_line(case_path, runs):
    run = runs.get(case_path)
    row, expected = run.row, run.committed["expected"]
    want_rows = 22 if run.kind in ("flash", "nowcast") else 16
    stored = print_series_rows(run.conn, run.print_id)
    assert len(stored) == want_rows == len(manifest.consumed_ids(runs.params, run.definition["kind"]))
    assert row["inputs_hash"] == run.committed["inputs_hash"]
    assert (row["obs_hwm"], row["vintage_policy"], row["asof_date"]) == (
        run.spec.hwm,
        "latest",
        run.definition["asof_date"],
    )
    assert bool(row["degraded"]) is expected["degraded"] and row["band"] == expected["band"]
    assert compare.close(row["fresh_weight_share"], expected["fresh_weight_share"])
    body = json.loads(row["result_json"])
    assert body["carried"] == expected["carried"] and body["partial"] == expected["partial"]
    assert body["disclaimer"] == disclaimer.STANDING_LINE and body["service_kind"] == run.kind
    assert "inputs_canonical" not in body
    params = prints.load_params(run.conn, row["methodology_hash"])
    assert prints.compare_results(body, prints.recompute(run.conn, params, row)) == []


def test_the_real_flash_carries_the_monthly_inputs_and_reports_partial_and_fresh_weight(runs):
    run = by_id(runs, "flash-2025-10")
    expected = run.committed["expected"]
    monthly = {name for name, spec in runs.params["inputs"].items() if spec["frequency"] == "monthly"}
    core = run.result.core
    assert core["carried"] == expected["carried"] and set(core["carried"]) == monthly
    assert core["partial"] == ["ea_eurosystem_assets"] == expected["partial"]
    assert core["degraded"] is True and core["stale"] == []
    assert 0.0 < core["fresh_weight_share"] < 1.0
    assert compare.close(core["fresh_weight_share"], expected["fresh_weight_share"])
    assert set(core["fresh_units"]) == set(expected["fresh_units"])
    assert "ea_eurosystem_assets" in core["fresh_units"]  # a partly observed input still counts as fresh
    for unit in runs.params["modes"]["fresh_weight_units"]:  # a unit is fresh only when none of its inputs is carried
        assert (unit["id"] in core["fresh_units"]) == (not set(unit["inputs"]) & set(core["carried"]))
    assert core["carry_detail"] == expected["carry_detail"]
    for name in monthly:  # carried at the last growth rate, from the last published month
        assert core["carry_detail"][name]["months_ahead"] >= 1


def test_the_nowcast_is_scored_against_the_frozen_yardstick(runs):
    run = by_id(runs, "nowcast-2025-11-17")
    expected = run.committed["expected"]
    core = run.result.core
    assert core["yardstick_month"] == expected["yardstick_month"] == "2025-09"
    problems: list[str] = []
    leaves("yardstick", expected["yardstick"], core["yardstick"], problems)
    assert problems == []
    assert set(core["yardstick"]) == {"med", "mad", "medC", "madC"}
    assert len(core["yardstick"]["med"]) == len(core["yardstick"]["mad"]) == 3
    assert set(core["yardstick"]["medC"]) == {"base", *core["variants"]}
    assert compare.close(core["fresh_weight_share"], expected["fresh_weight_share"])
    assert core["degraded"] is True and core["carried"] == expected["carried"]


@pytest.mark.parametrize("case_id", ["degraded-2025-10", "degraded-2015-06"])
def test_a_degraded_print_names_exactly_the_carried_input_the_case_names(case_id, runs):
    run = by_id(runs, case_id)
    expected = run.committed["expected"]
    core = run.result.core
    assert expected["carried"], "a degraded case carries at least one input"
    assert core["degraded"] is True and expected["degraded"] is True
    assert core["carried"] == expected["carried"] and core["partial"] == expected["partial"]
    assert core["stale"] == expected["stale"]
    assert set(core["carry_detail"]) == set(expected["carried"])
    assert compare.close(core["fresh_weight_share"], expected["fresh_weight_share"])
    assert core["fresh_weight_share"] < 1.0
    assert run.kind == "final" and core["yardstick"] is None


def test_the_synthetic_degraded_case_names_the_cut_series(runs):
    run = by_id(runs, "degraded-2015-06")
    cut = run.definition["cut"]["series_id"]
    assert run.result.core["carried"] == [cut] == run.committed["expected"]["carried"]
    assert run.result.core["carry_detail"][cut]["last_month"] == run.definition["cut"]["after"]
