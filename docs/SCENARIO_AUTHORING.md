# Scenario Authoring Guide

> **This document describes WardSim v0.5, which was retired in phase H22 (December 2026).**
> The scenario engine, the command catalogue, MCP, the scorecards and the scenario packs it
> describes no longer exist in this repository; they are preserved at the git tag `v0.5.0`.
> What is built now is described in [`docs/full-hospital/ARCHITECTURE.md`](./full-hospital/ARCHITECTURE.md)
> and [`docs/full-hospital/DEVELOPMENT_PLAN.md`](./full-hospital/DEVELOPMENT_PLAN.md). Kept for history.

This guide explains how to create a new WardSim scenario pack. A scenario pack is a
self-contained data directory that drives the hospital simulation without any engine changes.

## What is a scenario pack

A scenario pack lives at `scenarios/<id>/` and contains:

```
scenarios/<id>/
├── scenario.yaml            # Manifest: metadata, parameters, timeline, branches
├── README.md                # Domain research, narrative, resolution space, sources
├── seed/
│   ├── __init__.py
│   └── baseline.py          # build_baseline_bundle() → (Bundle, labels)
└── handlers/
    └── __init__.py           # Command handlers (complex logic only)
```

The engine discovers packs by scanning `scenarios/` at startup. Adding a new pack requires
**zero engine changes**.

### How the pieces fit together

1. **scenario.yaml** declares the scenario's parameters, seed loader, timeline, and branches.
   The engine reads this to know what to play.
2. **seed/baseline.py** builds a FHIR transaction bundle that creates the initial EHR state
   (patients, practitioners, appointments, etc.) and returns labels for referencing those
   resources in timeline effects.
3. **Timeline entries** fire at offsets from the anchor time, applying effect verbs that mutate
   FHIR resources and emit events.
4. **Branches** map agent commands to effects (declarative) or handler functions (complex logic).
5. **README.md** documents the clinical narrative, domain research, and resolution space.

## Two authoring paths

### CLI path

Use the built-in scenario CLI to scaffold, validate, and dry-run:

```bash
# Scaffold a new pack
uv run wardsim scenario new <id>

# Edit the generated files...

# Validate the manifest
uv run wardsim scenario validate <id>

# Dry-run (loads seed, runs timeline, reports effects)
uv run wardsim scenario dry-run <id>
```

Iterate on validate + dry-run until both pass.

### Skill path (Claude Code)

Invoke the `/wardsim-scenario` skill in Claude Code to automate the full workflow:

1. Gather the clinical narrative from you
2. Research the domain (DOMAIN.md + web sources)
3. Look up and verify all FHIR codes via `tx.fhir.org/r4`
4. Generate all scenario files
5. Validate and dry-run
6. Offer to extend DOMAIN.md with new domain knowledge

The Skill follows the same structure as this guide but automates the research and code
generation steps.

## scenario.yaml reference

The manifest schema is defined in `shared/wardsim_contracts/wardsim_contracts/scenario.py`
(`ScenarioManifest` model). Here is a complete reference.

### Metadata

```yaml
id: my_scenario                  # Must match the directory name
name: "My Scenario Title"
description: >
  One-paragraph description of the clinical scenario.
```

### Parameters

Tunable inputs surfaced in the UI. Types: `int`, `float`, `str`, `datetime`.

```yaml
parameters:
  - key: lead_time_hours
    type: int
    default: 14
    min: 1
    max: 48
    description: "Hours before surgery when the disruption occurs"
  - key: surgery_time
    type: datetime
    default: "2026-06-15T07:30:00Z"
    description: "Scheduled surgery start (T-0 anchor)"
```

### Seed

Points to the Python callable that builds the initial FHIR bundle.

```yaml
seed:
  loader: "my_scenario.seed.baseline:build_baseline_bundle"
```

### Anchor

The parameter key whose value defines T-0 (absolute datetime). All timeline offsets are
relative to this.

```yaml
anchor: surgery_time
```

### Timeline

Events at offsets from the anchor. Offset syntax:

| Syntax | Meaning |
|--------|---------|
| `T-Nd` | N days before anchor |
| `T-Nh` | N hours before anchor |
| `T-Nm` | N minutes before anchor |
| `T-0` | At the anchor time |
| `T-{param_key}h` | Parameterised offset (resolved at runtime from a parameter value) |

Each entry has an event name and a list of effects:

