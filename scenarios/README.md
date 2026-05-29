<!-- SPDX-License-Identifier: Apache-2.0 -->
# Scenarios

Pluggable **scenario packs** — the data + config that defines a simulation scenario. The engine
discovers packs from this directory (mounted as a volume / ConfigMap in deployment), so adding or
editing a scenario needs no engine code change. See [ARCHITECTURE §6](../docs/ARCHITECTURE.md)
for the pack contract and [DOMAIN.md](../docs/DOMAIN.md) for the realism bar.

A pack is a directory containing:

```
<scenario_id>/
  scenario.yaml   # metadata, parameters, anchor + timeline, branch hooks
  README.md       # scenario + domain documentation (narrative, realism notes, sources)
  seed/           # initial FHIR transaction bundles (FHIR.md §8)
  handlers/       # optional Python command/effect hooks
```

> **Phase 0 status:** this directory is scaffolding only. The first pack
> (`knee_replacement`) is authored in DEVELOPMENT_PLAN **Phases 2 & 4**, and the
> `wardsim-scenario` authoring Skill (Phase 12) automates research → documentation → pack.
