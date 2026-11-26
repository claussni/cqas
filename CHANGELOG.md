# Changelog

## 1.0.0 — 2026-11-26
First release, packaged from the cQAS Project docs.

- Agents: `architect` (design, border revision, recover), `survey-agent` (read-only document and code surveys), `orchestrator`, `module-owner`, `test-agent` (spec and characterization modes), `reviewer` (code review, border stress test, codebase review), `doc-agent`.
- Skills: `quality-criteria` (rules R1–R16, size levers, quality baseline), `agent-process` (process, loops, escalation template, context boundaries, shared-file formats incl. contracts with source markers, ADRs and quality baseline, existing-project adoption), `init-project` (templates; new and adopt modes).
- Existing-project adoption: recover → characterize → baseline → ratchet, with per-module exit criteria.
- Plugin manifest and same-repo marketplace; `install.sh` fallback for global or per-project copies.
