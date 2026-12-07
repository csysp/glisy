"""Prints from a store snapshot: the golden month, the D-02 link, idempotence and recompute (RS-1).

One store is seeded once per module with the golden real inputs and the six frozen ECB reference
rates. Every computation here pins its snapshot by the high-water mark taken after seeding, so the
tests that add observations above it cannot disturb the others.
"""

from __future__ import annotations

import copy
import json
import sqlite3
import tomllib
from types import SimpleNamespace

import pytest
import svc_seed

from gli import disclaimer, golden_replay, prints
from gli.core import compare, manifest
from gli.store import max_obs_id, open_writer, print_row, print_series_rows
from gli.store import prints as stored_prints
from gli.store.schema import PRINT_ORIGINS, VINTAGE_POLICIES

NOW = "2026-11-24T12:00:00Z"
FINAL_DATE = "2025-11-27"  # rule Final date of 2025-09: the 27th of M+2
DISCLAIMER_TOML = "research/phase2/disclaimer.toml"


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    conn = open_writer(tmp_path_factory.mktemp("prints") / "gli.db")
    params, sha = svc_seed.seed_methodology(conn, repo_root, now=NOW)
    frame = svc_seed.golden_real_frame(repo_root)
    seeded = svc_seed.seed_observations(conn, frame, now=NOW)
    yield SimpleNamespace(conn=conn, params=params, sha=sha, hwm=max_obs_id(conn), seeded=seeded, frame=frame)
    conn.close()


def final_spec(world, *, asof=FINAL_DATE):
    return prints.SnapshotSpec(hwm=world.hwm, policy="latest", asof_date=asof)


def compute_final(world, ref="2025-09"):
    return prints.compute(
        world.conn, world.params, world.sha, kind="final", ref_period=ref, spec=final_spec(world)
    )


def store_print(world, result, *, revision=1, origin="live", extra=None):
    return prints.store(
        world.conn,
        result,
        origin=origin,
        vintage_basis=disclaimer.vintage_basis_text("latest"),
        revision=revision,
        run_id=None,
        code_version="test",
        now=NOW,
        extra=extra,
    )


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# -- the golden month through the store -------------------------------------------------------


def flat_row(core):
    """The columns of ``expected_monthly.csv`` for one print (stage names as in the golden file)."""
    out = {"Z": core["Z"], "score": core["score"], "display": core["display"], "band": core["band"]}
    out["weight_sensitive"] = core["weight_sensitive"]
    for i in range(3):
        out[f"x{i + 1}"] = core["x"][i]
        out[f"z{i + 1}"] = core["z"][i]
        out[f"sub{i + 1}"] = core["sub"][i]
    for name, variant in core["variants"].items():
        out[f"score_{name}"] = variant["score"]
        out[f"Z_{name}"] = variant["Z"]
        out[f"band_{name}"] = variant["band"]
    return out


def test_a_final_print_from_the_store_equals_the_golden_month(world, repo_root):
    result = compute_final(world)
    want = {r["period"]: r for r in golden_replay.read_expected_monthly(repo_root / svc_seed.REAL_TIER / "expected_monthly.csv")}["2025-09"]
    got = flat_row(result.core)
    keys = [k for k in got if k in want]
    assert {"x1", "z3", "sub2", "Z", "score", "display", "band", "weight_sensitive"} <= set(keys)
    assert any(k.startswith("score_") for k in keys) and any(k.startswith("band_") for k in keys)
    exact, floats = golden_replay.comparison_keys(keys)
    assert compare.compare_rows(want, got, exact_keys=exact, float_keys=floats) == []
    assert result.kind == "final" and result.core["kind"] == "official" and result.core["degraded"] is False


def test_the_print_has_16_digest_rows_that_equal_the_canonical_series(world):
    result = compute_final(world)
    assert len(result.digests) == 16
    want = {r["series_id"]: r for r in manifest.series_digests(result.core["inputs_canonical"])}
    for row in result.digests:
        base = want[row["series_id"]]
        assert row["series_digest"] == base["digest"] and row["n_rows"] == base["n_rows"] > 0
        assert (row["first_obs"], row["last_obs"]) == (base["first_obs"], base["last_obs"])
        assert row["max_known_at"] == svc_seed.SEED_KNOWN_AT
        assert 1 <= row["max_obs_id"] <= world.hwm
        assert row["source_keys"] == ["seed:golden"]
    assert result.fallback_sources == ()


