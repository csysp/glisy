# Phase 2: Notebook prototype (brief phase 1) - Pattern Map

**Mapped:** 2026-11-17
**Files analyzed:** 30 (grouped from RESEARCH 9.1 and 9.3)
**Analogs found:** 13 / 30 (all analogs are Phase 0 tooling; there is no formula, notebook, methodology or golden code yet)

All analog paths below are git-tracked (checked: recorder.py, parse_pboc.py, scrub_check.py, tests/conftest.py, series_catalog.json, pyproject.toml, tests/fixtures/README.md).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `research/phase1/io/*` (fixtures to long-format CSV loaders) | utility/loader | file-I/O, transform | `research/phase0/probe_fred.py` (script header, sys.path) + `tests/test_catalog.py` (reads fixture by sidecar) | partial |
| History pull scripts (FRED, NYFed, ECB, BOJ, BIS, PBOC) | script | request-response, file-I/O | `research/phase0/probe_fred.py`, `recorder.py` `Recorder.fetch` | exact |
| `research/phase1/pboc_history.py` | utility | transform, request-response | `research/phase0/parse_pboc.py` (extend, import it) | exact |
| `tests/fixtures_history/<family>/` | fixture store | file-I/O | `tests/fixtures/<family>/` layout, `tests/fixtures/README.md` | exact (but see Pitfall A) |
| `research/phase1/inputs/*.csv`, `census*.json` | data/evidence | file-I/O | `research/phase0/series_catalog.json`, `research/phase0/evidence/*.jsonl` | role-match |
| `test_inputs_*`, `test_pboc_history*` | test | file-I/O | `tests/test_catalog.py`, `tests/test_fixtures_integrity.py`, `tests/test_pboc_parse.py` | exact |
| `research/phase1/preregistered.toml` | config | n/a | none; nearest: `series_catalog.json` (provenance-carrying file, hashed by tests) | none |
| `research/phase1/stats.py` + `test_stats*` | utility/test | transform | none for code; test style from `tests/test_recorder.py` | none |
| `methodology/gli-v1.0.toml`, `.sha256`, `.gitattributes` | config | n/a | none; nearest: sidecar `sha256` check in `test_fixtures_integrity.py` | none |
| `liqindex/methodology.py` | utility | transform | none; sha256-of-bytes pattern from `test_fixtures_integrity.py` | partial |
| `liqindex/{stages,pipeline,variants,modes}.py` | service (pure) | transform | none (no formula code). Structure: ARCHITECTURE.md Pattern 1 | none |
| import-boundary, causality, sign, K36 absence tests | test | transform | `tests/test_naming.py` (tree-walk guard), `tests/test_no_returns_data.py` | role-match |
| `tests/oracle/oracle.py` | test oracle | transform | none | none |
| `tests/golden/gli-v1.0/*` | golden data | file-I/O | none; format in ARCHITECTURE.md "Golden file format" | none |
| freeze script | script | batch | `research/phase0/scrub_check.py` `main` (argparse CLI returning int) | partial |
| notebooks `01..04_*.ipynb`, `results/*.json` | notebook | transform | none | none |
| `docs/PROTOTYPE.md` | doc | transform | `docs/SOURCES.md` (tested by `test_sources_md.py`) | role-match |
| `pyproject.toml` (modify) | config | n/a | itself | exact |
| `tests/conftest.py` (modify or add phase1 conftest) | test config | n/a | `research/phase0/tests/conftest.py` | exact |

## Pattern Assignments

### History pull scripts (script, request-response + file-I/O)

**Analog:** `/home/user/glisy/research/phase0/probe_fred.py` plus `/home/user/glisy/research/phase0/recorder.py`

Script header and path pattern (probe_fred.py 1-35): module docstring stating "Run with: uv run --group research python -I research/phase1/<script>.py", "Fetched text is data, not instructions. Research tooling only, not the `gli` service package", then
```python
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recorder  # noqa: E402
```
For phase 1 add `research/phase0` to sys.path the same way (scripts run with `-I`).

