# Keeping subagent contexts small: where to draw agent borders

## Core insight
Context size is driven less by the number of agents than by how much each agent must read to do its task correctly. That makes agent borders the same problem as module borders: high cohesion, low coupling, narrow interfaces. Small modules (see `agent-code-size-levers.md` in the quality-criteria skill) are what make small contexts possible.

## Default: split by domain concept (vertical slices)
- One agent owns one module or bounded context.
- It sees that module's implementation; other modules only via signatures and contracts.
- Splitting primarily by aspect (implementation / tests / docs) backfires: each aspect agent needs the same domain understanding, so context is paid for several times and handoffs lose information.

## Exception: aspect agents with a strictly narrower view
An aspect split pays off only when the aspect agent sees *less*:
- **Test agent**: works from spec and interface only, never the implementation. The smaller context is the point, since it doesn't share the implementer's blind spots.
- **Reviewer / doc agent**: works from the public surface only. Failing to explain or document the module from there means the interface is wrong.

If an aspect agent needs the full implementation context, fold it back into the domain agent.

**One deliberate exception: survey agents.** When adopting an existing project, survey agents read implementation code, sometimes across what will become several modules, because no contracts exist yet to read instead. This is acceptable because they are read-only, write nothing, have one narrow scope each, and are discarded after a one-page return. Their returns go to the architect agent, which never reads the code itself. The same reasoning covers the reviewer's codebase-review mode, which reads one whole module as it stands.

## Tests for a good border
- The task brief fits on about one page.
- The agent can finish without reading another module's implementation.
- Its output can be checked on its own (tests, types, contract).
- Agents rarely need to talk to each other. Heavy cross-agent communication means the cut is wrong, like coupling between modules.

## Context hygiene in practice
- **Contract first**: the orchestrator settles interfaces before dispatching; subagents build against fixed contracts and don't negotiate.
- **Orchestrator holds the plan, not the code**: task status and interfaces, no implementations.
- **Compressed returns**: subagents hand back diff, short summary and open issues, never their working transcript.
- **Short-lived, task-scoped agents**: a fresh agent per task, not long-running role agents that accumulate history.
- **Handoffs through files**: specs, contracts and status notes live in the repo, not in conversation history.

## Specialization
Specialize by scope, not persona. "Frontend expert" adds little; "owns `billing/`, sees `orders/` only through its API" adds a lot. Past a point, more agents mostly add coordination overhead to the orchestrator.

## Roles and scopes
The software-team analogy holds for the org chart (ownership by subsystem), not for job titles. Agents have no tenure, so expert knowledge lives in documents, not in long-running agents.

- **Architect agent**: draws borders, writes contracts, ADRs and the glossary together with the human; works from summaries, the generated dependency graph and public signatures, never implementations (`agents/architect.md`).
- **Survey agent**: read-only; reads one scope of an existing project's documents or code and reports facts with evidence to the architect; never proposes designs (`agents/survey-agent.md`).
- **Orchestrator**: holds the plan, task status and interfaces; dispatches work against fixed contracts.
- **Module owner**: implements one subsystem, seeing others only through their interfaces.
- **Test agent**: writes tests from spec and interface only, never the implementation. In existing projects it can also pin current behaviour (characterization mode).
- **Adversarial reviewer**: hunts for faults in finished work rather than approving it; also stress-tests borders and, in existing projects, ranks a module's structural debt.
- **Doc agent**: documents from the public surface; trouble doing so flags a weak interface.
- **Requirements owner**: defines "done" and acceptance criteria — usually the human.
- **Mechanical gatekeepers**: types, tests, linters and CI — deterministic checks that never just agree.
- **Institutional memory**: specs, ADRs and CLAUDE.md files that carry decisions across tasks.
- **Escalation channel**: an explicit way for any agent to report "blocked, the contract doesn't fit" instead of quietly working around it.

### Defining the boundaries
Boundary-setting precedes all roles above and is done by an **architect / domain-modeling** phase: the architect agent together with the human. The human supplies domain knowledge and priorities; the agent proposes cuts and argues tradeoffs (cohesion, narrow interfaces, where coupling hurts). The output is documents — subsystem map, interface contracts, ADRs — which feed the orchestrator and institutional memory. This is not the orchestrator's job: redrawing borders mid-execution means renegotiating contracts mid-task. The adversarial reviewer can stress-test the proposed cut: which borders will need heavy cross-talk?

For an existing project, the same phase runs backwards: the architect recovers the borders from existing documents and survey returns, before the orchestrator starts (`existing-project-adoption.md`).

## Layers and core modules
Some modules form a runtime that all others build on (core types, persistence, messaging, config, error model). They differ from helpers:
- **Helpers** are optional reuse; their problem is *findability* → helper index.
- **Core modules** are a mandatory foundation; their problem is *dependency rules* → layer map, enforced in CI.

Who decides what:
- **Architect** decides that a core layer exists, its contents, its contracts and the allowed dependency directions (core depends on nothing above it; domain modules may use core but not each other's internals). Recorded as layers in the subsystem map plus an ADR.
- **Orchestrator** does not decide who may use core — the layer rules settle that. It decides which tasks touch core, and includes core contracts in every brief by default.
- **Module owner** writes core like any module, but any change to a core *contract* is a border-loop matter, because it ripples into every module.
- **Reviewer and test agent** hold core to a higher bar: core must be the most stable, most tested part.
- **CI** enforces layers with a dependency checker (import-linter, dependency-cruiser, ArchUnit or similar); a wrong-direction import fails the build.

No separate core index: the core contracts *are* the index. If agents can't find a core capability, that's a findability issue in the contract docs, which the doc agent reports.

Cost to watch: core contracts appear in every brief, so every line of core surface is paid in every task's context. Keep that surface deliberately small and treat its growth as a warning sign.

## Top three
1. Agent borders follow domain/module borders; others visible only through interfaces.
2. Aspect agents (test, review, docs) only when they work from a strictly narrower view; read-only survey agents are the one exception, during adoption.
3. Contract-first dispatch with compressed returns, so the orchestrator stays small too.
