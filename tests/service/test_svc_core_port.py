"""The port in ``gli.core`` is shown equal to the frozen research copy and the independent oracle (D-06, RS-1, T-4-09, T-4-10).

``research/phase1/liqindex`` (frozen) and ``tests/oracle/plain_oracle.py`` (standard library only,
written separately) are the independent checks of the ported formula. Everything here compares
``gli.core`` output with theirs on the committed golden inputs: ``compute_monthly`` frame for frame,
``compute_print`` key for key on the six mode cases, every stage and month against the oracle,
the ``is_complete`` refactor against the original loop, the comparator constants, and an AST
boundary proving ``src/gli/core`` is pure (no file, network or clock access).
"""

from __future__ import annotations

import ast
import functools
from datetime import date, timedelta
from pathlib import Path

import cases as research_cases
import goldens as research_goldens
import numpy as np
import pandas as pd
import plain_oracle
import pytest
from liqindex import compare as ref_compare
from liqindex import modes as ref_modes
from liqindex import pipeline as ref_pipeline

from gli import golden_replay, methodology_io
from gli.core import compare, modes, pipeline

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "src" / "gli" / "core"
METHODOLOGY = ROOT / "methodology" / "gli-v1.0.toml"
SYNTHETIC_INPUTS = ROOT / "tests" / "golden" / "gli-v1.0" / "synthetic" / "inputs.csv"
REAL_INPUTS = ROOT / "tests" / "golden" / "gli-v1.0" / "real" / "inputs.csv"


@functools.lru_cache(maxsize=None)
def _loaded():
    return methodology_io.load_methodology(METHODOLOGY)


@functools.lru_cache(maxsize=None)
def _tier_obs(tier):
    return research_cases.load_tier_observations(tier)


@pytest.fixture(scope="module")
def params():
    return _loaded()[0]


@pytest.fixture(scope="module")
def sha():
    return _loaded()[1]


# -- compute_monthly equals the frozen copy -------------------------------------------------


@pytest.mark.parametrize(("name", "path", "end"), [("synthetic", SYNTHETIC_INPUTS, "2016-12"), ("real", REAL_INPUTS, "2026-09")])
def test_compute_monthly_equals_the_frozen_copy_frame_for_frame(name, path, end, params):
    obs = golden_replay.read_inputs(path)
    ours = pipeline.compute_monthly(obs, params, end=end)
    theirs = ref_pipeline.compute_monthly(obs, params, end=end)
    assert list(ours.columns) == list(theirs.columns) == ref_pipeline.stage_columns(params)
    assert ours.index.equals(theirs.index) and len(ours) > 100
    pd.testing.assert_frame_equal(ours, theirs, check_exact=False, rtol=compare.REL_TOL, atol=compare.ABS_TOL)
    # same code, same arithmetic: the port is in fact bit for bit equal, not only within the tolerance
    assert ours.equals(theirs)
    assert ours["score"].notna().sum() > 30  # the comparison is not over an all-missing frame


def test_stage_columns_and_score_from_signals_equal_the_frozen_copy(params):
    assert pipeline.STAGE_COLUMNS == ref_pipeline.STAGE_COLUMNS
    assert pipeline.stage_columns(params) == ref_pipeline.stage_columns(params)
    rng = np.random.default_rng(7)
    x = rng.normal(0.0, 0.05, size=(140, 3))
    ours = pipeline.score_from_signals(x, params)
    theirs = ref_pipeline.score_from_signals(x, params)
    assert sorted(ours) == sorted(theirs)
    for key in ours:
        np.testing.assert_array_equal(ours[key], theirs[key])


# -- compute_print equals the frozen copy on the six mode cases -----------------------------


def _leaves(where, want, got, problems):
    if isinstance(want, dict) and isinstance(got, dict):
        for key in sorted(set(want) | set(got)):
            if key not in want or key not in got:
                problems.append(f"{where}.{key}: present in only one side")
            else:
                _leaves(f"{where}.{key}", want[key], got[key], problems)
    elif isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            problems.append(f"{where}: length {len(want)} vs {len(got)}")
            return
        for i, (a, b) in enumerate(zip(want, got)):
            _leaves(f"{where}[{i}]", a, b, problems)
    elif isinstance(want, bool) or isinstance(got, bool) or isinstance(want, str) or isinstance(got, str):
        if want != got or type(want) is not type(got):
            problems.append(f"{where}: {want!r} vs {got!r}")
    elif isinstance(want, (int, float)) and isinstance(got, (int, float)):
        if not compare.close(got, want):
            problems.append(f"{where}: {want!r} vs {got!r}")
    elif want != got:
        problems.append(f"{where}: {want!r} vs {got!r}")


_CASES = [("synthetic", c) for c in research_cases.SYNTHETIC_CASES] + [("real", c) for c in research_cases.REAL_CASES]


