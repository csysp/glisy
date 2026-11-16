# Decisions and deviations

Every deviation from `docs/GLI-design-report.md`, every conflict between the report and `BUILD_BRIEF.md`, and every owner decision is recorded here with its reason. Newest entries at the bottom.

## 2026-11-16 — Kickoff

| # | Decision | Reason |
|---|---|---|
| K1 | GSD Core installed: `@opengsd/gsd-core` **1.21.0**, `npx @opengsd/gsd-core@1.21.0 --claude --local`. | Brief section 3: record the installed version so the build is repeatable. The installer wrote its hooks and permissions to `.claude/settings.local.json` (not `settings.json`); the diff was reviewed: GSD hook registrations plus read/edit permission on `.planning/*` and `STATE.md`. |
| K2 | The build machine for phases 0-2 is a Claude Code cloud container (x86-64, Python 3.13, uv 0.11, Node 22, Docker 29). | Owner choice. Phase 0's "from the build machine" therefore means this container; the eventual deployment host is still decided at G4 and the weekly canary must be re-run from that host. |
| K3 | Network access comes from a personal cloud environment named `glisy` that allows only the data hosts in the report's series table. | The container's default network refused every data host (proxy 403). Owner approved the environment. |
| K4 | The FRED API key is stored as a proxy-injected `Authorization: Bearer` network secret for `api.stlouisfed.org`. It is not in an environment variable, the repo or chat. | Brief section 11 and R-O3. **Observed consequence:** FRED API v2 accepts the header; FRED API v1 (`/fred/series/observations`, which the report relies on, including vintages) rejects header-only requests because v1 takes the key only as a URL parameter. Resolution is a phase 0 task. |
| K5 | Python confirmed for version 1. | Owner answer; closes the brief section 11 item. D2 stands. |
| K6 | Pushes to `main`: the bootstrap, then each phase only after its exit test passes and the owner approves its gate. Phase 3 (no gate) merges when its exit test passes. | Owner answer, reconciling "push to main at milestones" with brief section 10. |
| K7 | Autonomy: full GSD cycle per phase without stopping; stop only at G1-G5 and the brief's stop-at-any-time conditions. | Owner answer. |
| K8 | GSD settings: standard granularity, parallel execution, planning docs tracked in git, phase research + plan check + verifier + drift guard on, balanced model profile, no optional PR-body sections. | Owner answers. |
| K9 | GSD numbers the roadmap's phases 0-5 to match brief section 8. | Brief section 4 roadmap rule. |
| K10 | GSD requirement IDs drop the brief's first hyphen: `RD-1` stands for brief `R-D1`, `RI-1` for `R-I1`, and so on for all 19. `.planning/REQUIREMENTS.md` names the brief ID on every line. | GSD 1.21.0's tools only parse IDs shaped `LETTERS-NUMBER`; `R-D1` does not match, so traceability and verification would silently skip every requirement. The mapping is one-to-one, so the brief's rule that requirements map to its section 7 IDs holds. |
| K11 | GSD phases are numbered **1 to 6**, one ahead of the brief's 0 to 5: GSD Phase 1 = brief phase 0 (Source smoke tests), 2 = brief 1 (Notebook prototype), 3 = brief 2 (Validation), 4 = brief 3 (Core service), 5 = brief 4 (Interfaces and packaging), 6 = brief 5 (Parallel run). Order, content, exit tests and gate names G1-G5 are unchanged; every roadmap title carries its brief number. Supersedes K9. | GSD Core 1.21.0 reserves phase number 0 as an internal backlog marker: `roadmap.analyze` reported five phases and `roadmap.get-phase 0` returned not found, so phase 0 could not be planned, executed or verified through GSD. Owner chose renumbering over patching GSD or running phase 0 by hand. In `docs/` and in conversation, "phase 0" etc. keeps the brief's meaning; inside `.planning/` the GSD number applies. |
