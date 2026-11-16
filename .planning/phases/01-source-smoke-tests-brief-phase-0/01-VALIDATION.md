---
phase: "1"
slug: "source-smoke-tests-brief-phase-0"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-16"
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> This phase (brief phase 0) delivers documents, fixtures and scripts, so validation checks the integrity and evidence linkage of those artifacts, not index behaviour. Source: `01-RESEARCH.md` § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (research dependency group) |
| **Config file** | root `pyproject.toml`, created by plan 01-01 Task 1 (`research` dependency group; pytest `testpaths = ["research/phase0/tests"]`, `pythonpath = ["research/phase0"]`) |
| **Quick run command** | `uv run --group research pytest research/phase0/tests -x -q` |
| **Full suite command** | `uv run --group research pytest research/phase0/tests -q && uv run --group research python -I research/phase0/scrub_check.py` |
| **Estimated runtime** | ~30 seconds (all offline) |

---

## Sampling Rate

- **After every task commit:** Run `uv run --group research pytest research/phase0/tests -x -q` and `uv run --group research python -I research/phase0/scrub_check.py`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green and the scrub check clean
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

Filled by the planner (2026-11-16). Task IDs are `<plan>-T<n>`. This phase maps no requirement IDs, so the "Requirement" column cites a success criterion (SC1-SC4 in ROADMAP.md) or a CONTEXT.md decision. Threat refs are the `T-1-NN` IDs in each plan's threat model. Spec-less probe fallback: skipped (no requirement IDs to probe), recorded here as a visible choice.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-T1 | 01-01 | 1 | D-08, D-09, D-11 / SC3 | T-1-01, T-1-SC | Tracer call stored with canonical URL (no `api_key`), decoded body, sidecar SHA-256 re-checked; both clients pinned | live tracer + self-check | `uv run --group research python -I research/phase0/probe_foundation.py --part tracer` | ❌ W0 | ⬜ pending |
| 01-01-T2 | 01-01 | 1 | D-10, D-12 / SC3 | T-1-01, T-1-02, T-1-04, T-1-05, T-1-06 | Recorder strips `api_key` and request headers, drops `Set-Cookie`/`Authorization`, caps size, raises HostDenied without retry, 3 attempts max | unit (offline, MockTransport, planted fake key) + parity records | `uv run --group research pytest research/phase0/tests/test_recorder.py research/phase0/tests/test_parity.py -q` | ❌ W0 | ⬜ pending |
| 01-01-T3 | 01-01 | 1 | D-11, D-12, D-08, D8 / SC3 | T-1-01 | Scrub check exits 1 on a planted token, `Bearer ` or `api_key=`, 0 on clean fixtures, 2 on a missing path; fixture/sidecar/evidence integrity; no `src/gli`; no trademark names | unit + script + integration over `tests/fixtures/**` | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-02-T1 | 01-02 | 2 | D-04, D-09, D-12 | T-1-07 | No FRED key in any fixture or evidence | integration over FRED fixtures | `uv run --group research pytest research/phase0/tests/test_fred_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-02-T2 | 01-02 | 2 | D-04, D-05, D-06, D-13 / SC4 | T-1-07, T-1-08 | No key added by scripts; v1 called only without a key | integration over FRED fixtures and route records | `uv run --group research pytest research/phase0/tests/test_fred_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-02-T3 | 01-02 | 2 | D-05, D-07, D-13, D-20 / SC4 | T-1-09 | At most 120 FRED/ALFRED requests; one POST only | integration (vintage headers, earliest vintages, WTREGEN ratio recomputed) | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-03-T1 | 01-03 | 2 | D-09, D-13 | T-1-11 | N/A | unit (week to Friday) + fixture facts | `uv run --group research pytest research/phase0/tests/test_ecb_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-03-T2 | 01-03 | 2 | D-13 / SC2 | T-1-10 | N/A | integration over ECB fixtures (M2, EXR, break windows, failures) | `uv run --group research pytest research/phase0/tests/test_ecb_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-03-T3 | 01-03 | 2 | D-19 / SC2 | T-1-11 | N/A | integration (includeHistory, calendar date in fixture) | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-04-T1 | 01-04 | 2 | SC2, D-09 | T-1-12 | N/A | integration (code rediscovered from metadata fixture) | `uv run --group research pytest research/phase0/tests/test_boj_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-04-T2 | 01-04 | 2 | SC2, D-13 | T-1-12, T-1-13 | N/A | integration (M2 code, 2003 start, failures) | `uv run --group research pytest research/phase0/tests/test_boj_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-04-T3 | 01-04 | 2 | D-19 | T-1-12 | N/A | integration (LAST_UPDATE lags) | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-05-T1 | 01-05 | 2 | D-18 / SC2 | T-1-14, T-1-16 | Links restricted to https www.pbc.gov.cn under two path prefixes | unit on recorded PBOC fixtures (Total Assets row, unit row, fail-closed) | `uv run --group research pytest research/phase0/tests/test_pboc_parse.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-05-T2 | 01-05 | 2 | D-18, D-19 | T-1-14 | N/A | unit on recorded PBOC fixtures (M2 split label, 2025 base, English site) | `uv run --group research pytest research/phase0/tests/test_pboc_parse.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-05-T3 | 01-05 | 2 | D-18 / G1 | T-1-15, T-1-SC | akshare wheel read in memory only (body withheld, never installed or executed) | integration (BIS facts, PBOC-BIS cross-check, verdict) | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-06-T1 | 01-06 | 2 | D-01, D-09 | — | N/A | integration over Treasury fixture | `uv run --group research pytest research/phase0/tests/test_fallbacks_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-06-T2 | 01-06 | 2 | D-01, D-13, D-18 | — | N/A | integration (NY Fed, Treasury holiday window, DBnomics) | `uv run --group research pytest research/phase0/tests/test_fallbacks_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-06-T3 | 01-06 | 2 | D-16, D8, D-09 | T-1-17, T-1-18, T-1-19 | Exactly one ICE request | integration (H.4.1 value, ICE single call, weights sum, PyPI versions) | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-07-T1 | 01-07 | 3 | D-15 / SC2 | T-1-20 | N/A | schema + route invariant + fixture linkage | `uv run --group research pytest research/phase0/tests/test_catalog.py -q -k "not twelve and not cross"` | ❌ W0 | ⬜ pending |
| 01-07-T2 | 01-07 | 3 | D-15, D-16, D-19 / SC2 | T-1-20, T-1-21 | N/A | schema test: exactly twelve ids, values in fixtures, bands | `uv run --group research pytest research/phase0/tests/test_catalog.py research/phase0/tests/test_naming.py -q -k "not cross"` | ❌ W0 | ⬜ pending |
| 01-07-T3 | 01-07 | 3 | D-15 | T-1-20 | N/A | cross-check arithmetic recomputed from fixtures | `uv run --group research pytest research/phase0/tests -q` | ❌ W0 | ⬜ pending |
| 01-08-T1 | 01-08 | 3 | D-17, D-20 / SC4 | T-1-22 | N/A | quotes occur in terms fixtures | `uv run --group research pytest research/phase0/tests/test_terms_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-08-T2 | 01-08 | 3 | D-14, D-17 / SC4 | T-1-22, T-1-24 | No proxy bypass; known-denied host recorded as not reviewed | doc evidence: terms record per D-17 publisher | `uv run --group research pytest research/phase0/tests/test_terms_evidence.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-08-T3 | 01-08 | 3 | D-02 / SC3 | T-1-23 | Equity page bodies withheld; no price value stored | guard: no fixture holds equity price or returns data | `uv run --group research pytest research/phase0/tests/test_no_returns_data.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 01-09-T1 | 01-09 | 4 | D-03 / SC1, SC3 | T-1-25 | Call log generated from scrubbed sidecars | doc-lint: headings, call log vs sidecars, cited fixtures | `uv run --group research pytest research/phase0/tests/test_sources_md.py -q -k "headings or call_log or every_sidecar or cited"` | ❌ W0 | ⬜ pending |
| 01-09-T2 | 01-09 | 4 | D-01, D-03, D-17 / SC1, SC4 | T-1-25, T-1-26 | Tokens-only scrub of docs/SOURCES.md | doc-lint: closure ids, series rows, terms (incl. K14 clauses), twelve inputs | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs/SOURCES.md` | ❌ W0 | ⬜ pending |
| 01-10-T1 | 01-10 | 5 | D-04, D-05, D-06 | T-1-28 | N/A | doc-lint of new DECISIONS.md rows | `uv run --group research pytest research/phase0/tests/test_decisions_md.py -q` | ❌ W0 | ⬜ pending |
| 01-10-T2 | 01-10 | 5 | D-08, D-12 / phase gate | T-1-28, T-1-29 | Tokens-only scrub of docs and the phase planning folder; branch asserted | full suite + scrubs + call-log check + layout | `uv run --group research pytest research/phase0/tests -q` and `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs .planning/phases/01-source-smoke-tests-brief-phase-0` | ❌ W0 | ⬜ pending |
| 01-10-T3 | 01-10 | 5 | Gate G1 | T-1-27 | No push or merge to main before approval | manual (owner gate) | manual: checkpoint:decision gate="blocking-human" | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

