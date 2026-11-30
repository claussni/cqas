# cQAS – Code Quality Agent Setup

A Claude Code plugin for multi-agent coding that produces correct, small, well-structured code, on new projects and on existing codebases. Eight agents with narrow contexts, ranked quality rules R1–R16, an explicit escalation process, and templates for the project files the agents share.

## What's inside

```
cqas/
├── .claude-plugin/
│   ├── plugin.json            # plugin manifest (version)
│   └── marketplace.json       # makes this repo its own marketplace
├── agents/
│   ├── architect.md           # borders, contracts, ADRs, glossary; recovers existing projects
│   ├── survey-agent.md        # read-only document/code surveys for the architect
│   ├── orchestrator.md        # plans, dispatches, checks gates, keeps STATUS.md
│   ├── module-owner.md        # implements one task in one module
│   ├── test-agent.md          # spec tests; characterization tests for existing code
│   ├── reviewer.md            # code review; border stress test; codebase review
│   ├── doc-agent.md           # docs from the public surface only
│   └── learner.md             # turns what you teach into topic learnings, after an interview
├── skills/
│   ├── architect/             # /cqas:architect — dispatches the architect, relays its questions
│   ├── orchestrator/          # /cqas:orchestrator — dispatches the orchestrator
│   ├── review/                # /cqas:review — dispatches the reviewer
│   ├── learn/                 # /cqas:learn — dispatches the learner, relays its interview
│   ├── init-project/          # /cqas:init-project — new, adopt or upgrade mode; creates the shared files
│   ├── spec-index/            # how the architect keeps a large spec addressable (spec mode)
│   ├── quality-criteria/      # R1–R16 quick reference + full rules, size levers (loaded by agents)
│   └── agent-process/         # loops, escalation, boundaries, file formats, adoption (loaded by agents)
├── hooks/
│   ├── hooks.json             # startup check; file-ownership hook
│   └── ownership.json         # which agent owns which project file
├── upgrade/                   # per-release manifests: expected files, changes, file hashes
├── settings.json              # hooks for copied installs
├── scripts/                   # cqas-check.py, cqas-ownership.py, cqas_layout.py, cqas-spec.py
├── tests/                     # python3 -m unittest discover -s tests
├── TESTING.md                 # manual checks that need a live Claude Code session
├── dev/manifest-hashes.py     # release helper: file hashes for the manifest
├── install.sh                 # fallback install without the plugin system
├── CHANGELOG.md
└── README.md
```

Agents load only their own prompt. They read the reference docs under `skills/*/references/` when they need them. The plugin adds about 1,000 tokens of descriptions to each session.

## Install

### As a plugin (recommended)
```bash
claude plugin marketplace add <owner>/<repo>        # or a git URL or local path
claude plugin install cqas@cqas-marketplace                  # global (user scope)
claude plugin install cqas@cqas-marketplace --scope project  # this project only, shared via .claude/settings.json
claude plugin install cqas@cqas-marketplace --scope local    # this project only, just for you
```
Components are namespaced: `cqas:orchestrator`, `cqas:reviewer`, `/cqas:init-project`, and so on.

### Without the plugin system
```bash
./install.sh --global            # copies into ~/.claude
./install.sh --project [DIR]     # copies into DIR/.claude
```
Existing files are skipped unless you pass `--force`. `--upgrade` replaces cQAS files you haven't edited since an earlier release and lists the ones you have. The hooks are merged into the target `settings.json`. Commands and agents are then named without the `cqas:` prefix (`/architect`, agent `architect`).

## Use

Everything runs from a normal `claude` session, through five commands:

| Command | Runs | Modes |
|---|---|---|
| `/cqas:init-project` | the setup itself | `new` · `adopt` · `upgrade` |
| `/cqas:architect` | the architect | `design` a new project · `revise` a border after an escalation · `adopt` an existing codebase · `spec` bring a large specification in, or change it |
| `/cqas:orchestrator` | the orchestrator | implementation runs, adoption phases |
| `/cqas:review` | the reviewer | `code-review` a diff (default) · `stress-test` a module map · `codebase-review` one module as it stands |
| `/cqas:learn` | the learner | `teach` a lesson (default) · `edit` an entry · `retire` an entry |

```
/cqas:architect adopt this project
/cqas:orchestrator implement requirement 12 against the frozen contracts
/cqas:review my last commit
```
Each command dispatches the agent of the same name from your session and relays what it returns. The other agents (module owner, test agent, survey agent, doc agent) are dispatched by the architect and the orchestrator, not by you. Name a mode in the request, or leave it out.

