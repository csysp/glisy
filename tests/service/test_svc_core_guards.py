"""Guards that keep ``gli.core`` the one, unchanged, pure formula (plan 04-04; T-4-09, T-4-10; D-01, D-31).

* differential: ``gli.core`` output equals ``liqindex`` (the frozen research code) on the real and the
  synthetic inputs and on the eight golden cases, so an edit to either copy fails here;
* oracle: the plain-Python oracle agrees with ``gli.core`` at every stage and month, and a perturbed stage
  is reported with its period and column;
* port-diff: ``stages``, ``pipeline`` and ``compare`` are byte-identical to research, ``modes`` differs only
  by the ``NotComputable`` signal, ``__init__`` holds only a docstring;
* loader: ``gli.core.methodology`` returns the same parameters as the research loader;
* import boundary: an AST walk keeps file, network, clock and research imports out of ``gli.core``, and the
  walk is shown to fail on planted modules.

Research modules are imported here, in a test, and nowhere in ``src``.
"""

from __future__ import annotations

import ast
import math
import re
from pathlib import Path

import cases
import goldens
import numpy as np
import plain_oracle
import pytest
from liqindex import modes as research_modes
from liqindex import pipeline as research_pipeline
from liqio.methodology_file import load_methodology as research_load_methodology

import gli.core
from gli.core import compare, modes, pipeline, stages
from gli.core.methodology import load_methodology

CORE = Path(gli.core.__file__).resolve().parent
GOLDEN = "tests/golden/gli-v1.0"


@pytest.fixture(scope="module")
def root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture(scope="module")
def research(root):
    return root / "research" / "phase1" / "liqindex"


@pytest.fixture(scope="module")
def loaded(root):
    return load_methodology(root / "methodology" / "gli-v1.0.toml")


@pytest.fixture(scope="module")
def params(loaded):
    return loaded[0]


@pytest.fixture(scope="module")
def digest(loaded):
    return loaded[1]


