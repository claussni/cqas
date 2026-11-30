# Upgrading a project to a newer cQAS version

## Core insight
A cQAS release changes two things: the **plugin** (agents, skills, rules) and what a **project** is expected to contain (the `CLAUDE.md` snippet, sections in shared files, contract format). The plugin updates itself through the plugin version. The project doesn't: `init-project` never overwrites, and nothing records which version set the project up. The upgrade closes that gap in two separate steps:

1. **Migrate** (always, cheap, repeatable): bring the project files to the new version and re-baseline the gates, so the build doesn't break on day one.
2. **Review against the new rules** (separate, expensive): a reviewer pass over the code for rules that changed. It is **recommended, not mandatory**. It becomes mandatory only when working with the new version shows that the code base needs an overhaul (see Overhaul triggers).

The principle from adoption applies unchanged: **never worse, shrink on every touch.** A rule change creates no regressions. It reveals old violations, which are baselined and then ratcheted away.

## Versions
- **Plugin version**: `version` in `.claude-plugin/plugin.json`, as today. The `agent-process` skill also states it (`cqas-version: X.Y.Z`), so agents can read it without access to the manifest.
- **Project version**: a stamp written by `init-project` and by every upgrade, inside the cQAS block of `CLAUDE.md`:
  ```markdown
  <!-- cqas:begin 1.0.6 -->
  ## cQAS
  ...
  <!-- cqas:end -->
  ```
  The markers also delimit the block the upgrade may replace. Everything outside them belongs to the project.
- **Mismatch check**: done at session start by a hook (see Startup check) and enforced by the orchestrator and the architect at the start of every run:
  - project older than plugin, and a skipped release has project changes or rule changes → stop before dispatching, and tell the human to run the upgrade
  - project older than plugin, and the skipped releases change neither → warn only; work continues
  - project newer than plugin → stop, and tell the human to update the plugin
  - no stamp → treat as unknown and suggest the upgrade, which infers the version (see Projects without a stamp)

## Startup check
A hook checks the version and the expected files whenever a session starts, so the human learns about a mismatch before any work begins. Hooks can't block a session, so the hook informs; the stop stays with the orchestrator and the architect.

### Hooks
- **`SessionStart`**, matcher `startup|resume|clear|compact|fork`. Runs `scripts/cqas-check.py` with `CLAUDE_PROJECT_DIR` (project root) and `CLAUDE_PLUGIN_ROOT` (plugin directory).
  - Result for the human: on a mismatch the script exits 2 with a one-line message on stderr, which Claude Code shows to the user, e.g. `cQAS: project 1.0.4, plugin 1.0.6 — run the upgrade (init-project upgrade)`.
  - Result for the session: when everything is in order, or as a second hook entry on a mismatch, the script prints `hookSpecificOutput.additionalContext` with the same finding, so the main session knows it and doesn't need to read files to find out.
- **`SubagentStart`**, matcher `cqas:orchestrator|cqas:architect` (bare names for copied installs). Adds the finding as context at the start of the agent's conversation. The agent then applies the mismatch rules above without doing its own check. The agent's own check stays as a fallback for sessions where the hook didn't run.
- **Plugin install**: `hooks/hooks.json` in the plugin; the hooks merge with the user's and project's hooks when the plugin is enabled. **Copied install**: the same entries in the `settings.json` that `install.sh` already copies.

### What the script checks
1. **Is this a cQAS project?** If `CLAUDE.md` has no cQAS block, exit 0 silently. A globally installed plugin runs the hook in every project, cQAS or not, so this must come first and cost almost nothing.
2. **Versions**: read the stamp from the block and `version` from `plugin.json`. No stamp → infer from fingerprints (see Projects without a stamp) and report the guess as such.
3. **Files and sections**: compare the project against a manifest the plugin ships per release, `upgrade/manifest-<version>.json`, with paths mapped through the project's folder layout (`.cqas/config.json`, `shared-files-spec.md`):
   ```json
   {
     "version": "1.0.6",
     "files": ["STATUS.md", "docs/architecture.md", "docs/glossary.md", "docs/helpers.md", "docs/quality-appendix.md"],
     "sections": {"docs/architecture.md": ["## Architect pass"]},
     "dirs": ["contracts", "adr"],
     "changes": {"project": true, "rules": ["R17"]}
   }
   ```
   `changes` is the machine-readable form of the changelog subsections; the script uses it to decide between "warn" and "agents stop". `optional` (from 1.0.11) lists files and dirs a project may have but need not, such as `docs/spec/`: the check never reports them missing, and an upgrade never adds them unasked. With `docs/spec/` present, the check adds the spec summary (`cqas-spec.py --check`) as a warning.
