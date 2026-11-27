# cQAS – Code Quality Agent Setup

A Claude Code plugin for multi-agent coding that produces correct, small, well-structured code, on new projects and on existing codebases. Seven agents with narrow contexts, ranked quality rules R1–R16, an explicit escalation process, and templates for the project files the agents share.

## What's inside

```
cqas/
├── .claude-plugin/
│   ├── plugin.json            # plugin manifest (v1.0.0)
│   └── marketplace.json       # makes this repo its own marketplace
├── agents/
│   ├── architect.md           # borders, contracts, ADRs, glossary; recovers existing projects
│   ├── survey-agent.md        # read-only document/code surveys for the architect
│   ├── orchestrator.md        # plans, dispatches, checks gates, keeps STATUS.md
│   ├── module-owner.md        # implements one task in one module
│   ├── test-agent.md          # spec tests; characterization tests for existing code
│   ├── reviewer.md            # code review; border stress test; codebase review
│   └── doc-agent.md           # docs from the public surface only
├── skills/
│   ├── quality-criteria/      # R1–R16 quick reference + full rules, size levers
│   ├── agent-process/         # loops, escalation, boundaries, file formats, adoption
│   └── init-project/          # /cqas:init-project — new or adopt mode; creates the shared files
├── settings.json              # agent-panel rows that show each cQAS agent's mode
├── scripts/subagent-statusline.py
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
Existing files are skipped unless you pass `--force`. Agents are then named without the `cqas:` prefix.

## Use

Two agents lead and dispatch the others: the **architect** and the **orchestrator**. How you start them depends on whether the phase needs a conversation with you:

- **Interactive phases, once per project**: the architect's design (Mode A) and recover (Mode C) phases walk you through decisions step by step. Start them as the lead agent so you can talk to the architect directly:
  ```bash
  claude --agent cqas:architect
  ```
- **Everything else, in a normal session**: call the leads like any other agent, by @-mention or by asking for them. They run, dispatch their own subagents and return one result:
  ```
  @agent-cqas:orchestrator implement requirement 12 against the frozen contracts
  @agent-cqas:architect Mode B: border escalation in STATUS.md, issue 7
  @agent-cqas:reviewer review my last commit
  ```

Nesting needs two levels below your session (lead → worker). That is the Claude Code default; if you lower `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, keep it at 2 or higher. The worker agents have no `Agent` tool, so they never nest further.

Leads run from a normal session return into that session's context. For a long implementation run, `claude --agent cqas:orchestrator` keeps your session small instead. Either way, all state lives in the shared files, so switching costs nothing.

### Green field: fresh start
```bash
claude                                    # in the new repo
> /cqas:init-project new                  # shared files + CLAUDE.md section
> /exit
claude --agent cqas:architect             # once, interactive
> Mode A. Requirements are in docs/requirements.md
```
The architect proposes module cuts, contracts, glossary and layer map. You decide. It asks the reviewer for a stress test and records ADRs. Confirm the hand-off, and the documents are frozen.

Then build in normal sessions:
```
> @agent-cqas:orchestrator implement the acceptance criteria in docs/requirements.md
```

### Brown field: adopting an existing codebase
```bash
claude                                    # in the existing repo
> /cqas:init-project adopt                # also adds the quality baseline and backlog
> /exit
claude --agent cqas:architect             # once, interactive
> Mode C. Recover the project.
```
Read-only survey agents read your docs and code, one directory each. The architect then drafts the map, contracts and glossary, marking every clause by source (`documented`, `observed`, `conflict`, `suspect`). It walks you through the conflicts first and ends with an adoption ADR.

Then continue in normal sessions:
```
> @agent-cqas:orchestrator Phase 1: characterization tests for <module>
> @agent-cqas:orchestrator Phase 3: next ratchet target
```
Before Phase 2, add a script that runs the gates and writes `docs/quality-baseline.md`. From then on, changes may not add violations, and the baseline shrinks with every fix. Modules are adopted one by one; details in the `agent-process` skill.

### Seeing the mode
While cQAS agents run, the agent panel below the prompt shows each one with its mode, for example `cQAS reviewer · B stress test · orders↔billing · 12k tok`. Other agents keep the default row. The plugin ships this as a `subagentStatusLine` default (needs `python3`, plugin install only); your own `subagentStatusLine` setting overrides it.

### Gates
Put the mechanical checks from `docs/quality-appendix.md` into CI: tests, types, lint with the R11 limits, duplication, dependency/layer check with the R16 budget, and a security scan. In adopted projects, compare them against the baseline. The rules work best as failing checks, not prose.

You can also use the pieces on their own. For example, ask for a `cqas:reviewer` review on any diff, or let the `quality-criteria` skill guide normal coding.

## Develop

```bash
claude plugin validate .                    # check manifest and marketplace
claude --plugin-dir .                       # try the plugin without installing it
```
Raise `version` in `.claude-plugin/plugin.json` on every release, because installed users stay on the pinned version until it changes. Record each change in `CHANGELOG.md`.

The reference docs in `skills/*/references/` are the canonical versions. If you keep a copy elsewhere (for example in a claude.ai Project), sync it from here.
