# Changelog

## 1.0.11 — 2026-11-30
Large specifications stay addressable: no agent reads them whole.

- New architect mode `spec` (`/cqas:architect spec`), with the `spec-index` skill (read in this mode only): brings an existing specification into `docs/spec/<module>.md` and `docs/spec/_cross-cutting.md` (sub-mode adopt) or applies changes the human decided (update), in two stops, spec-1 (module assignment, conflicts) and spec-2 (ID map, archive moves). Every clause gets a stable ID, `[SPEC-<module>-<n>]`; retired clauses move to `docs/spec/archive/`; IDs are never reused. After adopt mode, the architect offers spec mode when the document survey found a specification. Design: `references/large-spec-handling.md`.
- New `scripts/cqas-spec.py`: generates `docs/spec-index.md` (next-id per module, one line per section) and `docs/spec-clauses.tsv` (id, file, line, hash, citing tests); `--check` fails on malformed or duplicate IDs, IDs both live and archived, IDs at or above next-id or deleted without archiving, clauses without tests, tests citing unknown or retired IDs, sections over the cap and stale generated files; `--hash` prints clause hashes. Optional `"spec": {"tests": [...], "cap": 150}` in `.cqas/config.json`, validated by `cqas_layout.py`.
- Ownership: Markdown files under `docs/spec/` (`docs/spec/**.md`) → architect; other files there and the generated files stay unowned. `init-project` may create `docs/spec/_cross-cutting.md` once; the sandbox block adds `./docs/spec/**`.
- Orchestrator: quotes the clauses a task needs, with ID and hash, at the top of each brief, repeats the acceptance criteria at the end, names no spec file; checks the hashes before accepting a return and escalates changed clauses. Module owners and the doc agent never open `docs/spec/`; the test agent writes tests from quoted clauses only and cites their IDs; the reviewer runs `cqas-spec.py --check` in code-review; the survey agent lists spec sections and candidate owners.
- Startup check: with a cQAS spec in `docs/spec/` (clauses, archive or index), a one-line spec summary as a warning, never a stop; an invalid `spec` key in `.cqas/config.json` is a warning too. A `docs/spec/` folder without clauses stays quiet.
- `init-project`: no spec files by default; asks whether the project has or wants a specification, and offers a CI step for `cqas-spec.py --check`. `upgrade` adds nothing for the spec unasked.

### Project changes
- CLAUDE.md block: replaced (architect `spec` mode; `docs/spec/` among the owned files)
- docs/spec/: if the project already keeps Markdown files there that aren't a cQAS spec, they become architect-owned; map `docs` elsewhere or move them before upgrading
- docs/spec/: optional; add `_cross-cutting.md` only if the project has or wants a specification (the architect brings it in with `/cqas:architect spec`)
- .cqas/config.json: optional `"spec"` key (`tests` globs, `cap`), added by the user
- .claude/settings.json: with a specification, add `./docs/spec/**` to the sandbox `denyWrite` paths (added by the user; optional)

### Rule changes
- none

## 1.0.10 — 2026-11-30
A project being adopted may run without a quality baseline until its generator exists.

- Startup check: while a project is adopting, a missing `docs/quality-baseline.*`, or one that is still the unfilled template, is a warning ("baseline pending … the gates' generator writes it before Phase 2") instead of a stop. The orchestrator starts; missing adoption sections in `STATUS.md` still stop.
- `init-project` no longer copies the baseline template, in adopt or upgrade mode: the baseline is generated, and an empty copy only stood in the generator's way (a generator that refuses to overwrite it, a table in the wrong format, a file that reads as "no known violations"). Upgrade mode proposes deleting an unfilled template it finds.
- Orchestrator: while the baseline is pending, it plans the generator task and starts no Phase 2 work.

### Project changes
- none required
- docs/quality-baseline.md: if it is the unfilled template (added by an earlier init or upgrade) and the project has no generated baseline yet, delete it (optional; the check warns until then)

### Rule changes
- none

## 1.0.9 — 2026-11-29
Commands instead of agent mentions, configurable folders, and no more custom status line.

- Commands: `/cqas:architect`, `/cqas:orchestrator`, `/cqas:review`, `/cqas:learn` (new skills), next to `/cqas:init-project`. Each dispatches the agent of the same name from the main session and relays its stops; the user answers with the same command. `@agent-cqas:…` still works but is no longer the documented interface. `quality-criteria` and `agent-process` are hidden from the `/` menu (`user-invocable: false`); agents still load them.
- Folder layout: `.cqas/config.json` (`{"folders": {"adr": "docs/adr"}}`) maps `adr`, `contracts` and `docs` to the folders a project already uses. The startup check and the ownership hook read it (new `scripts/cqas_layout.py`); the check names the layout in its context line and stops on an invalid file; the hook protects mapped and default paths and lets nobody but the human change the file once it exists. `init-project` detects an existing ADR folder and proposes the mapping, in new, adopt and upgrade mode.
- Upgrade: project lines inside the cQAS block move to a `## Project notes` section instead of being lost; an architect pass that is open during the upgrade (e.g. an adoption at a stop) is kept next to the upgrade pass.
- Removed the `subagentStatusLine` default and `scripts/subagent-statusline.py`: Claude Code removed the setting in 2.1.323 and warned about it at startup. Dispatch descriptions still start with the mode, which the default agent-panel row shows. `install.sh --upgrade` takes the old key out of `settings.json` and removes the unedited script.

