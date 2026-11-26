# Code quality criteria for the reviewer agent (ranked)

## Purpose
This doc lists the quality rules the cQAS agents work to, ranked by how much damage each failure does in agent-written code. It adds to the reviewer agent's prompt (`agents/reviewer.md`, whose priority order it follows) and `agent-code-size-levers.md` (which covers size in depth).

SOLID alone isn't enough. It covers class-level object-oriented design only. Agents fail mostly on correctness at boundaries, hidden errors, test tampering, over-engineering, duplication and drift from the codebase's conventions. Each rule below names the failure it prevents and how it's checked.

## How to use
- **Gate**: a mechanical check (linter, CI, dependency checker). If a rule can be a gate, make it one. Agents respond to failing checks far more reliably than to prose.
- **Review**: judged by the fresh-context reviewer, with a concrete failure scenario as evidence.
- **Author**: guidance for the module owner while writing the code. The reviewer checks it only when the result is visible in the diff.

**Existing projects**: when cQAS is adopted on an existing codebase (`existing-project-adoption.md` in the agent-process skill), the gates compare against a checked-in **quality baseline** of violations that existed before adoption. A change fails only if it adds a violation or makes a listed one worse. Removing a violation shrinks the baseline in the same commit. The baseline never grows except through an ADR (R4). The rules themselves don't change; only when they start failing the build.

**Citations:**
- Every rule has a stable ID (`R1`–`R16`). Reviewer findings cite the ID, for example `[R3]`.
- A finding that fits no rule is tagged `[R-]`. Several `[R-]` findings on the same theme mean this doc is missing a rule.
- IDs are never reused or renumbered. New rules get the next free number and are placed in their tier, so numbers aren't always in order within a tier. A retired rule keeps its ID and is marked retired.

Source systems are given in brackets so each rule can be looked up.

---

## Tier 1: blockers

### R1. The code honors its contract
- The public behavior matches the interface contract, including error cases, defaults and ordering.
- The public surface changes only together with a contract change and an ADR.
- *Prevents:* silent surface drift.
- *Check:* Review, plus contract tests at the Gate.
- *[Design by Contract, Meyer]*