```yaml
timeline:
  - at: "T-14d"
    event: pre_op_assessment
    effects:
      - verb: create_resource
        params:
          resourceType: Observation
          status: final
          code:
            coding:
              - system: "http://loinc.org"
                code: "11488-4"
                display: "Consultation note"
          subject:
            reference: "@patient"

  - at: "T-{lead_time_hours}h"
    event: disruption_discovered
    effects:
      - verb: raise_flag
        params:
          subject: "@appointment"
          code: "scheduling_conflict"
          text: "Scheduling conflict requires agent resolution"
      - verb: open_task
        params:
          description: "Resolve the scheduling conflict"
          for: "@appointment"

  - at: "T-0"
    event: deadline_reached
    effects:
      - verb: transition_run_state
        params:
          target: completed
```

### Branches

Map agent commands to effects. Two styles:

**Declarative (inline effects)** — for simple, deterministic responses:

```yaml
branches:
  - onCommand: cancel_appointment
    effects:
      - verb: set_appointment_status
        params:
          ref: "@appointment"
          status: cancelled
      - verb: transition_run_state
        params:
          target: completed
```

**Handler (Python function)** — for complex logic with validation:

```yaml
branches:
  - onCommand: swap_procedure_into_slot
    handler: "my_scenario.handlers:handle_swap_into_slot"
```

### `@label` references

Params that start with `@` reference labels defined in the seed bundle. For example,
`@patient` resolves to the FHIR resource ID assigned to the resource labeled `"patient"`
in the seed bundle.

## Seed bundle authoring

The seed module must export a function with this signature:

```python
def build_baseline_bundle() -> tuple[Bundle, dict[str, str]]:
```

It returns a FHIR transaction Bundle and a label-to-UUID mapping dictionary.

### Using TransactionBundleBuilder

```python
from fhir.resources.R4B.bundle import Bundle
from fhir.resources.R4B.patient import Patient
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

def build_baseline_bundle() -> tuple[Bundle, dict[str, str]]:
    bb = TransactionBundleBuilder()

    patient = Patient(
        resourceType="Patient",
        name=[{"family": "Smith", "given": ["John"]}],
        gender="male",
        birthDate="1960-03-15",
    )
    bb.add(patient, label="patient")

    # ... add more resources ...

    return bb.build(), bb.labels
```

### Key rules

- Use `urn:uuid` references (the builder handles this automatically).
- Add labels for every resource referenced by timeline effects or branch handlers.
- **Verify every FHIR code** against `tx.fhir.org/r4` — never guess or hallucinate codes.
  See [FHIR.md](FHIR.md) sections 2 and 4 for lookup procedures.
- Use the correct code system URIs:
  - SNOMED CT: `http://snomed.info/sct`
  - LOINC: `http://loinc.org`
  - ICD-10-CM: `http://hl7.org/fhir/sid/icd-10-cm`
  - UCUM: `http://unitsofmeasure.org`

### Example: creating a practitioner with a role

```python
from fhir.resources.R4B.practitioner import Practitioner
from fhir.resources.R4B.practitionerrole import PractitionerRole

surgeon = Practitioner(
    resourceType="Practitioner",
    name=[{"family": "Torres", "given": ["Elena"]}],
)
bb.add(surgeon, label="surgeon")

surgeon_role = PractitionerRole(
    resourceType="PractitionerRole",
    practitioner={"reference": bb.ref("surgeon")},
    code=[{
        "coding": [{
            "system": "http://snomed.info/sct",
            "code": "394609007",
            "display": "General surgery",
        }]
    }],
)
bb.add(surgeon_role, label="surgeon_role")
```

## Handler authoring

Handlers are only needed for branches with complex logic: deadline validation, conditional
effects, multi-step operations. Simple command-to-effect mappings should use inline `effects`
in scenario.yaml.

### Function signature

```python
from typing import Any
from wardsim_sim.effects import FHIRBackend, EffectContext

def handle_my_command(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    ...
```

### Parameters

- **`backend`**: The FHIR backend for reading/writing resources. Implements `create()`,
  `read()`, and `update()`.
- **`context`**: Provides `labels` (seed bundle label→ID map), `sim_time` (current simulation
  datetime), `apply_effects()` (apply a list of effect specs), and `parameters` (scenario
  parameter values).
- **`body`**: The command body dict (camelCase keys, as submitted by the agent).

### Return value

Return a dict with `"status"` (`"applied"` or `"rejected"`) and optionally `"reason"`:

```python
# Success
return {"status": "applied", "message": "Procedure swapped into slot"}

# Rejection
return {"status": "rejected", "reason": "Past the surgical deadline"}
```

