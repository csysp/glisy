# %% [markdown]
# # 01 The validation panel, protocol version 2: descriptive facts of the frozen inputs
#
# What is run. Protocol version 2 is version 1 with Bitcoin removed by the owner on 2026-11-23; its six targets
# are the Kenneth R. French Data Library market returns. The frozen history of GLI v1.0 (the official prints of
# `tests/golden/gli-v1.0/real/expected_monthly.csv`, whose SHA-256 the protocol pins) and the version 2 frozen
# monthly return series of `research/phase2/v2/inputs/` are loaded through `validate.panel`, which checks the
# version 2 protocol digest, the history digest, the freeze manifest's protocol digest and the digest of the return
# series before it reads a value. This notebook then records the descriptive facts of that panel: the number and
# the dates of the prints, the end month of the return data and the download date, the check that every print's
# Preliminary date lies before the first return month it may be paired with (D-08), the number of observations of
# every family cell by split, horizon and lag, the span of return months each split resamples, the autocorrelation
# of each predictor with the analytic effective sample sizes it implies, the descriptive summary of each return
# series and the facts of the freeze (the regional risk-free comparison).
#
# Reading rules. No number in this notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/v2/results/01_panel.json` with the cell that computed it. This notebook is descriptive only: it
# pairs no index value with any return, computes no correlation, slope or test of the index against a return, and
# makes no network call. French US is a stand-in for the S&P 500, not the S&P 500 (D-03). Every value is current
# vintage (D-15).

# %%
import nbrun2

nbrun2.print_hashes(version=2)

# %%
import alignment
from validate import panel as vp

results = nbrun2.Results("01_panel", version=2)

panel = vp.load_panel(protocol_file=vp.PROTOCOL_FILE_V2)
protocol = panel.protocol
freeze = panel.freeze
stand_in = next(t for t in protocol["targets"] if t["stand_in"])
assert protocol["meta"]["version"] == 2

print(f"official prints: {len(panel.print_months)}")
print(f"first print {panel.print_months[0]}, last print {panel.print_months[-1]}")
print(f"return months {panel.months[0]} to {panel.end_month}: {len(panel.months)} rows, {panel.monthly.shape[1]} targets")
print(f"download date {freeze['download_date']}")
print(stand_in["caption"])

results.record("protocol_version", int(protocol["meta"]["version"]), cell="c02")
results.record("target_ids", list(panel.target_ids), cell="c02")
results.record("n_prints", len(panel.print_months), cell="c02")
results.record("first_print", panel.print_months[0], cell="c02")
results.record("last_print", panel.print_months[-1], cell="c02")
results.record("end_month", panel.end_month, cell="c02")
results.record("return_first_month", panel.months[0], cell="c02")
results.record("n_return_months", len(panel.months), cell="c02")
results.record("download_date", freeze["download_date"], cell="c02")
results.record("stand_in_caption", stand_in["caption"], cell="c02")

# %%
# The information set (D-08): the Preliminary date of each print comes from the frozen publication rules.
preliminary = vp.preliminary_dates(panel)
all_27th = all(
    d.day == 27 and d.isoformat()[:7] == alignment.month_add(m, 1) for m, d in preliminary.items()
)
before_first_admissible = all(
    d.isoformat()[:7] < alignment.first_return_month(m) for m, d in preliminary.items()
)
vp.check_information_set(panel)  # raises if any print fails the check

print(f"every Preliminary date is the 27th of M+1: {all_27th}")
print(f"every Preliminary date falls before the first admissible return month M+2: {before_first_admissible}")
print(f"first Preliminary date {min(preliminary.values())}, last {max(preliminary.values())}")

results.record("preliminary_dates_all_27th", all_27th, cell="c03")
results.record("preliminary_before_first_admissible_month", before_first_admissible, cell="c03")
results.record("first_preliminary_date", min(preliminary.values()).isoformat(), cell="c03")
results.record("last_preliminary_date", max(preliminary.values()).isoformat(), cell="c03")
results.record("first_admissible_return_month_rule", protocol["alignment"]["first_admissible_return_month"], cell="c03")