@pytest.mark.parametrize(("tier", "case"), _CASES, ids=[c["case_id"] for _t, c in _CASES])
def test_compute_print_with_rules_equals_the_frozen_copy_key_for_key(tier, case, params, sha):
    obs = research_cases._apply_cut(_tier_obs(tier), case.get("cut"))
    kwargs = dict(kind=case["kind"], ref_period=case["ref_period"], asof=case["asof_date"], methodology_sha256=sha)
    ours = modes.compute_print(obs, params, availability="rules", **kwargs)
    theirs = ref_modes.compute_print(obs, params, **kwargs)
    assert sorted(ours) == sorted(theirs)
    problems: list[str] = []
    _leaves("print", theirs, ours, problems)
    assert problems == []
    assert ours["inputs_hash"] == theirs["inputs_hash"]
    assert ours["inputs_canonical"] == theirs["inputs_canonical"]
    assert modes.inputs_hash(ours["inputs_canonical"]) == ours["inputs_hash"]


def test_snapshot_availability_changes_only_what_the_publication_filter_removes(params, sha):
    """With observations that the filter would keep anyway, snapshot and rules give the same print but the label."""
    case = research_cases.REAL_CASES[0]  # flash 2025-10 at 2025-11-03
    kwargs = dict(kind=case["kind"], ref_period=case["ref_period"], asof=case["asof_date"], methodology_sha256=sha)
    kept = ref_modes.pseudo_real_time(_tier_obs("real"), params, case["asof_date"])
    by_rules = modes.compute_print(kept, params, availability="rules", **kwargs)
    by_snapshot = modes.compute_print(kept, params, availability="snapshot", **kwargs)
    assert by_rules["label"] == modes.LABEL and by_snapshot["label"] == modes.SNAPSHOT_LABEL
    problems: list[str] = []
    _leaves("print", {k: v for k, v in by_rules.items() if k != "label"}, {k: v for k, v in by_snapshot.items() if k != "label"}, problems)
    assert problems == []
    assert modes.pseudo_real_time(kept, params, case["asof_date"]).equals(kept.reset_index(drop=True))  # idempotent


# -- agreement with the independent oracle --------------------------------------------------


@functools.lru_cache(maxsize=None)
def _both():
    params = _loaded()[0]
    obs = golden_replay.read_inputs(SYNTHETIC_INPUTS)
    frame = pipeline.compute_monthly(obs, params, end="2016-12")
    ours = dict(golden_replay.frame_to_records(frame))
    oracle = plain_oracle.compute(plain_oracle.read_long_csv(str(SYNTHETIC_INPUTS)), params, end="2016-12")
    return frame, ours, oracle


def test_gli_core_and_the_oracle_agree_at_every_stage_and_month():
    frame, ours, oracle = _both()
    columns = list(frame.columns)
    assert list(ours) == list(oracle) and len(ours) == 168
    assert set(columns) == set(next(iter(oracle.values())))
    exact_keys, float_keys = golden_replay.comparison_keys(columns)
    problems = []
    compared = 0
    for period in ours:
        for message in compare.compare_rows(oracle[period], ours[period], exact_keys=exact_keys, float_keys=float_keys):
            problems.append(f"{period} {message}")
        compared += sum(1 for k in float_keys if ours[period][k] is not None and oracle[period][k] is not None)
    assert compared > 3000  # a large number of real float comparisons, not a vacuous pass
    assert not problems, f"{len(problems)} mismatches, first 20:\n" + "\n".join(problems[:20])


def test_score_from_signals_of_gli_core_and_the_oracle_agree_for_every_print_window(params):
    frame, _ours, _oracle = _both()
    window = params["normalisation"]["window"]
    x = frame[["x1", "x2", "x3"]].to_numpy(dtype=float)
    weights = {"base": None, **{k: v for k, v in params["weights"]["variants"].items() if isinstance(v, list)}}
    names = params["bands"]["names"]
    seen = 0
    for label, w in weights.items():
        got = pipeline.score_from_signals(x, params, weights=w)
        scored = ~np.isnan(got["score"])
        assert int(scored.sum()) == 37
        for n in np.flatnonzero(scored):
            rows = [tuple(r) for r in x[n : n + window]]
            theirs = plain_oracle.score_from_signals(rows, params, weights=w)
            seen += 1
            where = f"{label} window ending {frame.index[n + window - 1]}"
            assert compare.close(got["score"][n], theirs["score"]), where
            assert compare.close(got["Z"][n], theirs["Z"]), where
            for i in range(3):
                assert compare.close(got["z_t"][n][i], theirs[f"z{i + 1}"]), where
                assert bool(got["mad_zero"][n][i]) is theirs[f"mad_zero{i + 1}"], where
            assert bool(got["mad_zero_C"][n]) is theirs["mad_zeroC"], where
            assert names[int(got["band_index"][n])] == theirs["band"], where
    assert seen == 37 * 3