Without a mode, the architect works it out from the repo (an open pass continues; no map yet means `design` or `adopt`) and tells you which it picked.

**The architect works in stops.** Design and recovery need your decisions, so the architect runs to the next decision point and returns a numbered list of questions. Answer them with `/cqas:architect <your answers>` (or just in your next message); the session resumes the architect with them. The open pass is recorded in `docs/architecture.md`, so you can also continue later, in a new session, with `/cqas:architect continue`. The learner interviews you the same way, through `/cqas:learn`.

The agents themselves are still there (`@agent-cqas:architect` works), but the commands are the supported interface. For long implementation runs, start the orchestrator as the main agent, `claude --agent cqas:orchestrator`, to keep your main session's context small.

Leads dispatch their own subagents, two levels below your session. That is the Claude Code default; if you lower `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, keep it at 2 or higher.

### Green field: fresh start
```bash
claude                                    # in the new repo
> /cqas:init-project new                  # shared files + CLAUDE.md section
> /cqas:architect design this project. Requirements are in docs/requirements.md
```
The architect proposes module cuts, contracts, glossary and layer map, in two stops. You decide. It asks the reviewer for a stress test and records ADRs. Confirm the hand-off, and the documents are frozen.

Then build:
```
> /cqas:orchestrator implement the acceptance criteria in docs/requirements.md
```

### Brown field: adopting an existing codebase
```bash
claude                                    # in the existing repo
> /cqas:init-project adopt                # also adds the quality baseline and backlog
> /cqas:architect adopt this project
```
Read-only survey agents read your docs and code, one directory each. The architect then drafts the map, contracts and glossary, marking every clause by source (`documented`, `observed`, `conflict`, `suspect`). Over three stops it asks you about the conflicts first, then the cut, and ends with an adoption ADR.

Then continue:
```
> /cqas:orchestrator Phase 1: characterization tests for <module>
> /cqas:orchestrator Phase 3: next ratchet target
```
Before Phase 2, add a script that runs the gates and writes `docs/quality-baseline.md`. From then on, changes may not add violations, and the baseline shrinks with every fix. Modules are adopted one by one; details in the `agent-process` skill.

### Large specifications
A specification that grows with the project gets ignored if agents read it whole: long contexts lose the middle. cQAS splits it into `docs/spec/<module>.md` (plus `_cross-cutting.md`), gives every clause a stable ID (`[SPEC-billing-12] An Invoice is issued only for a paid Order.`), and lets no agent but the architect open those files:
```
> /cqas:architect spec bring docs/requirements.md into docs/spec/
```
The architect works in two stops (module assignment and conflicts, then the ID map) and changes no requirement without your yes. `scripts/cqas-spec.py` generates `docs/spec-index.md` and `docs/spec-clauses.tsv`. The orchestrator quotes the clauses a task needs, with ID and hash, at the top of the brief; tests cite the IDs; `cqas-spec.py --check` fails on clauses without tests, tests citing unknown or retired IDs, oversized sections and stale generated files. Retired clauses move to `docs/spec/archive/`; IDs are never reused. Test globs and the section cap can be set in `.cqas/config.json` (`"spec": {"tests": ["tests/**"], "cap": 150}`). Design: `skills/agent-process/references/large-spec-handling.md`.

In CI (GitHub Actions, cQAS checked out next to the project):
```yaml
- uses: actions/checkout@v4
- uses: actions/checkout@v4
  with: { repository: <owner>/cqas, path: .cqas-plugin }
- name: cQAS spec check
  run: python3 .cqas-plugin/scripts/cqas-spec.py --check
