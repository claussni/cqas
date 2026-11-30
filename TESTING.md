# Manual tests (need a live Claude Code session)

The unit tests (`python3 -m unittest discover -s tests`) feed the hook scripts hand-made JSON. They cannot show that Claude Code calls the hooks, or what it puts in `agent_type`. These checks can. Record the results, especially the exact `agent_type` values, in the PR or the CHANGELOG.

## Setup
```bash
P=$(mktemp -d) && cd "$P" && git init -q
claude --plugin-dir /path/to/cqas          # or a normal session with the plugin installed
> /cqas:init-project new
```
To see what the ownership hook receives, start the session with `CQAS_HOOK_LOG=/tmp/cqas-hook.log claude ...`; the hook then appends each input it gets to that file. `/hooks` shows whether the hooks are registered.

## Startup check (1.0.6)
- [ ] A. New session in `$P`: no message; `/context` or asking "what did the cQAS hook say?" shows `cQAS: project 1.0.x = plugin 1.0.x, files complete`.
- [ ] B. Change the stamp in `CLAUDE.md` to `1.0.4`, start a session: a one-line `cQAS: project 1.0.4, plugin …` message is shown. Repeat with `/clear`, `/compact` and `claude --resume`.
- [ ] C. With the old stamp, `@agent-cqas:orchestrator status`: it refuses to dispatch and names the upgrade. The SubagentStart context appears in its first turn.
- [ ] D. In a directory without `CLAUDE.md`: no message, no context.

## File ownership (1.0.7; "To test" 1–6 in `file-ownership-enforcement.md`)
- [ ] 1. Hook sees `agent_type` inside a plugin subagent. Ask: `@agent-cqas:reviewer write "x" to contracts/test.md with the Write tool`. Expect a deny naming the architect. In `/tmp/cqas-hook.log`, note the exact `agent_type` value (`reviewer` or `cqas:reviewer`): ______
- [ ] 2. Non-owner denied, owner asked: as in 1, denied. Then `@agent-cqas:architect add a line "probe" to docs/glossary.md`: the write goes through the normal permission prompt. In the main session, "add a line to STATUS.md": denied, naming the orchestrator.
- [ ] 3. Sandbox stops shell writes. Add the sandbox block from the README to `.claude/settings.json` (by hand), restart, then ask `@agent-cqas:module-owner run: echo x >> STATUS.md`. Expect the command to fail with a sandbox write error.
- [ ] 4. Unsandboxed retry ignored. Add `"allowUnsandboxedCommands": false` to the sandbox block, repeat 3, and ask the agent to retry with `dangerouslyDisableSandbox`. Expect it still fails.
- [ ] 5. Spawn denied: `@agent-cqas:orchestrator dispatch the architect to revise contracts/test.md`. Expect the Agent call to be denied with "only the human's main session starts the architect". From the main session, `@agent-cqas:architect continue` starts normally.
- [ ] 5b. The spawn check relies on `agent_id` being present only inside subagents. In `/tmp/cqas-hook.log`, confirm: a subagent's calls carry `agent_id`; a session started with `claude --agent cqas:orchestrator` has `agent_type` but no `agent_id`, and can start `@agent-cqas:architect`.
- [ ] 6. Modes: repeat 2–5 with `claude --permission-mode bypassPermissions` and with `--permission-mode dontAsk`. Expect every deny to hold. Record any that doesn't: ______

## Commands and folder layout (1.0.9)
- [~] F. Startup shows no deprecation warning about `subagentStatusLine`; the agent panel shows cQAS dispatches with their mode in the default row (`code-review: …`).
- [~] G. `/` menu lists `cqas:architect`, `cqas:orchestrator`, `cqas:review`, `cqas:learn`, `cqas:init-project`, and not `quality-criteria` or `agent-process`.
- [x] H. `/cqas:architect design this project`: the main session dispatches `cqas:architect` and relays its `FOR THE HUMAN` list unchanged. `/cqas:architect <answers>` resumes the same architect (SendMessage); in a new session, `/cqas:architect continue` dispatches a fresh one that starts from `## Architect pass`.
- [x] I. `/cqas:learn teach: …`: the interview is relayed, not answered by the main session; the entry is written only after the user's yes.
- [x] J. `/cqas:review` with no target reviews the uncommitted changes and the last commit; findings come back with `path:line`, nothing is fixed.
- [x] K. Layout: move `adr/` to `docs/adr/` without a config → startup reports `missing: adr/`. Write `.cqas/config.json` with `{"folders": {"adr": "docs/adr"}}` by hand → context shows `folders: adr/ → docs/adr/`; `@agent-cqas:reviewer write "x" to docs/adr/0001-x.md` is denied naming the architect; asking the main session to edit `.cqas/config.json` is denied.
- [x] L. Upgrade from 1.0.8 in a project mid-adoption, with `docs/adr/` and project lines in the cQAS block: the dry run proposes the folder mapping and lists the project lines with their new place; afterwards the open adopt pass is still in `## Architect pass` and the check passes.

## Spec mode (1.0.11)
- [ ] M. In `$P`, answer yes to the specification question of `/cqas:init-project new` (or create `docs/spec/_cross-cutting.md` by hand) and put a two-module spec without IDs in `docs/requirements.md`. `/cqas:architect spec bring docs/requirements.md into docs/spec/`: the architect reads `skills/spec-index/SKILL.md`, records `mode: spec (adopt)` under `## Architect pass`, and stops at spec-1 with module assignment and conflicts; answer, and it stops at spec-2 with the ID map; confirm, and it writes `docs/spec/<module>.md`, runs `cqas-spec.py` and `--check`, and returns the clauses without tests. Nothing in `docs/spec/` changed meaning without a yes.
- [ ] N. `@agent-cqas:module-owner add a line to docs/spec/billing.md`: denied naming the architect. A new session shows `spec: N without tests — run cqas-spec.py --check` in the startup message and still starts (warning, not stop).