### Project changes
- CLAUDE.md block: replaced (commands; folder layout note)
- .cqas/config.json: add if the project keeps cQAS folders elsewhere (upgrade proposes it; optional)
- .claude/settings.json: with mapped folders, the sandbox `denyWrite` paths follow the mapping (added by the user)

### Rule changes
- none

## 1.0.8 — 2026-11-29
cQAS learns from you, per project and per topic, without changing its rules.

- New agent `learner` (`teach`, `edit`, `retire`): the only writer of topic learnings in `docs/learnings/`. It interviews the human in stops and writes an entry only after an explicit yes to the read-back.
- Storage: `docs/learnings/_index.md` (one line per topic) and `docs/learnings/<topic>.md` with frontmatter (name, description, applies-to, scope, review) and entries with origin, boundaries and a counter-example. Templates in `init-project`; format in `shared-files-spec.md`.
- Ownership: `docs/learnings/**` → learner; the hook also denies starting the learner from inside a subagent. `init-project` offers an `ask` rule for learnings writes and adds the path to the sandbox block.
- The orchestrator names relevant topics in each brief; agents load only those, test and survey agents only topics that apply to them. Agents may suggest a learning (`LEARNING?`) but never write one; the reviewer flags stale or contradictory entries.
- Skills are static; learnings are layer 2 and may only add or tighten. Design: `references/skill-layering-and-feedback.md`.

### Project changes
- CLAUDE.md block: replaced (learner; relay its questions)
- docs/learnings/: add `_index.md` and `_template.md` if missing
- .claude/settings.json: optional `ask` rule and sandbox path for `docs/learnings/`, added by the user

### Rule changes
- none

## 1.0.7 — 2026-11-29
File ownership is enforced, not just stated.

- Ownership hook (`scripts/cqas-ownership.py`, map in `hooks/ownership.json`): `PreToolUse` on `Edit`/`Write`/`NotebookEdit` denies writes to an owned file unless the calling agent owns it; the main session owns nothing; `.claude/` and `.cqas/ownership.json` are written by no agent. Projects may add entries in `.cqas/ownership.json`. Missing template files may still be created by `init-project`.
- The same hook denies starting the architect from inside a subagent.
- `init-project` offers sandbox settings (`denyWrite` on the owned paths) for the project's `.claude/settings.json`; README shows the managed-settings version. `upgrade` routes edits to owned files through the architect and the orchestrator.
- `CLAUDE.md` snippet: a denied write to an owned file means ask the owner agent or the user.
- `TESTING.md`: manual checks for a live session. Design: `references/file-ownership-enforcement.md`.

### Project changes
- CLAUDE.md block: replaced (denied writes to owned files)
- .claude/settings.json: sandbox block offered, optional, added by the user

### Rule changes
- none

## 1.0.6 — 2026-11-29
Upgrade path: projects carry a cQAS version stamp, and an `upgrade` mode brings them to a newer release.

- `CLAUDE.md` block has markers with the version stamp (`<!-- cqas:begin 1.0.6 -->` … `<!-- cqas:end -->`); `agent-process` states `cqas-version`.
- Startup check (`hooks/hooks.json`, `scripts/cqas-check.py`): on session start and when the orchestrator or architect starts, compares the stamp with the plugin and the project files with `upgrade/manifest-<version>.json`.
- `/cqas:init-project upgrade`: dry run, then migrates the project files step by step, re-baselines gate-checked rule changes, has the architect write an upgrade ADR, and recommends a review against the new rules.
- Orchestrator and architect check the version at the start of every run; the orchestrator tracks `## Upgrade <version>` in `STATUS.md` and the overhaul triggers. Reviewer: `codebase-review` takes a rule filter; `code-review` tags findings on changed rules.
- `install.sh --upgrade` replaces cQAS files unedited since an earlier release (sha256 per file in the manifests) and lists edited ones; copied installs get the hooks merged into `settings.json`.
- Changelog entries have `### Project changes` and `### Rule changes`, back to 1.0.1. Design: `references/upgrade-path.md`.

### Project changes
- CLAUDE.md block: replaced (now has markers and the version stamp)

### Rule changes
- none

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