4. **Open architect pass with old terms** (lettered modes or stops): reported as an upgrade item.

### Limits
- Fast and read-only: file reads and string matches, no gates, no review, no network. It never writes or fixes anything; fixing is the upgrade's job.
- Adoption files (`docs/quality-baseline.md`, the adoption section in `STATUS.md`) are checked only if the project is being adopted, i.e. an adoption ADR exists and not every module is adopted. A missing or unfilled (template) baseline is a warning, "baseline pending", not a stop: the project's generator writes it before Phase 2, and no upgrade or init copies the template in its place.
- A missing file on a fresh project before `init-project` has run is not a finding: no cQAS block means no check.

## Changelog format
Every release entry gets two fixed subsections. The upgrade reads them; a human can too. The release's manifest mirrors them in `changes`.

```markdown
## 1.0.6 — 2026-11-29
<summary>

### Project changes
- CLAUDE.md block: replaced
- docs/architecture.md: add section `## Architect pass` if missing
- contracts/*.md: add section `## Hides` (architect pass; not automatic)

### Rule changes
- R17 new — check: judgement (reviewer) — gate: none
- R16 cap 5 → 4 — check: gate
```

Kinds of project change, and who carries them out:
| kind | example | done by |
|---|---|---|
| replace cQAS block | new `CLAUDE.md` snippet | upgrade |
| add missing file or section | `## Architect pass`, `docs/helpers.md` | upgrade, from the template, without touching existing content (never the quality baseline: it is generated) |
| rename term | lettered modes in an open architect pass (`Mode C`, `C2` → `adopt`, `adopt-2`) | upgrade, only in fields cQAS defines |
| content change in an architect-owned file | `## Hides` in every contract | listed for an architect pass; the upgrade never writes contracts, ADRs, the layer map or the glossary |
| content change in a human-owned file | requirements, acceptance criteria | listed for the human |

Rule changes say whether the rule is checked by a **gate** (script) or by **judgement** (reviewer). That decides which step handles it.

## Step 1: Migrate
Run as `upgrade` mode of the `init-project` skill, from a normal session. It works in stops, like the architect.

1. **Read the stamp** and collect the changelog entries between the project version and the plugin version, in order. Skipped versions are applied one after another.
2. **Dry run (stop)**: show the human the plan, one line per change: file, kind, what changes. Show a diff for the `CLAUDE.md` block if the project edited text inside the markers. Nothing is written yet.
3. **Apply file changes** after a yes. Each step is idempotent: running the upgrade twice changes nothing the second time.
4. **Re-baseline the gates** for gate-checked rule changes. Run the gates and add the new violations to `docs/quality-baseline.md`, tagged with the rule and the version that introduced it (`R16 (1.0.6)`). A project that had finished adoption and has no baseline file gets one again. Relaxed rules shrink the baseline in the same run.
5. **Architect pass (`revise`)**, dispatched with the upgrade report. The architect:
   - writes the **upgrade ADR**: version from → to, rule changes, baseline entries added per rule and module, open items. The baseline may only grow through an ADR (R4), so this ADR is what makes step 4 legitimate.
   - plans or makes the contract-format changes the changelog lists (e.g. `## Hides`), in its usual stops with the human.
6. **Write the new stamp** and commit everything as one upgrade commit, separate from any code change.
7. **Run the startup check script** once more; it must report no findings.
8. **Report**: files changed, baseline growth per rule, items left for the architect and the human. It always ends by recommending the review in Step 2 for the judgement rules, with a cost estimate (one reviewer run per module).

What the migration never does: change code or tests, edit characterization tests, write files owned by the architect or the human, or run the review.

### Projects without a stamp
The upgrade and the startup check infer the version from fingerprints; the upgrade asks the human to confirm before migrating.
| fingerprint | means |
|---|---|
| `CLAUDE.md` block tells users to start the architect with `--agent` | ≤ 1.0.3 |
| no `## Architect pass` section in `docs/architecture.md` | ≤ 1.0.3 |
| open architect pass with lettered modes or stops | 1.0.4 |
| plain mode names, no stamp | 1.0.5 |

## Step 2: Review against the new rules
A separate step, started by the human or by an overhaul trigger. It is the codebase review from adoption Phase 3, limited to what changed.

- **Scope**: only rules the changelog marks as new or tightened, and as `judgement`. Gate-checked rules are already covered by the re-baseline.
- **One reviewer per module**, in `codebase-review` mode, with a fresh context and the changed rules in the brief. Findings come back ranked, with `path:line` evidence.
- **Results**: findings go into the backlog in `STATUS.md`, tagged with the rule and version. The backlog section comes back if the project had removed it. Flags from rules that never fail a build on their own (such as R17) go to the human, who accepts, consolidates or redraws, as the rule says.
- **The review dispatches no fixes.** Fixes follow the normal ratchet: consolidation tasks, boy-scout removals inside task budgets, and border moves through an architect pass.
- **Order**: modules by change frequency × escalation count, as in adoption. Review where agents actually work first. The review can stop after any module.

## Until the review runs
New rules apply to new and changed code from the moment of migration:
- **Gates** fail on new violations of changed rules; baselined ones pass until touched.
- **`code-review`** applies the changed judgement rules to the diff and the code it touches, and tags such findings with the rule and version.
- The orchestrator counts these findings per module and rule in an `## Upgrade <version>` section of `STATUS.md`, next to border health. That count drives the triggers below.

## Overhaul triggers
The review becomes **mandatory for a module** when working with the new version shows the module needs it. The orchestrator detects the trigger, stops dispatching new feature tasks into that module, and escalates to the human with the evidence. The human confirms or overrides. On confirmation, the orchestrator dispatches the review for that module before further feature work there. Bug fixes may continue.

A trigger fires for a module when any of these hold:
1. **Recurring findings**: 3 or more `code-review` findings on changed rules in that module since the upgrade.
2. **Escalations**: 2 or more escalations in that module, or on one of its borders, that cite a changed rule. A border trigger also asks for a reviewer `stress-test` of that border.
3. **Stuck ratchet**: the module's baseline entries for changed rules haven't shrunk after 5 tasks that touched it.
4. **Budget pressure**: a task in that module failed or needed a budget exception because new-rule code couldn't fit around old-rule code.

The review becomes **mandatory for the whole code base** when triggers fire for more than half the modules, or when the human decides so. The human can always order a review, of one module or of all of them, without a trigger.

The thresholds are starting values, to be calibrated once real projects have gone through an upgrade.

## Where this lives in the plugin
- **`hooks/hooks.json`** and **`scripts/cqas-check.py`**: the startup check (`SessionStart`, `SubagentStart`).
- **`upgrade/manifest-<version>.json`**: expected files, sections and changes per release; used by the startup check and the upgrade.
- **`init-project` skill**: new `upgrade` mode (Step 1); writes the stamp and the cQAS markers in new mode as well.
- **`CHANGELOG.md`**: `### Project changes` and `### Rule changes` in every entry from 1.0.6 on, plus retro entries and manifests for 1.0.1–1.0.5.
- **`agent-process` skill**: `cqas-version`; this document as `references/upgrade-path.md`.
- **`orchestrator`**: version check (fallback when the hook context is missing), `## Upgrade` section in `STATUS.md`, trigger detection and the per-module dispatch stop.
- **`architect`**: version check (same fallback); `revise` handles the upgrade report and writes the upgrade ADR.
- **`reviewer`**: `codebase-review` accepts a rule filter; `code-review` tags findings on changed rules.
- **`shared-files-spec.md`**: stamp and markers in `CLAUDE.md`; baseline entries tagged with rule and version; the `## Upgrade` section in `STATUS.md`; the upgrade ADR.
- **`settings.json`** and **`install.sh`**: hook entries for copied installs; `--upgrade` replaces cQAS files whose content matches a previous release, and lists any locally edited ones instead of overwriting them.

## Still open
- Calibrate the trigger thresholds (3 findings, 2 escalations, 5 tasks).
- How `install.sh --upgrade` recognises unedited files: content hashes per release, shipped with the plugin (could live in the release manifest).
- Downgrades are not supported. A project stamped newer than the plugin stops until the plugin is updated.
- Test the hooks: that exit 2 shows the message on every start source, that `SubagentStart` matches namespaced plugin agent names, and how long the check takes in a large repo. The mechanism is taken from the Claude Code hooks docs and has not been tested yet.

## Top three
1. Stamp every project with its cQAS version, and migrate project files step by step from the changelog, never by overwriting.
2. A rule change reveals old violations; it doesn't create regressions. Baseline them under an upgrade ADR and ratchet them away.
3. The review against new rules is separate, and becomes mandatory only per module, when real work shows the module needs it.
