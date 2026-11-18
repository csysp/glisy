# Phase 3: Validation (brief phase 2) - Pattern Map

**Mapped:** 2026-11-18
**Files analyzed:** 31 new or modified
**Analogs found:** 29 / 31 (two have only a partial analog; see "No Analog Found")

All analog paths below were checked as git-tracked (`git ls-files`). None is a gitignored mirror. Line numbers refer to the files as read on 2026-11-18.

Naming rules that bind every new file: no directory named `gli`, no `gli.py`, no `src/gli` (K36, enforced by `find_gli_package` in `research/phase1/tests/test_guards_phase1.py:114-122`); never write the two forbidden dollar-index names, build them from halves in tests (`"DX" + "Y"`, `"US" + "DX"`); returns ids such as `SP500` must not appear in the closed roots.

Pytest collection caveat (read before naming test files): `pyproject.toml` runs with no `__init__.py` in test dirs, so test **basenames must be unique across `research/phase0/tests`, `research/phase1/tests` and the new `research/phase2/tests`**. `test_prereg.py`, `test_prereg_order.py`, `test_prototype_doc.py`, `test_notebooks_reexecute.py`, `test_import_boundary.py`, `test_lock_diff.py`, `test_guards_phase1.py` already exist: Phase 3 copies need different names (suggested in the table).

Fixture caveat: `repo_root` is defined in `research/phase1/tests/conftest.py:52-54` and is invisible to tests under `research/phase2/tests`. The new `research/phase2/tests/conftest.py` must define its own `repo_root` (same one-liner `return pytestconfig.rootpath`). Do not register `--history-families` or `--families` again (a duplicate option breaks a whole-suite run, see the docstring at `research/phase1/tests/conftest.py:3-13`).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `research/phase2/protocol.toml` (+ `.sha256`) | config (hashed pre-registration) | batch (read-only constants) | `research/phase1/preregistered.toml` (+ `.sha256`) | exact |
| `research/phase2/disclaimer.toml` | config (one constant) | transform | `research/phase1/preregistered.toml` `[band_trigger]` `wording_*` keys | role-match |
| `research/phase2/protocol_sims/*.py` | utility (synthetic power/size sims) | batch | `research/phase1/g2stats.py` `calibrate` / `ar1_columns` | role-match |
| `research/phase2/pull_returns.py` | service (recorder driver) | request-response, file-I/O | `research/phase1/pull_history.py` | exact |
| `research/phase2/returns_loader.py` | utility (parse, construct, freeze manifest) | file-I/O, transform | `research/phase1/liqio/loaders.py`, `research/phase1/freeze.py` | role-match |
| `research/phase2/alignment.py` | utility (pure date logic) | transform | `research/phase1/liqindex/modes.py` `published_on` (lines 93-111) | role-match |
| `research/phase2/validate/*.py` (engine, hodrick, maxt, power) | utility (statistics) | transform | `research/phase1/g2stats.py` | exact |
| `research/phase2/nbrun2.py` (Phase 3 runner and `Results`) | utility | file-I/O | `research/phase1/nbrun.py` | exact (copy, repoint constants) |
| `research/phase2/notebooks/*.cells.py` + `.ipynb` | notebook | batch | `research/phase1/notebooks/01_history.cells.py` | exact |
| `research/phase2/results/*.json` | results data | file-I/O | `research/phase1/results/01_history.json` (written by `nbrun.Results.write`) | exact |
| `research/phase2/build_validation_doc.py` | service (doc builder) | transform | `research/phase1/build_prototype_doc.py` | exact |
| `research/phase2/validation_template.md` | template | transform | `research/phase1/prototype_template.md` | exact |
| `research/phase2/sources_and_modifications.md` | config (credit text, K29) | transform | `research/phase1/sources_and_modifications.md` | exact |
| `docs/VALIDATION.md` | generated doc | transform | `docs/PROTOTYPE.md` | exact |
| `tests/fixtures_returns/<family>/*` + `.meta.json` | fixtures | file-I/O | `tests/fixtures_history/ecb/*` + `.meta.json` | exact |
| `research/phase2/evidence/*.jsonl` | evidence log | file-I/O | `research/phase1/evidence/ecb.jsonl` | exact |
| `research/phase2/inputs/**` (monthly return CSVs, provenance, freeze manifest) | data | file-I/O | `research/phase1/inputs/us_m2.csv` + `.provenance.json` | exact |
| `research/phase2/tests/conftest.py` | test config | n/a | `research/phase1/tests/conftest.py` | role-match |
| `research/phase2/tests/test_protocol_order.py` | test | git-ancestry | `research/phase1/tests/test_prereg_order.py` | exact |
| `research/phase2/tests/test_protocol.py` | test | batch | `research/phase1/tests/test_prereg.py` | exact |
| `research/phase2/tests/test_validation_doc.py` | test | transform | `research/phase1/tests/test_prototype_doc.py` | exact |
| `research/phase2/tests/test_notebooks_p3_reexecute.py` | test (fast static + slow) | batch | `research/phase1/tests/test_notebooks_reexecute.py` | exact |
| `research/phase2/tests/test_returns_loader.py`, `test_alignment.py`, `test_validate_*.py` | test | transform | `research/phase1/tests/test_g2stats.py`, `test_history_fixtures.py` | role-match |
| `research/phase2/tests/test_import_boundary_p3.py` (AST boundary for `alignment`/`returns_loader`) | test | static analysis | `research/phase1/tests/test_import_boundary.py` | exact |
| `research/phase2/tests/test_guards_phase3.py` (new returns-id, D8, K36 over new roots) | test | static analysis | `research/phase1/tests/test_guards_phase1.py` | exact |
| `research/phase1/tests/test_lock_diff.py` (MODIFY) | test | static analysis | itself | n/a |
| `research/phase0/scrub_check.py` `DEFAULT_PATHS` (MODIFY) | utility | file-I/O | itself (lines 70-80) | n/a |
| `pyproject.toml` (MODIFY) | config | n/a | itself | n/a |
| `.gitattributes` (MODIFY) | config | n/a | itself | n/a |
| `docs/DECISIONS.md` (APPEND) + the two lints (MODIFY) | doc + tests | n/a | `research/phase0/tests/test_decisions_md.py`, `research/phase1/tests/test_decisions_phase2.py` | exact |
| `.planning/config.json` `build_command` (MODIFY) | config | n/a | itself (line 53) | n/a |

