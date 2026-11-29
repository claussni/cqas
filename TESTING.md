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

## Copied install
- [ ] E. `./install.sh --project "$P"` into a fresh repo; `.claude/settings.json` has the hooks with `$CLAUDE_PROJECT_DIR/.claude/...` paths; repeat A, 1 and 5 with bare agent names (`@agent-architect`).
