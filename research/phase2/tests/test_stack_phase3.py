"""Phase 3 stack checks: scipy and statsmodels run from the research group (SC4, D-18).

Research tooling for brief phase 2, not the ``gli`` package (K36). The two packages are
research-group pins only; the runtime ``dependencies`` list stays empty.
"""

from __future__ import annotations

import random
import re
import tomllib

import numpy as np
import scipy
import statsmodels
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.sandwich_covariance import cov_hac


def test_pinned_versions_are_installed():
    assert scipy.__version__ == "1.18.1"
    assert statsmodels.__version__ == "0.15.0"


def _synthetic_regression():
    rng = random.Random(3)
    x = np.array([rng.gauss(0.0, 1.0) for _ in range(60)])
    noise = np.array([rng.gauss(0.0, 1.0) for _ in range(60)])
    y = 0.5 + 0.8 * x + noise
    return y, x


def test_hac_fit_runs_and_matches_cov_hac():
    y, x = _synthetic_regression()
    exog = sm.add_constant(x)
    fit = sm.OLS(y, exog).fit(
        cov_type="HAC",
        cov_kwds={"maxlags": 3, "kernel": "bartlett", "use_correction": True},
    )
    plain = sm.OLS(y, exog).fit()
    expected = cov_hac(plain, nlags=3, use_correction=True)
    assert fit.cov_params().shape == (2, 2)
    assert np.allclose(np.asarray(fit.cov_params()), expected, rtol=0.0, atol=1e-12)


def _holm(p):
    """Brute-force Holm step-down adjusted p-values."""
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def test_multipletests_holm_equals_brute_force():
    p = [0.04, 0.001, 0.30, 0.012, 0.012, 0.75]
    _, adjusted, _, _ = multipletests(p, method="holm")
    assert np.allclose(adjusted, _holm(p), rtol=0.0, atol=1e-12)
    # the planted vector exercises a tie and a clipped-to-one value
    assert max(_holm(p)) <= 1.0


def test_pyproject_runtime_dependencies_are_the_phase5_list(repo_root):
    text = (repo_root / "pyproject.toml").read_text(encoding="utf-8")
    data = tomllib.loads(text)
    assert data["project"]["dependencies"] == [
        "httpx2==2.16.2",
        "numpy==2.5.5",
        "pandas==3.1.1",
        "pydantic>=2.12,<3",
        "tzdata",
        "fastapi==0.163.1",
        "uvicorn==0.54.0",
        "mcp==2.3.0",
    ]
    # D-05: plain fastapi and uvicorn, no extras on any of the three new entries
    for entry in data["project"]["dependencies"]:
        if entry.startswith(("fastapi", "uvicorn", "mcp")):
            assert "[" not in entry, f"{entry} carries an extras bracket"
    research = data["dependency-groups"]["research"]
    assert "scipy==1.18.1" in research and "statsmodels==0.15.0" in research
    # outside the research group the names appear nowhere in the file
    group_block = re.search(r"^research = \[.*?^\]", text, flags=re.S | re.M)
    assert group_block is not None
    outside = text.replace(group_block.group(0), "")
    for name in ("scipy", "statsmodels"):
        assert name not in outside, f"{name} appears outside the research group"
    # the HTTP surface is runtime only (D-05): these never appear inside the research group
    group_text = group_block.group(0)
    for name in ("fastapi", "mcp", "uvicorn"):
        assert name not in group_text, f"{name} appears in the research group"