## Pattern Assignments

### `research/phase2/protocol.toml` and `protocol.toml.sha256` (config, hashed pre-registration)

**Analog:** `research/phase1/preregistered.toml` and its `.sha256`; pins verified by `research/phase1/tests/test_prereg.py`.

**Hash file format** (`research/phase1/tests/test_prereg.py:133-139`): exactly one line, `<64 lowercase hex>  <basename>\n`, two spaces, one newline, name equals the file basename.
```python
line = (repo_root / PREREG_HASH).read_text(encoding="ascii")
assert line.endswith("\n") and line.count("\n") == 1
digest, name = line.rstrip("\n").split("  ")
assert name == "preregistered.toml"
assert len(digest) == 64 and digest == digest.lower()
assert digest == hashlib.sha256(prereg_bytes).hexdigest()
```
**Byte rules** (`test_prereg.py:142-146`): no `\r`; no forbidden names. Add `protocol.toml`, its `.sha256`, `inputs/**`, `tests/fixtures_returns/**` to `.gitattributes` as `-text` (see that entry below).
**Content pattern** (`test_prereg.py:55-107`): top-level tables, each pinned by value in a test (statistic name, seed, resamples, max counts, `wording_*` strings, and an internal-consistency assertion such as `(1 + max_count) / (1 + surrogates) <= 0.05`). Mirror this: pin block 6, B = 20,000, seed, horizons {1,3,6,12}, lags 0..6, family cells, alpha split, and assert each derived rule agrees with its own numbers.
**Rule from RESEARCH Pattern 1:** no numeric N or end month inside the file; fix the rule "E = last month present in all seven target files".
**Frozen-artefact pins to carry** (from RESEARCH): methodology SHA-256 `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c`, `expected_monthly.csv` SHA-256 `b4d611b952681f9b493d3eade26dd422a44ff363212ebc89d5fd78570c11eeb3` (`tests/golden/gli-v1.0/manifest.json`).

### `research/phase2/disclaimer.toml` (config, single constant)

**Analog:** `research/phase1/preregistered.toml` `[band_trigger]` keys `wording_not_met` / `wording_never`, consumed in `build_prototype_doc.py:896` and `test_prototype_doc.py:334-340`.
**Pattern:** the document builder reads wording from the TOML via a `prereg:`-style field and records a `<!-- file:... -->` marker; the doc test loads the same TOML and asserts the string equals what the document shows, and asserts a "never" phrase is absent. Planned tables `[disclaimer]` `standing` / `proposed` / `in_force`. Test: the document contains `in_force` text exactly once-per-use via the builder field, and the string literal appears nowhere else under `research/phase2/` except the TOML (changing it must be one edit).

### `research/phase2/pull_returns.py` (service, recorder driver)

**Analog:** `research/phase1/pull_history.py`, which wraps `research/phase0/recorder.py`.

**Path bootstrap and imports** (`pull_history.py:34-41`; scripts run under `python -I`, which drops the script directory from `sys.path`):
```python
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "phase0"))
sys.path.insert(0, str(_HERE))

import recorder  # noqa: E402
```
**Recorder construction** (`pull_history.py:55-63`):
```python
def make_recorder(family: str, *, max_bytes: int = 5_000_000) -> recorder.Recorder:
    return recorder.Recorder(
        family,
        client_name="httpx",
        fixtures_root=FIXTURES_ROOT,      # new: "tests/fixtures_returns"
        evidence_root=EVIDENCE_ROOT,      # new: "research/phase2/evidence"
        max_bytes=max_bytes,
    )
```
**Request budget** (`pull_history.py:66-89`): `count_calls()` counts `kind == "call"` records in the evidence JSONL; `share_ok(planned)` prints `STOP:` and returns False when `used + planned > LIMIT`. Copy with a Phase 3 limit.
**Host denial** (`pull_history.py:97-99`): `except recorder.HostDenied as exc: return _denied(exc)`, recorded and never worked around.
**Fetch and fact recording** (`pull_history.py:110-137`): `fetched = rec.fetch(name, url, ext, parity=False)`; check `fetched.status == 200`; then `rec.fact(name, statement=..., fixture=fetched.fixture, value_as_published=..., first_date=..., last_date=..., rows=...)`. Wrap network failures: `recorder.FetchError`, `recorder.ResponseTooLarge`.
**Recorder facts to rely on** (`recorder.py`): body stored decoded; sidecar `<name>.meta.json` holds `sha256`, `bytes`, `url` (secrets stripped), `fetched_utc`, `status`, `headers`, `body_withheld`; `safe_name` accepts only `^[a-z0-9][a-z0-9_.-]{0,80}$` so French zip names must be lower-cased fixture names (the URL keeps the original case); politeness `pause_s` 2.0 per host default; `max_bytes` default 5,000,000 (French zips are small; Coin Metrics one request); retries only 429/5xx/timeouts (`recorder.py:56-58`).
**Zip handling:** the recorder stores whatever bytes the host sends. RESEARCH ASVS V12 requires `zipfile` member read with name and size checks, no `extractall`, no path joins from archive names; that lives in `returns_loader.py`, not here.
**Note on terms pages and no-licence:** record the French footer wording and the Coin Metrics CC BY-NC credit text as `rec.fact(...)` records so the evidence JSONL carries the exact wording seen (D-11).
**Scope:** the recorder module itself must not be edited (frozen Phase 0 tool); only construct it with the new roots.

