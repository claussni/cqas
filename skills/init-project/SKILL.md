---
name: init-project
description: Set up a repository for the cQAS multi-agent workflow — a new project, or an existing codebase being adopted. Creates STATUS.md, docs/architecture.md, docs/glossary.md, docs/helpers.md, docs/quality-appendix.md, contracts/ and adr/ from templates (plus a quality-baseline template and adoption/backlog sections for existing projects) and adds a cQAS section to CLAUDE.md. Use when the user asks to set up, initialize or adopt cQAS in a project.
disable-model-invocation: true
---

# Initialize a project for cQAS

Templates are in `templates/` next to this file. Never overwrite an existing file.

## 1. Pick the mode
- **new**: the project has little or no code yet. Next step afterwards: architect Mode A.
- **adopt**: the project already has a codebase. Next step afterwards: architect Mode C (`references/existing-project-adoption.md` in the `agent-process` skill).

If the user's request doesn't say and the repo has substantial source code, use **adopt** and say so.

## 2. Create the files
Check which of these already exist in the project root. List the ones you skip.

Both modes:
- `templates/STATUS.md` → `STATUS.md`
- `templates/docs/architecture.md` → `docs/architecture.md`
- `templates/docs/glossary.md` → `docs/glossary.md`
- `templates/docs/helpers.md` → `docs/helpers.md`
- `templates/docs/quality-appendix.md` → `docs/quality-appendix.md`
- `templates/contracts/_template.md` → `contracts/_template.md`, plus an empty `contracts/core/` with a `.gitkeep`
- `templates/adr/0000-template.md` → `adr/0000-template.md`

Adopt mode only:
- `templates/docs/quality-baseline.md` → `docs/quality-baseline.md`
- append `templates/STATUS.adoption.md` to `STATUS.md`, before `## Open issues`
- keep the "Known violations" section in `docs/architecture.md`; in new mode, delete it

## 3. CLAUDE.md
Append `templates/CLAUDE.md.snippet` to the project's `CLAUDE.md` (create it if missing), unless it already has a `## cQAS` section.

## 4. Fill in only what you can detect
- The language and the test, lint and type-check commands in `docs/quality-appendix.md`.
- In adopt mode: existing specs, ADRs, design docs and READMEs, listed in `STATUS.md` under Open issues as input for the document survey; whether a dependency-graph tool is available for the language.

Leave everything else as placeholders. Module cuts, contracts and the glossary come from the architect phase, and the baseline from a generator script run over the gates, never from guessing.

## 5. Tell the user what's next
- **new**: start `claude --agent cqas:architect` and run Mode A (design); it asks the `reviewer` for a Mode B stress test. After that, work in normal sessions and call `@agent-cqas:orchestrator` for implementation.
- **adopt**: start `claude --agent cqas:architect` and run Mode C (recover). After that, work in normal sessions and call `@agent-cqas:orchestrator` for Phases 1–3. Before Phase 2, set up a script that runs the gates and writes `docs/quality-baseline.md`.