def test_the_oracle_comparison_has_teeth(params):
    """A one-millionth change to one pipeline column is reported, so the agreement test cannot pass vacuously."""
    frame, ours, oracle = _both()
    columns = list(frame.columns)
    exact_keys, float_keys = golden_replay.comparison_keys(columns)
    moved = {**ours["2015-06"], "score": ours["2015-06"]["score"] + 1e-6}
    assert compare.compare_rows(oracle["2015-06"], moved, exact_keys=exact_keys, float_keys=float_keys) != []


# -- is_complete and last_complete_month ------------------------------------------------------

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


def _month_last_day(key):
    year, mon = int(key[:4]), int(key[5:7])
    first_next = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return first_next - timedelta(days=1)


def _loop_accepts(obs, params, key):
    """The body of the ``while month >= first`` loop of the frozen ``last_complete_month``, restated per month."""
    by_series = {sid: g for sid, g in obs[["series_id", "obs_date"]].groupby("series_id")}

    def dates(series_id):
        sub = by_series.get(series_id)
        return [] if sub is None else sorted(sub["obs_date"].tolist())

    native_months, avg_dates = {}, {}
    for name, spec in params["inputs"].items():
        listed = dates(spec["series_id"])
        if spec["agg"] == "native":
            native_months[name] = {d[:7] for d in listed}
        else:
            avg_dates[name] = (set(listed), listed[-1] if listed else "", spec["observation_weekday"])
    member_latest = {m["series_id"]: (dates(m["series_id"])[-1] if dates(m["series_id"]) else "") for m in params["dollar_index"]["members"]}
    last_day = _month_last_day(key).isoformat()
    ok = all(key in months for months in native_months.values())
    if ok:
        for have, newest, weekday in avg_dates.values():
            day = _month_last_day(key)
            while day.weekday() != _WEEKDAYS[weekday]:
                day -= timedelta(days=1)
            if not (newest > last_day or day.isoformat() in have):
                ok = False
                break
    if ok:
        ok = all(newest > last_day for newest in member_latest.values())
    return ok


def _months(first, last):
    out, year, mon = [], int(first[:4]), int(first[5:7])
    while f"{year:04d}-{mon:02d}" <= last:
        out.append(f"{year:04d}-{mon:02d}")
        year, mon = (year + 1, 1) if mon == 12 else (year, mon + 1)
    return out


def _truncate(obs, series_id, after):
    return obs[~((obs["series_id"] == series_id) & (obs["obs_date"] > after))].reset_index(drop=True)


def test_is_complete_is_true_for_exactly_the_months_the_original_loop_accepts_on_the_real_inputs(params):
    obs = _tier_obs("real")
    months = _months("2003-01", "2026-10")
    assert len(months) == 286
    ours = [pipeline.is_complete(obs, params, m) for m in months]
    theirs = [_loop_accepts(obs, params, m) for m in months]
    assert ours == theirs
    assert any(ours) and not all(ours)  # both outcomes occur, so equality is not vacuous
    assert months[max(i for i, ok in enumerate(ours) if ok)] == ref_pipeline.last_complete_month(obs, params)


def test_is_complete_accepts_a_period_and_a_text_month_alike(params):
    obs = _tier_obs("real")
    assert pipeline.is_complete(obs, params, pd.Period("2025-06", "M")) == pipeline.is_complete(obs, params, "2025-06")


def test_last_complete_month_equals_the_frozen_copy_on_the_real_inputs_and_three_truncations(params):
    real = _tier_obs("real")
    cases = {
        "real": real,
        "us_m2 cut": _truncate(real, "us_m2", "2025-06"),
        "DEXJPUS cut": _truncate(real, "DEXJPUS", "2025-03-31"),
        "us_tga cut": _truncate(real, "us_tga", "2025-02-14"),
    }
    results = {}
    for name, obs in cases.items():
        got = pipeline.last_complete_month(obs, params)
        assert got == ref_pipeline.last_complete_month(obs, params), name
        assert pipeline.is_complete(obs, params, got) and not pipeline.is_complete(obs, params, _next_month(got)), name
        results[name] = got
    assert len(set(results.values())) >= 3  # the truncations move the answer


def _next_month(key):
    year, mon = int(key[:4]), int(key[5:7])
    return f"{year + (mon == 12):04d}-{1 if mon == 12 else mon + 1:02d}"


def test_no_complete_month_still_raises(params):
    empty = _tier_obs("real").iloc[0:0]
    with pytest.raises(ValueError, match="no complete month"):
        pipeline.last_complete_month(empty, params)


# -- the comparator constants -----------------------------------------------------------------