### `research/phase2/returns_loader.py` and `alignment.py` (utility, pure)

**Analogs:** `research/phase1/liqio/loaders.py` (decoding publisher files, sentinel handling) and `research/phase1/liqindex/modes.py:93-111` (`published_on`), plus the AST boundary test below.
**Preliminary-date source (to reuse, not reimplement):**
```python
def published_on(series_id, obs_date, params) -> date:
    pub = _publication(series_id, params)
    if "rule" in pub:
        if pub["rule"] != "following_monday":
            raise ValueError(...)
        d = _as_date(obs_date)
        return d + timedelta(days=7 - d.weekday())
    lag = timedelta(days=pub["lag_days"])
    if pub["from"] == "observation_date":
        return _as_date(obs_date) + lag
    if pub["from"] == "period_end":
        return _last_day(str(obs_date)[:7]) + lag
```
`research/phase2/alignment.py` should call `liqindex.modes` through `liqio.methodology_file.load_methodology()` (verified hash then parse) and stay pure (no file, no network): the AST boundary test (`test_import_boundary_p3.py`) forbids `os`, `sys`, `pathlib`, `io`, `socket`, `httpx`, `recorder`, `clients`. `returns_loader.py` is where file I/O lives; it must not import any `liqindex` formula module (RESEARCH: "AST boundary: no index import").
**Methodology load** (`research/phase1/liqio/methodology_file.py` docstring lines 1-16): reads bytes once, compares digest to `<path>.sha256`, raises `ValueError: methodology hash mismatch`. Use `params, methodology_sha = load_methodology()` exactly as `01_history.cells.py` does.
**Loader error discipline:** missing-value codes (assumed -99.99 or -999) must raise, never become zeros; RF column equality across US and developed files must be a test.

### `research/phase2/validate/` (utility, statistics; NOT named `gli`)

**Analog:** `research/phase1/g2stats.py`.
**Module contract** (`g2stats.py:1-26`): research tooling docstring; no rule constants inside the module (every rule number reaches it through arguments from the hashed TOML); randomness only from stdlib `random.Random(seed)` (`.random()`, `.gauss()`), never numpy generators; numpy and stdlib only (scipy/statsmodels only allowed in the Newey-West comparison column, per RESEARCH).
**Block resampling pattern** (`g2stats.py:156-170`): draw block starts one stdlib draw per block, deterministic order, then vectorise the statistic over `idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n_resamples, -1)` (`g2stats.py:231-232`):
```python
def _block_starts(n, block, resamples, rng):
    starts = n - block + 1
    n_blocks = -(-n // block)
    return np.array(
        [[int(rng.random() * starts) for _ in range(n_blocks)] for _ in range(int(resamples))],
        dtype=np.int64,
    )
```
**Result-dict shape** (`mbb_corr_ci`, `g2stats.py:216-253`): return a plain dict with the observed statistic, interval, `n`, `block`, `resamples`, `seed`, `undefined` count, floats via `float(...)` so `nbrun.Results` can serialise it (`_clean` rejects non-str keys and infinities).
**Pearson helper** (`g2stats.py:200-213`): raises `ValueError` on constant input and fewer than two observations; copy the error discipline.
**Per-resample undefined handling:** `ok = den > 0.0`, report `(~ok).sum()` as `undefined`, never silently drop (`g2stats.py:236-246`).
**Test analog:** `research/phase1/tests/test_g2stats.py` (synthetic data, fixed seed, stdlib stream: `again == verdict`; see the tracer at `test_prereg.py:177-201`).

### `research/phase2/nbrun2.py` (utility, runner and `Results`)

**Analog:** `research/phase1/nbrun.py`. Its constants are hard-wired to Phase 2 (`PREREGISTERED = "research/phase1/preregistered.toml"`, `SOURCES_FILE`, `PYTHONPATH_DIRS = ("research/phase1", "research/phase0", "tests/oracle")`, lines 37-42) and `print_hashes()` / `Results.write()` read them from module scope, so **importing and reusing `nbrun` unchanged would hash the wrong file**. Make a Phase 3 copy that points them at `research/phase2/protocol.toml`, `research/phase2/sources_and_modifications.md`, and `PYTHONPATH_DIRS = ("research/phase2", "research/phase1", "research/phase0", "tests/oracle")`.
**Keep byte-for-byte:** `cells_from_percent` (lines 60-102), `build`, `_offline_environment` (dead proxy `http://127.0.0.1:9`, `NO_PROXY` removed, lines 124-151), `execute`, `write` (drops kernel version, deterministic ids `c00`, `c01`), `_clean`, `Results.record` (key regex `[a-z][a-z0-9_]*`, cell regex `c\d{2,}`, duplicate key raises), `NBRUN_RESULTS_DIR` redirect in `Results.write` (line 278-280, used by the re-execution test).
**Results JSON keys** (`nbrun.py:282-288`, asserted at `test_notebooks_reexecute.py:194`): `{"notebook", "vintage", "preregistered_sha256", "methodology_sha256", "values"}` with `vintage == "current vintage"`. If Phase 3 renames `preregistered_sha256` to `protocol_sha256`, the copied re-execution test and doc builder must use the same name; the simplest low-risk choice is to keep `preregistered_sha256` key but hold the protocol's hash, and say so in the copy's docstring.
**Print hashes** (`nbrun.py:228-236`): first code cell of every notebook calls it; the order test requires the first code cell's output to contain the protocol digest.
**Run command:** `uv run --group research python -I research/phase2/nbrun2.py <cells.py> <out.ipynb>`.

