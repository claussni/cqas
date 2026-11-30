# Adopting cQAS on an existing project

## Core insight
cQAS assumes the architect phase has already produced the map, contracts, ADRs and glossary, and that the code already meets the gates. An existing project has neither. Adoption fills that gap in four steps: **recover the structure, pin current behaviour, baseline the gates, then refactor by ratchet.** After adoption, the normal flow in `agent-process-and-escalation.md` applies unchanged.

The key distinction throughout: **observed behaviour is not intended behaviour.** Everything recovered from code is marked as observed until the human confirms it. Existing documents state intent, but they may be stale, so they don't settle it alone either.

## Phase 0: Recover (architect phase, run backwards)
Goal: the documents the orchestrator needs before it may dispatch.

**Roles**: the **architect agent** runs this phase with the human, in adopt mode of `agents/architect.md`. It never reads implementation code. Because the orchestrator isn't running yet, the architect dispatches **survey agents** itself (`agents/survey-agent.md`): short-lived and read-only, they report facts with evidence and never propose designs.

1. **Collect existing documents**: find whatever the project already has: specifications, requirements, plans and roadmaps, ADRs, design docs, READMEs. A survey agent in document mode reads them and returns, per document, a short summary of what it claims: intended behaviour, module boundaries, decisions with their reasons, domain terms, and its apparent date or status (current, superseded, abandoned plan). It reads documents only, no code.
2. **Survey the code**: a survey agent in code mode per top-level directory (or per subsystem, if a directory is too large) reads code and returns a one-page summary: responsibilities, public entry points, dependencies in and out with their purpose, state, domain terms, tests, hotspots, suspect behaviour. No agent reads the whole codebase. A survey whose scope is too big returns a proposed split instead of skimming.
3. **Draft the map**: from the code summaries and the real import graph (tool-generated, not inferred), draft `docs/architecture.md` with modules and a layer map. Use boundaries named in existing documents as the first candidate cut, then check them against the import graph. Where the code has no clear layering, record the layers you *want* and list current violations.
4. **Draft contracts**: for each module, write its contract from its public surface, checked against the existing documents. Mark each clause (format in `shared-files-spec.md`):
   - `intended`: confirmed by the human
   - `documented`: an existing spec or ADR states it and the code agrees; a candidate for quick confirmation
   - `observed`: the code does it and no document says so
   - `conflict`: a document and the code disagree; record both and the source
   - `suspect`: looks accidental
5. **Import decisions**: existing ADRs carry over into `adr/` with their original date and a status (still valid, superseded, contradicted by the code). Decisions that are implied by a plan or design doc but never recorded become draft ADRs for the human to confirm. Plans for work not yet done go to the requirements owner, not into contracts.
6. **Glossary**: collect domain terms from documents and code together. Synonyms, one term used for two concepts, and terms that appear only in documents or only in code are the first hints of a doubled, missing or abandoned module.
7. **Stress-test**: run the reviewer's stress test on the *recovered* map. Its scenarios show which borders are weak today; those become the refactor backlog, not something to fix now.
8. **Adoption ADR**: records the recovered cut, the target cut if different, known violations, which `suspect` behaviours the human decided to keep or drop, and how each `conflict` was resolved.

The human reviews steps 3, 4, 5 and 8, starting with the `conflict` list: each one is either a code bug (fix loop later), a stale document (update the document), or an open question (spec loop). Until a clause is confirmed, the orchestrator treats it as fixed for dispatch, but a test agent may not cite an `observed` or `conflict` clause as the spec for new behaviour.

## Phase 1: Pin current behaviour (characterization tests)
Refactoring without tests turns every move into a guess. Before any module is refactored:

- A **test agent in characterization mode** writes tests that pin what the module does today, through its public surface only: outputs for representative and edge inputs, error types, ordering, defaults, rounding.
- Unlike spec mode, it **may run the code** to learn expected values. It may not read the implementation.
- Every pinned behaviour that is `suspect` or `conflict` gets a test named as such, so a later fix changes one clearly labelled test instead of silently breaking a pin.
- Gate: coverage of the module's public surface, and for core modules the mutation score from the brief.
- A module with no characterization tests may not be refactored, only touched for bug fixes.

