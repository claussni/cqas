# Subsystem map

<!-- Written by the architect phase (human + agent). Agents treat it as fixed; changes go through escalation and an ADR. -->

## Architect pass
<!-- Filled by the architect while a pass is open (mode, stop reached, waiting for); empty when none is open. -->
none

## Modules
| module | owns (concepts from the glossary) | contract |
|--------|-----------------------------------|----------|
| <module> | <concepts> | contracts/<module>.md |

## Layers
| layer | modules | may depend on |
|-------|---------|---------------|
| core | <core/...> | — (nothing above) |
| shared | <shared/...> | core |
| domain | <domain modules> | core, shared; other domain modules via contracts only |
| edge | <api, cli, jobs> | domain, shared, core |

Core contracts: contracts/core/*.md   (included in every task brief)
ADR: adr/0001-<initial-cut>.md

## Known violations (existing projects only; delete for new projects)
| from → to | rule broken | baseline id |
|-----------|-------------|-------------|

## Dependency budget (R16)
Domain modules: <n>   Domain→domain dependencies: <m> (must be ≤ n)   Highest fan-out: <module, k> (must be ≤ 5)

## Dependency checker
Tool: <import-linter | dependency-cruiser | ArchUnit | ...>   Config: <path>  (mirrors the Layers table 1:1)