### R2. Correctness at the boundaries
- **Parse, don't validate:** turn untrusted input into typed values once, at the entry point. Inner code never re-checks it.
- **Make illegal states unrepresentable:** prefer types such as sum types, newtypes and non-empty collections over runtime flags.
- **Fail fast:** reject bad input loudly and early.
- *Prevents:* scattered defensive checks, and inner code that trusts unchecked data.
- *Check:* Review. Strict type-checker settings at the Gate.
- *[Parse don't validate (King), Minsky]*

### R3. Errors are never hidden
- No catch-all handlers, no swallowed exceptions, no `log and continue` without a decision to do so.
- Handle errors at boundaries and let them propagate in between.
- Error types are part of the contract.
- *Prevents:* agents making failures disappear so the task "works".
- *Check:* Gate with lint rules against empty or bare catch blocks. Review for subtler cases.

### R4. Tests and gates are not gamed
- Never weaken, delete or skip an assertion, loosen a tolerance or add a suppression to get green.
- Tests check behavior through the public surface, not internals.
- This also covers the R11 and R16 limits: an inline suppression of a complexity or length rule, or a dependency that raises the R16 ratio, needs a one-line justification. The reviewer judges whether it holds. A suppression or ratio increase without one is a blocker.
- **Existing projects**: growing the quality baseline without an ADR is gaming, and so is editing a characterization test to make a refactor pass. The only exception is a test labelled `suspect` or `conflict` whose behaviour the brief says is being fixed.
- *Prevents:* a green build that proves nothing.
- *Check:* Gate on diffs to test files, suppression counts and the baseline file. Review.
- *[FIRST test properties, Arrange-Act-Assert]*

### R5. Dependencies follow the layer map
- Dependencies point only in permitted directions, toward stable and abstract code.
- No cycles.
- No reaching into another module's internals.
- *Check:* Gate with the dependency checker. Review for indirect smuggling through re-exports, callbacks or config.
- *[Martin's package principles: ADP, SDP, SAP; Law of Demeter]*

### R6. Secure by default
- No injection paths, secrets in code, unsafe deserialization or missing authorization checks at entry points.
- *Check:* Gate with static application security testing (SAST) and secret scanning. Review at trust boundaries.
- *[OWASP ASVS, CWE Top 25]*

## Tier 2: major (compounds over time)

### R7. Simplest design that works
Use Beck's four rules, in order:
1. passes the tests
2. reveals intent
3. no duplication
4. fewest elements

YAGNI also applies: no speculative parameters, config options, extension points or layers "for later".
- *Prevents:* agent over-engineering.
- *Check:* Review.
- *[Four Rules of Simple Design (Beck), KISS, YAGNI]*

### R8. Duplication handled with judgment
- Don't re-implement what the helper index or core already provides.
- Abstract only after the third occurrence. A premature abstraction is a finding too.
- *Check:* Gate with a duplicate detector such as jscpd. Review for wrong or hasty abstractions.
- *[DRY, Rule of Three, AHA]*

### R9. High cohesion, low coupling
- **Cohesion:** a module changes for one reason, and things that change together live together.
- **Coupling:** a module talks only to its direct collaborators. Behavior sits with the data it needs (information expert). Code tells objects what to do instead of pulling out their state to decide for them.
- Prefer composition over inheritance.
- *Check:* Review. The coupling limits are in R16.
- *[SOLID (SRP, ISP, DIP), GRASP, Martin's package principles: CCP, CRP; Tell-Don't-Ask]*

### R16. Domain modules stay loosely connected (dependency budget)
These limits apply to the module dependency graph and are checked at the Gate.

| Check | Limit |
|---|---|
| **Domain dependency ratio** | Dependencies between domain modules ≤ number of domain modules, i.e. each domain module depends on at most one other domain module on average. |
| **Per-module fan-out** | No domain module depends on more than 5 other domain modules. |
| **Trend** | A change that raises the domain dependency ratio needs a one-line justification (handled through R4), even when the ratio stays under the limit. |

- **What counts:** only direct dependencies from one domain module to another, each pair counted once however many imports it has. Dependencies on core, shared, the standard library and third-party libraries don't count. Those are governed by the layer map (R5), and dependencies pointing at stable, abstract code are wanted.
- **Why the ratio is ≤ 1:** a graph that's a pure tree has N−1 edges, so this allows a near-tree. Domain modules should be mostly independent and talk to each other rarely.
- **Why there's also a per-module cap:** an average hides hubs. One module with 12 dependencies plus many leaf modules passes the ratio, and the cap catches it.
- **Ways to game it, which the reviewer must catch:**
  - moving domain logic into core or shared so its edges stop counting (blocker under R5; check core growth)
  - copying code instead of depending on it (R8)
  - routing a dependency through re-exports, callbacks or events to hide the edge (R5)
  - merging modules that don't belong together just to remove edges (R9)
- *Prevents:* agents adding one import at a time until every module depends on every other.
- *Check:* Gate computes all three checks from the dependency graph. Review handles the justification and the gaming.
- *Possible upgrade:* propagation cost (MacCormack, Rusnak, Baldwin). It counts dependencies that run through other modules as well, and measures what share of the system a change in one module can reach on average. Consider it once the system has enough modules to make it meaningful.
- *[Martin's package principles: SDP; design structure matrix and propagation cost]*

### R10. Side effects at the edges
- Keep pure logic in a functional core and do input/output and state changes in a thin imperative shell.
- A function either answers a question or changes state, not both.
- Default to immutability.
- *Prevents:* hidden coupling through state, and untestable logic.
- *Check:* Review.
- *[Functional core / imperative shell (Bernhardt), Command-Query Separation (Meyer)]*

### R11. Function-level complexity stays under hard limits
These limits are per function and enforced at the Gate.

| Metric | Limit | Basis |
|---|---|---|
| Function length | ≤ 60 lines, from signature to closing brace, blank lines and comments included | Must fit on one regular screen without scrolling. The common linter default is 50 (ESLint `max-lines-per-function`). |
| Cognitive complexity | ≤ 15 (≤ 25 for C/C++) | SonarQube rule S3776 defaults. Sonar first tried 10, found it too noisy on real code, and settled on 15. |
| Cyclomatic complexity | ≤ 10, up to 15 with a justification | McCabe / NIST SP 500-235. NIST says 10 is well supported and that up to 15 has been used successfully. |
| Nesting depth | ≤ 4 | ESLint `max-depth` default. |
| Parameters | ≤ 4. Above that, pass one typed parameter object. | ESLint's `max-params` default is 3. 4 is the common relaxed setting. |

- A justified exception goes through R4.
- Language appendices may tune the cognitive complexity and nesting limits. The function-length limit is fixed.
- *[SonarQube cognitive complexity, McCabe cyclomatic complexity]*

### R12. File size follows cohesion, with no hard cap
- A file holds everything that belongs together and nothing else. Never split a file just to meet a line count.
- Above **1,000 lines**, the reviewer must check the file against R9: does it still have one reason to change? Can it be explained from its public surface (R13)? Passing this check is a legitimate result.
- Watch for agent accuracy dropping on very large files. If module owners repeatedly miss things in one large file, raise it as a structure finding even when the file is cohesive.
- *Check:* Review, triggered by a Gate warning. The Gate warns but doesn't fail.
- *Conflicts with:* earlier versions of `agent-code-size-levers.md` listed hard file caps. This rule supersedes that for files.

### R13. The interface explains the module
- The reviewer must be able to explain the module from its public surface in five lines or fewer. If that fails, the interface is the finding.
- *Check:* Review.

## Tier 3: minor or author guidance

### R14. Names reveal intent, and the code matches the codebase
- **Names:** use the domain vocabulary from the glossary, with one name per concept across modules. The reviewer flags only misleading names. Style is the linter's job.
- **Consistency:** follow existing patterns, error style and file layout. Introduce no new library or pattern without an ADR.
- *Prevents:* style drift between agents.

### R15. Clean diffs
- No dead or commented-out code, and no comments that restate the code. Comments explain *why*.
- Refactor commits are separate from behavior commits.
- Make no unrequested changes outside the brief.
- *Check:* Gate on the commit structure. Review.
- *[Google engineering practices: code review guide; refactor-first (Beck)]*

---

## Left to the gates, not the reviewer
Formatting, import order, naming case, and language-specific rules that linters encode (for example `clippy`, `ruff`, `eslint` rule sets). The reviewer ignores these.

## Language-specific layer
Each project adds a short appendix with its language idioms (ownership rules, async patterns, nullability, type-strictness flags), any R11 tuning, and the linter rule sets that enforce them. Keep it under a page so it fits in every brief. The `init-project` skill creates a starting template at `docs/quality-appendix.md`.

## Decisions log
- 2026-11-26: Function length is capped at what fits on one screen (60 lines). Files have no hard cap and are judged by cohesion, with a review trigger at 1,000 lines. Complexity limits follow the SonarQube and McCabe/NIST defaults. Reviewer findings cite rule IDs.
- 2026-11-26: Added R16, the dependency budget: domain-to-domain dependencies ≤ number of domain modules, per-module fan-out ≤ 5, and any ratio increase must be justified. Refined from the user's proposal "total fan-out ≤ total modules". Dependencies on core and shared are left out because counting them would fail any layered design on day one and push agents toward a god module.
- 2026-11-26: Existing projects are adopted with a quality baseline: gates fail only on new or worsened violations, and the baseline only shrinks. Growing it without an ADR, or editing characterization tests to pass a refactor, falls under R4.

## Still open
- Which Tier 1 checks can be fully automated now and which stay with the reviewer.
- Calibrate the R16 per-module cap of 5 once real modules exist.
- When to switch R16 to propagation cost.
