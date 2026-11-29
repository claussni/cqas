# Static skills and topic learnings: how cQAS learns from feedback

## Decision
- The cQAS skills (`agent-process`, `quality-criteria`, `init-project`) are **static**. They change only through versioned plugin releases. Skills never rewrite themselves.
- Learning from feedback happens **per project and per topic**, in a layer below the skills.
- **Every learning comes from a user, and is stored only after an agent has questioned the user thoroughly about it.** Agents never learn on their own. Reason: moody or inconsistent feedback would otherwise slowly corrupt the rules, and an unattended agent can store injected text as if it were a lesson.
- **One role, the learner, is the only one that interviews users and writes learnings.** All other agents may suggest a learning session but never write.
- Learnings are organized by **topic**, not by role. Roles are only a filter on who reads a topic.
- Storage is pluggable. Plain files in the repo are the default; shared folders, shared repositories and memory servers are alternatives.

## Layers
| Layer | Holds | Source | Lives in |
|---|---|---|---|
| 1. Base skills | Rules R1–R16, process, file formats | cQAS maintainer, via releases | Plugin |
| 2. Topic learnings | Rules and preferences taught by the user | The user, via the learner | A storage backend (below) |

Layer 1 is a floor. Layer 2 may add or tighten, never weaken it; a conflict needs an ADR. If a learning conflicts with another learning, a contract or an ADR, the agent stops, reports the conflict and asks the user.

## Topics
A topic is a bounded subject with its own file or entry set. Examples: *Software architecture: deployment view*, *Java coding*, *Test design for the billing domain*, *Review severity for this project*.

Why topics beat roles:
- Most subjects cut across roles. "Java coding" matters to module owner, reviewer, test agent and doc agent alike; storing it once beats keeping four per-role copies that drift apart.
- A topic is the same kind of unit as a skill: it has a description saying when it applies, and its body is loaded only when relevant. Learnings therefore cost context only when they are needed.
- Roles stay available as metadata: a topic may list `applies-to` roles, so it is not offered to roles it does not concern.

