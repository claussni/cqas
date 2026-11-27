# Changelog

## 1.0.3 — 2026-11-27
- Agent panel shows each running cQAS agent with its mode (`settings.json` + `scripts/subagent-statusline.py`).
- Leads start every dispatch description with the mode tag, which the panel reads.

## 1.0.2 — 2026-11-27
- README: quickstart for the green-field (fresh start) and brown-field (adoption) workflows.

## 1.0.1 — 2026-11-27
Leads no longer require their own session.

- Claude Code now lets subagents dispatch subagents (default: three levels). The orchestrator and the architect's Mode B can be called from a normal session; only the interactive architect Modes A and C need `claude --agent cqas:architect`.
- Updated the README, the architect and orchestrator descriptions, `init-project` next steps, the `CLAUDE.md` snippet and `install.sh`.
- README notes that `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` must stay at 2 or higher.

## 1.0.0 — 2026-11-26
First release, packaged from the cQAS Project docs.

- Agents: `architect` (design, border revision, recover), `survey-agent` (read-only document and code surveys), `orchestrator`, `module-owner`, `test-agent` (spec and characterization modes), `reviewer` (code review, border stress test, codebase review), `doc-agent`.
- Skills: `quality-criteria` (rules R1–R16, size levers, quality baseline), `agent-process` (process, loops, escalation template, context boundaries, shared-file formats incl. contracts with source markers, ADRs and quality baseline, existing-project adoption), `init-project` (templates; new and adopt modes).
- Existing-project adoption: recover → characterize → baseline → ratchet, with per-module exit criteria.
- Plugin manifest and same-repo marketplace; `install.sh` fallback for global or per-project copies.
