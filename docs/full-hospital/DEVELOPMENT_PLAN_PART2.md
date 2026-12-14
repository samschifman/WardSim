# WardSim — development plan, part 2: the whole hospital and its viewer

**Phases H27 to H60. Target release 0.7.0.** Written 10 December 2026; revised the same day after
an independent review (§12 lists what changed).

This plan continues `DEVELOPMENT_PLAN.md` (H0–H26, built). It does two things, in this order:

1. **Makes the simulator model what the viewer design found it could not** — every item in
   `CHANGES_NEEDED.md` — with the modelling **front-loaded**, as Sam asked.
2. **Builds the viewer** proposed in `VIEWER_DESIGN.md` and worked out in the mock-up at
   `docs/full-hospital/mockups/viewer-mockup.html`.

It is written for a model that was not in the conversations that produced it. Everything needed
is in the repository; nothing depends on memory of a chat.

---

## 0. How this plan is worked

**`DEVELOPMENT_PLAN.md` §0 applies in full and is not repeated here. Read it first.** In brief:
build straight through with no review stops; commit locally after each phase; never push, merge
or tag; when a question comes up, assume, log and continue; a failed check is logged and worked
around; a new session resumes from `PROGRESS.md` without asking.

What differs for part 2:

| | Part 2 |
|---|---|
| **Branch** | The same one: `full-hospital-expansion`. It is already pushed to a **public** repository; **do not push again** without Sam's word |
| **Commit prefix** | `H<N>:` continuing from H27. End with the `Co-Authored-By` line `CLAUDE.md` gives |
| **Progress** | A section per phase appended to `PROGRESS.md`; assumptions appended to `ASSUMPTIONS.md` (next row 118) and `DECISIONS.md` (new §21, numbered from 149) |
| **The one review** | After H60. Write `docs/full-hospital/REVIEW_PART2.md` in the form §0.6 gives, and stop |
| **Backlog** | `CHANGES_NEEDED.md` stays the backlog. When a phase closes an item, mark it **Done in H<N>** there, do not delete it. Add any new need found, as before |
| **Measurement** | §0.45 stands: no stand-up experiments unless something fails. Soaks and timings that a phase asks for are run in-process with the memory backend, as H26's were |
| **`make ci`** | Green before every checkpoint commit. The UI's tests are part of it |

**Five things this plan asks for that the first did not:**

- **Research before the numbers are used.** `CLAUDE.md` requires content to be researched and
  every number to trace to `docs/full-hospital/research/parameter-register.csv`. Phase H28 does
  the research for the whole of part 2 before any phase adds a parameter. No phase may invent a
  number.
- **Verify every code.** Any FHIR, SNOMED CT, LOINC or HL7 code written into content or the
  implementation guide is checked with `uv run wardsim content verify-codes`. Never write a code
  from memory. If the terminology server cannot be reached, mark the code **unverified** in the
  content file and in `PROGRESS.md` under "needs Sam", and carry on.
- **New behaviour is off until content turns it on, and the first unit is watched.** Every
  ability a modelling phase adds — caseloads, breaks, handover, lending, faults — does nothing
  for a hospital whose content does not ask for it. H27 records the emergency department's
  measures from a two-week run as a **baseline**. Each phase of part A ends by re-running it and
  recording that the measures are within tolerance of the baseline, **or** naming the change the
  phase made on purpose and why. A drift nobody can explain is a defect.
- **Say what agents will see change.** Whenever a phase changes what the record holds or what an
  event carries, add an entry to `CHANGELOG.md` in that phase, under an "Agent-visible" heading,
  not at the end. Outside agent systems read it.
- **The mock-up is the specification of behaviour, not code to port.** It is one file of plain
  JavaScript over data that is partly invented. Build the viewer properly in `ui/`; use the
  mock-up to settle what a thing should show and do. Where sources disagree, the later one wins:
  the mock-up, then `VIEWER_DESIGN.md` §12c, then the body of the design.

**Checks that need a real browser.** Unit and component tests run in jsdom, which has no layout
and no canvas. Where a phase's acceptance is about speed, scrolling or what fits on a screen
(H48, H49, H51, H52, H59), run it **once** in a real browser — the app's own preview, or
Playwright (Apache-2.0) added as a development dependency — and record the result and the
machine in `STRESS.md`, as H26 did. These are checks to run and write down, not tests in
`make ci`. In component tests, mock anything that draws to a canvas, the graph library included.

---

## 1. What to read before starting

| Document | For |
|---|---|
| `CLAUDE.md` | The rules of the repository |
| `docs/full-hospital/DEVELOPMENT_PLAN.md` §0 | How a plan is run |
| `docs/full-hospital/ARCHITECTURE.md` | The design: kernel, world, plug-ins, content, record, gateway, faces |
| `docs/full-hospital/CHANGES_NEEDED.md` | **The requirements for parts A and B.** Each item says what exists today and what is needed |
| `docs/full-hospital/VIEWER_DESIGN.md` | **The requirements for parts C to E.** Sections 3–9 are the design; 12 holds decisions; 12b and 12c are the latest review |
| `docs/full-hospital/mockups/viewer-mockup.html` | Open it in a browser and use every view before building any of them |
| `docs/full-hospital/PROGRESS.md`, `DECISIONS.md`, `ASSUMPTIONS.md`, `REVIEW.md` | What was built and decided in part 1 |
| `docs/DOMAIN.md`, `docs/fhir-ig/` | Hospital operations; the FHIR guide the record must stay true to |

---

## 2. Rules that bind every phase

These are tested where a test is possible. Breaking one is a defect, however good the feature.

1. **The simulator holds no agents and does not judge.** No scores, targets, thresholds, alerts
   or colours that mean good or bad — in the engine, the API or the viewer.
2. **The engine names no kind of unit, device, role or service.** The neutrality test scans
   `engine/`, `services/` and `shared/`. **The viewer is held to the same rule for what a
   hospital is made of**: nothing under `ui/src/viewer/` may name a kind of unit, place, role,
   service or device except in test fixtures. H48 adds a test that scans for it, using the
   vocabularies under `content/`.
   - **FHIR resource types and elements may be named.** FHIR is a standard, not hospital
     content: the viewer reads a name from `Patient.name` and may colour a graph by type.
   - **What a chart's sections are still comes from content.** Which resource types make up
     "results" or "orders" is in the hospital's layout file (H40), not in the viewer.
3. **The truth and the record are separate, and agents see only the record.** Nothing in part 2
   weakens this.
4. **The FHIR record is the one place for descriptive data** (`CHANGES_NEEDED.md` §0; Sam,
   10 December). What a thing *is* — a patient's name, birth date and record number; a person's
   name and qualifications; a device's kind and owner; a place's name — is written to the record
   and **read from there** by the viewer and by agents. The engine keeps a copy of a fact **only
   where its own behaviour needs it**, and then only the code, never the display text.
   - *Identity is in the record only.* A patient's name, birth date and record number are not
     fields of the truth. They are drawn when the registration is documented and written to
     `Patient`. Until then the patient has no name anywhere, and the viewer says "not registered
     yet". H29 has a test that the truth store's dump holds none of them.
   - *A worked example of "real need".* A step may require a qualification, so the engine holds
     each person's qualification **codes**. The name of the qualification, the person's name and
     everything else about them are in `Practitioner` and `PractitionerRole` only.
   - *Descriptive data can be late; it cannot be wrong or missing.* It has no truth to be checked
     against, so nothing could detect the error. The behaviours of H38 that write a wrong value
     or skip a write **never apply to it**. A stale record delays it like any other write.