### `research/phase2/notebooks/*.cells.py` (notebook, percent format)

**Analog:** `research/phase1/notebooks/01_history.cells.py`.
**Structure to copy** (lines 1-60 and tail):
```python
# %% [markdown]
# # NN Title ... what was run, reading rules, "No number in this notebook is typed" ...

# %%
import nbrun2   # Phase 3 runner

nbrun2.print_hashes()

# %%
import json, tomllib
import numpy as np, pandas as pd
from liqio.methodology_file import load_methodology
results = nbrun2.Results("NN_name")
params, methodology_sha = load_methodology()
...
results.record("n_prints", n_prints, cell="c02")   # cell id is the 0-based index of the cell, zero-padded

# %% [markdown] sources

# %%
results.write("research/phase2/results/NN_name.json")
print("wrote research/phase2/results/NN_name.json")
```
**Rules enforced by tests you must satisfy** (`test_notebooks_reexecute.py`): no import or name of `httpx`, `httpx2`, `requests`, `urllib`, `socket`, `recorder`, `clients`, `pull_*`; no call named `fetch*`, `pull_*`, `download*`, `urlopen`, `urlretrieve` in any code cell; each `.ipynb` equals `nbrun.build(cells.py)` (same cell source and ids); a `# %% [markdown] sources` cell holds the canonical sources text; the `.record(key, ...)` first argument must be a string literal or an f-string/`%` with a literal prefix so the doc test can find it (`_recorded_keys`, `test_prototype_doc.py:216-242`).
**Statistic-order rule (D-10):** no notebook that computes a relationship statistic may be committed before `protocol.toml` and its hash. Descriptive-only notebook (returns files load and checks) may precede; keep it in a different directory or name it so the guarded root list in the order test can exclude it (see order-test section).

### `research/phase2/tests/test_protocol_order.py` (test, git ancestry)

**Analog:** `research/phase1/tests/test_prereg_order.py` (full file read). Copy `_git`, `prereg_precedes`, `first_code_cell_text`, the `real_repo` fixture (skips on shallow clone) and the throwaway-repo tests, changing the constants:
```python
PREREG = "research/phase2/protocol.toml"
PREREG_HASH = "research/phase2/protocol.toml.sha256"
GUARDED_ROOTS = (
    "research/phase2/validate",
    "research/phase2/notebooks",
    "research/phase2/results",
    "docs/VALIDATION.md",          # a file path works with git ls-tree -r
)
```
**Core helper to copy** (`test_prereg_order.py:42-84`): lists tracked files per root with `git ls-tree -r --name-only HEAD -- <root>`; takes `git log --format=%H -- <PREREG>` commits; for each guarded path takes its first add (`git log --diff-filter=A --format=%H -- path`, last line) and requires `git merge-base --is-ancestor <prereg_commit> <first_add>` to return 0, a strict ancestor (same commit counts as a violation); returns `[]` when nothing is committed (vacuous). One git command per `subprocess.run`, env stripped of `GIT_*`.
**Phase 3 extensions required by RESEARCH Q7:** (a) hash-file/content test as `test_the_registered_file_has_a_commit_and_its_hash_matches` (lines 117-122); (b) every notebook's first code cell prints the digest (lines 129-134), pointing at `research/phase2/notebooks`; (c) new: the freeze manifest (`research/phase2/inputs/freeze_manifest.json` or similar) commit and the results commits are descendants of the protocol commit; the loader and fixtures live in separate roots so they are allowed to predate the hash (D-10 allows loading and descriptive checks first), so keep `returns_loader.py`, `alignment.py`, `tests/fixtures_returns` and `evidence` **out** of `GUARDED_ROOTS`.
**Throwaway-repo tests to copy as they are** (lines 140-207): violation when guarded added first; pass when after; same commit is a violation; editing the registered file after a guarded file exists is a violation; no registered file with guarded files is a violation; untracked files ignored; empty repo passes.
**Name collision:** call the file `test_protocol_order.py`, not `test_prereg_order.py`.

### `research/phase2/tests/test_protocol.py` (test, content pins)

**Analog:** `research/phase1/tests/test_prereg.py:21-146`: `prereg_bytes` and `prereg` module fixtures reading from `repo_root`; `test_the_file_parses_and_has_every_table`; numbers pinned; internal-consistency asserts; hash file matches bytes; no `\r`; forbidden names built from halves.
**Tracer test pattern** (`test_prereg.py:152-201`): a synthetic-data verdict from the registered rule, proving the engine runs and is deterministic with the fixed seed (`assert again == verdict`). Do the same for one `validate` cell on synthetic data only.

### `research/phase2/build_validation_doc.py` and `validation_template.md` (service, doc builder)

