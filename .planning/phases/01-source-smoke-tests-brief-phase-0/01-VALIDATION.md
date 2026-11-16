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
| **Config file** | none — Wave 0 installs (`pyproject.toml` with a `research` dependency group and pytest `testpaths = ["research/phase0/tests"]`) |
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

Filled by the planner. The checks below are the ones the plans must wire to tasks; this phase maps no requirement IDs, so the "Requirement" column cites a success criterion (SC1-SC4 in ROADMAP.md) or a CONTEXT.md decision.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | 1 | D-12 / SC3 | TBD | Recorder strips `api_key` and `Authorization`, drops `Set-Cookie`; stored URL holds no secret | unit (offline, planted fake key) | `uv run --group research pytest research/phase0/tests/test_recorder.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-12 | TBD | Scrub check exits 1 on a planted token, `Bearer ` or `api_key=`; exits 0 on clean fixtures | unit + script | `uv run --group research pytest research/phase0/tests/test_scrub_check.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-11 | — | N/A | integration over `tests/fixtures/**` (every fixture has a sidecar; sidecar SHA-256 equals the body) | `uv run --group research pytest research/phase0/tests/test_fixtures_integrity.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 2 | D-09 | — | N/A | integration over parity records (`httpx` vs `httpx2`) | `uv run --group research pytest research/phase0/tests/test_parity.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 2 | D-18 | — | N/A | unit on recorded PBOC fixtures (Total Assets and M2 rows, latest period, unit row) | `uv run --group research pytest research/phase0/tests/test_pboc_parse.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 2 | D-02 | — | N/A | check that no fixture holds equity price or returns data | `uv run --group research pytest research/phase0/tests/test_no_returns_data.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | D-15 / SC2 | — | N/A | schema test of `research/phase0/series_catalog.json`; `verified: true` implies an existing fixture | `uv run --group research pytest research/phase0/tests/test_catalog.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | D-03 / SC1 | — | N/A | doc-lint: every confirmed row in `docs/SOURCES.md` cites an existing fixture with a matching SHA-256; every unverified report row appears as confirmed, replaced or not run | `uv run --group research pytest research/phase0/tests/test_sources_md.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | D-17 / SC4 | — | N/A | doc-lint: a terms entry (quote and URL) or an explicit "not reviewed" for each source | `uv run --group research pytest research/phase0/tests/test_sources_md.py::test_terms -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-08 | — | N/A | filesystem check: no `src/gli/` directory | `test ! -d src/gli` | ✅ | ⬜ pending |
| TBD | TBD | 1 | D8 naming | — | N/A | grep test: the forbidden dollar-index trademark strings appear nowhere outside recorded publisher bytes | `uv run --group research pytest research/phase0/tests/test_naming.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `pyproject.toml` — `research` dependency group pinning `httpx==0.28.1`, `httpx2==2.16.2`, `pytest==9.2.0`; pytest `testpaths`
- [ ] `research/phase0/tests/conftest.py` — shared fixtures, including a planted-secret fixture directory under a temporary path
- [ ] `research/phase0/tests/test_*.py` — the test files named in the map above
- [ ] `research/phase0/recorder.py`, `research/phase0/scrub_check.py`, `research/phase0/clients.py`
- [ ] Framework install: `uv run --group research pytest --version`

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