```

### Seeing the mode
Every dispatch's short description starts with the agent's mode (`stress-test: orders↔billing`, `characterization: transport`), so the agent panel below the prompt shows it in Claude Code's default row. (Until 1.0.8 the plugin shipped a custom `subagentStatusLine`; Claude Code removed that setting in 2.1.323.)

### Project layout
cQAS keeps its shared files in `adr/`, `contracts/` and `docs/` by default. A project that already keeps them elsewhere maps the folders in `.cqas/config.json`:
```json
{"folders": {"adr": "docs/adr"}}
```
Keys are `adr`, `contracts` and `docs`; values are folders inside the project. The startup check, the ownership hook and the agents then use the mapped folders (the check's context line names them, e.g. `folders: adr/ → docs/adr/`). `/cqas:init-project` offers the file when it finds an existing ADR folder. Like `.claude/`, no agent may change it once it exists; edit it by hand, and move the files in the same commit.

### Upgrading a project
Each project records the cQAS version it was set up with, as a stamp in its `CLAUDE.md` block (`<!-- cqas:begin 1.0.6 -->`). After you update the plugin:
```
> /cqas:init-project upgrade
```
It shows a dry run first, and writes nothing until you say yes. It then replaces the cQAS block, adds missing files and sections without touching existing content, re-baselines the gates for changed rules, and has the architect record an upgrade ADR. It never changes code or tests. A review of the code against the new rules is recommended afterwards, one `codebase-review` per module. It becomes required for a module only when working in it shows the need (`references/upgrade-path.md`).

**Startup check.** A hook runs `scripts/cqas-check.py` when a session starts, and again when the orchestrator or architect starts. In a cQAS project it compares the stamp with the plugin version and checks the expected files. If the project needs the upgrade, you see a one-line message, and the orchestrator and architect wait until it is done. Projects without a cQAS block are skipped at once. The script needs `python3`.

### Teaching cQAS
The cQAS rules change only with releases. What you want this project to do differently goes into **topic learnings** in `docs/learnings/`, for example *Java coding* or *Review severity*. Only the learner writes them, and only from what you tell it:
```
> /cqas:learn teach: public methods return Optional, never null
```
It interviews you in stops: it restates the lesson, asks for the case behind it, when it applies and when it doesn't, which topic and roles it belongs to, and a review date, and it checks for conflicts with the rules, contracts and other learnings. It writes the entry only after you confirm the read-back. `edit` and `retire` work the same way. The orchestrator names the relevant topics in each task brief, and agents load only those. Other agents may suggest a lesson ("this keeps recurring — teach it?"); they never write one. Learnings may tighten the rules, never weaken them. Design: `skills/agent-process/references/skill-layering-and-feedback.md`.

### File ownership
Every shared file has one writer: the architect owns `docs/architecture.md`, `docs/glossary.md`, `docs/spec/`, `contracts/` and `adr/`; the orchestrator owns `STATUS.md`; the learner owns `docs/learnings/`. A plugin hook enforces this. It denies `Edit`/`Write` on an owned file to every other agent and to the main session, and it denies starting the architect or the learner from inside another agent. Nobody but you writes `.claude/` in a cQAS project. When Claude is denied, it asks the owner agent or asks you to make the edit. A project can add entries in `.cqas/ownership.json`, but can't remove any. Folders moved in `.cqas/config.json` are protected at both places, the default and the mapped one.

The hook doesn't see shell commands. To close that gap, turn on the sandbox with the owned paths in `denyWrite`; `/cqas:init-project` offers the block for `.claude/settings.json`. The escape hatches hold firmly only in **managed settings**, because an agent could in principle edit project settings:
```json
{
  "sandbox": {
    "enabled": true,
    "allowUnsandboxedCommands": false,
    "failIfUnavailable": true,
    "filesystem": {
      "denyWrite": ["./contracts/**", "./adr/**", "./docs/architecture.md", "./docs/glossary.md", "./STATUS.md", "./docs/learnings/**", "./docs/spec/**", "./.cqas/**"]
    }
  }
}
```
With folders moved in `.cqas/config.json`, list the mapped paths here (e.g. `./docs/adr/**`). The hook is built from the Claude Code docs and is not yet tested in a live session; see `TESTING.md`.

### Gates
Put the mechanical checks from `docs/quality-appendix.md` into CI: tests, types, lint with the R11 limits, duplication, dependency/layer check with the R16 budget, and a security scan. In adopted projects, compare them against the baseline. The rules work best as failing checks, not prose.

You can also use the pieces on their own. For example, run `/cqas:review` on any diff, or let the `quality-criteria` skill guide normal coding.

## Develop

```bash
claude plugin validate .                    # check manifest and marketplace
claude --plugin-dir .                       # try the plugin without installing it
```
Raise `version` in `.claude-plugin/plugin.json` on every release, because installed users stay on the pinned version until it changes. Each release also needs:
- `cqas-version` in `skills/agent-process/SKILL.md` and the stamp in `skills/init-project/templates/CLAUDE.md.snippet`, both set to the new version
- a `CHANGELOG.md` entry with `### Project changes` and `### Rule changes`
- `upgrade/manifest-<version>.json`, with `changes` mirroring those subsections; then `python3 dev/manifest-hashes.py <version>` as the last step before the release commit
- `python3 -m unittest discover -s tests`

The reference docs in `skills/*/references/` are the canonical versions. If you keep a copy elsewhere (for example in a claude.ai Project), sync it from here.
