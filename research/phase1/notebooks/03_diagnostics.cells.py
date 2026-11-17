# %% [markdown]
# # 03 Diagnostics (plan 02-12)
#
# The pre-registered diagnostics of gate G2 beyond band frequencies, correlations and the
# 2020 distortion (D-18, D-33), measured on the recorded inputs at **current vintage**
# (D-13). Definitions and thresholds are read from `[diagnostics.*]` in
# `research/phase1/preregistered.toml`, whose hash is printed in the first code cell.
# Every diagnostic is **reported, not applied**: no threshold below is a floor or an
# adjustment of the index (D-05), and the methodology file is read only. The dollar pillar
# is the "synthetic dollar index".

# %%
import nbrun

nbrun.print_hashes()

# %%
import tomllib

import numpy as np
import pandas as pd

import diagnostics
from liqindex import pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)
diag = prereg["diagnostics"]

params, methodology_sha = load_methodology()
obs = inputs.load_observations()
history_end = pipeline.last_complete_month(obs, params)
frame = pipeline.compute_monthly(obs, params, end=history_end)
x = frame[["x1", "x2", "x3"]]
prints = frame.index[frame["official"]]
results = nbrun.Results("03_diagnostics")
print("history end", history_end, "| print months", len(prints), prints[0], "to", prints[-1])

# %% [markdown]
# ## Effective weights
#
# For each print window, `EW_i = w_i cov(z_i, C) / var(C)` over the 120 in-window values
# (population moments), using the in-window clipped `z` and the composite `C` that the
# pipeline's own stage functions give on the same window. Nominal weights are 0.40, 0.35,
# 0.25.

# %%
ew = diagnostics.effective_weights(frame, x, params)
ew["note"] = (
    "population moments over the 120 in-window values of each print window; the shares of a window sum to 1; "
    "windows ending at official print months only"
)
results.record("effective_weights", ew, cell="c04")
print("nominal", ew["nominal"])
for label, key in (("mean", "mean"), ("min", "min"), ("max", "max")):
    print(label, [round(v, 4) for v in ew[key]])
print("windows", ew["n_windows"], "| undefined", ew["undefined"], "| max |sum-1|", ew["max_abs_sum_minus_one"])

# %% [markdown] sources

# %%
results.write("research/phase1/results/03_diagnostics.json")
print("wrote", len(results.values), "values")