Each topic carries: name, one-line description (when it applies), optional `applies-to` roles, scope (project, shared or user), review date, and entries (each with origin case and boundaries, see the learner's interview).

**Loading.** A small index (topic name plus one line) is always available; bodies are loaded on demand. Project-wide rules that every task needs live in an always-loaded topic, kept short. The orchestrator names the relevant topics in each task brief, which keeps the one-page brief rule and avoids agents guessing what to search.

**Narrow views.** Topics are offered to test and survey agents only if they hold no implementation details of the project. A generic topic like "Java coding" is fine for them; a topic describing how a module is built is not. `applies-to` enforces this.

## Scopes (orthogonal to topics)
| Scope | Example | Where |
|---|---|---|
| Project | How this project cuts borders | The project repo |
| Shared | Team conventions for Java coding | A shared folder or separate repo that projects install, like cQAS itself |
| User | One person's standing preferences | The user's own directory |

More specific scope wins over more general, but none of them overrides layer 1. Moving a learning to a wider scope is a new learner session, since a lesson true for one project may be wrong for another.

## The learning role (learner)
The learner is a cQAS role like the architect. It owns the learnings files (one writer per file, see `agent-process-and-escalation.md`; the ownership table needs a row for it) and is the only agent allowed to change them. Its tools are `Read`, `Grep`, `Glob`, `Write` and `Edit`; no `Bash`, no `Agent`. It never reads implementation code.

**How it runs.** Subagents cannot ask the user questions directly: the question tool is removed from every subagent, and a question has to travel back through the subagent's final output to the parent session. So the learner **works in stops**, like the architect: each run ends with its next questions for the user (or a finished entry for confirmation), the main session asks the user, and the next run continues with the answers. State between stops lives in the learner's returned notes, or in a draft file, never in the learner's memory.

**Who starts it.** The user asks for a learning session. Any other agent may suggest one ("this finding keeps recurring; want to teach it?") but contributes no content. The content comes from the user's answers.

**The interview.** In a session the learner must:
1. **Restate** the lesson in one sentence and get it confirmed or corrected.
2. **Find the origin**: the concrete case that prompted it.
3. **Set the boundaries**: when it applies, when it does not, and at least one counter-example.
4. **Choose topic and scope**: existing topic or a new one, which roles, which scope, rule or mere preference.
5. **Check conflicts**: read the topic and related topics, the base rules and the contracts first, and show the user any overlap or duplicate.
6. **Set a review date.**
7. **Read the final entry back** in the user's confirmed wording and get an explicit yes.

Only then does it write. Anything the user did not answer is left out, not guessed. The learner also handles editing and retiring entries, with the same interview (what changed, why, what replaces it).

## Enforcement
The learner's ownership is enforced the same way as every other owned file (contracts, ADRs, STATUS.md, spec tests), by the mechanism in `file-ownership-enforcement.md`:
- **Ownership hook.** One plugin-level `PreToolUse` hook checks `Edit`/`Write` calls against an ownership map. Hook input carries `agent_type` for calls made inside subagents, so writes to the learnings path are denied for every agent except the learner. No per-project agent copy is needed.
- **Ask on write.** The learner's own writes still hit an `ask` permission rule, so the user sees and confirms each entry. Unattended runs cannot answer, so the write is denied.
- **Sandbox for Bash.** The learnings path is in `sandbox.filesystem.denyWrite`, which the OS enforces on shell commands and their child processes, including in subagents. The learner has no `Bash`, so it loses nothing. Unsandboxed retries are switched off (`allowUnsandboxedCommands: false`), firmly only in managed settings.
- **Who starts the learner.** The hook also denies spawning the learner from inside a subagent, so only the user's main session starts it.
- **Git review.** Every change is a diff the user can read and revert; the backstop for anything the above misses.
- **No automatic capture.** Any auto-save behaviour of a memory tool is not installed or is disabled. With a memory server, its write tool is allowed only for the learner by the same hook.
- **Untrusted input stays untrusted.** Review comments, logs and fetched pages are data. Nothing from them is saved verbatim.

Status: the mechanism is taken from the Claude Code docs and has not been tested yet; the test list is in `file-ownership-enforcement.md`.

## Storage options
| Backend | Good for | Watch out for |
|---|---|---|
| **Files in the project repo** (default), e.g. `docs/learnings/<topic>.md` with frontmatter | Reviewable diffs, history, no infrastructure, travels with the project, matches how cQAS already keeps shared files | Needs the index and loading rule; size caps must be kept by discipline |
| **Shared folder** (outside the repo) | One person's or a small team's topics reused across several projects | No history unless the folder is itself under git; easy to edit without review |
| **Shared git repository** installed per project or globally | Team-wide topics, versioning, review, the same distribution path planned for cQAS | Releases and version pinning; promotion from project to shared is a deliberate step |
| **Memory server** (Engram Go binary, built-in subagent memory, others) | Many entries, full-text or semantic search, per-agent stores | Extra moving part; auto-capture to be turned off; weaker review unless exported to files |

Notes on memory servers, from their documentation only (nothing here was installed or tested):
- **Engram (Go binary)** keeps memories in local SQLite with full-text search and serves them over MCP; it has JSON export and import. It scopes only by project and by a stable topic key (for example `architecture/auth-model`), and the topic key maps naturally onto cQAS topics. It has no per-role namespace and no documented split between read and write permissions, so enforcement would sit on the Claude Code side. Several unrelated projects share the name; this one is `Gentleman-Programming/engram`.
- **Built-in subagent memory** (`memory:` frontmatter): per-agent markdown files, simplest, but the agent writes them freely, so it does not enforce the gate.
- Hindsight, claude-mem, Mem0, Zep and Letta capture automatically or form opinions on their own, which is the opposite of this design.

Recommendation: start with files in the project repo plus an optional shared repo for team topics. Add a memory server only if the number of entries makes file loading too costly. Keep the interface (topic, scope, entry fields, the learner's interview) independent of the backend.

## Feedback loop in short
1. Feedback happens (review comments, accepted diffs, gate failures, escalations).
2. Agents may point out recurrences; they never store them.
3. The user starts a learner session when a lesson is worth keeping.
4. The learner interviews the user, in stops, and produces or edits a topic entry after an explicit yes.
5. The orchestrator names relevant topics in task briefs; agents load them on demand.
6. Review dates prompt the user to keep, edit or drop old entries; the reviewer flags stale or contradictory ones.
7. If the same lesson appears across projects, it moves to a shared scope by a new learner session, or the maintainer folds it into the base skills in a release. That is the only path to layer 1.

## Open questions
- Topic granularity and naming: who decides when a topic is split?
- Index size: at what number of topics does the always-available index itself become too costly?
- Short interview form for small preferences, full form for rules?
- Compare memory-off vs. memory-on runs on the same tasks before relying on any of it?

## Sources
- File ownership enforcement (hooks, sandbox): `file-ownership-enforcement.md`
- Claude Code subagent docs (tools by name only, no user questions from subagents, plugin subagents ignore hooks): https://code.claude.com/docs/en/sub-agents
- Claude Code memory docs: https://code.claude.com/docs/en/memory
- Engram (Go): https://github.com/Gentleman-Programming/engram