**Analog:** `research/phase1/build_prototype_doc.py` (generic helpers), `research/phase1/prototype_template.md`.
**Reuse by import** (RESEARCH Pattern 10): `from build_prototype_doc import fmt, _md_table, _dig, _FIELD, _split_path, _cell_marker, _marker_for` (importable because `research/phase1` is on `pythonpath` and, for the script, add the same `sys.path.insert` bootstrap as `pull_history.py:34-38`).
**Own `_Doc`** (`build_prototype_doc.py:83-139`): over a new `RESULTS_DIR = "research/phase2/results"` and `NOTEBOOKS` tuple. Keep `read_json`, `results(nb)` (rejects unknown notebook), `get(nb, key)` which appends `("cell", nb, key, cell_id)` to `trace`, and `stored_hash(rel)` which checks the `.sha256` beside a file against its bytes.
**Field grammar to keep** (docstring lines 12-38): `{{<notebook>:<key>.<path>|<format>}}`, `{{table:<nb>:<key or view>}}` alone on its line, `{{hash:protocol}}`, `{{prereg:...}}` renamed to protocol, `{{sources}}`. Each value is followed by `<!-- cell:<nb>/<cell> -->`; table rows collect markers at the row end (`_render_line`, lines 921-967).
**Formats** (`fmt`, lines 182-223): floats need an explicit format (`.3f`, `signed2`, `pct1`, `sci2`...). Reuse and add none unless needed (`p4`, for p-values, may be a one-line addition in the new module only; do not edit the Phase 2 builder).
**Table views** (`VIEWS` dict, lines 713-729, each view returns `(headers, rows)` built only from `doc.get(...)`): add one view per result table. Required columns from RESEARCH Pattern 10: target, horizon, lag, predictor, N, r, slope, Hodrick interval, Newey-West interval, raw p, family-adjusted p, label, minimum detectable correlation. Every table caption must say "French US is a stand-in for the S&P 500, not the S&P 500" (D-03).
**Errors:** every template error is `ValueError` naming the field (`_named`, lines 915-918); `render()` raises if `{{` remains (line 986).
**Output:** `render(template_path, *, root=None, trace=None)` then `main()` writes `docs/VALIDATION.md` and prints `wrote ... (N lines)` (lines 970-1004); no CLI arguments.
**Legacy-level trap** (RESEARCH Pattern 10, `research/phase1/diagnostics.py:637`): `docs/VALIDATION.md` must not quote either legacy dollar-index level; the Phase 2 diagnostics notebook scans every text file under `docs`. Assert this with a test that greps the generated doc for the two level strings stored in `research/phase1/results/03_diagnostics.json` `legacy_level_check`, rather than typing them.

### `research/phase2/tests/test_validation_doc.py` (test, no-typed-numbers guard)

**Analog:** `research/phase1/tests/test_prototype_doc.py`. Copy these test shapes:
- `test_render_leaves_no_template_field_and_is_the_committed_document` (lines 50-55): `bpd.render() == DOC.read_text()`.
- `test_a_bad_field_raises_value_error_naming_it` parametrised (lines 58-74).
- marker test (lines 77-93) and `_planted_root` plant-and-flip test (lines 36-47, 119-149) to prove both branches of the evidence-bar wording (survivor and non-survivor).
- `_recorded_keys(cell_source)` AST helper and `_cells(nb)` (lines 216-250), and `test_every_marker_names_a_cell_whose_source_records_that_key` (lines 268-284), pointing `_cells` at `research/phase2/notebooks/<name>.cells.py` and calling `nbrun2.cells_from_percent(..., sources_text="sources")`.
- **The no-typed-numbers guard** (lines 295-331), copy verbatim:
```python
def _typed_numbers(text: str) -> list[str]:
    text = re.sub(r"\{\{.+?\}\}", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = text.replace("SHA-256", " ")
    text = re.sub(r"\b(?:K|D|G|SC|V|RD|RI|R|T)-?\d+(?:-\d+)?[a-z]?\b", " ", text)
    text = re.sub(r"\b[a-z]+\d+(?:\(|\b)", " ", text)
    text = re.sub(r"(?<![\d.])\d{4}(?:-\d{2})?(?![\d]|\.\d)", " ", text)
    return [n for n in re.findall(r"\d+(?:\.\d+)?", text) if len(n) > 1 and n not in ALLOWED_NUMBERS]
```
  with `ALLOWED_NUMBERS` rebuilt for Phase 3 (it will not include the Phase 2 band constants; allow the horizon and lag values only if the template really spells them as text, e.g. `0`, `6` are single digits and already pass the `len(n) > 1` rule; `12`, `20` and `95` are already in the Phase 2 set). Also copy `test_the_typed_number_scan_has_teeth` (lines 321-331).
- Forbidden names built from halves and `"synthetic dollar index" in text` (lines 184-187, 334-343); require `"current vintage"`, the "stand-in" caption, and the disclaimer constant from `disclaimer.toml`.
- Frozen hash test (lines 379-397): results files carry the methodology digest and the protocol digest, `vintage == "current vintage"`.
- Headings-in-order test (lines 258-265) with a Phase 3 `HEADINGS` list; sources section equals the canonical text (lines 346-355).
- Disclosure phrases test (lines 416-462): required phrases such as `not determined`, `stand-in`, `power`, `out of sample`.
- `test_the_document_proposes_nothing_as_adopted` (lines 465-476): the doc may only *propose* wording (D-05).

### `research/phase2/tests/test_notebooks_p3_reexecute.py` (test)

**Analog:** `research/phase1/tests/test_notebooks_reexecute.py`. Copy: `network_names` AST scanner (lines 44-60) with `FORBIDDEN_MODULES` and `FETCH_CALL_PREFIXES` (lines 32-33), `read_notebook`, `cell_triples`, `test_each_committed_notebook_is_what_nbrun_builds_from_its_cells_file` (123-128), `result_differences` (144-167) and its planted tests (170-188), `test_every_committed_results_file_parses_as_plain_json_with_values` (191-195), and the slow `@pytest.mark.slow` re-execution (206-228) which sets `NBRUN_RESULTS_DIR` to `tmp_path` and compares value by value via `liqindex.compare.close` (relative 1e-9). Replace `NOTEBOOKS`, `NOTEBOOK_DIR`, `RESULTS_DIR`; drop the `CHART_DIR` snapshot if the new notebooks write no charts. Add `"pull_returns"` to `FORBIDDEN_MODULES`.
**Slow-suite budget:** Phase 2's slow suite is about 11 minutes. Resampling with B = 20,000 must be vectorised (RESEARCH reference sketch) so re-execution stays within budget.

### `research/phase2/tests/test_import_boundary_p3.py` (test, AST)