def test_comparator_constants_equal_the_research_values():
    assert (compare.REL_TOL, compare.ABS_TOL, compare.BOUNDARY_TOL) == (ref_compare.REL_TOL, ref_compare.ABS_TOL, ref_compare.BOUNDARY_TOL)
    assert (compare.REL_TOL, compare.ABS_TOL, compare.BOUNDARY_TOL) == (1e-9, 1e-12, 1e-9)
    for a, b in ((100.0, 100.0 + 1e-8), (0.0, 1e-13), (1.0, 1.0 + 1e-10), (5.0, None), (None, None)):
        assert compare.close(a, b) == ref_compare.close(a, b)
    assert compare.display_equal("50.1", 50.1 + 1e-12) == ref_compare.display_equal("50.1", 50.1 + 1e-12)
    assert compare.compare_rows({"a": 1.0, "b": "x"}, {"a": 1.0 + 1e-6, "b": "x"}, exact_keys=["b"], float_keys=["a"]) == ref_compare.compare_rows(
        {"a": 1.0, "b": "x"}, {"a": 1.0 + 1e-6, "b": "x"}, exact_keys=["b"], float_keys=["a"]
    )


# -- the import boundary ----------------------------------------------------------------------

ALLOWED = frozenset(
    {
        "__future__",
        "math",
        "decimal",
        "dataclasses",
        "typing",
        "collections",
        "itertools",
        "functools",
        "datetime",
        "hashlib",
        "json",
        "numpy",
        "pandas",
        "re",
        "gli",
    }
)
FORBIDDEN = frozenset(
    {
        "os",
        "sys",
        "pathlib",
        "io",
        "subprocess",
        "socket",
        "urllib",
        "http",
        "httpx",
        "httpx2",
        "requests",
        "tomllib",
        "sqlite3",
        "zoneinfo",
        "scipy",
        "statsmodels",
    }
)
FORBIDDEN_CALLS = frozenset({"open", "__import__"})


def forbidden_imports(paths):
    """Violations (``"<file>:<line>: <what>"``) in the given Python files; empty means clean."""
    violations = []
    for path in sorted(Path(p) for p in paths):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                roots = [] if node.level else [(node.module or "").split(".")[0]]  # relative: inside the package
            else:
                roots = []
            for root in roots:
                if root in FORBIDDEN:
                    violations.append(f"{path.name}:{node.lineno}: imports forbidden module {root}")
                elif root not in ALLOWED:
                    violations.append(f"{path.name}:{node.lineno}: imports {root}, which is not on the allowed list")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                violations.append(f"{path.name}:{node.lineno}: calls {node.func.id}()")
    return violations


def _core_files():
    return sorted(CORE.glob("*.py"))


def test_the_core_package_files_exist():
    names = {p.name for p in _core_files()}
    assert {"__init__.py", "stages.py", "pipeline.py", "compare.py", "modes.py", "methodology.py", "manifest.py"} <= names


def test_gli_core_imports_only_what_the_boundary_allows():
    assert forbidden_imports(_core_files()) == []


def test_the_methodology_loader_lives_outside_the_core():
    assert "tomllib" not in "".join(p.read_text(encoding="utf-8") for p in _core_files()).replace("``tomllib``", "")
    outside = (ROOT / "src" / "gli" / "methodology_io.py").read_text(encoding="utf-8")
    assert "import tomllib" in outside and "from pathlib import Path" in outside


def test_a_planted_module_importing_os_tomllib_or_pathlib_fails_the_same_check(tmp_path):
    clean = tmp_path / "clean.py"
    clean.write_text("import math\nimport re\nimport numpy as np\nfrom pandas import Series\nfrom . import stages\n")
    assert forbidden_imports([clean]) == []
    for source in (
        "import os\n",
        "import os.path\n",
        "import httpx2\n",
        "from httpx import Client\n",
        "from pathlib import Path\n",
        "import tomllib\n",
        "import sqlite3\n",
        "import zoneinfo\n",
        "import scipy.stats\n",
        "import urllib.request\n",
        "import csv\n",  # not forbidden by name, but not on the allowed list either
    ):
        planted = tmp_path / "planted.py"
        planted.write_text(source)
        assert forbidden_imports([planted]) != [], source


def test_a_planted_open_call_fails_the_same_check(tmp_path):
    planted = tmp_path / "reads.py"
    planted.write_text("import math\n\n\ndef load():\n    return open('methodology/gli-v1.0.toml').read()\n")
    found = forbidden_imports([planted])
    assert len(found) == 1 and "open()" in found[0]
    dynamic = tmp_path / "dynamic.py"
    dynamic.write_text("mod = __import__('os')\n")
    assert forbidden_imports([dynamic]) != []


def test_forbidden_names_are_not_on_the_allowed_list():
    assert not (ALLOWED & FORBIDDEN)
    assert {"os", "sys", "pathlib", "io", "tomllib", "socket", "httpx", "httpx2"} <= FORBIDDEN