All Wave 0 items are delivered by plan 01-01 (wave 1); every later plan adds its own test file before relying on it.

- [ ] `pyproject.toml` + `uv.lock` — `research` dependency group pinning `httpx==0.28.1`, `httpx2==2.16.2`, `pytest==9.2.0`; pytest `testpaths` and `pythonpath` (01-01-T1)
- [ ] `research/phase0/recorder.py`, `research/phase0/clients.py` (01-01-T1, hardened in 01-01-T2)
- [ ] `research/phase0/tests/conftest.py` — temporary roots and a planted-secret directory (01-01-T2)
- [ ] `research/phase0/tests/test_recorder.py`, `test_parity.py` (01-01-T2); `test_scrub_check.py`, `test_fixtures_integrity.py`, `test_naming.py` (01-01-T3)
- [ ] `research/phase0/scrub_check.py` + `scrub_allowlist.txt` (01-01-T3)
- [ ] Framework install: `uv run --group research pytest --version` (01-01-T1)
- Later test files, each created by the plan that needs it: `test_fred_evidence.py` (01-02), `test_ecb_evidence.py` (01-03), `test_boj_evidence.py` (01-04), `test_pboc_parse.py` and `test_china_evidence.py` (01-05), `test_fallbacks_evidence.py` (01-06), `test_catalog.py` (01-07), `test_terms_evidence.py` and `test_no_returns_data.py` (01-08), `test_sources_md.py` (01-09), `test_decisions_md.py` (01-10)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| G1 plain-language summary: which sources worked, which were replaced, whether China has a usable machine source | Gate G1 (brief section 9) | Owner judgement; the gate is a human stop | Owner reads the G1 summary and `docs/SOURCES.md`, then approves or redirects |
| Reading of the FRED and ICE terms clauses | D-17, D-20 (K14) | Legal judgement belongs to the owner | Owner reads the quoted clauses in `docs/SOURCES.md` |
| Live source calls actually happened | SC1, SC2 | Network calls are not repeatable offline; evidence is the recorded fixture and its sidecar | Verifier spot-checks sidecar timestamps and SHA-256 values against fixture bodies |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