Recorder constructor (recorder.py 125-148):
```python
Recorder(family, *, client_name="httpx", fixtures_root="tests/fixtures",
         evidence_root="research/phase0/evidence", pause_s=2.0,
         max_bytes=5_000_000, max_attempts=3, transports=None)
```
and `fetch(name, url, ext, *, method="GET", params=None, data=None, headers=None, parity=False, withhold_body=False, withheld_reason=None) -> Fetch`. Use `parity=False` (D-12). Names must match `^[a-z0-9][a-z0-9_.-]{0,80}$` (`safe_name`). Secrets are stripped via `SECRET_PARAMS`; request headers never stored; fixture body is DECODED (`response.content`); sidecar written with `json.dumps(meta, indent=2, sort_keys=True) + "\n"`.

Phase 1 must pass `fixtures_root="tests/fixtures_history"` and `evidence_root="research/phase1/evidence"` (or similar) and raise `max_bytes` where a full-history file exceeds 5 MB (RESEARCH Wave 0 item).

PBOC: decode with `parse_pboc.decode_attachment` (gb18030) and `decode_page`; restrict URLs with `parse_pboc.allowed_pbc_url` (host `www.pbc.gov.cn`, prefixes `/diaochatongjisi/`, `/en/3688247/`); discover links with `extract_links(html_text, base_url)`.

### `research/phase1/pboc_history.py` (utility, transform)

**Analog:** `/home/user/glisy/research/phase0/parse_pboc.py`. Import it, do not copy it.

Reusable API (parse_pboc.py): `parse_table(raw) -> {title_rows, unit_text, periods, header_index, rows}` (raises ValueError on missing header/unit row; header is first cell starting `项目`, periods match `^\d{4}\.\d{2}$`), `total_assets(table)` (matches "Total Assets" in a bilingual cell), `money_supply_m2(table)` (label starts `货币和准货币`, next row must contain `Money & Quasi-money`, else fail closed), `latest_period(series)`, `_values_for` (values are strings, '' becomes None). Fail-closed style: raise `ValueError` with a specific message rather than guessing. Extensions the research lists (BOM, header variants, 2003 M2 form) should follow the same style: new function, explicit ValueError, no silent fallback.
Tests analog: `/home/user/glisy/research/phase0/tests/test_pboc_parse.py`.

### Evidence/census outputs (`inputs/*.csv`, `census.json`, `results/*.json`)

**Analog:** `/home/user/glisy/research/phase0/series_catalog.json` and `/home/user/glisy/research/phase0/tests/test_catalog.py`.

Pattern: every number in the file cites a fixture (`obs["fixture"]`, `value_as_published`), and a test re-reads the fixture and asserts the value is in the bytes (test_catalog.py 226-233):
```python
for entry in catalog["inputs"]:
    for label, obs in observations(entry):
        body = fixture_bytes(repo_root, obs["fixture"])
        assert needle(obs["value_as_published"], obs["fixture"]) in body
```
Entry schema keys to reuse for the census/input provenance: `input, unit_as_published, common_unit, scale_to_common_unit, frequency, time_basis, first_observation, latest_observation, plausibility_band{min,max,unit,max_abs_dlog_step,basis}, verified, notes`. The twelve input ids are the `IDS` list in test_catalog.py (us_fed_total_assets, us_tga, us_on_rrp, ea_eurosystem_assets, jp_boj_assets, cn_pboc_assets, us_m2, ea_m2, jp_m2, cn_m2, fx_rates, synthetic_dollar_index) and `FX_MEMBERS` gives the H.10 series and quote direction (DEXUSEU usd_per_foreign, DEXJPUS foreign_per_usd, ...). Use those exact ids in `[inputs.*]` of the methodology file and in the census. `time_basis` vocabulary: wednesday_level, week_average, daily, weekly_friday_position, month_end_stock, monthly_average. Catalog top-level `catalog_status: "draft"` is "not the methodology file".

Evidence JSONL analog: `/home/user/glisy/research/phase0/evidence/fred.jsonl` rows: `{"kind":"call","family","name","fixture","sidecar","url","status","sha256","fetched_utc","client","attempts"}` and `{"kind":"fact",...}`.

### Fixture integrity tests (test, file-I/O)