def _same(a, b):
    """Deep equality in which NaN equals NaN; floats are compared exactly (the two copies must be identical)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return list(a) == list(b) and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float):
        return a == b or (math.isnan(a) and math.isnan(b))
    return type(a) is type(b) and a == b


# -- differential against the research code ------------------------------------------------


@pytest.mark.parametrize(("tier", "end"), [("real", "2026-09"), ("synthetic", "2016-12")])
def test_compute_monthly_equals_the_research_frame_on_the_golden_inputs(root, params, tier, end):
    obs = goldens.read_inputs(root / GOLDEN / tier / "inputs.csv")
    ours = pipeline.compute_monthly(obs, params, end=end)
    theirs = research_pipeline.compute_monthly(obs, research_load_methodology(root / "methodology" / "gli-v1.0.toml")[0], end=end)
    assert ours.shape[0] == (285 if tier == "real" else 168)
    assert ours.equals(theirs) and list(ours.columns) == list(theirs.columns) and list(ours.index) == list(theirs.index)


@pytest.mark.parametrize(
    ("tier", "case"),
    [("real", c) for c in cases.REAL_CASES] + [("synthetic", c) for c in cases.SYNTHETIC_CASES],
    ids=lambda v: v if isinstance(v, str) else v["case_id"],
)
def test_compute_print_equals_the_research_print_for_the_six_mode_cases(root, params, digest, tier, case):
    obs = cases._apply_cut(cases.load_tier_observations(tier), case.get("cut"))
    kwargs = {"kind": case["kind"], "ref_period": case["ref_period"], "asof": case["asof_date"], "methodology_sha256": digest}
    ours = modes.compute_print(obs, params, **kwargs)
    theirs = research_modes.compute_print(obs, research_load_methodology(root / "methodology" / "gli-v1.0.toml")[0], **kwargs)
    assert _same(ours, theirs)
    assert ours["inputs_hash"] == theirs["inputs_hash"] and ours["inputs_canonical"] == theirs["inputs_canonical"]


@pytest.mark.parametrize("case_id", goldens.EDGE_CASES)
def test_score_from_signals_equals_the_research_result_for_the_edge_cases(root, params, case_id):
    import json

    case = json.loads((root / GOLDEN / "synthetic" / "cases" / f"{case_id}.json").read_text(encoding="utf-8"))
    for weights in (None, params["weights"]["base"]):
        ours = pipeline.score_from_signals(case["x"], params, weights=weights)
        theirs = research_pipeline.score_from_signals(case["x"], params, weights=weights)
        assert list(ours) == list(theirs)
        for key in ours:
            assert np.array_equal(np.asarray(ours[key]), np.asarray(theirs[key]), equal_nan=True), key


def test_the_differential_has_teeth_a_changed_parameter_changes_the_frame(root, params):
    import copy

    obs = goldens.read_inputs(root / GOLDEN / "synthetic" / "inputs.csv")
    base = pipeline.compute_monthly(obs, params, end="2016-12")
    changed = copy.deepcopy(params)
    changed["normalisation"]["clip"] = 2.5
    assert not base.equals(pipeline.compute_monthly(obs, changed, end="2016-12"))


# -- agreement with the plain-Python oracle ------------------------------------------------


def _both(root, params, **kwargs):
    path = root / GOLDEN / "synthetic" / "inputs.csv"
    frame = pipeline.compute_monthly(goldens.read_inputs(path), params, end="2016-12", **kwargs)
    formula = dict(goldens.frame_to_records(frame))
    oracle = plain_oracle.compute(plain_oracle.read_long_csv(path), params, end="2016-12")
    return frame, formula, oracle


def _problems(frame, formula, oracle):
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    return [
        f"{period} {message}"
        for period in formula
        for message in compare.compare_rows(oracle[period], formula[period], exact_keys=exact_keys, float_keys=float_keys)
    ]


def test_gli_core_and_the_oracle_agree_at_every_stage_and_month(root, params):
    frame, formula, oracle = _both(root, params)
    assert list(formula) == list(oracle) and len(formula) == 168
    assert set(frame.columns) == set(next(iter(oracle.values())))
    assert _problems(frame, formula, oracle) == []
    # the tier exercises the stages: 37 windows, a moving score, more than one band
    scores = [r["score"] for r in formula.values() if r["score"] is not None]
    assert len(scores) == 37 and max(scores) - min(scores) > 5.0
    assert len({r["band"] for r in formula.values() if r["band"] is not None}) >= 2


def test_a_perturbed_stage_is_reported_with_its_period_and_column(root, params):
    def perturbed(z, weights, *, mad_scale, clip):
        two = stages.stage_two(z, weights, mad_scale=mad_scale, clip=clip)
        return two._replace(Z=two.Z + 1e-6)

    frame, formula, oracle = _both(root, params, stage_two_fn=perturbed)
    problems = _problems(frame, formula, oracle)
    assert any(p.startswith("2014-06 Z: ") for p in problems)
    assert any(p.startswith("2014-06 score: ") for p in problems)


def test_the_window_scores_of_gli_core_and_the_oracle_agree_for_every_weight_set(root, params):
    frame, _formula, _oracle = _both(root, params)
    window = params["normalisation"]["window"]
    x = frame[["x1", "x2", "x3"]].to_numpy(dtype=float)
    weight_sets = {"base": None, **{k: v for k, v in params["weights"]["variants"].items() if isinstance(v, list)}}
    seen = 0
    for label, weights in weight_sets.items():
        ours = pipeline.score_from_signals(x, params, weights=weights)
        for n in np.flatnonzero(~np.isnan(ours["score"])):
            theirs = plain_oracle.score_from_signals([tuple(r) for r in x[n : n + window]], params, weights=weights)
            seen += 1
            where = f"{label} window ending {frame.index[n + window - 1]}"
            assert compare.close(ours["score"][n], theirs["score"]), where
            assert compare.close(ours["Z"][n], theirs["Z"]), where
            assert params["bands"]["names"][int(ours["band_index"][n])] == theirs["band"], where
    assert seen == 37 * len(weight_sets) and len(weight_sets) >= 3


# -- port-diff: what differs from research ------------------------------------------------

_BLOCK = re.compile(r"# --- NotComputable \(D-31\) ---\n.*?# --- end NotComputable ---\n\n", re.DOTALL)


@pytest.mark.parametrize("name", ["stages.py", "pipeline.py", "compare.py"])
def test_stages_pipeline_and_compare_are_byte_identical_to_research(research, name):
    assert (CORE / name).read_bytes() == (research / name).read_bytes()


def _restored(ported):
    """``modes.py`` with the NotComputable block removed and every ``NotComputable(`` mapped back to ``ValueError(``."""
    return _BLOCK.sub("", ported).replace("NotComputable(", "ValueError(")


def test_modes_differs_from_research_only_by_the_notcomputable_signal(research):
    ported = (CORE / "modes.py").read_text(encoding="utf-8")
    assert len(_BLOCK.findall(ported)) == 1 and ported.count("class NotComputable(ValueError)") == 1
    assert _BLOCK.sub("", ported).count("NotComputable(") >= 1  # the signal is raised somewhere
    original = (research / "modes.py").read_text(encoding="utf-8")
    assert _restored(ported) == original
    assert "class NotComputable" not in _restored(ported)


def test_the_port_diff_has_teeth_any_other_edit_to_modes_is_seen(research):
    original = (research / "modes.py").read_text(encoding="utf-8")
    ported = (CORE / "modes.py").read_text(encoding="utf-8")
    for old, new in (("carry_months", "carry_month"), ("math.exp(gbar * steps)", "math.exp(gbar * steps) * 1.0"), ("LABEL = ", "LABEL  = ")):
        assert old in ported
        assert _restored(ported.replace(old, new, 1)) != original, old
    # mapping back hides which ValueError sites were converted, so the number of converted sites is pinned here
    # (11 of the 14 sites the research notes listed; 177, 199 and 438 are argument or invariant errors, see the SUMMARY)
    assert _BLOCK.sub("", ported).count("NotComputable(") == 11


def test_init_holds_only_a_docstring():
    tree = ast.parse((CORE / "__init__.py").read_text(encoding="utf-8"))
    assert len(tree.body) == 1
    node = tree.body[0]
    assert isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def test_notcomputable_is_a_valueerror_raised_for_not_computable_now_and_not_for_an_argument_error(params, digest):
    assert issubclass(modes.NotComputable, ValueError) and modes.NotComputable is not ValueError
    obs = cases.load_tier_observations("synthetic")
    kwargs = {"methodology_sha256": digest}
    # a schedule not reached: flash for a month that is not the month before the as-of date's month
    with pytest.raises(modes.NotComputable):
        modes.compute_print(obs, params, kind="flash", ref_period="2015-05", asof="2015-07-06", **kwargs)
    with pytest.raises(modes.NotComputable):
        modes.compute_print(obs, params, kind="nowcast", ref_period="2015-06", asof="2015-07-13", **kwargs)
    with pytest.raises(modes.NotComputable):
        modes.compute_print(obs, params, kind="official", ref_period="2015-07", asof="2015-07-31", **kwargs)
    # a programming or argument error keeps the plain ValueError
    with pytest.raises(ValueError) as unknown:
        modes.compute_print(obs, params, kind="monthly", ref_period="2015-06", asof="2015-07-06", **kwargs)
    assert not isinstance(unknown.value, modes.NotComputable)
    # the research code raises a plain ValueError at the same point: callers of either see a ValueError
    with pytest.raises(ValueError):
        research_modes.compute_print(obs, params, kind="flash", ref_period="2015-05", asof="2015-07-06", **kwargs)


# -- the loader ------------------------------------------------------------------------------


def test_the_service_loader_returns_the_same_params_as_the_research_loader(root, loaded):
    path = root / "methodology" / "gli-v1.0.toml"
    theirs = research_load_methodology(path)
    assert loaded[0] == theirs[0] and loaded[1] == theirs[1]
    toy = root / GOLDEN / "hand" / "methodology-toy.toml"
    ours = load_methodology(toy, check_hash=False, require_modes=False)
    assert ours == research_load_methodology(toy, check_hash=False, require_modes=False)
    # the toy file has no mode tables: the default (require_modes=True) refuses it, as the research loader does
    with pytest.raises(ValueError, match="missing"):
        load_methodology(toy, check_hash=False)


def test_the_loader_has_no_default_path():
    with pytest.raises(TypeError):
        load_methodology()  # type: ignore[call-arg]


# -- the import boundary -----------------------------------------------------------------------

ALLOWED = frozenset(
    {"__future__", "math", "decimal", "dataclasses", "typing", "collections", "itertools", "functools", "datetime", "hashlib", "json", "numpy", "pandas"}
)
EXTRA_ALLOWED = {"methodology.py": frozenset({"tomllib", "pathlib", "re"}), "calendar.py": frozenset({"zoneinfo", "calendar"})}
FORBIDDEN = frozenset(
    {
        "os", "sys", "io", "subprocess", "socket", "urllib", "http", "httpx", "httpx2", "requests", "sqlite3",
        "liqindex", "liqio", "recorder", "clients", "parse_pboc", "pboc_history", "goldens", "plain_oracle", "scipy", "statsmodels",
    }
)  # fmt: skip
# Research-only code (and the research-group packages) no service module may import. FORBIDDEN is the
# narrower rule for gli.core alone (it also bans the standard library's I/O modules, which the rest of
# the service legitimately uses).
RESEARCH_MODULES = frozenset(
    {
        "liqindex", "liqio", "recorder", "clients", "parse_pboc", "pboc_history", "goldens", "plain_oracle",
        "scipy", "statsmodels", "cases", "nbrun", "freeze", "compute_k", "census_core", "census_pboc",
    }
)  # fmt: skip
FORBIDDEN_CALLS = frozenset({"open", "__import__", "exec", "eval"})


def boundary_violations(paths):
    """Violations (``"<file>:<line>: <what>"``) in the given files of ``gli.core``; empty means clean."""
    found = []
    for path in sorted(Path(p) for p in paths):
        allowed = ALLOWED | EXTRA_ALLOWED.get(path.name, frozenset())
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level >= 2:
                    found.append(f"{path.name}:{getattr(node, "lineno", 0)}: relative import leaves gli.core")
                    continue
                names = [] if node.level else [node.module or ""]
            for name in names:
                root = name.split(".")[0]
                if root in FORBIDDEN:
                    found.append(f"{path.name}:{getattr(node, "lineno", 0)}: imports forbidden module {root}")
                elif name == "gli.core" or name.startswith("gli.core."):
                    continue
                elif root not in allowed:
                    found.append(f"{path.name}:{getattr(node, "lineno", 0)}: imports {name}, which is not on the allowed list")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                found.append(f"{path.name}:{getattr(node, "lineno", 0)}: calls {node.func.id}()")
    return found


def test_the_core_package_files_are_the_expected_ones():
    names = {p.name for p in CORE.rglob("*.py")}
    assert {"__init__.py", "stages.py", "pipeline.py", "modes.py", "compare.py", "methodology.py"} <= names


def test_gli_core_imports_only_what_the_boundary_allows():
    assert boundary_violations(CORE.rglob("*.py")) == []


def test_no_module_of_the_service_imports_research_code():
    src = CORE.parents[1]
    for path in sorted(src.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
            for name in names:
                assert name.split(".")[0] not in RESEARCH_MODULES, f"{path}:{getattr(node, "lineno", 0)} imports {name}"


@pytest.mark.parametrize(
    "source",
    [
        "import socket\n",
        "import liqindex\n",
        "from liqindex import modes\n",
        "from liqio import methodology_file\n",
        "import os.path\n",
        "import sqlite3\n",
        "import httpx2\n",
        "from pathlib import Path\n",  # allowed only in methodology.py
        "import tomllib\n",  # allowed only in methodology.py
        "import zoneinfo\n",  # allowed only in calendar.py
        "import csv\n",  # not forbidden by name, not on the allowed list either
        "from gli import store\n",  # a sibling package, not gli.core
        "from .. import store\n",  # relative import that leaves gli.core
        "def load():\n    return open('x').read()\n",
        "mod = __import__('os')\n",
    ],
)
def test_a_planted_module_fails_the_boundary_check(tmp_path, source):
    planted = tmp_path / "planted.py"
    planted.write_text(source)
    assert boundary_violations([planted]) != [], source


def test_the_boundary_check_passes_clean_modules_and_applies_the_two_narrow_allowances(tmp_path):
    clean = tmp_path / "clean.py"
    clean.write_text("import math\nimport numpy as np\nfrom pandas import Series\nfrom . import stages\nfrom gli.core import compare\nimport gli.core.modes\n")
    assert boundary_violations([clean]) == []
    for name, source in (("methodology.py", "import tomllib\nimport re\nfrom pathlib import Path\n"), ("calendar.py", "import zoneinfo\nimport calendar\n")):
        allowed = tmp_path / name
        allowed.write_text(source)
        assert boundary_violations([allowed]) == []
    # the allowance is narrow: each file gets only its own, and the forbidden list still applies to both
    swapped = tmp_path / "methodology.py"
    swapped.write_text("import zoneinfo\n")
    assert boundary_violations([swapped]) != []
    for name in ("methodology.py", "calendar.py"):
        bad = tmp_path / name
        bad.write_text("import socket\n")
        assert boundary_violations([bad]) != []
    # a call of open() is refused even where pathlib is allowed
    opener = tmp_path / "methodology.py"
    opener.write_text("from pathlib import Path\n\n\ndef f():\n    return open('x')\n")
    assert len(boundary_violations([opener])) == 1


def test_forbidden_names_are_not_on_the_allowed_lists():
    allowed = ALLOWED | EXTRA_ALLOWED["methodology.py"] | EXTRA_ALLOWED["calendar.py"]
    assert not (allowed & FORBIDDEN)
    assert {"os", "sys", "socket", "httpx", "sqlite3", "liqindex", "liqio", "plain_oracle", "scipy", "statsmodels"} <= FORBIDDEN