# -- storing, idempotence, recompute ----------------------------------------------------------


def test_store_links_the_print_to_its_snapshot_and_stores_digest_rows(world):
    result = compute_final(world)
    print_id = store_print(world, result)
    assert isinstance(print_id, int)
    row = print_row(world.conn, print_id)
    assert (row["kind"], row["origin"], row["revision"], row["ref_period"]) == ("final", "live", 1, "2025-09")
    assert (row["obs_hwm"], row["vintage_policy"], row["asof_date"], row["known_at_cutoff"]) == (
        world.hwm,
        "latest",
        FINAL_DATE,
        None,
    )
    assert row["methodology_hash"] == world.sha and row["inputs_hash"] == result.inputs_hash
    assert row["score"] == result.score and row["band"] == result.band and row["degraded"] == 0
    stored = print_series_rows(world.conn, print_id)
    assert len(stored) == 16
    for digest, kept in zip(sorted(result.digests, key=lambda d: d["series_id"]), stored, strict=True):
        assert kept["series_id"] == digest["series_id"] and kept["series_digest"] == digest["series_digest"]
        assert json.loads(kept["source_keys"]) == ["seed:golden"]
        assert kept["max_known_at"] == svc_seed.SEED_KNOWN_AT


def test_a_second_store_of_the_same_result_adds_nothing(world):
    result = compute_final(world)
    assert isinstance(store_print(world, result, revision=3), int)
    before = (count(world.conn, "print"), count(world.conn, "print_series"))
    assert store_print(world, result, revision=3) is None
    assert (count(world.conn, "print"), count(world.conn, "print_series")) == before


def test_recompute_matches_and_a_later_revision_above_the_hwm_changes_nothing(world):
    result = compute_final(world)
    store_print(world, result, revision=4)
    row = next(r for r in stored_prints(world.conn, kind="final") if r["ref_period"] == "2025-09" and r["revision"] == 4)
    params = prints.load_params(world.conn, row["methodology_hash"])
    stored = json.loads(row["result_json"])
    assert prints.compare_results(stored, prints.recompute(world.conn, params, row)) == []

    revised = world.frame[(world.frame["series_id"] == "us_m2") & (world.frame["obs_date"] == "2025-09")].copy()
    revised["value"] = revised["value"] * 1.05
    assert len(revised) == 1
    added = svc_seed.seed_observations(
        world.conn, revised, now=NOW, known_at="2026-11-20T00:00:00Z", source_key="seed:revision"
    )
    assert added == 1 and max_obs_id(world.conn) > world.hwm
    assert prints.compare_results(stored, prints.recompute(world.conn, params, row)) == []

    moved = prints.compute(
        world.conn,
        params,
        world.sha,
        kind="final",
        ref_period="2025-09",
        spec=prints.SnapshotSpec(hwm=max_obs_id(world.conn), policy="latest", asof_date=FINAL_DATE),
    )
    assert moved.inputs_hash != result.inputs_hash
    findings = prints.compare_results(stored, moved)
    assert "inputs_hash" in {f["field"] for f in findings}


def test_result_json_has_no_canonical_text_no_nan_and_the_service_fields(world, repo_root):
    result = compute_final(world)
    print_id = store_print(world, result, revision=2)
    text = print_row(world.conn, print_id)["result_json"]

    def refuse(constant):
        raise AssertionError(f"non-finite constant {constant} in result_json")

    body = json.loads(text, parse_constant=refuse)
    assert "inputs_canonical" not in body and len(text) < 20_000
    assert body["fallback_sources"] == [] and body["service_kind"] == "final"
    assert body["inputs_hash"] == result.inputs_hash and body["label"] == result.core["label"]
    tom = tomllib.loads((repo_root / DISCLAIMER_TOML).read_text(encoding="utf-8"))["disclaimer"]
    assert body["disclaimer"] == tom[tom["in_force"]]


