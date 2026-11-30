# cQAS – Code Quality Agent Setup

A Claude Code plugin for multi-agent coding that produces correct, small, well-structured code, on new projects and on existing codebases. It ships eight agents with narrow contexts, ranked quality rules R1–R16, an explicit escalation process, and templates for the project files the agents share.

**Why.** A single agent with the whole codebase in view writes code that drifts: borders blur, duplicates pile up, tests mirror the implementation, and long contexts lose the middle. cQAS splits the work so that each agent sees only what it needs. The architect fixes borders and contracts with you, module owners build against them, test agents write tests without seeing the code, and an adversarial reviewer tries to break the result. Shared files have exactly one writer, enforced by a hook.

## Install

As a plugin (recommended):
```bash
claude plugin marketplace add claussni/cqas
claude plugin install cqas@cqas-marketplace                  # user scope
claude plugin install cqas@cqas-marketplace --scope project  # this project, shared via .claude/settings.json
```
Then, in each project:
```
> /cqas:init-project new      # fresh repo
> /cqas:init-project adopt    # existing codebase
```

Without the plugin system: `./install.sh --global` (into `~/.claude`) or `./install.sh --project [DIR]`. Commands and agents are then named without the `cqas:` prefix.

The startup hook needs `python3`.

## Update

```bash
claude plugin marketplace update cqas-marketplace
claude plugin update cqas@cqas-marketplace
```
Then, in each project:
```
> /cqas:init-project upgrade
```
A startup check tells you when a project is behind the plugin version; the architect and orchestrator wait until the upgrade is done. The upgrade shows a dry run first, never touches code or tests, and records an upgrade ADR. For copied installs, run `./install.sh --upgrade`, which replaces only cQAS files you haven't edited.

## Commands (skills you run)

| Command | When to use | Modes |
|---|---|---|
| `/cqas:init-project` | Once per project, and after each plugin update. Creates `STATUS.md`, `docs/`, `contracts/`, `adr/` and a `CLAUDE.md` section. | `new` · `adopt` · `upgrade` |
| `/cqas:architect` | Before building anything, and whenever a border or the spec must change. Works in stops: it returns numbered questions, you answer with `/cqas:architect <answers>` or `continue` later. | `design` · `revise` · `adopt` · `spec` |
| `/cqas:orchestrator` | To implement requirements against frozen contracts, or to run adoption phases. For long runs start it as the main agent: `claude --agent cqas:orchestrator`. | implementation, adoption phases, status |
| `/cqas:review` | After a change, before freezing a module map, or to rank the debt of an existing module. Works on any diff, cQAS project or not. | `code-review` · `stress-test` · `codebase-review` |
| `/cqas:learn` | When you want the project to do something differently from now on. Interviews you, then writes a topic learning to `docs/learnings/`. | `teach` · `edit` · `retire` |

Examples:
```
/cqas:architect design this project. Requirements are in docs/requirements.md
/cqas:architect adopt this project
/cqas:architect spec bring docs/requirements.md into docs/spec/
/cqas:orchestrator implement requirement 12
/cqas:orchestrator Phase 1: characterization tests for billing
/cqas:review my last commit
/cqas:learn teach: public methods return Optional, never null
```

## Agents

You start the architect, orchestrator, reviewer and learner through the commands above. The others are dispatched for you.

| Agent | Role | Started by |
|---|---|---|
| `architect` | Module borders, contracts, glossary, layer map, ADRs; recovers them from existing code; sole writer of `docs/spec/`. Never reads implementation code. | you |
| `orchestrator` | Plans tasks, sends one-page briefs to fresh subagents, checks gates, keeps `STATUS.md`, routes failures to the fix, border or spec loop. | you |
| `reviewer` | Adversarial: hunts for faults and proves each with a concrete failure, citing R1–R16. | you, architect, orchestrator |
| `learner` | Only writer of `docs/learnings/`, and only from what you teach it. | you |
| `module-owner` | Implements one task inside one module, against fixed contracts, within a line budget. | orchestrator |
| `test-agent` | Spec tests from contracts and acceptance criteria, without seeing the code; characterization tests for existing code. | orchestrator |
| `doc-agent` | Documents a module from its public surface only; reports what can't be explained from it. | orchestrator |
| `survey-agent` | Read-only survey of one directory or document set, for adoption. | architect |

## Background skills

Loaded by the agents when needed; you don't call them.

- **`quality-criteria`**: the ranked rules R1–R16 and levers for keeping agent-written code small. Also useful for normal coding without the rest of cQAS.
- **`agent-process`**: loops, escalation, context boundaries, file ownership, adoption phases, and the formats of all shared files. The reference docs under `skills/agent-process/references/` are the detailed design.
- **`spec-index`**: how the architect keeps a large specification addressable: one file per module, stable clause IDs, a generated index, and `scripts/cqas-spec.py --check` for clause-to-test mapping.

## Typical flows

- **New project:** `init-project new` → `architect design` (two stops, ends with a reviewer stress test and frozen contracts) → `orchestrator implement …`.
- **Existing project:** `init-project adopt` → `architect adopt` (survey, then three stops) → orchestrator phases: characterization tests, quality baseline, then ratchet module by module.
- **Large spec:** `architect spec` splits it into `docs/spec/<module>.md` with clause IDs; the orchestrator quotes the needed clauses in each brief, tests cite the IDs.

## Configuration and enforcement

- **Folders:** map `adr`, `contracts` or `docs` elsewhere in `.cqas/config.json`, e.g. `{"folders": {"adr": "docs/adr"}}`.
- **File ownership:** a hook denies edits to owned files by any other agent or the main session. It doesn't see shell commands; `/cqas:init-project` offers a sandbox `denyWrite` block to close that gap (strongest in managed settings). See `skills/agent-process/references/file-ownership-enforcement.md`.
- **Gates:** put the checks from `docs/quality-appendix.md` (tests, types, lint, duplication, layer check, security scan) into CI.

## Develop

```bash
claude --plugin-dir .                     # try without installing
claude plugin validate .
python3 -m unittest discover -s tests
```
Each release bumps `version` in `.claude-plugin/plugin.json`, `cqas-version` in `skills/agent-process/SKILL.md` and the stamp in `skills/init-project/templates/CLAUDE.md.snippet`, adds a `CHANGELOG.md` entry and `upgrade/manifest-<version>.json`, then runs `python3 dev/manifest-hashes.py <version>` last. Manual live-session checks are in `TESTING.md`.