5. **Same seed, same resolved parameters, same run.** Every new source of chance is a named
   random draw. Every phase that adds one extends the determinism test.
6. **Numbers live in data with a traced source.** A new number is a parameter with a row in the
   register, or it is not added.
7. **Behaviour that may change is a plug-in with a contract test.** Part 2 adds several; each
   gets a default, a contract test and, where the plan says so, a second implementation.
8. **Adding a unit needs no engine change.** Part B is the test of this. If a content phase finds
   it needs an engine change, that is a finding: make the change general, log it in
   `DECISIONS.md` as **[A]** flagged "engine change forced by content", and add it to the review.
9. **The picture is a pure function of the playhead.** The viewer's state at a moment is computed
   from the index and the moment, never accumulated by having watched. Replay is the base case;
   live is replay at the head.
10. **Open source only.** Every new dependency is OSI-approved and added to `docs/DEPENDENCIES.md`.

---

## 3. Decisions already taken

Do not reopen these. They are recorded in `DECISIONS.md` §20.

| # | Decision | From |
|---|---|---|
| 1 | The plan covers the viewer **and** every item in `CHANGES_NEEDED.md`, modelling first | Sam, 10 Dec |
| 2 | FHIR is the one place for descriptive data; do not repeat in the model what the record holds unless there is a real need | Sam, 10 Dec |
| 3 | Patient identity is in the record only; the truth does not carry it | Sam, 10 Dec |
| 4 | Same rules and same branch as part 1 | Sam, 10 Dec |
| 5 | The viewer has both a board and tables | `VIEWER_DESIGN.md` §12.1 |
| 6 | Schematic only; the layout file is shaped so coordinates could be added later | §12.2 |
| 7 | The replay index lives in the run bundle, as a `view/` folder that can be rebuilt from the log | §12.3 |
| 8 | Events agents receive name the agent write that caused them | §12.4 |
| 9 | Outside markers arrive by `setMarkers` **and** from a sidecar file the viewer can be pointed at | §12.5 |
| 10 | The timeline has a wall-clock axis when agents are shown | §12.6 |
| 11 | The viewer replaces the current dashboard once live viewing works; until then it is a page beside it | §12.7 |
| 12 | Within the viewer: the player, then seeing more, then the Record lens, then live | §12.8 |

---

## 4. The shape of what is built

### 4.1 Descriptive data: from content to the record

```
content package ──► engine (codes it needs to behave) ──► truth
        │
        └──────────► documenter ──► record (FHIR) ──► agents (gateway)
                                         │
                                         └──► run log ──► view index ──► viewer
```

- Content supplies descriptive data: name lists and distributions for patients; names,
  qualifications and units for staff; kinds, names and owners for devices; names for places.
- The **documenter** (`engine/wardsim_record/wardsim_record/documenter.py`) writes it. Static
  things — staff, places, devices — are written by `write_static` when a run is seeded. A
  patient's identity is written when the step that registers them is documented.
- The viewer never reads a live FHIR server for a replay: it reads the **writes the run logged**,
  through the view index, so it can show the record as it stood at any moment. That is still
  "from FHIR": the resources are the ones the run wrote, unaltered.

### 4.2 The view index

A `view/` folder inside a run bundle, built when a run ends and rebuildable with
`wardsim run index <bundle>`. **`VIEWER_DESIGN.md` §7.2 is the authority** for what it holds and
what the files are called; H45 fixes the exact format and updates that section if it must differ.

| File | Holds |
|---|---|
| `view/index.json` | Format version; run id; the run's span in each axis; which hour holds which sequence numbers; counts; the other files with content hashes |
| `view/catalogue.json` | What exists for the whole run and does not move: units, places, people, devices, each with its id and the reference of its FHIR resource; the layout as it was; the roster for the whole run, shifts and planned maintenance to come included |
| `view/keys/<n>.json` | The state at the start of each simulated hour, **only what is live**: every place, person on shift, device, patient in the building, open case, outstanding request, and for the record **the id and version** of each resource about them. Finished cases and departed patients are left out, so a keyframe does not grow with the run |
| `view/record/<n>.json` | **Every version of every resource the run wrote, stored once**, by resource id, in chunks. A keyframe points into it; it is never repeated in one |
| `view/chunks/<n>.json` | The log for that hour, reduced to what the viewer uses: sequence, simulated and wall time, kind, visibility, actor, cause, and the subject, place, person, device and unit each entry involves (`CHANGES_NEEDED.md` §4.7) |
| `view/subjects/`, `view/people/`, `view/devices/`, `view/units/` | For each patient, member of staff, device and unit: where their entries are, so a whole history can be drawn without scanning every hour |
| `view/series.json` | Overview series at a fixed step, one per strip the layout names |
| `view/measures.json` | The run's measures, as the bundle already holds them |

State at a moment is the keyframe before it with that hour's chunk applied up to it. Nothing
else. The size of the whole index must grow **in proportion to the run's length**, not faster;
H45 measures it.

### 4.3 The viewer's structure

Under `ui/src/viewer/`. Everything is new; the existing `ui/src/fhir/` hooks and
`ui/src/pages/chart/` sections are reused where they can take their data as props.

| Folder | Holds | Tested by |
|---|---|---|
| `data/` | Fetching and caching the index, keyframes, record chunks and log chunks; the live stream | Unit tests against a fixture bundle |
| `model/` | **Pure functions.** `stateAt(index, t)`; the unit model the mock-up calls `models()`; the lens; staff, device, request and patient facts; record-as-of; version differences | Unit tests. This is where most tests live |
| `store/` | The playhead, lens, view, selection and trail; the address | Unit tests |
| `board/` | Units as tile, panel and expanded; cells, tokens, dots, squares; the legend; the hospital line | Component tests |
| `panels/` | One detail panel per kind of selection; the trail; the related-thing card | Component tests |
| `lists/` | The list view (search, filter, sort, pages) and each list | Component tests |
| `records/` | The record page shell and the four record pages | Component tests |
| `timeline/` | Controls, strips, marks, axes, zoom | Component tests |
| `embed/` | The `postMessage` contract and markers | Unit tests |

**The selection model, as the mock-up settled it:** one thing is selected at a time, of any kind;
the detail panel shows it and never substitutes something else; a trail records how the panel got
there; a selection made from inside the panel or from a row of a record page extends the trail,
one made anywhere else starts it again.

**New front-end dependencies allowed without asking:** `vis-network` (Apache-2.0 or MIT) for the
record graph; Playwright (Apache-2.0), development only, for the browser checks of §0. Anything
else: check its licence, add it to `docs/DEPENDENCIES.md`, log an **[A]**.

---

## 5. Sequence

| Part | Phases | What it gives |
|---|---|---|
| **A. The model** | H27–H39 | Research for everything; then the engine can express what `CHANGES_NEEDED.md` §1–§5.5 says it cannot, and descriptive data reaches the record |
| **B. The hospital** | H40–H44 | Content: equipment, wards, bed management, imaging, laboratory, transport, operating suite, outpatients, disruptions |
| **C. Replay plumbing** | H45–H47 | The view index, playback over the API, an observer stream |
| **D. The viewer** | H48–H55 | The player, the board, selection, lists, record pages, lenses, the timeline, measures and schedules |
| **E. Live and outside** | H56–H58 | Live viewing, the dashboard replaced, embedding, markers, clips, two runs side by side |
| **F. Finish** | H59–H60 | Scale, access, documents, release 0.7.0, the hand-over |