## Phase 2: Baseline the gates
Turning on R11, R16, duplication and layer checks against legacy code fails everything at once. Instead:

- **Record a baseline**: run all gates once and check the violation list into the repo (`docs/quality-baseline.*`), generated by script.
- **Fail only on new violations**: a change may not add a violation or worsen an existing one (e.g. a function over the cap may not grow).
- **Ratchet**: when a change removes a violation, the baseline shrinks in the same commit. The baseline never grows except through an ADR.
- **Track the trend** in `STATUS.md`: violations per rule, R16 ratio, core surface size. The orchestrator reports the trend to the human.
- Layer violations in the baseline are listed per edge, so the reviewer can tell an old edge from a new one.

## Phase 3: Refactor by ratchet
- **Pick targets by cost, not by ugliness**: rank modules by baseline violations × change frequency (from git history) × escalation count. Refactor where agents actually work.
- **Codebase review**: once per adoption (then periodically), the reviewer runs a codebase review, one module at a time with a fresh context, and returns a ranked list of structural findings. This feeds the backlog in `STATUS.md`; it does not dispatch fixes.
- **Consolidation tasks** follow the normal brief format with the goal "shrink module X without changing behaviour". Done when characterization tests stay green, the module's baseline entries shrink, and net LOC is negative.
- **Boy-scout rule inside budgets**: ordinary tasks may remove baseline violations in code they touch, as a separate refactor commit within the task's line budget.
- **Moving a border** (from the Phase 0 backlog) is a border-loop matter: architect pass, ADR, then dispatch.

## Exit criteria
Adoption ends per module, not for the whole project. A module is adopted when:
- its contract has no `observed`, `documented` or `conflict` clauses left (all confirmed `intended` or explicitly declared unspecified),
- it has characterization or spec tests covering its public surface,
- it passes the reviewer's five-line surface explanation (R13),
- its baseline entries are zero, or each remaining one has an ADR.

Unadopted modules can still be worked on, with the baseline gate and characterization-test rule above.

## Where this lives in the plugin
- **`agents/architect.md`**: adopt mode runs Phase 0 and dispatches survey agents.
- **`agents/survey-agent.md`**: read-only document and code surveys.
- **`agents/orchestrator.md`**: dispatch against adoption markers once an adoption ADR exists and conflicts are decided; characterization, consolidation and codebase-review tasks; baseline-aware gates; baseline trend in the final report.
- **`agents/test-agent.md`**: characterization mode; spec mode may not cite `observed` or `conflict` clauses.
- **`agents/reviewer.md`**: codebase-review mode; code-review mode ignores unchanged baseline violations and treats edited characterization tests as gaming.
- **`code-quality-criteria.md`** (quality-criteria skill): baseline explained under "How to use"; R4 covers baseline growth and edited characterization tests.
- **`shared-files-spec.md`**: contract format and markers, ADR format with `imported` status, quality-baseline format, adoption and backlog sections in `STATUS.md`, known violations in the layer map.
- **`agent-context-boundaries.md`**: architect and survey agents added to the roles; survey agents named as the one read-only exception to interface-only reading.
- **`agent-process-and-escalation.md`**: entry point for existing projects; file ownership for the baseline, characterization tests and survey agents.
- **`init-project` skill**: in adopt mode also creates the adoption and backlog sections. The quality baseline is not copied from a template: the project's generator writes it before Phase 2, and the startup check warns "baseline pending" until it exists.

## Still open
- Tooling for the baseline per gate (some linters support it natively, e.g. baseline files; others need a wrapper).
- How large a codebase Phase 0 can recover in one pass before it needs to be split by subsystem.
- Whether characterization tests should later be replaced by spec tests or kept as regression tests.

## Top three
1. Recover the documents first, from existing docs and code together, and mark everything recovered by its source until the human confirms it.
2. No refactor without characterization tests.
3. Baseline the gates and ratchet: never worse, shrink on every touch.