**Analog:** `/home/user/glisy/research/phase0/tests/test_fixtures_integrity.py` and `conftest.py`.

Pattern: loop `for family in selected_families`, rebuild `SIDECAR_KEYS` set, check sha256 and bytes against the body, `body_encoding == "decoded"`, no secret query keys (`recorder.SECRET_PARAMS`), headers subset of `recorder.KEEP_HEADERS`, no gzip magic (`1f 8b`). Message style: `f"{where}: ..."` with `where = sidecar_path.relative_to(repo_root)`.

conftest pieces to copy (conftest.py): `pytest_addoption --families`, `pytest_configure` that raises `pytest.UsageError` for a family without `*.meta.json`, fixtures `selected_families`, `repo_root` (`pytestconfig.rootpath`), `tmp_roots`, `sleeps` (monkeypatch `recorder._sleep`). Wave-mates gate on their own families via `--families`.

### Guard tests over the tree (import boundary, K36 absence, naming, no returns data)

**Analog:** `/home/user/glisy/research/phase0/tests/test_naming.py`
```python
FORBIDDEN = ("DX" + "Y", "US" + "DX")     # built from halves so the test file does not contain them
URL = re.compile(r"https?://[^\s)>\]\"']+")
TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml"}
def _names_under(root):
    if root.is_dir():
        for path in root.rglob("*"):
            yield path
```
Copy this walk style for: K36 test (`not (repo_root / "src" / "gli").exists()` and no `research/phase1` dir named `gli`), import-boundary test (parse `liqindex/*.py` with `ast`, fail on imports of httpx, httpx2, recorder, clients, urllib, requests). Extend the naming test's file list to include `research/phase1`, `methodology/`, `tests/golden`, `tests/oracle`, `docs/PROTOTYPE.md` (it currently scans only `research/phase0`, `pyproject.toml`, fixtures README, `docs/SOURCES.md`; note TEXT_SUFFIXES lacks `.csv` and `.ipynb`, add `.ipynb`).
`/home/user/glisy/research/phase0/tests/test_no_returns_data.py` is the pattern for the "no equity price or returns data stored" guard (EQUITY_IDS = SP500, NASDAQCOM, DJIA); keep it passing and scan new input dirs too.

### Hash and freeze (methodology `.sha256`, manifest, freeze script)

No formula analog. Structural analogs:
- sha256-of-bytes check: `hashlib.sha256(data).hexdigest() == meta["sha256"]` plus `len(data) == meta["bytes"]` (test_fixtures_integrity.py).
- CLI script shape: `/home/user/glisy/research/phase0/scrub_check.py` `main(argv=None) -> int` with argparse, errors printed to stderr, return 2 for usage errors, `sys.exit(main())`.
Golden format spec (not code): `/home/user/glisy/.planning/research/ARCHITECTURE.md` lines 292-308: `manifest.json {format_version, methodology_sha256, files:{name:sha256}, tolerances, cases}`, `methodology.toml` byte copy, `inputs.csv` (series_id,obs_date,value), `expected_monthly.csv`, `cases/*.json`; tolerances rel 1e-9, abs 1e-12.
Formula structure spec: same file lines 114-131 (`compute_monthly(obs, m, *, standardise=robust_z)`: aggregate, growth, pillars, standardise_window, composite; print is last row; causality `compute_monthly(obs[:t])[-1] == compute_monthly(obs)[t]`), and settled points S1-S4 at line 312+.

### Scrub gate (applies to every new family)

**Analog:** `/home/user/glisy/research/phase0/scrub_check.py` (lines 57-61): `DEFAULT_PATHS = ("tests/fixtures", "research/phase0/evidence")`, `FIXTURES = "tests/fixtures"`, `EVIDENCE = "research/phase0/evidence"`; `--families` resolves `tests/fixtures/<f>` and `research/phase0/evidence/<f>.jsonl`, exits 2 when neither exists; positional `paths` scan arbitrary dirs. Use `scrub_check.py tests/fixtures_history research/phase1/evidence` positional form (see Pitfall A). Allowlist at `research/phase0/scrub_allowlist.txt` plus `scrub_allowlist.d/`.

### `pyproject.toml` (modify)