Research is first because the modelling phases add parameters. A is before B because content
needs the engine's new abilities. B is before D so the viewer is built against a hospital that
has wards, equipment and staff movement, not against one unit. C is after B so the index is
designed for the entities that then exist — but H37 proves the log is complete enough to build it
from, twelve phases earlier.

---

# Part A — The model

## Phase H27 — Start; a baseline; and three debts that later phases need paid
`Size: M` · `Depends on: H26`
**Goal:** part 2 is under way, the first unit's behaviour is on record, and three engine limits
that would distort a larger hospital are gone.

**Tasks:**
- Start the part 2 section of `PROGRESS.md`. (`CLAUDE.md` already names this plan.)
- **The baseline.** Run the emergency department for two weeks, plain and with human limits, and
  commit its measures as `docs/full-hospital/findings/H27-baseline.md`, with the tolerance each
  is to be held to. §0's regression check compares against this.
- **Retire finished cases** (`CHANGES_NEEDED.md` §3.4). Once a case is complete and its last
  entry is in the log, remove it and its departed subject from the truth store's live set, in
  `engine/wardsim_kernel/wardsim_kernel/truth.py`. Snapshots and replay must still work.
- **Audit everything that counts or names by what is in memory.** Retirement breaks any code that
  assumes finished things are still there. A known case: `start_case` in
  `engine/wardsim_world/wardsim_world/world.py` numbers a new case by counting the subject's
  cases, so a second case for a returning patient would reuse an id. Find every `truth.query` and
  `truth.all` whose result is counted, or used to make an id or an ordinal, in `engine/` and
  `services/`; replace each with a counter that survives retirement, or with the log. List what
  was found in `PROGRESS.md`. Add a test: a subject with a retired case starts another and gets a
  new id.
- **Ordering by step** (§1.6). Let a step name the ordering that applies to its queue, defaulting
  to the unit's. A fact found by a step — triage level — is usable for ordering only after the
  step that finds it; before that the subject is ordered by arrival. Change the emergency
  department's content so triage is first come, first served. **This one is on, on purpose:** it
  mends a known defect. Take the baseline **after** it, and describe the change.
- **A wait measured from a named point** (§3.3). A time limit and a hazard can be anchored to a
  point from the shared vocabulary (`Deadline.anchor` in
  `engine/wardsim_content/wardsim_content/schema.py` gains `point:<name>`).

**Acceptance:** a four-week run in-process holds memory flat after the first days (record the
figure). Replay of a two-week run reproduces it exactly. The audit's list is in `PROGRESS.md` and
the returning-subject test passes. The lowest-acuity patients no longer queue for triage behind
nursing care in a slowed run. The baseline is committed.
**Closes:** §1.6, §3.3, §3.4.

## Phase H28 — Research for the whole of part 2
`Size: L` · `Depends on: H27`
**Goal:** every number parts A and B will add has a source before a phase needs it.

**Tasks:** for each of the following, find public sources, record them with their licence, add
register rows, and extend `docs/DOMAIN.md`:
- **Staff:** breaks, handover length, sickness absence rate, nurse-to-patient ratios by unit
  (needed by H31–H33).
- **Equipment:** counts of each mobile kind per bed by unit type, cleaning times, fault and
  maintenance rates, time to fetch a borrowed device (needed by H34, H35).
- **Patients:** reasons for emergency visits by triage level; the age and sex distribution
  identity must agree with (needed by H29, H30).
- **Inpatient wards and critical care:** beds, length of stay by route, discharge timing by hour,
  bed cleaning times.
- **Bed management and transport; imaging and the laboratory; an operating suite; an outpatient
  clinic:** who does the work, task and turnaround times, downtime, session shapes.
- Derived tables go under `working/` and are **not** committed (`DECISIONS.md` §14.5, §19.136).

Where no source can be found for a number, it is entered as an **assumption** in the register
with that word, and listed in the review.

**Acceptance:** every parameter phases H29–H44 name exists in the register with a source or the
word assumption; `DOMAIN.md` has a section for each kind of unit to be written and for staff and
equipment.
**Retires risk:** numbers written from imagination; a modelling phase blocked on a number.

## Phase H29 — Descriptive data in the record
`Size: L` · `Depends on: H28`
**Goal:** who and what things are is supplied by content, written to the record, and nowhere else
unless behaviour needs it.

**Tasks:**
- **An identity plug-in.** A new interface in `engine/wardsim_plugins/wardsim_plugins/interfaces.py`:
  given a subject's id and what the population package says, return the fields of an identity.
  The default draws, by a named random draw keyed on the subject, a family and given name from
  lists in the population package, a birth date consistent with the age distribution the
  population already has, an administrative sex, and a record number in a format content gives.
  Names must be plainly synthetic: the lists live in content with a note of where they came from.
- **Written at registration, not before.** The documenter calls the plug-in when it renders a
  template that asks for identity, through new placeholders in
  `engine/wardsim_record/wardsim_record/templates.py` — `{identity:family}`, `{identity:given}`,
  `{identity:birth-date}`, `{identity:sex}`, `{identity:record-number}`. The truth's `Patient`
  entity gains **no** field.
- **Patient resource:** `name`, `birthDate`, `gender`, and an `identifier` typed as a medical
  record number. Verify the identifier type code before writing it.
- **Staff:** content gives each person a name; the hospital package says how. `write_static`
  writes `Practitioner.name` and a `PractitionerRole` naming the unit and the role.
- **Places:** `Location.name` becomes a name a person would say, from the hospital package; the
  id stays as it is.
- **The rule, tested:** a test dumps the truth store of a run and fails if any identity field or
  any display name appears in it.
- Update `docs/fhir-ig/` — the profiles for Patient, Practitioner, PractitionerRole and Location —
  and `FHIR_COVERAGE.md`. The guide's drift tests must pass. `CHANGELOG.md`, agent-visible.

**Acceptance:** in a run, a patient's `Patient` resource appears when registration is documented
and carries a name, birth date, sex and record number; before that moment the record has nothing
of them. Two runs with one seed write identical identities. With the stale-record behaviour, the
identity arrives late with the rest. The truth dump test passes. Baseline held.
**Closes:** §0 (mechanism), §1.7, §4.8.

## Phase H30 — Why a patient came
`Size: M` · `Depends on: H29`
**Goal:** the record says why each patient is there.

**Tasks:**
- The population package gives every patient a presenting complaint, from H28's rows; the seven
  researched conditions keep theirs.
- The hospital package's templates write a reason for the visit on the `Encounter` and a
  `Condition` for a modelled condition, at the step where a clinician would record it. Codes
  verified.
- The complaint is a patient need the engine may hold as a code, since journeys branch on needs.
  Its display text is in the record only.
- `CHANGELOG.md`, agent-visible.

**Acceptance:** every finished emergency visit in a two-week run has a reason in the record; the
share of each reason is within tolerance of its register row; no code is unverified, or each
unverified code is listed under "needs Sam". Baseline held.
**Closes:** §4.1, §4.2.