**Analog:** `research/phase1/tests/test_import_boundary.py` (read lines 1-80; remaining tests plant temporary modules). Copy `forbidden_imports(paths)` with `ALLOWED` / `FORBIDDEN` / `FORBIDDEN_CALLS = {"open", "__import__"}`. For `alignment.py`: allowed `{"__future__","datetime","dataclasses","typing","math"}` plus `liqindex` only if it needs `published_on`. Note `FORBIDDEN` already lists `scipy` and `statsmodels` for `liqindex`; `validate/` is the only place those two may be imported.

### `research/phase2/tests/test_guards_phase3.py` (test, guards over the new roots)

**Analog:** `research/phase1/tests/test_guards_phase1.py`. Pattern: each guard is a function of a base `Path` plus module constants, run on `repo_root` and again on `tmp_path` with planted files to prove teeth (lines 1-13, 247 onward).
**Reusable helpers to copy** (lines 91-122): `_files`, `_names`, `_rel`, `find_gli_package`.
**Existing guard facts that stay closed** (all read this session; do not loosen):
- `EQUITY_IDS = ("SP500","NASDAQCOM","DJIA","^GSPC","WILL5000","NIKKEI225")` (line 28), `ALLOWED_SERIES` (32-61), `find_returns_data` scans `tests/fixtures_history/*/*.meta.json`, `research/phase1/inputs/*.csv`, `tests/golden/**/inputs.csv`, `.py`/`.toml`/`.ipynb` under `CODE_SCAN_ROOTS = ("research/phase1","methodology")` (lines 132-166). None of these roots includes the new ones, so loading returns into `tests/fixtures_returns` does not break them.
- D8 scan: `TEXT_SCAN_ROOTS = ("research/phase1","methodology","tests/golden","tests/oracle")`, `TEXT_SCAN_FILES = ("docs/PROTOTYPE.md", "tests/fixtures_history/README.md")` (66-69).
**New test file contents:** (1) a Phase 3 id list `EQUITY_IDS3 = EQUITY_IDS + ("CBBTCUSD",)` applied to the **closed** roots (`research/phase1`, `methodology`, `tests/golden`, `tests/fixtures_history`, `tests/fixtures`) to prove `CBBTCUSD` never leaks into them; (2) a D8 text scan over `research/phase2`, `tests/fixtures_returns` **file and directory names only** (fixture bodies are publisher data, same carve-out as line 229), and `docs/VALIDATION.md`; (3) K36 over `research/phase2` (already covered by `find_gli_package` for `research`, `tests`, `methodology`); (4) every `research/phase2/notebooks/*.ipynb` carries the canonical Phase 3 sources text (copy `find_notebooks_without_sources`, lines 195-212, repoint `SOURCES_FILE` and `NOTEBOOKS_DIR`); (5) sources file names every new publisher and the required phrases (copy lines 238-244 shape; publishers: Kenneth R. French (Dartmouth), Coin Metrics, Federal Reserve Bank of St. Louis if `CBBTCUSD` cross-check is used).
**Phase 0 guard** `research/phase0/tests/test_no_returns_data.py` (lines 1-70): looks only at `tests/fixtures/validation` and `tests/fixtures/*/*.meta.json` URLs naming `SP500`, `NASDAQCOM`, `DJIA`. Not triggered by the new root. Do not record any returns file under `tests/fixtures/`.

### `tests/fixtures_returns/<family>/` and `research/phase2/evidence/*.jsonl` (fixtures and evidence)

**Analog:** `tests/fixtures_history/ecb/bsi_m2_full.csv` + `bsi_m2_full.meta.json`, produced by `Recorder.fetch`. Sidecar keys, verbatim from `bsi_m2_full.meta.json`: `body_encoding`, `body_withheld`, `bytes`, `client`, `ext`, `family`, `fetched_utc`, `headers`, `http_version`, `method`, `name`, `request_form_keys`, `sha256`, `status`, `url`, `wire_content_encoding`, `withheld_reason`.
**Integrity test analog:** `research/phase1/tests/test_history_fixtures.py` (sidecar sha256 equals body bytes; honours `--history-families`). Write a new `test_returns_fixtures.py` that, for every `tests/fixtures_returns/*/*.meta.json`, asserts `sha256(body) == meta["sha256"]`, `len == meta["bytes"]`, `status == 200`, and the URL host is in the approved set (`mba.tuck.dartmouth.edu`, `community-api.coinmetrics.io`, `fred.stlouisfed.org`). Zips are binary: `.gitattributes` must mark them binary/`-text` (see below).
**Scrub:** add the new roots to `DEFAULT_PATHS` (see modification below); the scrub test analog is `research/phase1/tests/test_scrub_history.py`.

### `research/phase2/inputs/**` (monthly return CSVs, provenance, freeze manifest)

**Analog:** `research/phase1/inputs/us_m2.csv` + `us_m2.provenance.json`. Provenance keys to copy: `construction`, `copyright_tag`, `count`, `first`, `last`, `fixtures` (list of fixture paths), `flags`, `frequency`, `role`, `route_url`, `series_id`, `source`, `unit`, `vintage` (`"current vintage"`), `missing_values_skipped`. Add `download_utc` and the file SHA-256s (D-15). The Phase 2 freeze script `research/phase1/freeze.py` and `research/phase1/tests/test_manifest.py` show the manifest-plus-test pattern.

## Modifications to Existing Files (each with the exact change)

