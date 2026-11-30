# Enforcing file ownership between agents

## Problem
cQAS has a one-writer-per-file rule (`agent-process-and-escalation.md`, File ownership): the architect owns contracts, ADRs, the subsystem map, glossary and the specification (`docs/spec/`); the orchestrator owns STATUS.md; the test agent owns spec-derived tests; the learner owns the learnings. Prompts state the rule, but prompts are soft. Subagent frontmatter restricts tools only by name, not by path, and most writers need `Edit`/`Write` anyway. So the rule must be enforced outside the agents.

## Mechanism (Claude Code features, from the docs; not yet tested by us)

### 1. Ownership hook for the file tools
- A `PreToolUse` hook on `Edit|Write|NotebookEdit` reads `tool_input.file_path` and the common input field `agent_type`.
- Hooks from settings files, managed settings and **plugins** fire for tool calls inside subagents, and their input carries `agent_id` and `agent_type` identifying the subagent. So one plugin-level hook (`hooks/hooks.json`) covers every agent; no per-project agent copies are needed.
- The hook looks the path up in an ownership map (glob → owning agent type) and returns `permissionDecision: "deny"` with a reason if the caller is not the owner. Paths with no entry fall through to the normal permission flow.
- `agent_type` is absent in the main session unless it was started with `--agent`. Policy: the main session is treated as "not an owner" for owned paths, so the human edits those files directly, or through the owning agent.
- Exit code 0 with no output means "no decision", so the owner's writes still go through the permission rules (for learnings: an `ask` rule, so the user sees and confirms each entry).

### 2. Sandbox for Bash
- File-tool hooks do not see what a shell command writes. The sandbox does: its write restrictions are enforced by the OS on shell commands and all their child processes, and subagents run under the parent session's sandbox.
- Add every owned path to `sandbox.filesystem.denyWrite`. No agent then writes owned files from Bash; owners write only through `Edit`/`Write`, where the hook applies.
- Close the escape hatches: `allowUnsandboxedCommands: false` (ignores `dangerouslyDisableSandbox` retries and repository-level loosening such as `excludedCommands`), `failIfUnavailable: true`. These hold firmly only in **managed settings**; in project settings an agent could in principle edit them.

### 3. Protect the enforcement itself
- The hook script, the ownership map and the settings that register them must not be writable by agents. Shipping them in the plugin keeps them outside the repo. Generated files (`docs/helpers.md`, `docs/spec-index.md`, `docs/spec-clauses.tsv`) stay outside the owned paths on purpose, so a `denyWrite` on `docs/spec/**` doesn't block their generator. Sandbox protected paths already include `.claude` settings and `.mcp.json`; the ownership hook also denies file-tool edits to `.claude/**`, the ownership map and the folder layout (`.cqas/config.json`; created once by `init-project`, then edited only by the human). Folders a project maps elsewhere are protected at the mapped and the default path, so a mapping can only add protection.
- Hooks and MCP servers run outside the sandbox, so the hook script must be trusted code.

### 4. Who may start an owner
- The orchestrator has the `Agent` tool and could dispatch an owner (say the learner or architect) with a brief that asks for unwanted edits. The same hook, matched on `Agent`, can deny spawning owner types from inside a subagent (`agent_type` present), so only the human's main session starts the architect or learner. For the learner this is cheap insurance; for the architect it matches the existing rule that the orchestrator never dispatches it.

### 5. Git as backstop
- Every owned file is in git, so changes are diffs. Optional: CODEOWNERS plus branch protection on owned paths for shared repositories, and a CI check that changes to owned paths only appear in commits made from owner sessions (via a commit trailer). The CI check is weak alone (trailers can be forged); its value is catching mistakes.

## Alternative for learnings: keep them out of reach entirely
Store learnings outside the working directory (shared folder or separate repo). Sandboxed Bash cannot write there by default. The learner writes through a small MCP server whose write tool the hook allows only for `agent_type == learner`; other agents get read access only. MCP servers run outside the sandbox, so the server itself is trusted code.

## Remaining gaps
- **Bypass mode.** In `bypassPermissions` mode, ask rules and unsandboxed retries behave differently; the hook's explicit deny should still hold, but this needs a test.
- **Exact `agent_type` value for plugin agents** (`learner` vs. `cqas:learner`) is not confirmed; the map must match it.
- **Human-typed `!` shell commands** run unsandboxed. That is the human, so acceptable.
- **Hard boundary.** The docs call the sandbox a strong risk reduction, not a complete isolation boundary. For a hard boundary, run Claude Code in a container or VM.

## To test
1. Plugin hook fires inside a plugin subagent and sees `agent_type`; record the exact value.
2. Non-owner `Edit` on an owned path is denied; owner's `Edit` gets the `ask` prompt.
3. `echo x >> docs/learnings/java.md` from Bash in a subagent fails under the sandbox.
4. `dangerouslyDisableSandbox` retry is ignored with `allowUnsandboxedCommands: false`.
5. Spawning the learner from the orchestrator is denied.
6. Behaviour of 2–5 in `bypassPermissions` and `dontAsk` modes.

## Sources
- Hooks (common input, `agent_type`, subagent tool calls, PreToolUse deny): https://code.claude.com/docs/en/hooks
- Subagents (tools by name only, plugin subagents ignore frontmatter hooks): https://code.claude.com/docs/en/sub-agents
- Sandboxing (Bash and child processes, subagents share the sandbox, `denyWrite`, escape hatches, managed settings): https://code.claude.com/docs/en/sandboxing