## Phase H31 — Staff: qualifications, caseloads, and beds nobody can staff
`Size: L` · `Depends on: H29`
**Goal:** a person can be responsible for several patients at once up to a limit, a place can be
there and unusable for want of staff, and work can require a qualification.

**Tasks:**
- **Qualifications.** Content gives each role, and optionally each person, qualifications from a
  new shared vocabulary: specialities, skills, roles a person can act in, units they can work in.
  The engine holds the **codes** on `Person`. A step's `who` can require a qualification as well
  as a role. The record carries them in `Practitioner.qualification` and
  `PractitionerRole.specialty`; codes verified.
- **Caseload.** A new kind of hold: a case takes a **share** of a person of a role for as long as
  it holds a place, up to a limit that is a parameter of the unit and role. `Person` records the
  cases it is responsible for. This is separate from being busy with a step.
- **A place that is not staffed.** A subject can be given a place only if someone has room on
  their caseload. A place that is free and clean with nobody able to take another patient is in a
  distinct, recorded condition — not staffed. In the record use `Location.operationalStatus`;
  verify the code.
- **When staffing falls below the patients already in beds** — a person goes absent, the next
  shift is smaller, staff are moved away (H32). A new plug-in decides, with three implementations
  and a contract test for each:
  - *spread* (the default): the patients are shared among those remaining, who may go over their
    limit; no patient loses a carer; the unit takes no new patient until it is back within limit;
  - *uncovered*: patients beyond the limit have nobody responsible, recorded as such, and any
    step for them that needs that role waits;
  - *call in*: a request for cover is raised, to be answered as content says.
  Whichever applies, the truth records that the unit is over its limit and by how many. Nothing
  says whether that is acceptable.
- Placement, in `world.py`, prefers a staffed place and says why when it can find none.
- A measure form, or a filter on occupancy, for places not staffed and for patients over the
  limit, over time — counts, nothing more.
- **Off unless content sets a limit.** The emergency department's nursing stays as it is
  (assumption 65) in this phase.

**Acceptance:** a test unit with ten places and staff for six fills six and holds four as not
staffed; adding a person opens places with no other change; removing one from a full unit
behaves as each of the three rules says; a step that requires a qualification waits for a person
who has it and the wait names the cause. Baseline held, unchanged.
**Closes:** §1.2, §1.9.

## Phase H32 — Staff: moving between units, and absence with a reason
`Size: M` · `Depends on: H31`
**Goal:** staff can be moved to where the pressure is.

**Tasks:**
- **Moving.** `Person` gains a home unit and a working unit. A reassignment — for a time, or until
  undone — can come from a disruption script, from a rule, or from outside. A person can go only
  where their qualifications allow (H31). Travel takes the time the hospital's travel table gives.
  The unit left behind is subject to H31's rule for a shortfall.
- **From outside, through the record.** An agent asks for a move the way it asks for anything: a
  request for a service — a staffing service content defines — which a person behind it, or a
  stand-in, accepts or refuses under a rule that is a plug-in. The gateway needs no special case.
  Log the choice of FHIR shape as **[A]**.
- **Absence with a reason.** `staff_absent` carries a reason from a list in content. In the record,
  use the element of `PractitionerRole` that says a person is not available and why.
- **The roster ahead of time** (§1.8): a function that gives every person's shifts, breaks and
  planned absences for the whole run from the resolved content, for the view index to carry.
- `CHANGELOG.md`, agent-visible.

**Acceptance:** a script that moves two nurses from one test unit to another opens places in the
second and applies the shortfall rule in the first; the move shows in the truth, the log and the
record. A request for a move from an agent identity is accepted or refused by rule and logged
with its cause. Baseline held, unchanged.
**Closes:** §1.1, §1.3, §1.8.

## Phase H33 — Staff: breaks, handover, staying late, and who has noticed
`Size: M` · `Depends on: H32`
**Goal:** the ordinary frictions of a shift exist.

**Tasks:**
- **Breaks.** A shift can have breaks: time on shift when a person takes no new work. Parameters
  from H28.
- **Handover.** At a change of shift, work that occupies both the leaving and the arriving person
  for a time content gives. While it runs, neither takes new work. With a caseload, the
  responsibility passes at the end of it.
- **Staying late**, named: a person busy after their shift ends is marked so in the truth.
- **Noticing.** With human limits, log a note when a person first sees a piece of ready work
  (§1.5), naming the person and the work.
- **All off unless content asks.** A behaviour package turns them on.

**Acceptance:** a shift change with handover delays new work by the handover time and loses
nothing; a break removes a person for its length and returns them. Baseline held, unchanged with
these off; with them on, the change in each measure is recorded and described.
**Closes:** §1.4, §1.5.

## Phase H34 — Equipment: kinds, where a device is, and lending
`Size: L` · `Depends on: H29`
**Goal:** the engine can express any kind of device, fixed or mobile, where it is and who has it.

**Tasks:**
- **A vocabulary of device kinds** in content. `EquipmentKind` in `schema.py` gains: fixed or
  mobile; its states; whether it is cleaned between patients and for how long; which other units
  may borrow it. All numbers are parameters from H28.
- **Where it is.** A mobile device has a location of its own when nobody holds it: a store, or
  the last place it was used, by a rule content chooses. A fixed device is a place a patient goes
  to, with a queue: model it so a step can require the patient to be at it.
- **Lending.** A new plug-in decides where a step's device comes from when its own unit has none:
  the default **never borrows**; a second implementation borrows from units the kind allows,
  taking a fetch time. The device keeps its owner and is at the borrower until returned.
- The engine holds a device's kind and state because steps need them. Its name is in the record.

**Acceptance:** a test unit with three mobile devices and five patients who need one shows two
patients waiting on the kind; with borrowing allowed, a device comes from a second unit after the
fetch time and goes back. Baseline held, unchanged.
**Closes:** §2.2, §2.3, §2.6 (engine side).

## Phase H35 — Equipment: faults, maintenance, history, and the record
`Size: M` · `Depends on: H34`
**Goal:** a device can be broken or due for maintenance, its history can be read back, and the
record says what it is and where.

**Tasks:**
- **Out of service, with a reason.** A fault is drawn, at a rate and for a time content gives;
  maintenance is scheduled and known ahead. A disruption can force either. Each is logged against
  the device.
- **Cleaning** between patients where the kind says so.
- **In the record:** a `Device` carries what it is (kind, a name staff would use, owner) and where
  it is, so the record can be wrong about where. Verify every code. Whether a maintenance
  schedule belongs in the record is an **[A]**: the default is that it is in the truth and the
  view index, and the record says only whether the device is usable.
- `CHANGELOG.md`, agent-visible.

**Acceptance:** a fault takes a device out and puts it back; a scheduled maintenance appears in
the roster of the run before it happens; a device's whole history can be read from the log by its
id. Baseline held, unchanged.
**Closes:** §2.4, §2.5, §2.7.

## Phase H36 — Places and movement
`Size: M` · `Depends on: H27`
**Goal:** a patient between units is somewhere, and waiting has a place.

**Tasks:**
- **In transit** as a condition of a case: from, to, who is moving them, since when. Travel stops
  being a bare delay. Placement in the receiving unit is held for the patient on the way.
- **Waiting areas** as kinds of place with a capacity. A subject waiting for a step is in one
  where the unit has it; a unit without one behaves as now.