### `research/phase1/tests/test_lock_diff.py` (the one test that fails when scipy/statsmodels enter the lock)
Three tests fail unless edited once, in the scaffold plan, and recorded in DECISIONS:
- `EXPECTED_GROUP` (lines 17-27) is exactly nine pins: add `"scipy==1.18.1"` and `"statsmodels==0.15.0"` (RESEARCH; pyproject must list them identically, with `constraint-dependencies = ["narwhals<2.29"]` under `[tool.uv]`).
- `test_every_new_lock_package_is_reachable_from_the_six` (lines 119-125) uses `SIX` (29-36) as roots: add `"scipy": "1.18.1"` and `"statsmodels": "0.15.0"` to the roots dict (rename mentally "the six" to "the eight"; the seven new transitive packages are reachable from them). Keep `BASELINE` unchanged (18 packages) so any stray package is still caught; `test_lock_holds_each_of_the_six_at_its_exact_version` (85-91) then also covers the two.
- `test_scipy_and_statsmodels_are_absent` (128-131) and `FORBIDDEN_PACKAGES` (65): drop both names (replace with the inverse assertion or delete the test).
- `ALLOWED_VERSION_CHANGES` (63) is empty; if the lock moves a baseline package, add an entry with the specifier reason.

### `research/phase0/scrub_check.py` `DEFAULT_PATHS` (lines 70-80)
Current tuple: `tests/fixtures`, `research/phase0/evidence`, `tests/fixtures_history`, `research/phase1/evidence`, `research/phase1/inputs`, `research/phase1/results`, `research/phase1/notebooks`, `tests/golden`, `methodology`. Append `"tests/fixtures_returns"`, `"research/phase2/evidence"`, `"research/phase2/inputs"`, `"research/phase2/results"`, `"research/phase2/notebooks"`. Targets are filtered by `Path(p).exists()` (line 206) so adding them before they exist is safe. Allowlist handling (`ALLOWLIST_DIR`, `HISTORY_ALLOWLIST_DIR`, lines 81-87, 216-226) is root-scoped; only add a new allowlist directory if a publisher body trips a pattern. The test command in `.planning/config.json` runs it with no arguments, so this is the line that makes the new roots scanned. Test analog: `research/phase0/tests/test_scrub_check.py`, `research/phase1/tests/test_scrub_history.py`.

### `pyproject.toml`
Current: `testpaths = ["research/phase0/tests", "research/phase1/tests"]`, `pythonpath = ["research/phase0", "research/phase1", "tests/oracle"]`, `[dependency-groups] research = [...]` alphabetical, `[tool.uv] package = false`. Change: add `"research/phase2/tests"` to `testpaths`; add `"research/phase2"` to `pythonpath` (keep Phase 1 and Phase 0 entries so `import nbrun`, `build_prototype_doc`, `recorder`, `liqio`, `liqindex` still resolve); add `"scipy==1.18.1"`, `"statsmodels==0.15.0"` to the research group (alphabetical placement keeps the file tidy; the lock test compares as a set); add `constraint-dependencies = ["narwhals<2.29"]` under `[tool.uv]`. The `slow` marker already exists.

### `.gitattributes`
Current six entries all use `-text` (`methodology/*.toml`, `methodology/*.sha256`, `research/phase1/preregistered.toml`, `research/phase1/preregistered.toml.sha256`, `research/phase1/inputs/**`, `tests/golden/**`, `tests/fixtures_history/**`). Add the same form: `research/phase2/protocol.toml -text`, `research/phase2/protocol.toml.sha256 -text`, `research/phase2/inputs/** -text`, `tests/fixtures_returns/** -text` (zip bodies as well; `-text` prevents CRLF conversion that would break sidecar hashes). Also add `research/phase2/disclaimer.toml -text` only if a test hashes it.

### `docs/DECISIONS.md` and the two lints
Last heading today: `## 2026-11-18 — GSD Phase 2 (brief phase 1) results` (file line 67), last row K69 (`Open (owner, later gates)`). New Phase 3 rows start at K70 with a new `## <date> — GSD Phase 3 (brief phase 2) ...` heading.
**What the lints do (read in full this session):**
- `research/phase0/tests/test_decisions_md.py`: `HEADING` = Phase 1 heading; `_split` returns everything below it **to end of file**; ids continue from K15 consecutively; three cells per row; each Reason cites `SOURCES.md` **or** an existing `tests/fixtures/` path.
- `research/phase1/tests/test_decisions_phase2.py`: `HEADING` = Phase 2 results heading (lines 24-26); `_new_rows` is everything below it **to end of file** (line 67 of DECISIONS to EOF, so Phase 3 rows are inside its scope); ids from K41 consecutive (115); three cells; each Reason cites `docs/PROTOTYPE.md § <existing heading>` **or** an existing path under `research/phase1/`, `tests/fixtures_history/`, `tests/golden/`, `methodology/` (lines 126-153) **and** `SOURCES.md` or a `tests/fixtures/` path; `ABOVE_HEADING_SHA256` pins the text above the Phase 2 heading (104-109), so only append.
**Traps that would fail on a K70+ row (found by reading, not by running):**
1. `test_remaining_rows_exist_and_open_items_are_listed` (lines 248-251) requires `rows[-1]` (the LAST row in the file) to start with `Open (owner,` and to mention K24, K27, K30 and K33. A new last row that is not an open row naming those four will fail it.
2. `test_nothing_is_decided_for_the_owner` skips ids above 66 (OK); `test_the_g2_outcome_rows...` pins K67-K69 text.
3. Reasons that cite only `research/phase2/...` or `docs/VALIDATION.md` fail both lints.
**Two workable options:** (A) append rows that carry both citation kinds (e.g. `SOURCES.md § Terms of use` plus `methodology/gli-v1.0.toml`) and make the final row an `Open (owner, ...)` row naming K24, K27, K30, K33; or (B) edit both lints once, in the scaffold plan, to stop at the next `^## ` heading (change `_split` to cut at the first `\n## ` after the heading) and add a Phase 3 lint of the same shape; copy `test_decisions_phase2.py` structure (`_split`, `_rows`, three-cell, citation, forbidden-name, open-marker tests). Option B is the cleaner one and was RESEARCH's recommendation; whichever is chosen, say so in the first Phase 3 DECISIONS row (D-12 requires the guard change to be recorded).
**Forbidden names:** both lints already assert the two dollar-index names are absent from the whole file.

