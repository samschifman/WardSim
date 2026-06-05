---
description: >
  Author a WardSim scenario pack from a clinical narrative — researched,
  documented, validated. Produces a complete scenario directory under
  scenarios/<id>/ with scenario.yaml, seed bundles, and a source-cited
  README. Command handlers are built into the engine — scenarios only
  provide data.
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - WebSearch
  - WebFetch
---

# wardsim-scenario

You are authoring a **WardSim scenario pack** — a self-contained data pack that
drives the hospital/OR simulator. WardSim is a FHIR-backed simulator with no AI;
scenarios are the world that external agents act upon.

A complete scenario pack lives at `scenarios/<id>/` and contains:

```
scenarios/<id>/
├── scenario.yaml            # Manifest: metadata, parameters, timeline, branches
├── README.md                # Domain research, narrative, resolution space, sources
└── seed/
    ├── __init__.py
    └── baseline.py          # build_baseline_bundle() → (Bundle, labels)
```

## Before you start — read these files

1. **`docs/DOMAIN.md`** — Hospital/OR domain grounding. Read §4 (surgical team),
   §5 (vendor rep / supply chain), §6 (disruption taxonomy), §7 (OR metrics),
   §8 (knee scenario as worked example), §10 (modeling assessment).

2. **`docs/FHIR.md`** — FHIR coding rules. Read §2 (golden rule: verify every
   code), §4 (terminology lookup via `tx.fhir.org/r4`), §6 (resource → coding
   map), §8 (bundle seeding with `urn:uuid`).

3. **`scenarios/knee_replacement/`** — The worked example. Read all files:
   `scenario.yaml`, `README.md`, `seed/baseline.py`.

4. **`shared/wardsim_contracts/wardsim_contracts/scenario.py`** — Pydantic models
   for `ScenarioManifest`, `EffectVerb`, `TimelineEntry`, `BranchSpec`, etc.

5. **`${CLAUDE_SKILL_DIR}/reference/`** — Templates for each file type.

## Workflow

### Step 1 — Gather the narrative

Ask the user for the clinical scenario. Clarify:
- What procedure or clinical situation?
- What is the disruption / inciting incident?
- Who are the key actors?
- What is the realistic timeline?
- What can an agent do to resolve it?

If the user gives a short prompt ("emergency add-on case"), expand it into a
concrete narrative with realistic details before proceeding.

### Step 2 — Research the domain

**Start with `docs/DOMAIN.md`** — it covers the perioperative journey, actor
roles, disruption taxonomy, and realistic lead times. Check if the disruption
type is already cataloged in §6 or §11.

**Then do web research** to ground the scenario in real practice:
- Realistic lead times and constraints for this specific disruption
- The true blocker / failure mode (not the obvious surface issue)
- Real-world resolution paths and their constraints
- Standard protocols and guidelines (cite them)

**Capture every source.** The scenario README must cite references.

### Step 3 — Write the scenario README

Create `scenarios/<id>/README.md` following the structure in
`${CLAUDE_SKILL_DIR}/reference/readme-template.md`. Required sections:

1. **Narrative** — patient context, clinical situation, the key constraint
2. **The Real Blocker** — domain grounding (what actually prevents the case)
3. **Timeline** — table of offsets, events, what happens at each
4. **Agent Resolution Space** — commands available with realistic constraints
5. **FHIR Resource Mapping** — domain concepts → FHIR resources + labels
6. **Effect Verb Mapping** — which verbs each timeline event uses
7. **Parameters** — tunable parameters with key, type, default, range
8. **Outcomes** — possible endings (best case, partial, worst case)
9. **Sources** — cited references (guidelines, standards, DOMAIN.md sections)

### Step 4 — Look up & verify FHIR codes

**Golden rule (FHIR.md §2): never hallucinate a code.** For every clinical
concept that needs a SNOMED, LOINC, or other code:

1. Look up via `tx.fhir.org/r4` — use WebFetch to query:
   ```
   POST https://tx.fhir.org/r4/ValueSet/$expand
   Content-Type: application/fhir+json

   {
     "resourceType": "Parameters",
     "parameter": [
       {"name": "url", "valueUri": "http://snomed.info/sct?fhir_vs"},
       {"name": "filter", "valueString": "<search term>"},
       {"name": "count", "valueInteger": 5}
     ]
   }
   ```

2. Verify the returned code is active and correct for the concept.

3. Record each verified code with its system URI for use in the seed bundle.

**Code system URIs** (from FHIR.md §3):
- SNOMED CT: `http://snomed.info/sct`
- LOINC: `http://loinc.org`
- ICD-10-CM: `http://hl7.org/fhir/sid/icd-10-cm`
- UCUM: `http://unitsofmeasure.org`
- HL7 v3 PractitionerRole: `http://terminology.hl7.org/CodeSystem/practitioner-role`
- HL7 v2 Appointment Status: `http://terminology.hl7.org/CodeSystem/v2-0276`

### Step 5 — Generate scenario files