- The record's `Encounter.location` shows a planned and an active place where the hospital's
  templates say so. `CHANGELOG.md`, agent-visible.

**Acceptance:** in a test fixture with invented names, a patient moving between two units is in
neither and is listed as in transit with the person moving them; a waiting area of ten holds ten
and the eleventh waits where content says. Baseline held, unchanged.
**Closes:** §3.1, §3.2.

## Phase H37 — What a run records about itself
`Size: M` · `Depends on: H33, H35, H36`
**Goal:** the log says enough for a viewer and an agent system to follow what happened, and that
is proved before the hospital is built on it.

**Tasks:**
- **Each log entry names what it involves**: subject, place, person, device and unit, where they
  apply (§4.7). Add them where the entry is made, not by guessing afterwards.
- **Disruptions carry a name and a description** in the log, and whether they were planned (§5.5).
- **Requests are followable**: asked, by which unit, of which service, for whom, answered when and
  by whom or by a stand-in. Check the log already holds each; add what is missing.
- **Conversations are whole**: the question, who asked it, the reply, and the time between.
- **Events agents receive name the agent write that caused them** (§4.3; decision 8): a request
  id, in the CloudEvents envelope in `shared/wardsim_contracts/`. Run `make schema`; update the
  event documentation in `docs/fhir-ig/`.
- **Simulated time, sequence number and run id on every response** from the gateway and the
  control face (§4.4), as headers. Document them.
- **A rough reducer, to prove the log is complete.** A throwaway Python function that rebuilds
  the truth and the record at a moment from the log alone. It is not the index; it is the check
  that an index can be built. H45 replaces it.
- Give the log a format version, so a tool can tell a bundle from before this phase.
- `CHANGELOG.md`, agent-visible.

**Acceptance:** for fifty random moments of a two-week emergency-department run, the rough
reducer's truth and record equal a snapshot taken at that moment by the engine. A test reads the
log and, with no other input, lists for one patient every place, person, device, request and
conversation they were part of. An agent's write and the event it causes share an id. Every
gateway response carries the three headers.
**Closes:** §4.3, §4.4, §4.7, §5.5.
**Retires risk:** finding at H45 that the log cannot support the index.

## Phase H38 — The other ways a record goes wrong
`Size: M` · `Depends on: H29`
**Goal:** the record can be wrong, have gaps, and follow local habit, as well as lag.

**Tasks:**
- Three further implementations of the documentation plug-in, or one with three settings: a
  **wrong** entry (a field written with a plausible other value, at a rate), a **gap** (a write
  that never happens, at a rate), and **local practice** (a unit writes a thing differently or at
  a different step). Rates are scenario settings with no claim to realism, and say so.
- **They apply only to what the truth can check.** Where a patient is, what stage they are at,
  whether a device is free: yes. Descriptive data — identity, names, kinds, qualifications — is
  never altered or dropped (rule 4). A test asserts it.
- A behaviour package for each, extending `stale-record`. Divergence, on the observer face, says
  which kind each difference is.

**Acceptance:** with each behaviour, the observer's divergence lists differences of that kind and
no other; with none, the record equals the truth wherever the truth is documented; under every
behaviour, every `Patient` that exists carries a complete identity.
**Closes:** §4.5.

## Phase H39 — Small debts from part 1
`Size: M` · `Depends on: H37`
**Goal:** the items of `CHANGES_NEEDED.md` §7 that belong to the engine and services are closed
or logged as not closed.

**Tasks:** each is independent; do what is tractable and log the rest.
- An extension package can change one line of a unit definition, not only replace the whole.
- A check and a sign-off change something in the world.
- A message can interrupt the step in hand, by a plug-in rule.
- The capability statement lists the gateway's refusals.
- Seasonal variation is loaded.
- The images build for arm64 as well as amd64.
- OpenTelemetry health export, if cheap.

**Acceptance:** each item is marked done or not done in `CHANGES_NEEDED.md` with the reason.
Baseline held, unchanged.
**Closes:** the engine and service rows of §7.
**Milestone:** the engine can express everything in the backlog.

---

# Part B — The hospital

## Phase H40 — The first unit, completed; and the layout
`Size: M` · `Depends on: H30, H35, H39`
**Goal:** the emergency department has equipment and a layout, and the hospital says how it is
drawn.

**Tasks:**
- Equipment in the emergency department's unit definition, of the kinds the research supports,
  with steps that need them (§2.1).
- **`layout.yaml`** in the hospital package (§5.4), with its schema and loader in
  `engine/wardsim_content/`, a check in `wardsim content`, and a default generated when a package
  has none. It says: where each unit sits on the board; what each unit calls its kinds of place;
  which need colours a patient's token; which overview strips the timeline shows; **the sections
  of a patient's chart and which resource types fall in each** (§4.6); what to call each kind of
  device.
- Regenerate each hospital's `CATALOGUE.md`.

**Acceptance:** the layout check passes for both hospital packages; a hospital with no layout
file gets a usable default; the emergency department's measures differ from the baseline only
where waits for equipment explain it, and that is described.
**Closes:** §2.1, §2.6 (content side), §4.6, §5.4.

## Phase H41 — Wards, critical care and bed management
`Size: L` · `Depends on: H33, H40`
**Goal:** an admitted patient goes to a real bed that someone found, cleaned and staffed.

**Tasks:**
- Unit definitions for a medical ward, a surgical ward and critical care, each with beds that are
  clean, occupied, need cleaning or being cleaned; caseloads (H31); equipment (H34, H35);
  admission, stay, discharge and bed turnover as chains.
- Bed management as a service with people behind it, replacing the stand-ins for inpatient and
  critical-care bed placement. Bed cleaning as a service.