# %%
# Observations per cell, by family, split, horizon, lag and predictor; the same for every target.
decision = vp.DECISION_SPLITS
counts = {}
totals = {}
for family in vp.families(panel):
    splits = decision + (vp.DESCRIPTIVE_SPLITS if family == "P" else ())
    counts[family] = {}
    totals[family] = {}
    for split in splits:
        specs = vp.cell_specs(panel, family, split)
        by_target = {}
        for spec in specs:
            key = (spec.cell.h, spec.cell.lag, spec.predictor)
            by_target.setdefault(spec.target_id, {})[key] = len(spec.prints)
        reference = next(iter(by_target.values()))
        assert all(v == reference for v in by_target.values()), f"{family} {split}: N differs between targets"
        table = {}
        for (h, lag, predictor), n in reference.items():
            table.setdefault(f"h{h}", {}).setdefault(f"l{lag}", {})[predictor] = n
        counts[family][split] = table
        totals[family][split] = len(specs)
    print(family, {split: totals[family][split] for split in totals[family]})

spans = {split: vp.split_span(panel, split).as_dict() for split in vp.SPLITS}
for split, span in spans.items():
    print(f"{split}: return months {span['first_month']} to {span['last_month']} ({span['n_months']} months)")

results.record("cell_counts", counts, cell="c04")
results.record("cell_totals", totals, cell="c04")
results.record("split_spans", spans, cell="c04")

# %%
# Predictor autocorrelations over the official prints and the analytic effective sample sizes they imply.
import power_rules

horizons = [int(h) for h in protocol["horizons"]["values"]]
max_lag = max(horizons)
acf = {}
n_eff = {}
for predictor in protocol["predictors"]["ids"]:
    values = [panel.predictors[predictor][m] for m in panel.print_months if m in panel.predictors[predictor]]
    acf[predictor] = vp.autocorrelations(values, max_lag)
    family = "P" if predictor == "level" else "S1"
    n_eff[predictor] = {}
    for h in horizons:
        ratio = power_rules.n_eff(acf[predictor], h)
        n = counts[family]["full"][f"h{h}"]["l0"][predictor]
        n_eff[predictor][f"h{h}"] = {"ratio": ratio, "n": n, "n_eff": n * ratio}
    print(predictor, "acf lag 1", round(acf[predictor][0], 3), {k: round(v["n_eff"], 1) for k, v in n_eff[predictor].items()})

results.record("predictor_acf", acf, cell="c05")
results.record("n_eff", n_eff, cell="c05")

# %%
# The return series of the freeze: descriptive summaries and the regional risk-free comparison.
import returns_loader

summary = {}
for column, target in enumerate(panel.target_ids):
    series = {m: float(v) for m, v in zip(panel.months, panel.monthly[:, column])}
    summary[target] = returns_loader.descriptive_summary(series)
    print(target, summary[target]["count"], summary[target]["first"], summary[target]["last"])

freeze_facts = {
    "months": freeze["months"],
    "first_month": freeze["first_month"],
    "end_month": freeze["end_month"],
    "end_month_rule": freeze["end_month_rule"],
    "downloaded_utc_first": freeze["downloaded_utc_first"],
    "downloaded_utc_last": freeze["downloaded_utc_last"],
    "monthly_csv_sha256": freeze["monthly_csv_sha256"],
    "n_series_files": len(freeze["files"]),
}

results.record("return_summary", summary, cell="c06")
results.record("rf_differences", freeze["rf_differences"], cell="c06")
results.record("freeze_facts", freeze_facts, cell="c06")

# %% [markdown]
# ## How to read this notebook
#
# The panel facts were produced by cells c02 to c06. The counts of cell c04 are the sample sizes every later
# table reports; they follow from the print months, the end month and the split rules of the protocol, and none
# is typed. The autocorrelations and effective sample sizes of cell c05 are descriptive and analytic: with a
# persistent index level and overlapping forward returns the number of effectively independent observations is
# well below the number of prints, which is why most cells are expected to be reported as not determined (D-09).
#
# The freeze facts of cell c06 are copied from the version 2 manifest. The stored history is current vintage: the
# value of month M used on its Preliminary date presumes it equalled the later, revised value, and the
# foreign-currency weights are constant 2025 means applied to all history (protocol, alignment). French US is a
# stand-in for the S&P 500, not the S&P 500. No relationship statistic of the index with a return is computed here;
# those are the later notebooks, under the same hashed protocol.

# %% [markdown] sources

# %%
results.write("research/phase2/v2/results/01_panel.json")
print("wrote research/phase2/v2/results/01_panel.json")
