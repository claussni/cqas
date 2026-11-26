# Keeping agent-written code small: levers

## Core insight
A human's limit on module size is hard: working memory forces restructuring once code stops fitting in their head. An agent's limit is soft: accuracy degrades as files grow, but nothing signals it, so the agent never hits the "this is too big" moment. Effective levers turn that soft limit into a hard signal, or make restructuring cheap and expected.

## 1. Make size hurt
- **Hard caps enforced in CI/lint**, not prompt guidance: function length, cognitive/cyclomatic complexity, nesting depth, parameters, fan-out/imports per module. Agents respond far more reliably to failing checks than to style notes. Concrete limits: `code-quality-criteria.md` R11.
- **Files: no hard cap.** Files are split by cohesion, never artificially by line count. Above 1,000 lines the gate warns and the reviewer runs a cohesion check (`code-quality-criteria.md` R12).
- **Constrained read budget**: limit lines per file read or context per task. If the agent can't load a 3,000-line module, it must split it (mimics human working memory).
- **Interface-only reading**: other modules are visible only via signatures/exports, not implementations. If the agent can't work from the interface, the interface is the problem.

## 2. Change the optimization target
- **Minimize the resulting codebase, not the diff.** "Minimal diff" instructions are a major cause of accretion (add-only patches, no consolidation). Treat net-negative LOC as a win.
- **Per-task line budgets**: e.g. "net ≤ 80 lines; if exceeded, propose a restructure first."
- **Penalize duplication**: agents re-implement because generating is cheaper than searching. Use a duplicate detector in CI (e.g. jscpd) plus an index of existing helpers in agent instructions.

## 3. Build restructuring into the workflow
- **Refactor-first planning**: "make the change easy, then make the easy change." Ask what structure makes the change small; refactor and implement as separate commits.
- **Periodic consolidation passes**: per-task work optimizes locally, nobody owns global shape. Schedule "shrink this module without changing behavior" tasks.
- **Fresh-context reviewer**: a second agent with a small context must explain the module from its public surface; failure gets flagged. Cheap comprehensibility test.
- **Strong tests and types**: agents avoid risky refactors; good test suites and strict types make big moves safe so they actually happen.

## 4. Trim verbosity at the source
Much bloat isn't structural: defensive checks, redundant error handling, comments restating code, speculative generality. Explicit rules: no speculative parameters, no comments that restate code, handle errors at boundaries.

## Top three
1. Hard lint/CI limits on function size and complexity.
2. "Smallest resulting codebase" instead of "minimal diff".
3. Mandatory refactor-first planning step.