- Arrivals to the wards that do not come through the emergency department, from the population
  package. A patient may be admitted more than once (H27's audit makes that safe).
- Starting full (H19's warm-up) extended to the new units.
- **No engine change.** If one is needed, rule 8 applies.

**Acceptance:** in a two-week run, patients admitted from the emergency department wait there for
a ward bed for a cause the log names — no clean bed, no staffed bed — and the wait's distribution
is recorded beside the register's source figure. Ward occupancy and length of stay are within
tolerance of their rows. A ward short of staff holds beds as not staffed.
**Closes:** §6 rows 1 and 2.

## Phase H42 — Imaging, the laboratory and transport
`Size: L` · `Depends on: H36, H41`
**Goal:** a result is late for a reason, and a patient between units is being moved by someone.

**Tasks:**
- Imaging as a unit whose places are fixed machines, with a queue, staff, mobile devices that go
  to other units, faults and maintenance.
- The laboratory as a unit with its own steps and turnaround by test.
- Transport as a unit of porters; patients in transit (H36) are with one.
- Each replaces its stand-in. Keep the stand-ins available in a variant hospital package so the
  simpler hospital still runs.

**Acceptance:** with the scanner out of service by script, requests for it wait and the log says
why; the turnaround distributions match their rows within tolerance; no patient is in transit
without a porter.
**Closes:** §6 rows 3 and 4.

## Phase H43 — The operating suite and an outpatient unit
`Size: L` · `Depends on: H41`
**Goal:** units that run to a booking.

**Tasks:**
- An operating suite: sessions booked ahead, cases with planned and actual times, turnover,
  recovery, and the bed each patient needs afterwards.
- An outpatient unit with scheduled arrivals and a waiting room that is a place (H36).
- The record carries the bookings as appointments; codes verified. `CHANGELOG.md`, agent-visible.

**Acceptance:** a week's operating list runs with late starts and overruns whose distribution
matches its row; a cancelled case frees its slot; the outpatient waiting room fills and empties
with the session.
**Closes:** §6 rows 5 and 6.

## Phase H44 — Disruptions, run manifests, and a soak
`Size: M` · `Depends on: H42, H43`
**Goal:** the whole hospital runs for weeks, and the things that go wrong are scripted.

**Tasks:**
- A library under `content/disruptions/`: a sick call with a reason; a surge; a scanner fault;
  planned maintenance; staff moved between units; a ward closed. Each named and described (H37).
- Run manifests: the whole hospital for two and four weeks, plain and with each behaviour.
- A four-week soak in-process. Record memory, time and the measures. Compare with the register.
- Update `STRESS.md`.

**Acceptance:** the four-week run completes, replays exactly, and holds memory flat (H27). Every
measure is reported beside its source figure with no judgement attached. Anything outside
tolerance is listed, not tuned away without a note.
**Milestone:** the hospital the viewer will show exists.

---

# Part C — Replay plumbing

## Phase H45 — The view index
`Size: L` · `Depends on: H37, H44`
**Goal:** a finished run can be opened at any moment in under a second, and its index does not
outgrow the run.

**Tasks:**
- Build `view/` (§4.2) in `engine/wardsim_kernel/wardsim_kernel/bundle.py` or a module beside it,
  from the log alone. Built when a run closes; `wardsim run index <bundle>` rebuilds it.
- **Keyframes hold only what is live, and point at record versions; the record is stored once.**
  The lookups for patients, people, devices and units are part of the format.
- Fix and document the format, with a version number, in `ARCHITECTURE.md`, in
  `VIEWER_DESIGN.md` §7.2, and as JSON Schema under `make schema`.
- A reference reducer in Python, replacing H37's rough one. The viewer's TypeScript reducer (H48)
  must agree with it on fixtures; commit a small fixture bundle for both to be tested against.
- **Bundles from before H37** lack the fields the index needs. `wardsim run index` refuses them
  with a message that says so and names the log's format version. It does not guess.
- Measure in-process and record: the size of the index for one, two and four weeks; the largest
  single file; the time to produce the state at an arbitrary moment.

**Acceptance:** rebuilding the index of a bundle gives byte-identical files. For a hundred random
moments of a two-week run, the reducer's state equals the state obtained by replaying the log
from the start. The index for four weeks is no more than about twice the size of that for two.
A whole history for one patient, one person and one device is produced by reading only the files
its lookup names. Deleting `view/` loses nothing.
**Closes:** §5.1.

## Phase H46 — Playback over the API
`Size: M` · `Depends on: H45`
**Goal:** the viewer can fetch a run.

**Tasks:**
- Read-only endpoints under `/api/observer/runs/{run}/view/…` in
  `services/api/wardsim_api/routers/observer.py`, serving the index files with cache headers.
  The API service reads bundles from a read-only mount; compose and Helm gain it.
- Agents are refused, as on every observer endpoint; a test proves it.
- Regenerate OpenAPI.

**Acceptance:** with only the API and a bundle directory, a client lists runs and fetches any
index file. An agent identity gets a refusal on each.
**Closes:** §5.2.

## Phase H47 — A stream for observers
`Size: M` · `Depends on: H46`
**Goal:** a run in progress can be watched.

**Tasks:**
- An observer stream, closed to agents, carrying log entries as they are made, in the reduced
  form of `view/chunks`. A live keyframe on request: the state now.
- A run in progress has a partial index: keyframes, record chunks and log chunks are written as
  each hour closes.

**Acceptance:** a client that connects mid-run gets the state now and then every entry, and its
state at the end equals the finished index's. An agent identity is refused.
**Closes:** §5.3.

---

# Part D — The viewer

**Before H48, open the mock-up and use it.** Each phase below names the sections of
`VIEWER_DESIGN.md` it builds. Every phase ends with component tests for what it added and a pass
of the viewer's neutrality test (rule 2).

## Phase H48 — The player
`Size: L` · `Depends on: H46`
**Goal:** open a finished run and move through it.
**Builds:** design §3, §5.1, §5.2, §7; the address (§12c).

**Tasks:**
- `ui/src/viewer/` as §4.3 lays out. A route for a run. The data layer; the reducer, tested
  against the fixture bundle and agreeing with the Python one.
- The store: playhead, playing, speed, lens, view, selection, trail. **The address** holds run,
  moment, view, lens, selection and open record; the browser's Back and Forward work; a link
  opens at the same moment.
- The timeline's controls: play, pause, step back and forward, speeds, drag to scrub, the
  keyboard. The clock in the header.
- The board at its simplest: units from the layout, each with its places and who holds them,
  under the Truth lens.
- The viewer's neutrality test, as rule 2 words it.

**Acceptance:** a link copied at one moment opens at it; the neutrality test passes.
**Browser check (§0):** a two-week run opens in under two seconds and scrubs without a visible
stall; record the figures and the machine.

## Phase H49 — What a unit shows
`Size: L` · `Depends on: H48`
**Builds:** design §4.1, §4.6, §4a, §4b (the panel), §4c (the panel), §12c tiles.

**Tasks:**
- One unit model for every unit, as §4a's table: waiting here; waiting elsewhere for a place
  here; places by kind with state; equipment; staff; what patients are waiting for; requests sent
  and received.
- Three sizes: tile, panel, expanded. Expanded is the unit's own tracking board (§4.6), its two
  columns scrolling separately.
- Tokens, cells, staff dots, equipment squares, with the marks the mock-up's legend lists. A
  place that is not staffed, a unit over its caseload limit (H31) and a patient in transit (H36)
  have their own appearance, designed here; none uses a colour that means bad. Past forty, dots
  and squares become a bar with counts.
- The hospital line; the grouped legend that lists only what is on screen.
- Age on a waiting token as a continuous shade. **No threshold colour.**

**Acceptance:** the whole hospital of H44 is drawn by one function with no branch on a unit's
kind.
**Browser check:** twenty units fit one screen as tiles; an expanded unit of sixty places scrolls
its places under a fixed heading.

## Phase H50 — Selection, the detail panel and the trail
`Size: L` · `Depends on: H49`
**Builds:** design §4.4, §12c.

**Tasks:**
- Anything drawn can be selected: a unit, a place, a patient, a member of staff, a device, a
  request, an event, an agent, a disruption, a resource. A panel for each, showing what §4.4's
  table and the mock-up show, with links to whatever is involved.
- **Identity from the record:** a patient's name, birth date with age, and record number, read
  from the `Patient` resource as it stood at the playhead; "not registered yet" before it exists.
  Staff and device names likewise from their resources.
- The related-thing card, so buttons that act on a patient inside another panel are visibly the
  patient's. The trail and its rules (§4.3 above).
- Cells, rows, squares and marks take keyboard focus and Enter.
- A selection the playhead has left behind says so and offers to move the playhead to it.

**Acceptance:** from any selection, every person, place, device and request involved is one click
away and the trail leads back; nothing in the panel is ever a different kind of thing from what
was clicked; the whole board can be worked by keyboard.

## Phase H51 — Lists
`Size: M` · `Depends on: H50`
**Builds:** design §4.2, §4.5, §4e.

**Tasks:**
- One list component: a search box, a filter, columns that sort, pages of 25 under a heading that
  stays put, rows built only for the page shown, state kept as the playhead moves. While time
  plays a list holds still and says it has changed.
- Six lists: Patients across the whole hospital; Staff, on shift or everyone, filterable by
  qualification; Equipment; Requests; Agents; Activity. Selecting a row selects that thing and
  never moves the playhead.

**Acceptance:** every column sorts correctly, durations and times included, in a unit test.
**Browser check:** with four hundred patients and a thousand devices each list answers a search
in under a hundred milliseconds.

## Phase H52 — Record pages
`Size: L` · `Depends on: H51`
**Builds:** design §4.7, §4.7a, §4c (record), and a unit's record page (§12c, left undone).

**Tasks:**
- One record page shell: a one-line banner that says what kind of record it is; sections as
  counts that filter; a searchable, sortable, paged list; a visual beside it; a Back that says
  where it goes. While one is open no view is marked in the header.
- **Patient:** the chart. Sections come from the layout (H40). The record graph with
  `vis-network`, drawing what the section filter leaves and grouping the rest; each write with
  what it changed. Reuse `ui/src/pages/chart/` sections where they fit.
- **Staff:** schedule, past and to come (H32); work done; patients cared for; conversations;
  qualifications; what the record holds. Their days, a row a day.
- **Device:** history; uses; faults and maintenance, planned included; patients; where it has
  been; what the record holds. Its days.
- **Unit:** occupancy over the run; roster against who came; requests sent and received;
  disruptions; equipment; its measures.
- Each page reads a whole history through the index's lookups (§4.2), never by scanning.

**Acceptance:** each page opens from its panel and returns to where it was opened from; under
the Record lens each page shows only what the record holds.
**Browser check:** a patient with three hundred resources is readable and its graph does not
overlap its labels.

## Phase H53 — The lenses
`Size: M` · `Depends on: H52`
**Builds:** design §4.3, §12b "consistency under the lens".

**Tasks:**
- For **every** view, panel and record page, a decided appearance under Truth, Record, and Where
  they differ. Write the table into `VIEWER_DESIGN.md` first, then build to it.
- A line across the stage whenever the lens is not Truth. The record-behind strip. Differences
  are marked by kind (H38).
- Equipment and staff under the Record lens show what the record holds of them.

**Acceptance:** under the Record lens nothing on screen comes from the truth — a test renders
each view from a state whose truth has been emptied and finds it unchanged.

## Phase H54 — The timeline in full
`Size: M` · `Depends on: H48`
**Builds:** design §5.2, §5.3, §4d (disruptions, day and night, shift changes).

**Tasks:**
- Overview strips from the layout; collapse to one; a zoom window for long runs.
- Strips for disruptions and for agents; marks at shift changes; day and night shaded.
- "Jump to the next", built from what the layout and the log offer, not from a fixed list.
  Bookmarks. Skip quiet stretches.
- The three axes: simulated time, sequence, and wall clock (decision 10).

**Acceptance:** a four-week run can be read at a glance and entered at an hour; every disruption
of H44's scripts is visible and selectable.

## Phase H55 — Measures, schedules, transit and conversations
`Size: M` · `Depends on: H52`
**Builds:** design §4.8, §4d.

**Tasks:**
- The measures panel: counts, times and durations as the run recorded them, with no comparison
  to anything.
- A schedule view for units with bookings: booked against what happened.
- A transit lane on the receiving unit. A "left in the last hour" lane.
- A conversation, question and reply together, on a person and on a patient.

**Acceptance:** the operating suite of H43 shows a day's list planned against actual; an exchange
between an agent and a nurse reads as one.
**Milestone:** the viewer shows everything the design asks, on a finished run.

---

# Part E — Live and outside

## Phase H56 — Live, and the dashboard replaced
`Size: M` · `Depends on: H47, H55`
**Builds:** design §7.4; decision 11.

**Tasks:**
- Live is replay at the head: the stream extends the index in memory; the playhead can be pulled
  back and returned to now.
- The operator's controls — choose a manifest, start, pause, speed, stop — sit in the viewer.
  Whether the clock is holding for an agent shows in the header.
- Remove the old dashboard's pages and their tests. Keep `ui/src/fhir/` and anything the viewer
  reuses. Update the UI's acceptance test.

**Acceptance:** a run started from the viewer can be watched, paused, scrubbed back and resumed;
at the end the viewer's state equals a fresh open of the finished run.

## Phase H57 — Outside: embedding and markers
`Size: M` · `Depends on: H56`
**Builds:** design §8; decisions 9 and 10.

**Tasks:**
- Embed mode and the `postMessage` contract of §8.2: `ready`, `timeupdate`, `seek`, `setMarkers`,
  with an allow-list of origins and no frame-blocking header for them.
- Markers from a sidecar file the viewer is pointed at, in a documented format.
- Markers on the timeline; a link from a marker to a trace where one is given.
- Document the contract in `docs/`, with a minimal example page under `docs/full-hospital/`.

**Acceptance:** the example page embeds the viewer, follows its playhead, moves it, and pins
markers that survive a reload from the sidecar file. A page from an origin not on the list is
refused.

## Phase H58 — Clips, and two runs side by side
`Size: M` · `Depends on: H57`
**Builds:** design §9, §4d.

**Tasks:**
- A clip: a run, a start, an end, a speed, a lens and a selection, as a link and as a file.
- Two runs of one seed side by side, patient for patient, with one playhead.
- **The comparison rests on a property; state it and test it.** Two runs with one seed and the
  same content give each arriving patient the same id, arrival time and drawn course, whatever
  an agent does in one of them — because arrivals and courses are named random draws that do not
  depend on the state of the hospital. A test runs one seed with and without a scripted client
  and compares every patient's id, arrival and course. If any draw is found to depend on
  hospital state, that is a finding: log it, and compare by arrival order instead.

**Acceptance:** a clip link replays the same stretch for someone else; the property test passes,
or the fallback is in use and recorded; two runs that differ only in an agent show the first
moment they diverge.

---

# Part F — Finish

## Phase H59 — Scale and access
`Size: M` · `Depends on: H58`

**Tasks:**
- Budgets, measured and recorded in a real browser: first open, scrub, and each list, on the
  four-week whole hospital. Fix what misses.
- Narrow and short screens down to 1100 by 760: nothing overlaps, the page never scrolls as a
  whole.
- Keyboard through every view; visible focus; colour never the only carrier of a meaning;
  reduced motion respected.
- A pass over every word on screen against §12b's wording table and the mock-up.
- The UI rows of `CHANGES_NEEDED.md` §7.

**Acceptance:** the budgets are met or the misses are listed with their cause.

## Phase H60 — Documents, release 0.7.0, and the hand-over
`Size: M` · `Depends on: H59`

**Tasks:**
- `ARCHITECTURE.md` describes what was built. `VIEWER_DESIGN.md` is marked built, with what
  differs. `CHANGES_NEEDED.md` has every item marked done, or not done with the reason.
- The FHIR guide and the agent guide are true to the record as it now is. Try `make ig` once and
  log the result. `README.md`, `docs/DEPENDENCIES.md`; `CHANGELOG.md` gathers the agent-visible
  entries of every phase under the release.
- Version 0.7.0 in the packages. Compose and Helm bring up the stack with the viewer.
- Write `docs/full-hospital/REVIEW_PART2.md` (§0.6 of part 1) and stop. **Do not push, merge or
  tag.**

**Acceptance:** `make ci` is green; one command brings the stack up and one starts a run that can
be watched.

---

## 6. Where each backlog item is closed

Every item of `CHANGES_NEEDED.md` as it stood on 10 December 2026.

| Item | Phase | Item | Phase |
|---|---|---|---|
| §0 One place for descriptive data | H29, and rule 4 throughout | §3.2 Waiting areas | H36 |
| §1.1 Staff moved between units | H32 | §3.3 A wait that spans steps | H27 |
| §1.2 Beds not staffed; caseload | H31 | §3.4 Finished cases retired | H27 |
| §1.3 Why someone is absent | H32 | §4.1 Why a patient came | H30 |
| §1.4 Breaks, handover, staying late | H33 | §4.2 Background patients' complaint | H30 |
| §1.5 Who has noticed what | H33 | §4.3 Events name the agent write | H37 |
| §1.6 Triage order | H27 | §4.4 Simulated time on answers | H37 |
| §1.7 A name for each person | H29 | §4.5 Other ways a record diverges | H38 |
| §1.8 Schedule ahead of time | H32, H45 | §4.6 Sections of a chart | H40, H52 |
| §1.9 Qualifications | H31 | §4.7 Events name who and where | H37 |
| §2.1 Equipment in content | H40 | §4.8 Who a patient is | H29 |
| §2.2 Equipment lent | H34 | §5.1 The index | H45 |
| §2.3 Fixed and mobile | H34 | §5.2 Playback over the API | H46 |
| §2.4 Out of service, cleaning | H35 | §5.3 Observer stream | H47 |
| §2.5 Equipment in the record | H35 | §5.4 Layout | H40 |
| §2.6 Kinds of device | H34, H40 | §5.5 Disruptions named | H37 |
| §2.7 Faults, maintenance, history | H35 | §6 Content to be written | H41, H42, H43 |
| §3.1 In transit | H36 | §7 Smaller things | H39; the UI rows in H59 |

Two rows of §7 may stay open: compiling the FHIR guide's Shorthand (`make ig`, refused by the
environment in H25 — tried once in H60) and OpenTelemetry health export (H39, if cheap).

---

## 7. Testing

- **Engine and content:** as part 1 §6. Every new plug-in has a contract test. Every new content
  package has a test under `content/tests/` that runs it and checks its measures against the
  register within a stated tolerance.
- **The baseline:** every phase of part A re-runs the emergency department against H27's baseline.
- **Determinism:** extended in every phase that adds a draw. A run and its replay agree exactly.
- **The record is FHIR:** `content/tests/test_record_is_fhir.py` covers every new resource.
- **The guide does not drift:** the existing tests, extended.
- **The viewer:** most tests are of pure functions in `model/` against the fixture bundle. The
  TypeScript and Python reducers are tested against the same fixtures. Component tests with the
  libraries already in `ui/package.json`, with canvas and the graph library mocked. No test in
  `make ci` needs a running server or a real browser.
- **Browser checks:** §0. Run once per phase that names one, recorded in `STRESS.md`.
- **Neutrality:** the engine's test, and the viewer's from H48.

---

## 8. Milestones

Progress markers. Nothing waits at one.

| After | The repository has |
|---|---|
| H28 | A source for every number part 2 will add |
| H39 | An engine that can express everything in the backlog; identity and descriptive data in the record; a log proved complete enough to index |
| H44 | A researched whole hospital that runs for four weeks |
| H47 | Any run openable at any moment over the API |
| H55 | The viewer complete on a finished run |
| H58 | Live viewing, embedding, clips and comparison |
| H60 | Release 0.7.0 ready for review |

---

## 9. Definition of done

- Every phase's acceptance is met, or what is not met is recorded with the reason.
- Every item of `CHANGES_NEEDED.md` is marked done or not done.
- The viewer shows, from a real run with no invented data, everything the mock-up shows.
- `make ci` is green. Nothing has been pushed, merged or tagged.
- `REVIEW_PART2.md` is written.

---

## 10. Where this plan rests on something not settled

Each is built on as it stands and listed at the review.

| # | What | Built as |
|---|---|---|
| 1 | The FHIR shape of a request to move staff (H32) | A request for a staffing service; logged **[A]** |
| 2 | Whether a maintenance schedule belongs in the record (H35) | Not in the record; in the truth and the view index |
| 3 | What happens when staffing falls below the patients in beds (H31) | A plug-in with three rules; *spread* is the default |
| 4 | Whether the emergency department moves to caseloads | Not in this plan; it stays as assumption 65 has it |
| 5 | Sources for some numbers may not exist (H28) | Entered as assumptions, by that name |
| 6 | A terminology server may be unreachable | Codes marked unverified and listed |
| 7 | The realism of wrong entries and gaps in a record (H38) | Scenario settings, not claims |
| 8 | How an outside agent system identifies itself for the Agents view | The identity the gateway already authenticates |
| 9 | That patients match across two runs of one seed (H58) | Tested; compare by arrival order if it fails |

---

## 11. Not in this plan

- Agents, a judge, or anything that scores. They stay outside.
- A floor plan; three dimensions; sound; alerts.
- Depth of access control beyond what part 1 built; the dataset applications. Both deferred by
  Sam in part 1 and still deferred.
- Pushing, merging to `main`, and tagging. They wait for Sam.

---

## 12. What the review of 10 December changed

An independent review of the first draft found the following; each is now in the plan.

| Finding | Change |
|---|---|
| Identity could be written wrongly under H38, with no truth to detect it | Rule 4: descriptive data can be late, never wrong or missing. H38 excludes it and tests that |
| The viewer was barred from naming FHIR resource types, which it must | Rule 2: FHIR types may be named; a chart's sections still come from the layout |
| Modelling phases added numbers before the research for them | Research is H28, before any parameter is added |
| The index dropped the design's per-patient lookup and its "only what is live" rule; keyframes would grow with the square of a run | §4.2: the design is the authority; keyframes hold only what is live; record versions are stored once; lookups for patients, people, devices and units; H45 measures growth |
| Retiring finished cases breaks code that counts what is in memory, case ids included | H27 audits every such use and tests a returning subject |
| Caseloads did not say what happens when staffing falls below the patients in beds | H31: a plug-in with three rules and a contract test for each |
| The first unit's measures could drift with no check | §0: new behaviour is off by default; H27 records a baseline; every phase of part A is held to it |
| Acceptance checks needing a real browser | §0: one browser check for each such phase, recorded, outside `make ci` |
| The index format was proved only late | H37 proves the log complete with a rough reducer |
| H34 was overloaded; H31 and H32 were each two phases | Small debts are H39; staff is H31–H33; equipment is H34–H35 |
| A porter was needed before transport existed | H36 uses a fixture with invented names |
| Comparison assumed patients match across runs | H58 states the property and tests it, with a fallback |
| Old bundles lack the new log fields | H37 versions the log; H45's indexer refuses old bundles clearly |
| Agent-visible changes were announced only at the end | §0: a `CHANGELOG.md` entry in the phase that makes the change |
