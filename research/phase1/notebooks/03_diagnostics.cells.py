# %% [markdown]
# # 03 Diagnostics for gate G2 (brief phase 1, plan 02-12)
#
# What this notebook is: the diagnostics that `research/phase1/preregistered.toml` lists under
# `[diagnostics.*]` (D-18, D-33), measured on the recorded inputs of `research/phase1/inputs/` by
# the frozen GLI v1.0 formula (`methodology/gli-v1.0.toml`). Everything is **current vintage**:
# the history as published on the pull date, not point-in-time vintages (D-13).
#
# What it is not: a change to the index. Every number below is **reported**; none is applied to
# the formula, no threshold acts as a floor or an adjustment, and nothing is recommended here
# (D-05). The owner judges at gate G2. The dollar pillar is the "synthetic dollar index".
#
# Where the other pre-registered diagnostics are reported: the 2020 distortion and the sanity
# episodes in `01_history` (results `01_history.json`), the flash and nowcast error distribution
# in `04_modes` (results `04_modes.json`). This notebook records pointers to them.
#
# Every number is written to `research/phase1/results/03_diagnostics.json` with the id of the
# cell that produced it; the lines printed below cite their cell as `[cell cNN]`.

# %% [markdown] sources

# %%
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

import nbrun

nbrun.print_hashes()
res = nbrun.Results("03_diagnostics")

# %%
import diagnostics as dg
from liqindex import pipeline, stages
from liqio.inputs import load_observations
from liqio.methodology_file import load_methodology

params, methodology_digest = load_methodology()
pre = tomllib.loads(Path("research/phase1/preregistered.toml").read_text(encoding="utf-8"))
dpre = pre["diagnostics"]
obs = load_observations()
history_end = pipeline.last_complete_month(obs, params)
frame = pipeline.compute_monthly(obs, params, end=history_end)
official = frame["official"].to_numpy(dtype=bool)
x_frame = frame[["x1", "x2", "x3"]]


def say(text, cell):
    print(f"{text} [cell {cell}]")


context = {
    "vintage": "current vintage",
    "history_end": history_end,
    "first_print": str(frame.index[official][0]),
    "last_print": str(frame.index[official][-1]),
    "n_official_prints": int(official.sum()),
    "window": params["normalisation"]["window"],
    "nominal_weights": params["weights"]["base"],
}
res.record("run_context", context, cell="c03")
say(
    f"frozen run on the recorded inputs: {context['n_official_prints']} official prints, "
    f"{context['first_print']} to {context['last_print']} (history_end {history_end})",
    "c03",
)

# %% [markdown]
# ## Effective weights (D-18)
#
# For the window ending at each print month, `EW_i = w_i cov(z_i, C) / var(C)` over the 120
# in-window values, population moments, with the in-window z and C that stage one and stage two
# produce on the same windows the pipeline uses. The three shares of a window sum to 1. They are
# reported against the nominal 0.40, 0.35, 0.25; nothing is rebalanced (D-05).

# %%
ew = dg.effective_weights(frame, x_frame, params)
assert ew["nominal"] == dpre["effective_weights"]["nominal"], "nominal weights differ from the pre-registered file"
res.record("effective_weights", ew, cell="c05")
for i, name in enumerate(("pillar 1", "pillar 2", "pillar 3")):
    say(
        f"effective weight {name}: mean {ew['mean'][i]:.4f}, min {ew['min'][i]:.4f}, max {ew['max'][i]:.4f}, "
        f"nominal {ew['nominal'][i]:.2f}",
        "c05",
    )
say(f"windows {ew['n_windows']}, degenerate {ew['n_degenerate']}, largest |sum - 1| {ew['max_abs_sum_error']:.2e}", "c05")

# %%
res.write("research/phase1/results/03_diagnostics.json")
print("wrote research/phase1/results/03_diagnostics.json")