### `.planning/config.json` `build_command` (line 53)
Current: `uv run --group research python -m compileall -q research/phase0 research/phase1`. Append ` research/phase2`. `test_command` (same file) is `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py`; it needs no change once `testpaths` and `DEFAULT_PATHS` are updated.

## Shared Patterns

### Pre-register, then compute (hash plus ancestry)
**Source:** `research/phase1/preregistered.toml`(+`.sha256`), `research/phase1/tests/test_prereg.py`, `test_prereg_order.py`, `nbrun.print_hashes` (`nbrun.py:228-236`).
**Apply to:** protocol, every notebook first code cell, every results file (`methodology_sha256` and protocol digest recorded), the doc builder (`stored_hash`).

### Offline notebooks, results JSON, generated doc
**Source:** `nbrun.py` (`_offline_environment`, `Results`), `build_prototype_doc.py` (`_Doc.get` trace + `<!-- cell:nb/cNN -->` markers), `test_prototype_doc.py` (`_typed_numbers`, marker-to-cell test).
**Apply to:** all Phase 3 notebooks and `docs/VALIDATION.md`. Invariant: every number in the doc comes from a results file read through `_Doc.get`, and every `.record(key)` key is a literal the AST test can find.

### Determinism
**Source:** `g2stats.py` header (stdlib `random.Random(seed)`, no numpy generators), `nbrun.write` (no kernel version, deterministic ids).
**Apply to:** resampling, max-T, power simulations: seed from the protocol, never from the notebook.

### Recorder, sidecar and budget
**Source:** `research/phase0/recorder.py` (`Recorder.fetch`, `safe_name`, `KEEP_HEADERS`, `HostDenied`), `research/phase1/pull_history.py` (`make_recorder`, `count_calls`, `share_ok`, `_denied`).
**Apply to:** `pull_returns.py` only. Never call an HTTP client directly (recorder docstring, lines 3-4). Secrets: none are needed (`CBBTCUSD` goes through the key-free `fredgraph.csv` route as in `pull_history.py`'s `FREDGRAPH_URL`; Coin Metrics community is keyless; French is a static file).

### Guard test shape (function of a base path, plus planted-file teeth)
**Source:** `test_guards_phase1.py`.
**Apply to:** every new guard (`test_guards_phase3.py`, order test throwaway repos, import-boundary planted modules).

### Forbidden dollar-index names built from halves
**Source:** `FORBIDDEN = ("DX" + "Y", "US" + "DX")` (`test_guards_phase1.py:63`, `test_prereg.py:145`, `test_decisions_phase2.py:37`).
**Apply to:** every new test and builder; use the phrase "synthetic dollar index" in prose.

### Credit text and canonical sources cell (K29)
**Source:** `research/phase1/sources_and_modifications.md` (heading `## Sources and modifications`, per-publisher paragraphs, closing sentence "All values are current vintage ..."), injected into notebooks by the `# %% [markdown] sources` marker and into the document by `{{sources}}`.
**Apply to:** the new `research/phase2/sources_and_modifications.md`: start with the same `## Sources and modifications` heading (guard test asserts `text.startswith`), keep the `current vintage` sentence and the phrase `modified information`, add Kenneth R. French Data Library wording exactly as seen on the page footer ("Copyright Eugene F. Fama and Kenneth R. French"; licence recorded as unverified), the Coin Metrics Community CC BY-NC attribution wording from the recorded terms, and the French-US stand-in sentence (D-03).

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `research/phase2/validate/` Hodrick 1B, Westfall-Young step-down max-T, Newey-West column, power procedure | utility | transform | `g2stats.py` supplies block-bootstrap and Pearson scaffolding only. No existing regression, HAC, or multiple-testing code. Use RESEARCH "Code Examples" (Hodrick, null-imposed max-T sketch) and the statsmodels 0.15.0 helpers; the stdlib-stream seed convention and result-dict shape from `g2stats.py` still apply. |
| `research/phase2/protocol_sims/*.py` committed before the hash | utility | batch | Closest is `g2stats.calibrate` / `ar1_columns` (`g2stats.py:256+`) and the Phase 2 calibration notebook `research/phase1/notebooks/00_calibration.cells.py`. Phase 2 ran its calibration after pre-registration; here the simulations must be committed before the hash (they fix protocol numbers, synthetic data only). That ordering is a new rule: the order test must not treat them as guarded. |

## Metadata

**Analog search scope:** `research/phase0`, `research/phase1` (code, tests, notebooks, results, inputs), `tests/fixtures_history`, `tests/golden`, `docs/DECISIONS.md`, `pyproject.toml`, `.gitattributes`, `.planning/config.json`.
**Files read in full or in the cited ranges:** CONTEXT.md; RESEARCH.md (structure, guards section, orchestrator corrections); `recorder.py`, `pull_history.py` (first 150 lines), `nbrun.py`, `build_prototype_doc.py`, `g2stats.py` (header and 150-255), `test_prereg.py`, `test_prereg_order.py`, `test_prototype_doc.py`, `test_notebooks_reexecute.py`, `test_lock_diff.py`, `test_decisions_phase2.py`, `test_decisions_md.py` (to line 140), `test_guards_phase1.py` (1-260), `test_import_boundary.py` (1-80), `test_no_returns_data.py` (1-70), `conftest.py`, `scrub_check.py` (DEFAULT_PATHS and allowlist wiring), `01_history.cells.py` (head and tail), `modes.py` (85-115), `methodology_file.py` (head), `pyproject.toml`, `.gitattributes`.
**Not run:** no test was executed; the DECISIONS-lint traps and basename-collision note come from reading the code, not from a failing run. Confirm with `uv run --group research pytest -q -m "not slow"` after the scaffold plan edits.
**Pattern extraction date:** 2026-11-18
