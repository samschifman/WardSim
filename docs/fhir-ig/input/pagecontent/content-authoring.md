# Content authoring

What a particular hospital *is* lives in `content/`, as data. The engine names no kind of unit,
role, place or service, and a test fails if it ever does. Adding a unit should need no change to
the engine.

Read `docs/DOMAIN.md` before writing content. Content must be researched and realistic, and
**every number traces to a row of `docs/full-hospital/research/parameter-register.csv`**.

## The pieces

| Piece | Says | Lives in |
|---|---|---|
| **Vocabularies** | The shared words: services, patient needs, roles, named points. Owned by no package | `content/vocabulary/` |
| **Hospital package** | What the building is and has: unit definitions, how many of each, how staffed, stand-ins, travel | `content/hospitals/<id>/` |
| **Population package** | Who comes through the door and what they need: arrival sources, journeys, and how many | `content/populations/<id>/` |
| **Behaviour package** | How staff work and document: which plug-in implementations, and their numbers | `content/behaviours/<id>/` |
| **Run manifest** | One of each package, a length, a start date, and optionally a seed, a snapshot, overrides | `content/runs/<name>.yaml` |
| **Disruption script** | Timed changes within one run | `content/disruptions/` |

The three packages are **separable**: a population names services, never units, so it runs
unchanged against any hospital that offers them. The kind of a parameter fixes which package may
carry it, so two packages can never set the same number.

## A unit definition

One YAML file. The worked example is
`content/hospitals/community-200/units/emergency-department.yaml`.

| Part | What it says |
|---|---|
| `offers` | The services this kind of unit provides |
| `places`, `equipment` | Kinds of place and equipment, with their states if they have any |
| `roles` | The roles that work here |
| `ordering` | Which ready work is taken first: `first_come`, `urgency_first`, `schedule_order` |
| `demand` | What starts a case: a service asked of the unit, and the chain that answers it. `only_if` restricts it to patients with given needs |
| `chains` | The work: steps and the order between them (`after`) — a graph, not a list |
| `measures` | Neutral quantities computed from the run log, defined between named points |
| `conversation` | What staff here can be asked, by role, and in which words |
| `equipment` | Kinds of device, each `mobile` (it goes to the patient; `rests` in the store or where it was used) or `fixed` (the patient goes to it, at a place of kind `at`), with the units that may borrow one (`lend_to`); how long it takes to clean between patients (`cleaned`), its faults per year and repair time (`faults`, `repair`), its planned maintenance (`maintenance_every`, `maintenance_takes`), and what staff call one (`name`, such as `Pump {n}`) (H35) |
| `waiting` | Waiting-area place kinds (each marked `waiting: true` among `places`), in the order they are used, where a patient waiting for a step sits (H36) |
| `caseload` | Who is responsible for how many patients (H31): a role, a `staffing_limit` parameter, the kinds of place whose occupants need someone, and optionally a service to ask for cover |
| `templates` | What is written to the record, as FHIR with placeholders. A part with `when: "{need:<code>}"` is written only for a patient with that need — a `Condition` only for a patient who has one |

### The layout (H40)

A hospital package may hold `layout.yaml`: where each unit sits on the viewer's board (a grid
cell and span), what to call each kind of place and device (a heading and one of them in a
sentence), which need colours a patient's token, which overview strips the timeline shows (a
level over time per unit, as a measure form computes it), and the sections of a patient's chart
with the FHIR resource types in each. Nothing but the viewer reads it, and it names nothing the
record holds. Without one, `wardsim content layout <hospital>` shows the default the viewer uses.

### A step

| Field | Meaning |
|---|---|
| `who`, `where`, `with_what` | The roles, the place and the equipment it needs; a place or equipment may be required in a state |
| `how_long` | `param:<name>` (the hospital's), `need:<code>` (the patient's own, drawn with them) or `zero` |
| `after` | The steps that must be done first |
| `only_if` | The values of a patient need for which the step is done at all |
| `holds` | Places, equipment or people kept across steps, and when they are let go |
| `asks_for`, `waits_for` | Ask another service for something; wait until it has answered |
| `time_limit` | How a wait can end other than by starting: a `deadline`, or a `hazard` — the patient's own chance per hour of giving up, named as `need:<code>`. A deadline's `anchor` may be `point:<code>`, and a hazard's `hazard_from` likewise, so the wait is counted from a named point the patient reached rather than from when this step became ready |
| `ordering` | The ordering rule for this step's queue, if not the unit's |
| `needs_sign_off` | A sign-off the step waits for: someone the unit's conversation catalogue says can sign it off must have said yes, for this patient (H39) |
| `requires` | Qualifications, from the qualifications vocabulary, the person filling a role must hold (H31) |
| `finds` | Needs the step finds out. A need some step finds — the triage level — cannot order a queue until that step is done for the patient; until then the patient comes before anyone whose urgency is known, in the order they came |
| `when_allowed` | Hours of the day and week the step may start |
| `sets` | The state it leaves a place or equipment in |
| `documents_as`, `documents_at_start` | The record template written when it finishes or starts |
| `point` | The named point reached, for measures |
| `time_critical` | Its timing is written to the run log, and compared with nothing |

**A chain never decides a clinical fact.** Whether a patient needs a test, how sick they are,
where they go next — the population drew that at arrival. A chain only reads it.

## A population

Arrival **sources** (how many a day, the shape over the hours and the weekdays) and **journeys**
(a share of arrivals, an acuity, needs, and the services needed in order, with branches on a
need). Everything about a patient is drawn once, at arrival, from their own random stream, stored
on them, and never redrawn or changed by delay. **Volume belongs here**, with the catchment it is
written for.

## A behaviour package

Binds implementations of the staff-facing plug-ins — staff rules, response, conversation,
documentation, charting, consequences — and carries their numbers. `plain` binds nothing: every
plug-in at its simplest. A package may **extend** another and state only what differs.

## Parameters

```yaml
- name: triage-duration
  kind: step_duration            # fixes which package may carry it
  value: {dist: lognormal, median: 5, sigma: 0.4, unit: minutes}
  traces_to: [ed_step_durations]  # rows of the parameter register
  confidence: Assumed             # High, Medium, Low or Assumed
```

Only rows whose role is *input* or *stand-in input* may be loaded. A row that is a **comparison
figure** — an outcome a run should produce — is loaded nowhere; comparing a run with it is the
judge's work.

## Stand-ins

A service the hospital needs but does not model is declared as a stand-in: it answers after a
drawn time, with nobody behind it. It is never invented silently, it is marked in the record as
not addressable, and no consequence may hang on its drawn delay.

## Checking

```bash
uv run wardsim content check community-200 community-adults plain
```

```bash
uv run wardsim content check-run ed-two-weeks
```

```bash
uv run wardsim content verify-codes
```

```bash
uv run wardsim content catalogue community-200
```

Each package has a `README.md` that says what it describes and where each number comes from.
Write it with the package, to the same standard as the existing ones.
