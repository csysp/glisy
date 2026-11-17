"""Replay of the committed golden tiers from the methodology file (plan 02-08; V-09, D-20).

The synthetic tier is regenerated in a temporary directory with ``methodology/gli-v1.0.toml``
and compared with the committed files: ``inputs.csv`` byte for byte, ``expected_monthly.csv``
row by row under the shared comparator (floats within relative 1e-9 and absolute 1e-12; bands,
flags, display and ``official`` exact). The tests also show the replay is not vacuous: a
committed value moved by 1e-6, a changed input byte or a missing file each give a mismatch.

Plan 02-13 extends this file to the manifest and the real-data tier. Research tooling, not
the ``gli`` package (K36).
"""

from __future__ import annotations

import shutil

import goldens
import pytest
from liqindex import compare, pipeline
from liqio.methodology_file import load_methodology


@pytest.fixture(scope="module")
def params():
    return load_methodology()[0]


@pytest.fixture()
def tier_copy(tmp_path, repo_root):
    """A copy of the committed synthetic tier that a test may damage."""
    shutil.copytree(repo_root / goldens.TIERS_DIR / "synthetic", tmp_path / "synthetic")
    return tmp_path


def test_the_committed_synthetic_tier_replays_from_the_methodology_file(params):
    assert goldens.replay("synthetic", params=params) == []


def test_the_expected_file_has_every_month_and_every_column_and_no_missing_text(repo_root, params):
    rows = goldens.read_expected_monthly(repo_root / goldens.TIERS_DIR / "synthetic" / "expected_monthly.csv")
    periods = [r["period"] for r in rows]
    assert periods[0] == "2003-01" and periods[-1] == "2016-12" and len(periods) == 168
    assert periods == sorted(set(periods))
    assert [c for c in rows[0] if c != "period"] == pipeline.stage_columns(params)
    by = {r["period"]: r for r in rows}
    # the first window ends 2013-12: a warm-up row with a score that is not an official print
    assert by["2013-11"]["score"] is None and by["2013-11"]["official"] is None
    assert by["2013-12"]["score"] is not None and by["2013-12"]["official"] is False
    assert by["2014-01"]["official"] is True and by["2016-12"]["official"] is True
    assert sum(1 for r in rows if r["score"] is not None) == 37
    assert by["2014-06"]["display"] is not None and by["2013-11"]["display"] is None


def test_a_committed_score_moved_by_one_millionth_makes_the_replay_name_the_period_and_column(tier_copy, params):
    path = tier_copy / "synthetic" / "expected_monthly.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    header = lines[0].split(",")
    col = header.index("score")
    for i, line in enumerate(lines):
        if line.startswith("2014-06,"):
            fields = line.split(",")
            fields[col] = repr(float(fields[col]) + 1e-6)
            lines[i] = ",".join(fields)
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    problems = goldens.replay("synthetic", params=params, tiers_dir=tier_copy)
    assert len(problems) == 1
    assert problems[0].startswith("2014-06 score: expected ")
    # inside the tolerance the same edit is not a mismatch (the replay is exact, not strict)
    assert compare.close(50.0 + 1e-12, 50.0) and not compare.close(50.0 + 1e-6, 50.0)


def test_a_changed_band_or_flag_or_input_byte_or_missing_file_is_a_mismatch(tier_copy, params):
    folder = tier_copy / "synthetic"
    expected = (folder / "expected_monthly.csv").read_text(encoding="utf-8")
    header = expected.split("\n")[0].split(",")
    lines = expected.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("2015-03,"):
            fields = line.split(",")
            fields[header.index("band")] = "Expanding" if fields[header.index("band")] != "Expanding" else "Easing"
            fields[header.index("weight_sensitive")] = "true" if fields[header.index("weight_sensitive")] == "false" else "false"
            lines[i] = ",".join(fields)
    (folder / "expected_monthly.csv").write_text("\n".join(lines), encoding="utf-8", newline="")
    problems = goldens.replay("synthetic", params=params, tiers_dir=tier_copy)
    assert any(p.startswith("2015-03 band: ") for p in problems)
    assert any(p.startswith("2015-03 weight_sensitive: ") for p in problems)

    inputs = (folder / "inputs.csv").read_bytes()
    (folder / "inputs.csv").write_bytes(inputs + b"x,2016-12-31,1\n")
    assert any(p.startswith("inputs.csv:") for p in goldens.replay("synthetic", params=params, tiers_dir=tier_copy))

    (folder / "inputs.csv").unlink()
    assert any("missing" in p for p in goldens.replay("synthetic", params=params, tiers_dir=tier_copy))


def test_the_writer_and_the_reader_round_trip_and_never_write_nan(tmp_path, params):
    folder = tmp_path / "out"
    _inputs, expected = goldens.build_synthetic(folder, params)
    text = expected.read_text(encoding="utf-8")
    assert "nan" not in text.lower() and "inf" not in text.lower()
    rows = goldens.read_expected_monthly(expected)
    again = tmp_path / "again.csv"
    frame = pipeline.compute_monthly(goldens.read_inputs(folder / "inputs.csv"), params, end=goldens.SYNTHETIC_END)
    goldens.write_expected_monthly(frame, again)
    assert again.read_text(encoding="utf-8") == text  # deterministic and byte-stable
    for record, (period, typed) in zip(rows, goldens.frame_to_records(frame)):
        assert record["period"] == period
        for key, value in typed.items():
            assert record[key] == value  # repr round-trips every float exactly


def test_build_synthetic_is_deterministic_and_the_inputs_are_what_the_generator_gives(tmp_path, params):
    one = goldens.build_synthetic(tmp_path / "a", params)
    two = goldens.build_synthetic(tmp_path / "b", params)
    assert one[0].read_bytes() == two[0].read_bytes()
    assert one[1].read_bytes() == two[1].read_bytes()
    assert one[0].read_text(encoding="utf-8").split("\n", 1)[0] == "series_id,obs_date,value"