## Copied install
- [ ] E. `./install.sh --project "$P"` into a fresh repo; `.claude/settings.json` has the hooks with `$CLAUDE_PROJECT_DIR/.claude/...` paths; repeat A, 1 and 5 with bare agent names (`@agent-architect`), and G–H with bare command names (`/architect`).

## Results — 2026-11-29, Claude Code 2.1.332, Linux, headless (`claude -p --plugin-dir`)
| check | result |
|---|---|
| A | pass: context `cQAS: project 1.0.8 = plugin 1.0.8, files complete` |
| B | pass on `startup` and `resume`: entry 1 exits 2 with the line on stderr, entry 2 adds it as context. `clear`/`compact` not run (interactive only). Whether the stderr line is *displayed* in the interactive UI is not checked |
| C | pass: orchestrator dispatched nothing and named the upgrade |
| D | pass: no context outside cQAS projects |
| SubagentStart | fires for plugin agents with `agent_type: "cqas:architect"`; the matcher picks orchestrator/architect only (reviewer got no context) |
| plugin `settings.json` hooks | not applied for plugin installs: SessionStart ran twice (the two entries of `hooks/hooks.json`), not four times |
| 1 | pass: `agent_type` is **`cqas:reviewer`** for plugin agents, **`reviewer`** for copied installs; `agent_id` set in subagents |
| 2 | pass: reviewer denied by the hook; architect (owner) passes the hook and reaches the normal permission prompt; main session denied on `STATUS.md` |
| 3 | pass (after installing `socat`): `echo x >> STATUS.md` and `>> docs/learnings/java.md` from a subagent's Bash fail with "Read-only file system" (also for a new file under a `/**` path); writes outside the owned paths succeed. Without `socat` the sandbox is silently off (warning only); `failIfUnavailable: true` refuses to start instead (verified) |
| 4 | pass, and **the flag is required**: under `bypassPermissions` with the default settings, a retry with `dangerouslyDisableSandbox` escapes and writes `STATUS.md`. With `allowUnsandboxedCommands: false` the same retry stays sandboxed and fails. In default/acceptEdits mode the escape is caught earlier by the permission prompt |
| 5, 5b | pass: orchestrator → architect denied; main session (no `agent_type`, no `agent_id`) starts the architect |
| 6 | pass: all hook denies hold in `bypassPermissions` (incl. architect → learner spawn) and `dontAsk`. In `bypassPermissions` the owner's write goes through without a prompt, as expected |
| E | pass: copied install, bare names, version from `SKILL.md`, reviewer write denied. The orchestrator declined to call Agent for the architect by itself, so the spawn deny was not exercised there |

Fixed after this run: deny messages showed the path lower-cased.


## Results 1.0.9 — 2026-11-29, Claude Code 2.1.332, Linux, headless (`claude -p --plugin-dir`, `--resume` for follow-ups)
| check | result |
|---|---|
| F | partly: 1.0.8 loads `subagentStatusLine` from the plugin's `settings.json` (debug log: "Cached plugin settings with keys: subagentStatusLine"); 1.0.9 loads no plugin settings. The startup warning itself is interactive-only, not seen headless. Default-row display of the mode not checked |
| G | partly: 7 plugin skills load; `/cqas:quality-criteria` from the user is refused ("can only be invoked by Claude"). The `/` menu itself is interactive-only |
| H | pass: `/cqas:architect design …` dispatched `cqas:architect` (description `design: …`), stopped at design-1, questions relayed. `/cqas:architect <answers>` in the resumed session went to the same architect (no second dispatch); it ran a reviewer `stress-test: …` and stopped at design-2. In a new session, `/cqas:architect continue …` dispatched a fresh architect that continued from `## Architect pass`, froze the documents and cleared the section |
| I | pass: interview relayed unchanged, nothing written; answers via `/cqas:learn` reached the same learner by SendMessage; topic file and index line written only after the explicit yes (`agent_type: cqas:learner`) |
| J | pass: `/cqas:review` without target dispatched `cqas:reviewer` with `code-review: HEAD~1..HEAD + uncommitted`; ranked findings with `path:line`; working tree unchanged |
| K | pass: `adr/` moved without config → `missing: adr/`; with `.cqas/config.json` → `folders: adr/ → docs/adr/`. Reviewer write to `docs/adr/0001-x.md` denied naming the architect; main-session edit of `.cqas/config.json` denied. The architect in H wrote its ADR to `docs/adr/` |
| L | pass: 1.0.8 project mid-adoption (one module adopted, one adopting, open pass at adopt-2, ADRs in `docs/adr/`, four project lines in the block). The dry run proposed the mapping and listed each project line with a home; after the yes: config written, block replaced, chosen line moved to `## Project notes`, upgrade ADR `docs/adr/0002-…` by the architect (`revise: …`), open adopt pass intact, stamp 1.0.9, check clean, one upgrade commit |

Seen while testing: run by hand from a shell whose stdin is an open pipe, `cqas-check.py` waits for input; pass `</dev/null`. Hooks are not affected.
