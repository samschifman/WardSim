<!-- SPDX-License-Identifier: Apache-2.0 -->
# wardsim-scenario (placeholder)

Reserved location for the **`wardsim-scenario` Claude Code Skill** — an authoring aid that turns
a clinical narrative into a *researched, documented, validated* scenario pack. It is **built in
DEVELOPMENT_PLAN Phase 12** (via the `skill-creator` skill) and proven in Phase 13.

Its encoded workflow: gather narrative → **research the domain** (consult
[DOMAIN.md](../../../docs/DOMAIN.md), then web research, with cited sources) → write the pack's
`README.md` → look up & verify codes ([FHIR.md](../../../docs/FHIR.md)) → generate
`scenario.yaml` + seed bundles → `wardsim scenario validate`/`dry-run` and iterate.

The Skill is an **authoring convenience only**; the WardSim engine has no dependency on it.

_Phase 0: placeholder only — no `SKILL.md` yet._