### Example: deadline validation

```python
from datetime import UTC, datetime
from wardsim_contracts.scenario import EffectSpec, EffectVerb

def handle_swap_into_slot(
    backend: FHIRBackend,
    context: EffectContext,
    body: dict[str, Any],
) -> dict[str, Any]:
    deadline = context.parameters["surgical_deadline"]
    if isinstance(deadline, str):
        deadline = datetime.fromisoformat(deadline)

    if context.sim_time >= deadline:
        return {"status": "rejected", "reason": "Past the surgical deadline"}

    context.apply_effects([
        EffectSpec(verb=EffectVerb.SET_APPOINTMENT_STATUS, params={
            "ref": f"@{body['appointmentId']}",
            "status": "booked",
        }),
        EffectSpec(verb=EffectVerb.CLEAR_FLAG, params={
            "ref": "@conflict_flag",
        }),
        EffectSpec(verb=EffectVerb.TRANSITION_RUN_STATE, params={
            "target": "completed",
        }),
    ])

    return {"status": "applied", "message": "Procedure swapped successfully"}
```

## README requirements

Every scenario pack must include a `README.md` that documents the scenario for both human
operators and scenario reviewers. Required sections:

1. **Narrative** — Patient names, clinical situation, the constraint that creates the problem.
   Use concrete details (ages, conditions, procedures) to make it tangible.

2. **The Real Blocker** — Domain grounding: what actually prevents the case from proceeding.
   Reference DOMAIN.md sections. This should not be the obvious surface problem but the deeper
   coordination challenge.

3. **Timeline** — Table of offsets, events, and descriptions showing the scenario progression.

4. **Agent Resolution Space** — What commands are available and their realistic constraints.
   Explain what an agent should consider, not just what buttons it can press.

5. **FHIR Resource Mapping** — Table of domain concepts to FHIR resource types and seed labels.

6. **Effect Verb Mapping** — Which effect verbs each timeline event and branch uses.

7. **Parameters** — Table of tunable parameters with key, type, default, range, and purpose.

8. **Outcomes** — Possible endings: best case, partial resolution, worst case (deadline missed).

9. **Sources** — Cited references: clinical guidelines, standards, DOMAIN.md sections.

## Effect verb catalog

| Verb | Parameters | Description |
|------|-----------|-------------|
| `create_resource` | `resourceType` + resource fields | Create any FHIR resource |
| `update_resource` | `ref` (Type/id) + fields to patch | Update an existing resource |
| `set_appointment_status` | `ref`, `status` | Change appointment status |
| `emit_communication` | `message`, `subject`, opt. `recipient`, `sender` | Create a Communication |
| `raise_flag` | `subject`, `code`, `text` | Create a Flag (attention needed) |
| `clear_flag` | `ref` | Set Flag.status to inactive |
| `open_task` | `description`, opt. `for`, `owner` | Create a Task |
| `close_task` | `ref` | Set Task.status to completed |
| `mark_device_unavailable` | `ref` | Set Device.status to inactive |
| `mark_device_available` | `ref` | Set Device.status to active |
| `transition_run_state` | `target` | Signal state transition (typically `completed`) |

## Quality checklist

Before delivering a scenario pack:

- [ ] `uv run wardsim scenario validate <id>` passes
- [ ] `uv run wardsim scenario dry-run <id>` passes
- [ ] README has all required sections (narrative, blocker, timeline, resolution, sources)
- [ ] Every FHIR code was verified via `tx.fhir.org/r4` (never hallucinated)
- [ ] Timeline uses realistic lead times grounded in domain research
- [ ] Resolution space has domain-realistic constraints (not trivially solvable)
- [ ] All files have SPDX license headers
- [ ] Seed bundle uses `TransactionBundleBuilder` with `urn:uuid` refs and labels
- [ ] All `@label` references in effects correspond to seed bundle labels
- [ ] `make ci` passes (no engine code changes needed)

## Worked examples

Two complete scenario packs are included in the repository:

- **`scenarios/knee_replacement/`** — Total knee replacement with vendor rep and sterilisation
  disruptions. The reference scenario: straightforward timeline, mix of declarative and handler
  branches.

- **`scenarios/emergency_addon/`** — Emergency hip fracture bumps elective cholecystectomy.
  Demonstrates: multi-patient seed, parameterised timeline offsets, handler with deadline
  validation, coordination cascade across surgical teams.

Read both packs end-to-end before authoring your own.