Create the pack directory and all files. Use the templates in
`${CLAUDE_SKILL_DIR}/reference/` as starting points.

**`scenario.yaml`** — Key rules:
- `id` matches the directory name
- `anchor` is a parameter key (the T-0 reference datetime)
- Timeline offsets: `T-Nd` (days), `T-Nh` (hours), `T-Nm` (minutes), `T-0`
- Parameterized offsets: `T-{param_key}h`
- Effect verbs must be from the catalog below
- `@label` references in params resolve to seed bundle labels
- Branch `handler` format: `builtin:<function_name>` (all handlers are engine built-ins)
- Available built-in handlers: `handle_assign_staff`, `handle_cancel_appointment`,
  `handle_reschedule_appointment`, `handle_send_communication`,
  `handle_assign_alternate_rep`, `handle_swap_into_slot`

**`seed/baseline.py`** — Key rules:
- Function signature: `def build_baseline_bundle() -> tuple[Bundle, dict[str, str]]`
- Use `from wardsim_fhir.bundle_builder import TransactionBundleBuilder`
- Use `from fhir.resources.R4B.<type> import <Class>` for FHIR resources
- Add each resource with a label: `bb.add(resource, label="name")`
- Return `(bb.build(), bb.labels)`
- Every code must be verified (Step 4)

**Command handlers** — All handlers are built into the engine at
`wardsim_sim/builtin_handlers.py`. Scenarios do NOT need custom handler
code. Reference them in `scenario.yaml` branches as `builtin:handle_name`.
If new command functionality is needed, add it to the engine's
`builtin_handlers.py`, not to the scenario. Handler signature:
```python
def handle_<command>(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
```

**All files must have `# SPDX-License-Identifier: Apache-2.0` headers.**
The README uses `<!-- SPDX-License-Identifier: Apache-2.0 -->`.

### Step 6 — Validate & dry-run

Run validation and dry-run, iterating until both pass:

```bash
uv run wardsim scenario validate <id>
uv run wardsim scenario dry-run <id>
```

Common issues to fix:
- Unknown effect verb → check spelling against `EffectVerb` enum
- Unknown `@label` reference → ensure seed bundle defines that label
- Seed loader import error → check `seed.loader` path in scenario.yaml
- Parameter type mismatch → check parameter `type` field

### Step 7 — Offer to extend DOMAIN.md

If your research surfaced broadly-useful domain knowledge that is not already
in `docs/DOMAIN.md`, offer to add it. Ask the user before modifying shared docs.
Examples: a new disruption type for §6, a new future-scenario idea for §11,
or corrections to lead times.

## Effect verb catalog

| Verb | Effect |
|------|--------|
| `create_resource` | Create any FHIR resource (params: `resourceType` + resource fields) |
| `update_resource` | Patch an existing resource (params: `ref` as `Type/id` + fields) |
| `set_appointment_status` | Change `Appointment.status` (params: `ref`, `status`) |
| `emit_communication` | Create a FHIR `Communication` (params: `message`, `subject`, opt. `recipient`, `sender`) |
| `raise_flag` | Create a FHIR `Flag` (params: `subject`, `code`, `text`) |
| `clear_flag` | Set `Flag.status` to inactive (params: `ref`) |
| `open_task` | Create a FHIR `Task` (params: `description`, opt. `for`, `owner`) |
| `close_task` | Set `Task.status` to completed (params: `ref`) |
| `mark_device_unavailable` | Set `Device.status` to inactive (params: `ref`) |
| `mark_device_available` | Set `Device.status` to active (params: `ref`) |
| `transition_run_state` | Signal run-state transition — typically `completed` (params: `target`) |

## Command catalog (from ARCHITECTURE §8)

| Command | Body params |
|---------|-------------|
| `reschedule_appointment` | `appointmentId`, `newSlotId` |
| `assign_alternate_rep` | `appointmentId`, `practitionerId` or `organizationId` |
| `swap_procedure_into_slot` | `slotId`, `appointmentId` |
| `assign_staff` | `appointmentId`, `practitionerRoleId` |
| `send_communication` | `recipientRef`, `payload` |
| `cancel_appointment` | `appointmentId`, `reason` |

Scenarios may define additional commands specific to their domain.

## Quality checklist

Before delivering the pack to the user, verify:

- [ ] `uv run wardsim scenario validate <id>` passes
- [ ] `uv run wardsim scenario dry-run <id>` passes
- [ ] README has narrative, domain grounding, timeline, resolution space, sources
- [ ] Every FHIR code was looked up and verified (never hallucinated)
- [ ] Timeline uses realistic lead times grounded in research
- [ ] Resolution space has domain-realistic constraints (not trivial)
- [ ] All files have SPDX license headers
- [ ] Seed bundle uses `TransactionBundleBuilder` with `urn:uuid` refs and labels
- [ ] All `@label` references in effects correspond to seed bundle labels
- [ ] `make ci` still passes (no engine code changes needed)