def test_extra_is_merged_but_cannot_overwrite_a_computed_field(world):
    result = compute_final(world)
    body = json.loads(prints.result_json(result, {"late": True}))
    assert body["late"] is True
    with pytest.raises(ValueError, match="overwrite"):
        prints.result_json(result, {"score": 0.0})


def test_a_nowcast_has_22_digest_rows_and_a_backfill_preliminary_is_refused(world):
    nowcast = prints.compute(
        world.conn, world.params, world.sha, kind="nowcast", ref_period="2025-11", spec=final_spec(world, asof="2025-11-24")
    )
    assert nowcast.core["kind"] == "nowcast" and len(nowcast.digests) == 22
    nid = store_print(world, nowcast)
    assert len(print_series_rows(world.conn, nid)) == 22

    preliminary = prints.compute(
        world.conn, world.params, world.sha, kind="preliminary", ref_period="2025-10", spec=final_spec(world)
    )
    assert preliminary.kind == "preliminary" and preliminary.core["kind"] == "official"
    before = (count(world.conn, "print"), count(world.conn, "print_series"))
    with pytest.raises(sqlite3.IntegrityError):
        store_print(world, preliminary, origin="backfill")
    assert (count(world.conn, "print"), count(world.conn, "print_series")) == before
    assert store_print(world, preliminary, origin="live") is not None


def test_a_fallback_row_in_the_window_is_named_in_the_digest_and_the_result(world):
    row = world.frame[world.frame["series_id"] == "us_tga"].tail(1).copy()
    row["obs_date"] = "2025-09-16"  # a Tuesday: the weekly series has no primary row for it
    row["value"] = 700000.0
    assert svc_seed.seed_observations(world.conn, row, now=NOW, role="fallback", source_key="treasury:seed") == 1
    result = prints.compute(
        world.conn,
        world.params,
        world.sha,
        kind="final",
        ref_period="2025-09",
        spec=prints.SnapshotSpec(hwm=max_obs_id(world.conn), policy="latest", asof_date=FINAL_DATE),
    )
    assert result.fallback_sources == ("treasury:seed",)
    tga = next(d for d in result.digests if d["series_id"] == "us_tga")
    assert tga["source_keys"] == ["seed:golden", "treasury:seed"]
    assert json.loads(prints.result_json(result))["fallback_sources"] == ["treasury:seed"]


# -- compare_results has teeth ----------------------------------------------------------------


def test_compare_results_names_each_kind_of_difference_and_allows_rounding_noise(world):
    result = compute_final(world)
    stored = json.loads(prints.result_json(result))
    assert prints.compare_results(stored, result) == []

    noisy = copy.deepcopy(stored)
    noisy["score"] *= 1 + 1e-13
    noisy["z"][0] *= 1 + 1e-13
    assert prints.compare_results(noisy, result) == []

    changed = copy.deepcopy(stored)
    changed["score"] += 1e-6
    changed["x"][1] += 1.0
    changed["band"] = "Other"
    changed["carried"] = ["us_m2"]
    changed["display"] = "0.0"
    variant = next(iter(changed["variants"]))
    changed["variants"][variant]["Z"] += 1.0
    changed["variants"][variant]["band"] = "Other"
    fields = {f["field"] for f in prints.compare_results(changed, result)}
    assert fields == {
        "score",
        "x[1]",
        "band",
        "carried",
        "display",
        f"variants.{variant}.Z",
        f"variants.{variant}.band",
    }
    finding = next(f for f in prints.compare_results(changed, result) if f["field"] == "band")
    assert finding == {"field": "band", "expected": "Other", "got": result.band}


# -- the link, the policies, the texts --------------------------------------------------------


