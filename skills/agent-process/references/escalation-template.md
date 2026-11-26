# cQAS escalation template

Any agent uses this template when it is blocked because a contract, border or spec doesn't fit. Fill in every field. Write it to the status file and include it in your return. Don't use it for ordinary bugs: if the contract holds and the code is wrong, that's the fix loop, not an escalation.

```
ESCALATION
id:            <task id>-E<n>
raised by:     <role + task id, e.g. module-owner billing T-14>
type:          spec-gap | border | budget
blocked:       <what can't be done, one sentence>
reference:     <exact contract / spec / ADR line, with path>
evidence:      <failing test, reviewer finding, or concrete example input → expected vs. possible output>
tried:         <what was attempted within scope, one or two lines>
proposal:      <smallest change that would unblock, e.g. "add optional `currency` to OrderTotal in contracts/orders.md">
impact:        <other tasks/modules affected, or "none known">
partial work:  <what is done and safe to keep / "none">
```

## Choosing the type
- **spec-gap**: the acceptance criterion is unclear, contradictory or wrong. Goes to the human (spec loop).
- **border**: the contract is missing a case or can't be implemented as written, or you'd need another module's internals. Goes to the architect phase (border loop).
- **budget**: the task can't fit its line or complexity budget even after a reasonable refactor. Goes to the orchestrator first. It may re-split the task, or treat it as a border problem if the module is cut wrong.

## How to write a good one
- **Be specific.** "Contract unclear" is useless. Name the line, and give a concrete input where the contract has no answer.
- **Give evidence, not opinion.** A failing test or an example beats an argument.
- **Propose the smallest fix.** The receiver decides, but a concrete proposal makes the decision cheap.
- **One blocker per escalation.** If there are two problems, write two escalations.

## How the orchestrator handles it
1. Check the type and re-classify it if needed: the cause decides the loop, not the label.
2. Pause only the affected tasks and keep the others running.
3. Route it: spec-gap → human, border → architect, budget → re-split or border.
4. After the resolution, record it in the status file. Link the ADR or contract change. Re-dispatch the paused tasks to fresh agents.
5. Add one to the escalation count for that border. At three or more, recommend redrawing the cut.
