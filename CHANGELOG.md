# Changelog

## 1.0.5 — 2026-11-27
Modes have plain names instead of letters.

- Architect: `design`, `revise`, `adopt` (was A, B, C); stops `design-1`–`design-2`, `adopt-1`–`adopt-3`. Without a mode in the request, the architect picks one from the repo state and says so.
- Reviewer: `code-review`, `stress-test`, `codebase-review`. Survey agent: `docs`, `code`. Test agent unchanged (`spec`, `characterization`).
- Dispatch descriptions and the agent-panel rows use the names.

### Project changes
- CLAUDE.md block: replaced (mode names instead of letters)
- docs/architecture.md: in an open `## Architect pass`, rename lettered modes and stops (`Mode C`, `C2` → `adopt`, `adopt-2`)

### Rule changes
- none

## 1.0.4 — 2026-11-27
No special launch needed: everything runs from a normal `claude` session.

- Architect Modes A and C work in stops (A1–A2, C1–C3). Each run ends at a decision point and returns numbered questions; the session resumes it with the answers. The open pass is recorded under `## Architect pass` in `docs/architecture.md`, so a fresh architect can continue.
- Return format gains `STOP` and `NEXT`.
- `CLAUDE.md` snippet tells the main session to relay the architect's questions unchanged and resume it, never answer them itself.
- README, `init-project` next steps and `install.sh` no longer tell users to start the architect with `--agent`; it stays an option.

### Project changes
- CLAUDE.md block: replaced (architect works in stops; relay its questions)
- docs/architecture.md: add section `## Architect pass` if missing

### Rule changes
- none

## 1.0.3 — 2026-11-27
- Agent panel shows each running cQAS agent with its mode (`settings.json` + `scripts/subagent-statusline.py`).
- Leads start every dispatch description with the mode tag, which the panel reads.

### Project changes
- none

### Rule changes
- none

## 1.0.2 — 2026-11-27
- README: quickstart for the green-field (fresh start) and brown-field (adoption) workflows.

### Project changes
- none

### Rule changes
- none

## 1.0.1 — 2026-11-27
Leads no longer require their own session.

- Claude Code now lets subagents dispatch subagents (default: three levels). The orchestrator and the architect's Mode B can be called from a normal session; only the interactive architect Modes A and C need `claude --agent cqas:architect`.
- Updated the README, the architect and orchestrator descriptions, `init-project` next steps, the `CLAUDE.md` snippet and `install.sh`.
- README notes that `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` must stay at 2 or higher.

### Project changes
- CLAUDE.md block: replaced (leads callable from a normal session)

### Rule changes
- none

## 1.0.0 — 2026-11-26
First release, packaged from the cQAS Project docs.

- Agents: `architect` (design, border revision, recover), `survey-agent` (read-only document and code surveys), `orchestrator`, `module-owner`, `test-agent` (spec and characterization modes), `reviewer` (code review, border stress test, codebase review), `doc-agent`.
- Skills: `quality-criteria` (rules R1–R16, size levers, quality baseline), `agent-process` (process, loops, escalation template, context boundaries, shared-file formats incl. contracts with source markers, ADRs and quality baseline, existing-project adoption), `init-project` (templates; new and adopt modes).
- Existing-project adoption: recover → characterize → baseline → ratchet, with per-module exit criteria.
- Plugin manifest and same-repo marketplace; `install.sh` fallback for global or per-project copies.