def test_spec_of_rebuilds_the_snapshot_link_and_us_pit_uses_the_pit_series(world):
    spec = prints.SnapshotSpec(hwm=7, policy="us_pit", asof_date="2025-11-27", cutoff="2025-11-27T23:59:59Z")
    assert spec.pit() == prints.PIT_SERIES
    assert prints.SnapshotSpec(hwm=7, policy="latest", asof_date="2025-11-27").pit() == ()
    row = {
        "obs_hwm": 7,
        "vintage_policy": "us_pit",
        "asof_date": "2025-11-27",
        "known_at_cutoff": "2025-11-27T23:59:59Z",
    }
    assert prints.spec_of(row) == prints.SnapshotSpec(7, "us_pit", "2025-11-27", "2025-11-27T23:59:59Z", prints.PIT_SERIES)
    expected = {"us_fed_total_assets", "us_tga", "us_m2"} | {m["series_id"] for m in world.params["dollar_index"]["members"]}
    assert set(prints.PIT_SERIES) == expected and len(prints.PIT_SERIES) == 9


def test_kinds_and_a_kind_mismatch_are_refused(world):
    assert prints.SERVICE_KINDS == ("nowcast", "flash", "preliminary", "final")
    assert prints.CORE_KIND == {"nowcast": "nowcast", "flash": "flash", "preliminary": "official", "final": "official"}
    with pytest.raises(ValueError, match="unknown print kind"):
        prints.compute(world.conn, world.params, world.sha, kind="official", ref_period="2025-09", spec=final_spec(world))
    with pytest.raises(ValueError, match="not 'flash'"):
        prints.store(
            world.conn,
            compute_final(world),
            kind="flash",
            origin="live",
            vintage_basis="x",
            revision=9,
            run_id=None,
            code_version="test",
            now=NOW,
        )


def test_the_standing_line_and_in_force_equal_the_disclaimer_file(repo_root):
    table = tomllib.loads((repo_root / DISCLAIMER_TOML).read_text(encoding="utf-8"))["disclaimer"]
    assert table["in_force"] == "standing"
    assert disclaimer.IN_FORCE == table["in_force"]
    assert disclaimer.STANDING_LINE == table["standing"] == table[disclaimer.IN_FORCE]


def test_origin_and_vintage_basis_texts_state_origin_and_basis_for_every_policy():
    assert set(disclaimer.ORIGIN_TEXT) == set(PRINT_ORIGINS)
    assert "not a live official print" in disclaimer.BACKFILL_NOTE and disclaimer.ORIGIN_TEXT["backfill"] == disclaimer.BACKFILL_NOTE
    assert "live" in disclaimer.ORIGIN_TEXT["live"].lower()
    for policy in VINTAGE_POLICIES:
        text = disclaimer.vintage_basis_text(policy)
        assert policy in text and text.endswith(".")
    assert "back-test" in disclaimer.vintage_basis_text("latest")
    pit = disclaimer.vintage_basis_text("us_pit")
    assert "back-test" in pit and "ALFRED" in pit and "first fetch" in pit
    assert "2026-11-17" in disclaimer.vintage_basis_text("us_pit", first_fetch="2026-11-17")
    assert "back-test" not in disclaimer.vintage_basis_text("strict")
    with pytest.raises(ValueError, match="unknown vintage policy"):
        disclaimer.vintage_basis_text("newest")


def test_compare_results_also_checks_the_descriptive_fields_a_reader_is_shown(world):
    result = compute_final(world)
    stored = json.loads(prints.result_json(result))
    present = [name for name in prints._DESCRIPTIVE_FIELDS if name in stored]
    assert present, "the stored result carries none of the descriptive fields"
    for name in present:
        damaged = copy.deepcopy(stored)
        value = damaged[name]
        if isinstance(value, bool) or value is None:
            damaged[name] = not value if isinstance(value, bool) else "x"
        elif isinstance(value, (int, float)):
            damaged[name] = value + 1
        elif isinstance(value, str):
            damaged[name] = value + "x"
        elif isinstance(value, list):
            damaged[name] = [*value, "extra"]
        elif isinstance(value, dict):
            damaged[name] = {**value, "extra": 1}
        fields = {f["field"] for f in prints.compare_results(damaged, result)}
        assert name in fields, f"damage to {name} passed compare_results"
    # a field the stored result does not carry is not invented as a finding
    sparse = {k: v for k, v in stored.items() if k not in prints._DESCRIPTIVE_FIELDS}
    assert prints.compare_results(sparse, result) == []