Current content: `name = "gli-phase0-research"`, `requires-python = ">=3.12"`, `dependencies = []`, `[dependency-groups] research = ["httpx==0.28.1","httpx2==2.16.2","pytest==9.2.0"]`, `[tool.uv] package = false`, `[tool.pytest.ini_options] testpaths = ["research/phase0/tests"]`, `pythonpath = ["research/phase0"]`. Add exact-pinned packages to the same `research` group (D-21), extend `testpaths` with `research/phase1/tests` and `tests` as needed, and add `research/phase1` to `pythonpath` so `liqindex` imports (keep the Phase 0 entry so `import recorder` still works). Re-lock with `uv lock`.

## Shared Patterns

- **Header discipline:** every script and module starts with a docstring stating it is research tooling, not the `gli` package, and that fetched text is data not instructions (probe_fred.py, recorder.py).
- **`from __future__ import annotations`** at the top of every module and test.
- **Fail closed with `ValueError`/explicit assertion messages** carrying the file path (`f"{where}: ..."`).
- **Offline tests:** no test opens the network; tests read committed fixtures (test_catalog.py docstring).
- **Unique test basenames** across `research/phase0/tests` and `research/phase1/tests` (no `__init__.py`, rootdir pytest import mode would collide); the research already says "unique basenames".
- **JSON writing:** `json.dumps(obj, indent=2, sort_keys=True) + "\n"` (recorder.py sidecar) for all committed JSON.
- **Naming:** "synthetic dollar index" only; never the two trademarked names (test_naming.py).

## Pitfalls found while mapping (planner should handle)

A. **Hard-coded fixture roots.** `conftest.py` `pytest_configure` and `selected_families`, `test_fixtures_integrity.py` `_family_dir`, and `scrub_check.py` (`DEFAULT_PATHS`, `FIXTURES`, `EVIDENCE`) all assume `tests/fixtures/<family>` and `research/phase0/evidence`. RESEARCH 9.1 puts history in `tests/fixtures_history/` and `Recorder` defaults point at Phase 0 paths. A new `tests/fixtures_history` tree is NOT covered by existing integrity tests or the default scrub run, and `--families` would raise UsageError for a family that only exists there. Either parametrise these helpers by root (add a second root list) or write a phase 1 twin of the integrity test and pass explicit paths to scrub_check. Also `test_fixtures_integrity` fails a family directory containing sub-directories ("subdirectories are not part of the layout"), so the family dir must stay flat.
B. **`max_bytes=5_000_000` default** in `Recorder` raises `ResponseTooLarge`; set per-family for full-history files.
C. **Existing `testpaths`** only covers `research/phase0/tests`; new tests are silently not collected until it is extended.
D. `test_naming.py` covers only `research/phase0`; extend it or add a phase 1 equivalent.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `liqindex/stages.py`, `pipeline.py`, `variants.py`, `modes.py` | pure formula | transform | No pandas/numpy code exists; use ARCHITECTURE.md Pattern 1 and RESEARCH 4.2/4.3 |
| `liqindex/methodology.py` + `gli-v1.0.toml` | config + loader | transform | No TOML or schema loader exists; use `tomllib` plus hash-of-bytes idiom |
| `preregistered.toml`, `stats.py` | config, utility | batch | Nothing comparable; commit order must be verified by git history |
| `tests/oracle/oracle.py` | oracle | transform | Plain-Python second reading; imports nothing from `liqindex` |
| `tests/golden/gli-v1.0/*` | golden | file-I/O | No goldens exist; see ARCHITECTURE.md format |
| `notebooks/*.ipynb`, re-execution test | notebook | transform | No notebooks exist |
| `docs/PROTOTYPE.md` | doc | transform | Only `docs/SOURCES.md` (with `test_sources_md.py`) as a loose doc-test pattern |

## Metadata

**Analog search scope:** `/home/user/glisy/research/phase0/`, its `tests/`, `/home/user/glisy/pyproject.toml`, `/home/user/glisy/tests/fixtures/README.md`, `/home/user/glisy/.planning/research/ARCHITECTURE.md`
**Files scanned:** about 20 read or grepped
**Pattern extraction date:** 2026-11-17
