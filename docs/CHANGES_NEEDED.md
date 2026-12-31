# Changes needed

A running list of changes that the viewer design, the first content and the first live run have
shown are needed — **in the engine, the content, the API and the UI**. It is a backlog, not a
plan: nothing here is scheduled or built, and each item needs its own design before it is.

Started 10 December 2026. Add to it whenever a need is found; say where it came from.

**How to read an item.** *Today* is what exists, checked against the code. *Needed* is the change.
*Why* is what cannot be modelled or shown without it. **Layer** says where the work falls:
**E** engine, **C** content, **A** API and services, **U** viewer.

| Mark | Meaning |
|---|---|
| **Blocks modelling** | A real hospital behaviour cannot be modelled until this exists |
| **Blocks the viewer** | The viewer design depends on it |
| **Improves** | Works today, less well than it should |

**Where the open items are** (22 December 2026). Sections 0–6, 8–11, 14, 17, 21, 24 and 27 hold
nothing still open: every item there is done, decided or carried into a later section. These do:

| § | What is still open |
|---|---|
| 7 | Items marked **Not done**: OpenTelemetry export, the observer's divergence after retirement, a record-number system, a durable observer stream, operating lists by case length, cancellations and add-on cases, the return leg from imaging, the going-home snapshot gap, the memory backend's growth |
| 12 | V6 (the live record page's activity list); §12.4, broker logins for agents, deferred |
| 13 | 13.3, 13.4, 13.6 not done; 13.5 for Sam |
| 15 | 15.1, 15.3, 15.4 |
| 16 | All of it: left for later by part 2.5 |
| 18 | 18.1–18.8, 18.10, 18.11 |
| 19 | 19.3, 19.4, 19.7–19.11 |
| 20 | 20.2, 20.3: before part 3's calibrations resume |
| 22 | 22.3–22.7, 22.9 |
| 23 | 23.13: "seen up to N", earned and not built |
| 25 | 25.2–25.4 |
| 26 | 26.3, 26.6, 26.8 |
| 28 | Found by the test clean-up: 28.1, 28.2, 28.4 |
| 29 | A trial's clock: 29.1, 29.2, 29.4 |
| 30 | WardLab's scenarios: 30.A–30.G and 30.5, each marked with the part that answers it; 30.6–30.12 found while building part 5; 30.13–30.17 found viewing a run of it (30.13, 30.15 done by ui-0.10.1; 30.16's diagnosis display open) |
| 31 | The viewer and the record page, seen on a run of part 5: 31.1–31.9 done by ui-0.10.1 (21 Dec); nothing open |
| 32 | Found and left by ui-0.10.1: 32.1–32.8 (32.9 done in 0.10.1) |
| 33 | WardLab's requests for 0.10.1: 33.7 done in 0.11.0; found while building, 33.10 (the hospital's own work, not checked), 33.11–33.14; found by the review, 33.16, 33.17 |
| 34 | WardLab's week-trial requests for 0.10.2: 34.6–34.8 found on the way |
| 35 | Found by part 6, stage A: 35.2, 35.5, 35.6; 35.1 and 35.3 are done in stage B's set-up only |
| 36 | Found while going through the nightly's slow tier: 36.2–36.7 |
| 37 | Found by part 6, stage B: 37.1–37.10; 37.9 (patients never sent home) is fixed in the clinical set-ups and **open in part 2.5's** |
| 38 | A test instrument told its baseline: 38.2–38.4 |
| 39 | Found by part 6, stage C: 39.1–39.12. In its set-ups only, 19.3, 19.4, 37.3 and the ward half of 37.10 are done |
| 40 | Found by part 6, stage D: 40.1–40.19 |
| 41 | Found answering WardLab's questions about scenario 5 (0.13.1): 41.1–41.8. **41.1 and 41.2 are for Sam** |

No section is removed or renumbered: code and other documents cite them by number.

---

## 0. One place for descriptive data: the FHIR record — **mechanism done in H29**

**Decided by Sam, 10 December 2026.** Who and what things *are* — a patient's name, birth date
and record number; a person's name, role and qualifications; a device's kind, model and owner; a
place's name — is stored in the FHIR record, as much of it as FHIR can hold, and **read from
there** by the viewer, by agents and by anything else. It is not kept a second time in the
viewer, in a layout file, or in a side table. One place is easier to manage.

- **Today.** Almost none of it exists anywhere. `Patient` is an id and `active`. `Practitioner`
  is an id and `active`. `Device` is a kind, a unit and a state. `Location` has a name built from
  ids. The truth store holds behaviour — where things are, what they are doing — and no
  descriptive data.
- **Needed.** Content to supply the descriptive data; the engine to write it to the record when a
  run is seeded and when a patient is registered; the viewer and agents to read it from the
  record. Items 1.7, 1.9, 2.5, 2.6 and 4.8 below are each a part of this, and name the FHIR
  elements.
- **What stays out of the record.** The truth — where a patient really is, who is really busy —
  is the simulator's and is not written to the record except as staff document it. That
  separation is the point of the simulator and does not change. Descriptive data does not
  diverge in that way: a name is a name.
- **A consequence to design for.** The record can lag. A patient who has arrived and is not yet
  registered has no name anywhere. The viewer shows them as not yet registered, by their
  simulator id. Whether the truth should also carry identity, so the Truth lens can name someone
  the record has not caught up with, is open; the default is no — one place.
- **Layer.** C, E, A, U.

---

## 1. Staff

### 1.1 Staff moved between units — *Blocks modelling* — E, C, U — **Done in H32** (engine; content uses it from H41)

- **Today.** A person belongs to one unit for the whole run (`Person.unit`). They take only work
  of their own unit. The only staffing change a run can make is `staff_absent` and `staff_return`,
  by role within a unit.
- **Needed.** A person can be **reassigned** to another unit for a time: by a disruption script,
  by a rule, or by an agent through the record. They keep a home unit; their working unit
  changes. Their role must be one the receiving unit uses, or content must say which roles
  substitute for which.
- **Why.** Moving staff to where the pressure is — to open beds, to clear a queue — is one of the
  main ways a hospital responds to crowding, and one of the most natural things for an agent to
  propose. Today it cannot happen.
- **Viewer.** A person lent out shows on both units: on the unit they came from as away, on the
  unit they are working in as lent.

### 1.2 Beds that cannot be used for want of staff — *Blocks modelling* — E, C, U — **Done in H31** (engine; the viewer draws it in H49)

- **Today.** A place is `free` or `held`. A step needs a person only while it runs. A person can
  be held by **one** case at a time (`Person.owner`), so "one nurse for every four patients"
  cannot be expressed: holding a nurse for a stay made eight nurses serve eight patients, which
  is why the emergency department's nursing was split into care and observation (assumption 65).
- **Needed.** Two things.
  - A **caseload**: a person of a role can be responsible for up to *N* subjects at once, *N* a
    parameter of the unit and role. A subject takes a place only if someone has room for them.
  - Following from it, a place that is **physically there but not staffed**: free, clean, and
    unusable. It needs to be a distinct state, because it reads differently from "full" and the
    remedy is different.
- **Why.** Many wards have more beds than staff to cover them. "Beds closed for staffing" is a
  normal state of a real ward, and it is what makes moving staff (1.1) open beds.
- **Viewer.** A third appearance for a place — there, but not staffed — and the count in the
  unit's header: "24 beds, 20 staffed, 19 in use".

### 1.3 Why someone is absent — *Improves* — E, C, U — **Done in H32**

- **Today.** A person can be `absent`. No reason is recorded.
- **Needed.** A reason carried with the absence, from a list content defines: sick, on leave,
  called away.
- **Why.** The viewer can say "absent"; it cannot say "called in sick". Agents reading the record
  see only `PractitionerRole.active = false`.

### 1.4 Breaks, handover, and staying late — *Improves* — E, C, U — **Done in H33**

- **Today.** Someone on shift is free or busy. Someone whose shift has ended stays until their
  step is done, which shows as busy while off shift; nothing names it.
- **Needed.** Breaks, as time on shift when a person takes no work. Handover at a change of shift,
  as work that occupies both the leaving and the arriving person. Staying late, named.
- **Why.** Shift changes are when things are dropped in real units. None of it can be shown or
  measured today.

### 1.5 Who has noticed what — *Blocks the viewer, in part* — E, U — **Done in H33**

- **Today.** With human limits, work waits until a person next looks. The wait is recorded; which
  person has seen which piece of work is not, because noticing is computed, not stored.
- **Needed.** A log note when a person first sees a piece of ready work.
- **Why.** The viewer wants to show "ready for twelve minutes, seen by nobody" on a token. It can
  show the wait; it cannot show the "seen by nobody".

### 1.6 Triage order knows the answer — *Improves* — E, C — **Done in H27**

- **Today.** The ordering rule for a unit uses the patient's acuity from the moment they arrive,
  before triage has found it. In a slowed run the lowest-acuity patients queue for triage behind
  everyone's nursing care.
- **Needed.** A step can say which ordering applies to it, so triage is first come, first served
  and what follows is sickest first; or acuity becomes usable only once the step that finds it is
  done.
- **Where from.** H21 and H23.

### 1.7 A name or designator for each person — *Improves* — C, E, U — **Done in H29** (engine and content; the viewer reads it from H50)

- **Today.** A person has an id built from unit, role, shift and a number
  (`ed-1-emergency-nurse-day-4`). The record's `Practitioner` carries the id and `active`, and no
  name.
- **Needed.** A name for each person, from content, written to the record as `Practitioner.name`
  and read from there (§0). `PractitionerRole` carries the unit and role. The mock-up derives
  *Nurse D4* from the id until then.
- **Why.** People have to be told apart on the board, in messages and in an agent's own reasoning.
  An id is not something to say aloud in a demo.
- **Where from.** The fourth viewer mock-up.

### 1.8 A person's schedule ahead of time — *Blocks the viewer, in part* — E, A — **Done in H32** (the function; the index carries it in H45)

- **Today.** Shifts are in content, and who is on shift is known at each moment. The run log does
  not say when a person's next shift is; the viewer can only show shifts already seen in the log.
- **Needed.** The roster for the run available to the viewer: each person's shifts, past and to
  come, and planned absences.
- **Why.** A member of staff's detail should show their schedule, not only their history.

### 1.9 Specialities, skills and where else a person can work — *Blocks modelling* — E, C, U — **Done in H31** (qualifications; where else a person may work arrives with moving in H32)

- **Today.** A person has one or more **roles** (`Person.roles`), and a step asks for a role.
  Nothing finer exists: no speciality, no skill, no registration, no list of other units they
  can work in.
- **Needed.** Qualifications on a person, from content: specialities, skills, roles they can act
  in, and the units they can be moved to. Steps able to ask for a qualification as well as a
  role. They live in the record — `Practitioner.qualification`, `PractitionerRole.specialty`,
  `PractitionerRole.location` for where a person may work — and are read from there (§0).
- **Why.** Moving staff between units (1.1) depends on who is able to work where. "No one on
  shift who can do this" is a real cause of delay. And an agent proposing a move needs to read
  who is qualified.
- **Viewer.** A member of staff's record page shows them; the Staff view filters by them.
  `VIEWER_DESIGN.md` §4.7a.
- **Where from.** Sam, on the fourth mock-up.

---

## 2. Equipment

### 2.1 Equipment in content at all — *Blocks modelling* — C — **Done in H40**

- **Today.** The engine has equipment: a kind, a state, the unit that owns it, the case that holds
  it. A step can need a kind in a state. **No content uses it.** The emergency department's unit
  definition names none.
- **Needed.** Equipment in the reference hospital: at least mobile pumps and monitors on units,
  and the fixed machines of imaging when imaging is a unit.
- **Why.** "No pump to be found" and "the scanner is down" are everyday causes of delay, and
  neither can occur.

### 2.2 Equipment lent between units — *Blocks modelling* — E, C, U — **Done in H34** (engine)

- **Today.** A piece of equipment belongs to one unit and can only be used by that unit's steps.
- **Needed.** Equipment can be **lent**: it keeps an owning unit, and is at another. A step that
  needs a kind its unit has none of can be satisfied from elsewhere, by a rule, a request, or an
  agent. Finding, fetching and returning take time.
- **Why.** Pumps drift between units in every hospital; a ward short of them borrows. The delay
  in finding one is the mechanism, and tracking them is a natural job for an agent.
- **Viewer.** A lent item shows on the unit that owns it as out on loan, and on the bed it is at.

### 2.3 Fixed and mobile are different things — *Blocks the viewer, in part* — E, C — **Done in H34**

- **Today.** All equipment is one sort. Where an item *is* follows from the case that holds it.
- **Needed.** Content says whether a kind is **fixed** (a scanner: the patient goes to it, it has
  a queue, it is effectively a place) or **mobile** (a pump: it goes to the patient). A mobile
  item needs a location of its own when nobody holds it — a store room, the last bed it was at —
  because "where is it now" is the question.
- **Why.** The viewer draws the two differently. And a mobile item that is free but in the wrong
  place is the realistic problem.

### 2.4 Out of service, cleaning, maintenance — *Improves* — E, C — **Done in H35** (engine and record; content in H40)

- **Today.** A disruption can remove equipment. Equipment has states if content names them.
- **Needed.** The reference content to give equipment the states that matter — in use, needs
  cleaning, out of service — and disruptions that put a machine down and bring it back.

### 2.5 Equipment in the record — *Improves* — E, C — **Done in H35** (engine and record; content in H40)

- **Today.** Equipment is written to the record as a `Device` with its unit and state. It does
  not say which patient or bed it is with.
- **Needed.** Where a device is, in the record, so the record can be wrong about it. That gap —
  the record says a pump is free and it is not — is the point. And what a device *is* — its kind
  (`Device.type`), a name staff would use, model, owner (`Device.owner`), fixed or mobile — held
  in the `Device` resource and read from there (§0).

### 2.6 Many kinds of device, described by content — *Blocks modelling* — C, E — **Done**: engine in H34, the emergency department's devices in H40; wards' in H41

- **Today.** The engine names no kind of equipment, which is right. But a kind is only a name:
  content cannot say what sort of thing it is.
- **Needed.** A vocabulary of device kinds in content, each saying whether it is fixed or mobile
  (2.3), which states it has, whether it needs cleaning between patients and how long that takes,
  and which steps need it. The reference hospital to use it for more than pumps: patient
  monitors, ECG machines, ventilators, blood pressure monitors, portable ultrasound, mobile
  X-ray, and the fixed machines of imaging. Codes verified on a terminology server.
- **Why.** Each behaves differently — a ventilator is with one patient for days, an ECG machine
  for fifteen minutes — and the shortages that matter differ by kind.
- **Where from.** Sam, on the fifth mock-up.

### 2.7 Faults, planned maintenance, and a device's history — *Blocks the viewer, in part* — E, C, U — **Done in H35** (engine and record; content in H40)

- **Today.** A disruption can remove equipment and that is all. There is no difference between a
  fault and maintenance, no schedule of maintenance, and no reason recorded.
- **Needed.** Out of service with a reason. Faults that occur at a rate content gives, for a
  time content gives. Maintenance as a schedule, known ahead. Each change logged against the
  device, so its whole history — every use, fault and visit — can be read back.
- **Why.** "When was this pump last out, and for how long?" is the question the device's record
  page answers. Planned maintenance is something an agent can plan around; a fault is not.
- **Viewer.** `VIEWER_DESIGN.md` §4c: a device's detail panel and record page.

---

## 3. Places and movement

### 3.1 Patients in transit — *Blocks the viewer, in part* — E, U — **Done in H36** (engine; content from H42)

- **Today.** Travel between units is a delay before the next service begins. During it the
  patient is in no unit and holds no place.
- **Needed.** In transit as a state the patient is in, with from, to and who is moving them.
- **Why.** Between units a patient vanishes from any board.

### 3.2 Somewhere to wait that is not a bed — *Improves* — E, C — **Done in H36** (engine; content from H43)

- **Today.** A subject waiting for a step is "in the unit". There are no waiting rooms, corridors
  or discharge lounges as places with a capacity.
- **Needed.** Waiting areas as places, where content wants them: an outpatient waiting room, a
  discharge lounge, a corridor used when the bays are full.
- **Why.** Outpatient units have their own waiting rooms; a discharge lounge is how wards free
  beds early; a corridor is what an overcrowded emergency department actually does.

### 3.3 A wait that spans steps — *Improves* — E — **Done in H27**

- **Today.** The hours a patient has waited start again between waiting for triage and waiting
  for a bay.
- **Needed.** A wait measured from a named point, not from when the current step became ready.
- **Where from.** H21.

### 3.4 Finished cases are never retired — *Blocks long runs* — E — **Done in H27**

- **Today.** Nothing is removed from the truth store. Memory grows by about 65 MB a simulated day
  and a run slows as it goes; four weeks reached 1.8 GB.
- **Needed.** Departed patients and their finished cases retired from memory once they are in the
  log.
- **Where from.** The H26 soak.

---

## 4. The record and what agents can see

### 4.1 Why a patient came — *Blocks the viewer, in part; limits agents* — C — **Done in H30**

- **Today.** The record holds no reason for a visit. A `Patient` is an id and whether they are
  active; an `Encounter` has a class, a status, a triage level, a location and a clinician.
- **Needed.** The hospital package's templates to write a reason for the visit, and a `Condition`
  for the modelled conditions, with codes verified on a terminology server.
- **Why.** An agent cannot see why anyone is there. Found when the viewer's drill-in had nothing
  to show.

### 4.2 Most patients have no diagnosis even in the truth — *Improves* — C — **Done in H30** (a presenting complaint for everyone; a diagnosis only for the researched conditions)

- **Today.** The seven researched conditions are about 8% of visits. The rest are "everyone else,
  by triage level".
- **Needed.** A decision on whether background patients get a presenting complaint — from public
  data on reasons for emergency visits — so the record and the viewer have something to say.

### 4.3 Events that name the agent write that caused them — *Blocks the viewer's agent view* — E, A — **Done in H37**

- **Today.** The run log records the cause of each entry. The events agents receive do not carry
  it.
- **Needed.** An event produced by an agent's write names that write.
- **Why.** So an agent system can tell its own echo from a new event (a defect Rookery hit), and
  so the viewer can link actions to effects. A decision is open on it: `VIEWER_DESIGN.md` §12.

### 4.4 Simulated time on every answer — *Blocks replay alongside an agent system* — A — **Done in H37**

- **Today.** Events carry simulated time. Responses to an agent's reads and writes do not.
- **Needed.** Simulated time, sequence number and run id on every response.
- **Why.** So an agent system can stamp its own traces with simulated time as they happen.

### 4.6 Sections of a chart — *Improves* — C, U — **Done in H40**

- **Today.** The record view groups resources by FHIR type, because three types are all there are.
- **Needed.** As the record grows, the hospital package says which resource types make up which
  section of a chart — encounters, problems, orders, results, medications, notes — so the viewer
  shows a record the way clinical systems do without knowing any type itself.
- **Where from.** The fourth viewer mock-up; `VIEWER_DESIGN.md` §4.7.

### 4.7 Events that name who and where — *Blocks the viewer, in part* — E — **Done in H37**

- **Today.** A log entry carries the entity that changed. Which patient, place and person an event
  involves has to be worked out from that; the mock-up reads them out of text.
- **Needed.** Each entry in the viewer's index names the subject, place and person it involves, so
  an event's detail can link to all three.

### 4.8 Who a patient is, in the Patient resource — *Blocks the viewer, in part; limits agents* — C, E — **Done in H29**

- **Today.** A patient is drawn with a triage level, needs and an outcome. No name, birth date,
  sex or record number, in the truth or the record. `Patient` is an id and `active`.
- **Needed.** The population package to draw identity from sourced distributions: a name, a birth
  date consistent with the age distribution the population already uses, administrative sex, and
  a medical record number. Written to the record at registration as `Patient.name`,
  `Patient.birthDate`, `Patient.gender` and a `Patient.identifier` of type MR
  (`http://terminology.hl7.org/CodeSystem/v2-0203`, to be verified on a terminology server), and
  **read from there** (§0). Names must be plainly synthetic.
- **Why.** The viewer's patient panel and record banner show name, birth date with age, and MRN,
  as any clinical system does. Agents cannot identify or reason about a patient without them.
- **Viewer.** Done in the mock-up with invented values placed in the Patient resource: the panel,
  the record banner and the Patients view read them from it, and show "not registered yet" until
  the resource is written.
- **Where from.** Sam, on the review of the sixth mock-up.

### 4.5 The other three ways a record diverges — *Improves* — E — **Done in H38**

- **Today.** The record can lag. It cannot be wrong, have gaps, or reflect local practice.
- **Where from.** H24; `DECISIONS.md` §8.

---

## 5. What a run records, for the viewer

### 5.1 An index in the run bundle — *Blocks the viewer* — E — **Done in H45**

- **Today.** A bundle has the whole log and no snapshots along the way.
- **Needed.** A `view/` folder built from the log: the state at the start of each simulated hour,
  the log in hourly chunks, overview series, an index. `VIEWER_DESIGN.md` §7.2.

### 5.2 Playback over the API — *Blocks the viewer* — A — **Done in H46**

- **Needed.** Read-only endpoints on the observer face serving the index; the API service able to
  read run bundles. `VIEWER_DESIGN.md` §7.3.

### 5.3 A live stream for observers — *Blocks the live viewer* — A, E — **Done in H47**

- **Today.** `/api/stream` carries only what agents may observe.
- **Needed.** An observer stream, closed to agents, carrying the whole log.

### 5.4 Layout in the hospital package — *Blocks the viewer* — C, E — **Done in H40**

- **Needed.** A `layout.yaml`: where each unit sits, what each unit calls its kinds of place,
  which need colours a patient. Schema, loader and a default. `VIEWER_DESIGN.md` §6.

### 5.5 Disruptions that say what they are — *Improves* — E, C — **Done in H37**

- **Today.** A disruption is logged as its changes.
- **Needed.** A name and a description on a disruption, in the log, so the viewer can mark the
  timeline with "sick call, medical ward" and not a list of field changes.

---

## 6. Content still to be written

Not engine changes: the engine should need none for these, and each is a test of that.

| Item | Unlocks |
|---|---|
| **A ward with beds that fill** — **Done in H41** | Boarding with a real cause; "held elsewhere for a bed"; bed cleaning as a state |
| **Bed management** as a service with people behind it — **Done in H41** | An inpatient bed is found by someone, not after a drawn delay |
| **Imaging and the laboratory** as units — **Done in H42** | Queues with machines and people; results that are late for a reason |
| **Transport** as a unit — **Done in H42** | Porters; patients in transit |
| **An operating suite**, with bookings — **Done in H43** | A schedule; planned against actual. The engine has bookings |
| **An outpatient unit** with its own waiting room — **Done in H43** | Scheduled arrivals; a waiting room as a place |

---

## 7. Smaller things found along the way

| Item | Layer | Where from |
|---|---|---|
| An extension package replaces a whole unit definition; it cannot change one line of one | E | H18 — **Done in H39**: `units/<name>.patch.yaml` sets paths in the base's unit definition |
| A check and a sign-off are answered but change nothing in the world | E, C | H20 — **Done in H39**: a check puts the record right about the thing; a sign-off is recorded on the subject's cases and a step may `needs_sign_off` |
| A message does not interrupt the step in hand | E | H23 — **Done in H39**: the response plug-in's optional `interrupts` rule; `interrupting` stops interruptible work for a sign-off or a check |
| The capability statement served is HAPI's own and lists none of the gateway's refusals | A | H25 — **Done**: the gateway has served its own since H15, refusals in `rest.documentation`; H39 adds `conditionalDelete: not-supported` and the security description |
| The FHIR guide's Shorthand has never been compiled | — | H25; needs `make ig` — **Done in H60**: `make ig` ran — SUSHI 3.21.1 compiled 10 profiles, 10 extensions and 9 code systems with 0 errors (one warning: `FSHOnly` leaves the IG-only settings unused) |
| OpenTelemetry health export is not built | A | H16 — **Not done in H39**: not cheap — it needs the OpenTelemetry SDK and an exporter in both services, and somewhere to send to; the health endpoints and the observer face's health stand meanwhile |
| The UI's patient list shows blank rows: simulated patients have no name and the list shows no id | U | First live run — **Done in H56–H59**: the dashboard's list is gone; the viewer's Patients list names each patient from the record, or says "not registered yet", and always shows the id |
| The Python images are built for amd64 and run under emulation on arm64 | A | First live run — **Done in H39, not run**: nothing in the Containerfiles or compose forces amd64 (both base images are multi-arch, so a native build is native); `make images-multiarch` builds both as one manifest. Not run here: it pulls images |
| Seasonal variation is not loaded | C | H18 — **Done in H39**: a source's `by_month` curve; `community-adults` loads a flat year, as the register says |
| The observer's divergence compares only what is live: since H27 a departed patient is retired from the truth store, so a record left wrong about them is no longer listed | E | H27 — **Not done**: a design question for the review (keep the record's last word about a retired thing, or compare against the log); `REVIEW_PART2.md` |
| The identifier on a `Patient` has a type (`MR`) but no `system`: a naming system of our own would need a definition the guide's tests can find, and SUSHI has no `^url` for one. Add `NamingSystem` support to the guide and give record numbers a system | A | H29 — **Not done**: needs SUSHI, which the environment refused (H25) |
| The observer stream drops entries when a run goes at full speed (engine → NATS → API → SSE). Make it durable — JetStream with the sequence number as its cursor, or let a client ask for the entries after a sequence number — so a watcher never sees the open hour wrong | E, A | H56 — **Not done**: found at the end; the viewer is built not to depend on the stream past the open hour |
| Operating lists book every slot the same length; book each case by its own expected length (the case mix drawn at booking, not on arrival), so lists overrun as often as `late_start_minutes` says rather than nearly every day | E, C | H43 — **Not done**: reported, not tuned, as the plan asks |
| Day-of-surgery cancellations for want of a bed, a surgeon or time (the rest of `day_of_surgery_cancellation_rate`) are not modelled: a case that cannot start waits | E, C | H43 — **Not done**: content and engine work beyond part 2's scope |
| Add-on cases (`add_on_case_rate`) and emergency operations: patients from the emergency department who need theatre | E, C | H43 — **Not done**: as above |
| An imaging examination does not move the patient; the trip to imaging and back, and its porter, need a return leg | E, C | H42 — **Not done**: needs a return leg in the engine (decision 174) |
| Who is going home after a timed move is held in memory, not in a snapshot: a run resumed from a snapshot taken while someone waited to go home leaves them where they are until their next move | E | H32 — **Not done**: rare (a snapshot at that instant); recorded |
| The in-process memory backend keeps every resource version, so a long in-process soak grows by about 3 MB a simulated day; against HAPI the server keeps them | E | H27 — **Not done, by design**: the memory backend stands in for HAPI, which keeps every version |

---

## 8. Where each item came from

| Source | Items |
|---|---|
| Sam's decisions | 0 |
| The viewer design and its mock-ups | 1.1–1.5, 1.7–1.9, 2.1–2.7, 3.1, 3.2, 4.1–4.4, 4.6–4.8, 5.1–5.5, 6 |
| The build, H18–H26 | 1.6, 3.3, 3.4, 4.5, 7 |
| The first run against the live stack | 7 |

---

## 9. Found by the code review of part 2 (11 December 2026)

A review of commits `884cb6e`..`521c0a9` (H27–H60). `make ci` was green. **Ran** means the defect
was reproduced; **read** means it was confirmed by reading every path involved; **likely** means
not confirmed. Area: E engine, C content, A API and services, U viewer. **Each is marked with its status after the fixes (R1) in the last column**; `PROGRESS.md` ("Fixes after the review") says what each fix did.

### 9.1 Engine (`engine/wardsim_world/wardsim_world/world.py` unless said)

| # | What | How sure | Status after R1 |
|---|---|---|---|
| E1 | A patient waiting for an escort is retried only when an escort walks back or a shift starts (`_escort_next` is called at two places). An escort freed by a return from absence, a break ending, a handover ending or a finished step is never offered the patient; with an always-on shift the patient waits for ever | Ran | Done (R1, `062164f`) |
| E2 | `open_unit` does nothing to a closure made with `hours` (`_on_reopen` returns early); and the reopen event of an earlier timed closure opens a later closure that has no end | Ran | Done (R1, `062164f`) |
| E3 | A fault and a planned maintenance that overlap cancel one of the two for that device for the rest of the run (`_falls_due`, `_on_back`); the roster ahead still lists the maintenance | Ran | Done (R1, `062164f`) |
| E4 | Staff moved "for N hours" who are off shift when the time is up never go home (the default move rule refuses the homeward move as off shift; nothing retries). `_going_home` is held outside the truth store, so a run resumed from a snapshot differs | Ran | Done (R1, `062164f`) |
| E5 | `_on_finish` frees a thing twice when it is both used by the step and released by it, and `_free` now has effects: two cleanings logged, and a fault that fell due in use is overwritten by `cleaning`, so the device is back after the clean, not the repair | Ran | Done (R1, `062164f`) |
| E6 | An interrupted step leaves its place and device held by the case for ever (the restart takes another); an interrupted step that `reserves` can never restart. H39 lets an agent's message reach this | Ran (place); read (reserves) | Done (R1, `062164f`) |
| E7 | The order of log entries depends on `PYTHONHASHSEED`: `for kind in covered_kinds` iterates a set (line 2526). Same seed, different process, different sequence numbers. Latent in the shipped content (one kind a caseload). Also `held_places[0]` from a set | Ran | Done (R1, `062164f`) |
| E8 | `Case.carers` goes stale once a case lets go of its caseload place: a later step may wait for a carer who has been moved, and `_room_for` exempts such a case from a closure | Likely | Done (R1, `062164f`); reproduced, so **Ran** |
| E9 | A reservation is released only when taken; a patient who leaves with one set holds the place for ever | Likely | Done (R1, `062164f`); reproduced, so **Ran** |
| E10 | A step asking two patient-comes services with travel: the second transit overwrites the first and an escort stays busy for ever | Likely | Done (R1, `062164f`); reproduced, so **Ran**. One trip at a time |
| E11 | Numbers in code: answered messages retired after `6 * HOUR`; booking slots default to 60 s and 1 s; `OPEN_BAND_YEARS = 15` and the default age band in `wardsim_plugins/defaults.py`. Some new test fixtures use real names (`porters`, `bed`, `monitor`) | Read | Done (R1, `062164f`) |
| E12 | `_noted_waits`, `_noticed` and `_misled` live outside the truth store: a resumed run logs them again; and a wait cause that recurs is logged only the first time | Read | Done (R1, `062164f`) |
| E13 | No engine tests for closing and opening a unit, for `reserves`, or for booking sources | Read | Done (R1, `062164f`) |

### 9.2 The view index, the engine service and the API

| # | What | How sure | Status after R1 |
|---|---|---|---|
| A1 | `/api/observer/live` sends the whole state as one NATS reply; it passes NATS's 1 MiB default about one simulated day into a whole-hospital run (0.92 MB at 24 h measured). The reply is never sent and the API returns 500 after 10 s. Compose and Helm do not raise the limit | Ran (size); read (failure) | Done (R1, `ef5039d`) |
| A2 | The view index of a run started from a snapshot is wrong: the builder starts from empty truth and the snapshot's state is not in the log (`kernel/view.py` `build`, `LiveBuilder`). Things appear only when they next change | Ran | Done (R1, `062164f`) |
| A3 | Stop and reset build the index and write Parquet (twice) inside the control request; on a four-week run that passes the API's 10 s timeout and the operator gets a 500 | Read | Done (R1, `ef5039d`); the index is built again from the log in the background, not from the live builder (decision 200) |
| A4 | `wardsim run index` deletes `view/` and then fails on a log whose last line is torn — the usual state after a crash — leaving no index and no clear message | Ran | Done (R1, `062164f`) |
| A5 | Playback files are served `public, max-age=31536000, immutable`: a shared cache may replay truth to a caller with no token. "Finished" is judged by `measures.json`, which exists before the index is rewritten, so a half-written chunk can be cached for a year; and a rebuilt index changes files a client holds as immutable | Read | Done (R1, `ef5039d`) |
| A6 | A NATS failure in `LiveView.publish_sync` is raised inside the engine's recorder for every log entry | Likely | Done (R1, `062164f`); reproduced, so **Ran** |
| A7 | The observer stream cannot be resumed (`Last-Event-ID` ignored) and drops silently (already in §7 as the durable stream); with A1 there is no way to recover | Read | Done (R1, `ef5039d`) |
| A8 | The lookups miss record writes about staff, devices and places, appointments (patient in `participant.actor`) and every `agent_request` | Read | Done (R1, `ef5039d`) |
| A9 | Every keyframe carries a pointer to every resource ever written, so keys grow with the run (2.07 MB at 108 h); the live builder holds it in the engine | Ran | Done (R1, `ef5039d`) |
| A10 | The API's NATS retry covers only the first connection; after about two minutes of outage the client closes for good and nothing reconnects | Read | Done (R1, `fffc9f2`) |
| A11 | The documenter's `_checked` set is not in the snapshot | Likely | Done (R1, `fffc9f2`); reproduced through CR5, so **Ran** |
| A12 | Smaller: playback follows symlinks out of the bundle; `X-WardSim-Request` is not in CORS `expose_headers`; a brace in a content name raises mid-run in `_describe`; `EventPublisher._writes` is never cleared | Read | Done (R1): links refused `ef5039d`; the header, braces and `_writes` `fffc9f2`/`062164f` |

### 9.3 Content and the register

| # | What | How sure | Status after R1 |
|---|---|---|---|
| C1 | `disruptions/sick-call.yaml` and `staff-moved.yaml` fire at 07:00 exactly, when the outgoing night shift is "working now": the people taken are night staff, and the day shift is never short | Ran | Done (R1, `cc0f045`) |
| C2 | The `community-200-fast-track` and `-stand-ins` hospitals are full copies without `absence_reasons` or `may_work_in`: `sick-call` raises on them and `staff-moved` moves nobody | Ran | Done (R1, `cc0f045`) |
| C3 | Sizes and staffing of every new unit have no register row (porters, scientists, cleaners, ward and critical-care nurses, theatre staff, clinic). Radiographers (3 day, 1 night for five rooms) and ED pumps (12) disagree with rows 130–131 and 107 | Read | Done (R1, `cc0f045`) |
| C4 | `inpatient-length` drops the +0.5 day shift of the fit it cites (median 3.17 d, not 2.67) | Read | Done (R1, `cc0f045`) |
| C5 | `start-slip` has mean 7.9 min against the 4.9 of the row it cites (the row is itself inconsistent); imaging faults and maintenance give about 99% uptime against the row's 97%, and are applied to X-ray with no row; `specimen-transit` sigma 0.6 against an IQR that implies about 1.0 | Read | Done (R1, `cc0f045`) |
| C6 | H41 and H42 asked for ward equipment, ventilators and mobile imaging devices; none exists, though the critical-care description mentions ventilators | Read | Done in part (R1, `cc0f045`): the devices exist, are in the record, fail and are maintained; no step uses them — which patients need them is not in the register (decision 206) |
| C7 | `shift-frictions` applies bedside-nurse handover and break figures to every role in whole-hospital runs | Read | Done (R1, `cc0f045`) |
| C8 | Tests that cannot fail for what they name: `test_disruptions.py` checks only that the event was logged; `test_imaging_lab_transport.py` accepts 10–90 and 20–240 min; `test_operating_suite_and_clinic.py` accepts on-time 0.35–0.8 | Read | Done (R1, `cc0f045`) |
| C9 | Stale words: the README says five 32-bed wards and two codes; `package.yaml` says every other service is a stand-in; the `ed-two-weeks*` manifests now run the whole hospital. Register rows with weak sources or garbled values (`monitors_per_bed_by_unit`, `imaging_equipment_uptime`, `icu_admission_share`, `record_rounds_interval`, `staying_late_minutes`); the `lab_turnaround_by_test` citation should be checked | Read; citation not checked | Done (R1, `cc0f045`); the Baymon 2026 citation checked and right; the Fernandes 2004 collection-to-receipt figure not re-read |

### 9.4 The viewer (`ui/src/viewer`)

| # | What | How sure | Status after R1 |
|---|---|---|---|
| U1 | Record bodies are cached by address, not by version (`ViewerPage.tsx` `locations`): under Record and Where they differ, statuses stay as first read, and seeking back shows later bodies. Breaks "the picture is a function of the playhead" | Read | Done (R1, `689013c`) |
| U2 | Every list is one `ListView` at one place in the tree, with no key: search, filter, sort and page carry from Patients to Staff and between a record page's sections; `initialSort` applies only on first mount | Read | Done (R1, `689013c`) |
| U3 | A list's filter is kept as an index into options rebuilt from the rows, so it changes meaning as the playhead moves | Read | Done (R1, `689013c`) |
| U4 | `state.seq` is 0 at any moment with no entry since the keyframe (keys carry no seq): the axes show "seq 0", embed events carry 0, and `useResources` does not refresh between two such moments | Read | Done (R1, `ef5039d`): keys carry their seq |
| U5 | A failed fetch is cached for good and the error is never cleared; a live run caches the absent `series.json` and `disruptions.json` and never asks again | Read | Done (R1, `689013c`) |
| U6 | Watching live, only the timeline and the embed `seek` leave "following": previous/next, bookmarks, strips and "go to this moment" change the address but not the picture; a shared `?live=1&t=` opens at the head | Read | Done (R1, `689013c`) |
| U7 | The playhead is rounded to whole seconds each tick, so slow rates are wrong (rate 1 plays at 2x) and "1 min/s" runs slow | Read | Done (R1, `689013c`) |
| U8 | While playing, the whole state is rebuilt 20 times a second (clone of the key, replay of up to six hours, every unit's model) with a `replaceState` each time; the measured seek (81 ms) is longer than the tick (50 ms), and Safari limits `replaceState` to 100 in 30 s | Read; browser limits likely | Done (R1, `689013c`): one state at a time, the address about once a second; each state is still built from its key, not stepped on from the last |
| U9 | Memory grows without bound in `LiveViewSource` and `HttpViewSource` | Read | Done (R1, `689013c`) |
| U10 | A clip's limit never leaves the address: playing from after the clip jumps back to its end | Read | Done (R1, `689013c`) |
| U11 | `ComparePage`: no error handling ("Opening both runs…" for ever on a bad id), a clock that is not elapsed time, never stops at the end | Read | Done (R1, `689013c`) |
| U12 | Under the Record lens, request, event and disruption selections and the staff and device record banners still show the truth | Read | Done (R1, `689013c`) |
| U13 | A case's subject is taken to be a patient everywhere but the place panel; cleaning and turnover cases have a place as subject, so rooms appear as patients "not registered yet" | Read | Done (R1, `689013c`) |
| U14 | Staff qualifications and device kind and owner are read from the truth, not `Practitioner.qualification` and `Device` (§0); the staff list and rosters never show the Practitioner's name | Read | Done (R1, `689013c`) |
| U15 | The patient graph is rebuilt and laid out again on every render, so on every click | Read; not seen in a browser | Done (R1, `689013c`) |
| U16 | With a record page or panel open while playing, history and names empty and refill on every tick | Likely | Done (R1, `689013c`); confirmed by a test that failed first |
| U17 | A staff record's schedule row moves the playhead, and a work row selects the patient, not the task (design §4.4) | Read | Done (R1, `689013c`) |
| U18 | "Changed since — pause to see the latest" shows on the first tick of every play (array identity); following live, lists re-sort under the reader | Read; live likely | Done (R1, `689013c`) |
| U19 | Embedding: no `ancestorOrigins` and no referrer skips the client allow-list and gives an allowed embedder no `ready`; `NaN` accepted in `seek` and markers; `event.source` not checked | Likely | Done (R1, `689013c`) |
| U20 | `index.format` is not checked; `recordId` shortens long ids without the engine's hash suffix; the Difference-lens test asserts only the caption; no test seeks back then forward or lands on a key hour | Read | Done (R1): the format check `ef5039d`; long ids and the tests `689013c` |

## 10. The combined list to fix, and the questions for Sam (11 December 2026)

Two reviews of part 2: §9 above, and `CODE_REVIEW_2026-12-11.md` (cited here as CR1–CR20). Of the
twenty CR findings, four repeat §9 items and sixteen are new. **Section 10.3 is what needs your
answers**; everything else will be done as written.

### 10.1 Where CR repeats §9

| CR | Same as | What CR adds |
|---|---|---|
| CR5 | A11 | Reproduced: after a warm-up snapshot is restored, the documenter's FHIR-ID lookup is empty (0 entries for 148 Practitioners), so agent messages to existing staff go nowhere. A11 goes from **Likely** to **Ran** and is serious |
| CR6 | E6 | Reproduced with a pump: the step switched from pump 1 to pump 10, and pump 1 stayed held for ever |
| CR13 | A1 | Measured on `hospital-two-weeks-plain`: 0.58 MB at creation, 1.56 MB on day 3, 2.22 MB on day 7 |
| CR14 | A2 | 4,092 entities in the engine against 0 in the first key |
| CR20 | U5 | The same defect seen through `measures.json` and the lookup shards |

### 10.2 New items from CR

They are numbered on from §9 and fixed in its order (E, A, C, U). **P1** marks what can spoil an
experiment or strand a run.

| # | CR | What | | Status after R1 |
|---|---|---|---|---|
| E14 | CR2 | The record view counts a version for every local change, but the writer sends one PUT per instant and throws away the server's reply. The two counts drift, and a valid agent update is dropped as a duplicate | P1 | Done (R1, `062164f`) |
| E15 | CR9 | A scripted fault on a device in use loses the fault's length; a new length is drawn when the device is freed. An 8-hour CT fault caused 17 hours of downtime | P2 | Done (R1, `062164f`) |
| E16 | CR11 | If a FHIR write fails, the writer has already taken the batch off its queue, the clock thread dies, and the service still says RUNNING. Its readiness check looks only at NATS | P1 | Done (R1, `062164f`); new run state FAILED |
| A13 | CR1 | Reset keeps the FHIR store, so the next run's agents can see the last run's patients | P1 | Done (R1, `fffc9f2`) |
| A14 | CR3 | Simultaneous agent writes can reach the engine out of order (versions 3 then 2) and wind the record back | P1 | Done (R1, `fffc9f2`) |
| A15 | CR4 | The gateway answers success when the engine timed out or refused, so an agent can be told yes for a Task nobody takes up | P1 | Done (R1, `fffc9f2`) |
| A16 | CR7 | The compose NATS has no authentication, and the observer truth goes out on the same broker the agent guide offers to agents. An agent can see more than the record | P1 | Done (R1, `fffc9f2`) |
| A17 | CR8 | A FHIR delete produces no record event: subscribers are not told, and playback keeps showing the deleted resource | P2 | Done (R1, `fffc9f2`) |
| A18 | CR10 | Reading the clock just as the run reaches its end can deadlock the host lock against the clock lock. The viewer reads the clock every second | P1 | Done (R1, `062164f`) |
| A19 | CR12 | A write while the operator has paused waits 30 s, then returns a permission refusal | P2 | Done (R1, `fffc9f2`) |
| A20 | CR15 | With Helm defaults, the engine and the API each get their own `emptyDir`, so the API's playback never sees a run | P1 | Done (R1, `fffc9f2`) |
| A21 | CR16 | For a run started from a snapshot, the viewer adds the warm-up to the calendar twice (shows 15 March instead of 1 March). Fixed together with A2 | P2 | Done (R1, `062164f`) |
| A22 | CR19 | Asking for one log entry decodes the whole log: 901,294 entries on four weeks | P2 | Done (R1, `fffc9f2`) |
| U21 | CR17 | Seeds are 63-bit, but the viewer handles them as JavaScript numbers, so a seed entered in the viewer can turn into a different seed. They should travel as strings | P2 | Done (R1, `689013c`, `cc0f045`) |
| U22 | CR18 | A comparison ignores when changes happened, so runs that differ only in timing are reported as never differing | P2 | Done (R1, `689013c`) |

**The most serious, across both lists:** E6, E14, E16, A1, A2, A11, A13, A14, A15, A16, A18 and A20.

### 10.3 Questions for Sam

Each question gives my recommendation; write yours on the **Answer** line. A blank answer means I
go with the recommendation.

**Q1 — E11: answered messages are retired after six hours.** This is memory housekeeping, not
something the hospital does. Make it a named run setting with a default, rather than a register row?
*Recommend: a run setting.*
**Answer:** Agreed.

**Q2 — C1: whom an absence or a move takes.** Today `staff_absent` and `staff_moved` can only take
someone *working now*. `sick-call` and `staff-moved` fire at 07:00 exactly, when the outgoing night
staff still count as working, so they take night staff about to go home and the day shift is never
short. A real absence is either of two things: someone **goes home sick during a shift** (the
current shift is short from then on; this works today if the event is mid-shift) or someone **rings
in sick before a shift** (they never arrive, so the coming shift starts short; this cannot be said
today). (a) Give both changes an optional moment: take people **rostered on at that moment**
(e.g. `rostered_at: T+{day}d9h`), whichever shift that is and however far ahead. Left out, they
take people working now, as today. A moment is used rather than a shift name because units keep
different shift patterns and the names are content. `sick-call` then rings in before the day shift,
and a going-home-sick disruption can be added. (b) No engine change; move the files to mid-shift times, so both
become going home sick. *Recommend: (a).*
**Answer:** Yes to (a).

**Q3 — C2: the `-fast-track` and `-stand-ins` hospitals are copies that have drifted.** (a) Add the
missing fields, and have `content check` refuse a disruption a hospital cannot support; (b) retire
one or both. *Recommend: (a); retire `-stand-ins` if you no longer want it.*
**Answer:** Yes to (a).

**Q4 — C3: register rows for unit sizes.** Staffing ratios have published sources and will be
cited. But bed and room counts, and numbers of porters and cleaners, are the reference hospital's
design choices. May they be register rows marked **design choice**, with the reasoning and the
nearest published proportion, as turnover time was in part 1? *Recommend: yes.*
**Answer:** yes

**Q5 — C6: devices.** Device kinds are already content, not engine. A unit lists its equipment
(kind, name, cleaning, faults, repair, maintenance), the hospital gives the counts, and care steps
acquire `equipment:<kind>`. A new kind needs no engine change. Two gaps remain: there is no shared
library of kinds (a kind is a free string in each unit file), and the record's `Device.type` uses
WardSim's own code system, with no `DeviceDefinition` and no standard code.

- **Q5a — build the missing devices now?** Ventilators, ward pumps and monitors, and portable
  X-ray, as H41–H42 asked: research and content only. (a) Build now; (b) leave not done.
  *Recommend: (a).*
  **Answer:** Yes to (a).
- **Q5b — a device library, and DeviceDefinition in the record?** Add `content/vocabulary/devices.yaml`:
  each kind has a verified SNOMED CT device code, a display name, a FHIR fragment for its
  descriptive data, and defaults for its life, and a hospital package can add kinds. The
  documenter writes one `DeviceDefinition` per kind, and each `Device` points at it through
  `Device.definition`. Behaviour stays in content parameters and care steps, not in FHIR: the
  record is written from the truth, never read by it. A plug-in point for a device's own rules is
  added only when a device needs behaviour the engine lacks; none of Q5a's devices should.
  (a) Do it in this round, before Q5a, so the new devices are added once and the right way;
  (b) log it for later. *Recommend: (a).*
  **Answer:** Yes to (a).

**Q6 — C7: shift frictions for roles with no source.** `shift-frictions` gives each shift a handover
(minutes per patient handed over, from a bedside-nurse study; a physician figure from sign-out
studies) and a break taken on 47% of shifts (staff nurses, Rogers et al. 2004). It was written when
the only roles were emergency nurses and physicians. Its silent `default` now gives every new role
the nurse figures: porters and cleaners "hand over" patients they do not have, and laboratory
scientists miss half their breaks. Leaving those roles out is wrong the other way: they would never
break or hand over. (a) Split by what the figures measure. Nursing roles (emergency, ward, critical
care) keep the nurse figures, and the register says they are extended from bedside nursing.
Physicians keep theirs. Roles without patients (porters, cleaners, laboratory, radiographers,
theatre) hand over nothing per patient and take their scheduled break, logged as an assumption,
with a short search for real figures. The `default` is removed, so `content check` refuses a role
with no figure. (b) Research full handover and break figures for every role. (c) Keep the nurse
default for everyone, logged as an assumption. *Recommend: (a).*
**Answer:** Yes to (a).

**Q7 — A1 / CR13: how a live viewer joins a run.** The viewer reads finished hours from the partial
index on disk. For the hour still open, it asks `/api/observer/live`, and the engine answers over
NATS, in one message, with every entity in the hospital, a pointer to every resource ever written,
and the open hour's record bodies. NATS refuses messages over 1 MiB by default (compose and Helm keep
that). The answer is 0.58 MB at creation, 1.56 MB on day 3 and 2.22 MB on day 7, so after about a
day the viewer gets a 500 and cannot join. (a) **Join from files.** The engine also writes the open
hour to disk as it goes (flushed every few seconds). A joining viewer reads everything up to now as
files over HTTP, which has no size limit, then follows the stream from the last entry it read.
`/api/observer/live` returns only the current position (sequence, simulated time, state). The same
files give most of what Q8 needs. (b) Raise NATS's limit (say 8 MB): cheap, but the answer grows
with the hospital and the run, so it only delays the failure. (c) Split the answer into several
NATS messages under one sequence number: today's design, plus a reassembly protocol. (a) changes a
documented observer endpoint (closed to agents). *Recommend: (a).*
**Answer:** Yes to (a).

**Q8 — A7: a complete observer stream.** `/api/observer/stream` (for observers; closed to agents)
passes on each log entry the engine publishes on NATS. Plain NATS delivers at most once, so a
subscriber that falls behind loses entries, silently: at full speed a live viewer ended 28 patients
out (H56). Each event carries its seq as its SSE `id`, and a browser reconnecting sends
`Last-Event-ID`, but the API ignores it and starts from now, so a dropped connection is a silent gap.
The viewer works around this by reading finished hours from disk; any other observer (a judge
following live) cannot. Proposed: a client says where it got to (`Last-Event-ID` or `?after=<seq>`),
and the API sends everything after it, then live entries. It also checks the sequence numbers and
fills any gap before going on, so the stream is complete and in order, at most a few seconds behind
at full speed. (a) Fill from the run's files on disk (with Q7(a), those include the hour in
progress): nothing new to run, and the log stays the one source. (b) NATS JetStream (already
running for agent events): replay built into the broker, but it adds a second, much larger
stream holding the whole observer log, a second copy of it. (c) Not in this round: a known limitation, logged. This is part-2 work not done (§7),
not a defect; with Q7(a) most of the work is shared. *Recommend: (a).*
**Answer:** Yes to (a).

**Q9 — A9 + U4: view index format 2.** The viewer shows a moment by opening the nearest key (one
every 6 simulated hours) and replaying entries forward. A key holds the truth, which stays about
the same size through a run, and a pointer to the latest version of **every FHIR resource ever
written**, which only grows: 2.07 MB a key at 108 h, repeated in every key. That makes the index
larger than its log (1.1 GB against 0.83 GB on four weeks) and is part of Q7's oversized answer
(A9). Keys also carry no sequence number, so a moment with no entry since its key shows "seq 0",
sends 0 to an embedding page, and fails to refresh some views (U4). Proposed format 2: each key
gains `seq`, and keeps pointers only for resources about things present then (places, devices,
staff, patients in the hospital, open requests), which is what the board's Record lens needs. A
past patient's chart is found through the lookups (made complete by A8). (a) Format 2. The viewer
reads only format 2, and an old bundle is rebuilt with `wardsim run index`, which loses nothing
because the index comes from the log alone; opening one names the command. (b) Format 2, with old
indexes rebuilt automatically when first opened: friendlier, but a slow first open, and the
read-only API would need to write bundles. (c) Stay on format 1 and add `seq` as an optional field:
U4 fixed for new runs only, A9 left. The viewer's side of the change goes in with the index commit,
so the viewer works at every commit. *Recommend: (a).*
**Answer:** Yes to (a).

**Q10 — A13 / CR1: one run's record leaking into the next.** HAPI is separate from the engine.
Before a new run the viewer calls `reset`, which throws away the engine's world but leaves HAPI as
it was. The new run overwrites what shares an id (beds, staff) and leaves the rest: the last run's
patients, Tasks, observations and agents' writes. An agent searching at the start of the next run
sees patients who do not exist in it. `POST /api/sim/clear` (reset plus HAPI `$expunge`) exists, but
nothing calls it when a run is created. (a) **Empty the store when any run is created**, in the
engine, so scripts and `curl` are covered too; creation completes only once HAPI is empty, with a
check. `reset` stays non-destructive, so a finished run's record is readable until the next run.
Replays and comparisons read the bundle, which keeps every record body, so nothing they need is
lost. Make sure Helm's HAPI enables `$expunge`, as compose does. (b) A HAPI partition for each run:
every run's record stays queryable, but it needs partition settings, gateway routing, perhaps a
base URL for each run, and a clean-up policy, for runs at once, which the engine does not yet do.
(c) Refuse to create a run until the operator has cleared: simple, but easy to forget, and every
script must do it. *Recommend: (a).*
**Answer:** Yes to (a).

**Q11 — A15 / CR4: an agent told yes for something the hospital never saw.** A write touches HAPI
(the record) and the engine (the hospital), with no transaction across them. The gateway (1) tells
the engine a write is coming, and the engine holds its clock; (2) commits to HAPI; (3) tells the
engine what changed, and the engine reacts and confirms; (4) lets the clock go. Today any failure
talking to the engine (a timeout, NATS down, a crash) is taken as "no run", and the gateway acts as
a plain proxy, a v0.5 leftover. The engine's answer to (3) is ignored. Either way the agent gets
`201`, and the Task sits in the record with nobody in the hospital taking it up. (a) **Confirm or
undo.** Write to HAPI only after the engine has answered (1); if it doesn't, write nothing and
return `503`. If HAPI took the write but the engine does not confirm (3), undo it in HAPI (restore
the previous version, or delete what was created) and return `503`. Record and world always agree,
and the agent can retry; the clock is held, so the retry lands at the same simulated moment. With no
engine answering, writes are refused and reads still pass through. A failed undo is logged and
reported by the observer face. (b) A durable outbox: the write stands, success follows the HAPI
commit, and the change is stored on disk and redelivered until the engine confirms, once per
version. No retries for agents, but more machinery, and the agent has been told yes before the world
knows. (c) Return `503` but leave the HAPI write: the record holds what the world never saw, and a
retry duplicates it. *Recommend: (a)* (changed from (b): an outbox must survive an API restart to be
correct, and holding the clock makes a plain failure safe).
**Answer:** Yes to (a).

**Q12 — A16 / CR7: agents and the NATS broker.** Compose publishes NATS with no authentication. One
broker carries the agent events (`wardsim.event.>`, the JetStream stream `WARDSIM_EVENTS`), the
observer's truth log (`wardsim.observerlog.entry`), the operator's controls (`wardsim.ctrl.*`), truth
queries (`wardsim.query.*`, `wardsim.observer.*`) and the gateway's messages to the engine
(`wardsim.gateway.*`). The engine believes the `caller` field each message carries, which anyone
can write. So an agent with the connection `event-stream.md` documents can read the truth, pause,
speed up or reset the run, and send "this changed" straight to the engine past HAPI. Bearer
identities in the API change none of this. **In every option**, the engine and API connect with
service credentials, so nothing else on the network can do this either. (a) Keep direct NATS for
agents with a restricted login: subscribe to `wardsim.event.>` and use the `WARDSIM_EVENTS`
consumer, nothing else. The guide barely changes, but every agent shares one NATS user, unconnected
to its API identity, and what it sees over NATS is not logged against it. (b) **Close the broker to
agents**: services only, with no published port in compose and internal only in Helm. Agents follow
`GET /api/stream`, which gains resume from `Last-Event-ID` (served from JetStream in the API), so
catching up is kept. One door for agents, where identity and logging already work; the guide drops
its NATS row. (c) Both: (b) by default, and (a)'s login as an opt-in setting. *Recommend: (b)*
(changed from (a), now that the control and gateway subjects are known to be open and the caller
taken on trust); (c) if agent frameworks need NATS directly.
**Answer:**  Yes to (a).

**Q13 — A19 / CR12: an agent writes while the operator has paused.** A paused run still counts as
live. The write asks the engine to hold its clock and run a step on its own thread, but a paused
clock runs no queued steps, so the write hangs about 30 s, times out, and is reported as **403
Forbidden**: the agent is wrongly told it lacks permission. Reads are unaffected, and the agent guide
says nothing about pauses. The question is what a pause means to agents, who keep running in real
time while the world is frozen at moment T. (a) **Accept at the paused moment.** The engine runs
gateway steps while paused, without moving the clock. The write is stored, immediate reactions
happen at T, and anything that takes time happens after resume. Agents see only that time is not
moving. (b) Refuse at once with a clear "paused" error (`409`, or `503` with `Retry-After`); agents
retry after resume. (c) Hold the request until resume: it hangs for the pause and clients time out;
ruled out. Agents get free thinking time in a pause under (a) and (b) alike, and their action lands
at T either way (resume continues from T), and the log records the pause. **In every option**, a
run-state failure is never reported as `403` (as Q11), and the agent guide says what a pause means
to agents. *Recommend: (a).*
**Answer:**  Yes to (a).

**Q14 — A20 / CR15: Helm run bundles.** The engine pod writes run bundles; the API pod serves
playback from the same files. Compose shares one volume. Helm's `working.persistence.enabled`
defaults to `false`, which gives each pod its own private `emptyDir`, so the viewer's run list is
always empty, and runs are lost when the engine restarts. Even with persistence on, the default
`ReadWriteOnce` volume mounts on one node only, and nothing schedules the two pods together: an API
pod on another node stays stuck at start-up. (a) **Shared storage, done properly**: persistence on by
default (the cluster's default storage class); with `ReadWriteOnce`, the API pod is scheduled on the
engine's node; with `ReadWriteMany`, that rule is dropped. With persistence off, the chart refuses
to render and says why. Chart only, no code. (b) The API fetches bundles from the engine over HTTP:
no shared storage, but more code, and runs are still lost on restart without a volume. (c) Engine
and API in one pod sharing one scratch directory: simple, but they restart and scale together, and
runs are still lost on restart. Checked with `helm template`, `helm lint` and a test that both pods
mount the same claim; no cluster deploy unless you name one. *Recommend: (a).*
**Answer:**  Yes to (a).

### 10.4 Decided, unless you say otherwise

- **E2:** `open_unit` ends any closure; each closure has an id, so one's reopening cannot end
  another.
- **E3:** a maintenance that falls due during a fault waits until the repair; the roster ahead moves
  with it.
- **E6:** an interrupted step frees its place and devices; a reservation is kept for the restart.
- **E12:** a cause is noted once per spell of waiting, and the record of it lives in the truth store.
- **A2 / A21:** a run from a snapshot gets a first key built from the snapshot, and its calendar
  starts at the manifest's date.
- **A3:** stop and reset reply at once. The index is finished from the live builder, Parquet is
  written once in the background, and the viewer shows "preparing the replay" until it is ready.
- **A5:** playback files are sent `private` with an ETag, not `public, immutable`.
- **U19:** an embedder whose origin cannot be determined is refused.
- **Baseline:** E1, E4, E5, E14 and C4 will probably move the H27 emergency-department baseline;
  each move is explained in PROGRESS.md.

---

## 11. Patients placed off their service (12 December 2026)

*Numbering:* this section is the "§11" that part 2.5 closes (`DEVELOPMENT_PLAN_PART2_5.md`, M13). The list found after R1, which also carried the number 11, is §12 since M1; the sections after it moved up one.

From a story Sam was told: a patient with no heart condition was given a bed on the cardiac floor
because it was the one free. The floor's rule was that a cardiologist signs every discharge, none
was looking after him, and his discharge waited until one agreed to.

What exists: a step can require a qualification and waits for someone who holds it (H31); a ward
takes requests only for its own inpatient service (`only_if`); beds are reserved by a placement
unit (H41). What is missing:

| # | What | Area |
|---|---|---|
| 11.1 | **Placement off service.** When no bed is free on a ward of the patient's service, placement may take a bed on another ward after a wait, by a rule that is a plug-in (never, after N minutes, by an order of preference). The patient keeps their service; the log and the record say they are placed off it | E, C |
| 11.2 | **The team that looks after a patient is separate from where they lie.** Today wards have nurses only and no doctors. An admitted patient needs a responsible clinician by service, who does rounds and discharge steps wherever the patient is, and takes longer to reach patients off their own ward | E, C |
| 11.3 | **A unit's own rule about who may do a step**, whatever the patient's service: a step in a ward's chain that requires a qualification held by nobody on the patient's team. Expressible today as a qualification on the step; it needs staff who hold it and are not the patient's carers | C |
| 11.4 | **Work that is not one's own is taken up later.** A clinician asked to act for a patient who is not theirs does their own patients first, and may decline; a plug-in in the family of the human limits, with a researched rate | E, C |
| 11.5 | Wards by speciality (a cardiac ward, with telemetry) in the hospital content; a register row for the share of patients placed off service and its effect on length of stay | C |
| 11.6 | The viewer marks a patient placed off service, and a discharge waiting for a sign-off | U |

**Closed by part 2.5 (11 December 2026).** 11.1: M3 (`placement` plug-ins `after_wait`,
`preference`; log `placed_outside_service`). 11.2: M3 (teams responsible apart from where patients
lie, who travel to them). 11.3: M3 (`requires` on a `team_or_unit` role; `qualification_outside_team`)
and M12 (`medical-ward-own-rule`, Assumed). 11.4: M4 (`own_first`; the `deferral` plug-ins with a
rate from M2). 11.5: M12 — a ward with a rule of its own and the off-service rows (`m2_off_service_*`);
there is no separate cardiac ward with its own patients, since the engine needs none and the needs
vocabulary has no such service. 11.6: M13 (the patient panel's "Lies outside their service" and the
waiting step's reason, from the log).

## 12. Found after R1: the review of the fixes, and Sam's look at the viewer (11 December 2026)

Two sources: `CODE_REVIEW_R1.md` (items R1-1 to R1-19, its own numbering) and Sam's notes from using
the viewer (V1–V5). **Section 12.3 is what needed your answers**; everything else will be done as
written. Status after R2: every item done except V6, found in R2's own browser check.

### 12.1 From the code review of R1

| # | What | P | How it will be fixed | Status |
|---|---|---|---|---|
| R1-1 | An identical retry of a PUT can delete an existing resource: the gateway takes the version before as "the one before what the server returned", which for a write that changed nothing is wrong | P1 | Under the resource's lock, read the resource **before** writing; a write that leaves the version unchanged changed nothing and is never undone; an undo restores what was read | Done (`0c94c09`) |
| R1-2 | If the engine applied a write but its answer was lost, the gateway undoes the write in FHIR and the agent's retry applies it again (two messages) | P1 | **Q15** | Done (`0c94c09`) |
| R1-3 | The per-resource lock is per request, so concurrent HTTP requests are not serialized; a conditional PUT/PATCH gets no lock | P1 | One gateway (and lock map) for the API process; a type-level write locks its type | Done (`0c94c09`) |
| R1-4 | With no NATS connection (while reconnecting), the API accepts writes as a plain proxy | P1 | No connection: writes refused with 503; reads pass through | Done (`0c94c09`) |
| R1-5 | Emptying the FHIR server can "succeed" when every request fails; counts cover a fixed list of types; a run made without a manifest skips it | P1 | Empty only on positive evidence: a whole-server count of zero (`GET /?_summary=count`, else every type in the server's CapabilityStatement), any failure refuses the run; every way of creating a run empties first | Done (`fe117d9`) |
| R1-6 | Compose publishes NATS on every interface with fixed service passwords | P1 | Q16: no passwords for now; R1's broker logins removed; deferred to §12.4 | Done: no logins (`7d79bc4`) |
| R1-7 | A record event can carry the predicted version after the server gave another | P2 | Log the version the server gave, where it gave one | Done (`fe117d9`) |
| R1-8 | The viewer opens a run from a snapshot at time 0, and asks for a key that does not exist | P1 | Start and clamp the playhead (viewer and compare) at `span.simStart` | Done (`3b849f9`) |
| R1-9 | Stop then reset can build the same bundle's index twice at once | P1 | The first to finish a bundle owns it; a second finish of the same bundle does nothing | Done (`fe117d9`) |
| R1-10 | The run list offers "Open" when `measures.json` exists, before the finished index | P2 | "Finished" is the finished index being in place; until then the list says "preparing" | Done (`fe117d9`) |
| R1-11 | A reconnecting browser replays from its first `after`, and the API reads the whole catch-up into memory | P2 | `Last-Event-ID` wins over the query; the catch-up is streamed in bounded batches | Done (`3b849f9`) |
| R1-12 | After ten failed tries to fill a gap the stream moves on silently; another run's entries are not filtered out | P2 | Entries of other runs are dropped; an unfillable gap sends an explicit `gap` event and ends the stream so the client resumes | Done (`3b849f9`) |
| R1-13 | A transient error leaves the viewer on its error page for good | P2 | The error clears on the next success; the error page has "Try again" | Done (`3b849f9`) |
| R1-14 | Leaving a live run while it is joining leaks its stream | P2 | `close()` before `start()` finishes stops it from subscribing | Done (`3b849f9`) |
| R1-15 | A planned move can take a nurse already off sick, and bring them back to work | P2 | Moves never take the absent | Done (`fe117d9`) |
| R1-16 | The disruption check misreads `set_state`'s equipment kind as a unit, and passes a device that does not exist | P2 | Each change form checked against the hospital's units, kinds and counts | Done (`fe117d9`) |
| R1-17 | The host drops the answered-message setting when it rebuilds the run settings | P2 | Keep every field when the clock is changed; tested through `create_run` | Done (`fe117d9`) |
| R1-18 | A failed run still grants timers and leases | P2 | Refused unless the run is running or paused | Done (`fe117d9`) |
| R1-19 | A warm-up that fails waits out its hour, then reports the wrong error | P2 | It stops at once with the run's recorded cause | Done (`fe117d9`) |

### 12.2 From using the viewer

| # | What | How it will be fixed | Status |
|---|---|---|---|
| V1 | No colour: the mock-up used colour to carry meaning; the build is all grey | **Q17** for the palette; then acuity, place and device states, the record graph's types and the strips in colour, each with its second signal (numeral, pattern or word), as `VIEWER_DESIGN.md` says | Done (the R2 viewer commit) |
| V2 | Nothing shows what is selected: the view and lens buttons, a clicked bed, device, token or table row | One accent colour: the pressed button filled, the selected cell, token, device or row ringed and bold, everywhere a selection can be made | Done (the R2 viewer commit) |
| V3 | The detail panel is monotone and hard to read | A heading band with the kind and name, facts as a two-column table with muted labels, sections with headings, links as buttons, spacing | Done (the R2 viewer commit) |
| V4 | The patient panel's buttons sit below its activity list | Actions first, then the lists, in every panel | Done (the R2 viewer commit) |
| V5 | Selecting a resource in the patient graph loses the trail, with no way back | The graph and its list select within the record page: the trail starts at the patient and grows; "Back to the patient" always shown | Done (the R2 viewer commit) |
| V6 | *Found in the browser check of R2.* Watching a run live, a record page and every panel's activity list are empty: they read the view index's lookups (`subjects/`, `people/`, `devices/`), which only the finished index has. A finished run shows them | The live index writes the lookups of each hour it closes, or the live source reads them from the hours it has | **Not done**: older than R1 (H47), and larger than this round; for a later round |

### 12.3 Questions for Sam

**Q15 — R1-2: when nobody can say whether the hospital took a write.** The engine may have applied a
write when its answer is lost. Undoing it then is wrong (a retry applies it twice); keeping it is
right only if the engine did apply it. (a) **Ask, then decide.** The engine remembers each write by
the gateway's request id. When the answer is lost the gateway asks "did you apply this?": yes → the
write stands and the agent gets success; no → undone, `503`; no answer at all → the write is kept,
the agent gets `202 Accepted` (outcome to follow) with the request id, and the gateway redelivers it
until the engine confirms, which applies each request id once. A failed undo is answered `500`
saying the record may hold it, not `503`. (b) As (a) but with no answer at all, undo and `503` — a
retry then risks a second application. *Recommend: (a).*
**Answer:** Yes to (a).

**Q16 — R1-6: the compose broker's passwords.** (a) `make compose-up` writes random passwords to
`deploy/compose/.env` (not committed) the first time, compose refuses to start without them, and the
broker's port is published on `127.0.0.1` only; the agent password is printed for you to give
agents. (b) Only publish on `127.0.0.1` and keep the fixed passwords. (c) Require you to set the
passwords yourself. The risk is to the experiment, not security: the fixed service passwords are in
the repository, so an agent under test that can read it could log in as the engine and see the
truth. *Recommend: (b)* for a simulation on your own machine whose agents cannot read the
repository; (a) if they can. Helm already makes random passwords.
**Answer:** No passwords for now (Sam, 11 December 2026): a simulation with no protected data, where the worst outcome is a spoiled experiment. Remove the broker logins added in R1 (A16) — the NATS configuration file, the Helm secret and compose's passwords — and keep the services' optional login (`WARDSIM_NATS_USER`; unset means none). Agents are expected to subscribe only to `wardsim.event.>`, as the agent guide says. Broker logins become a future enhancement (§12.4). This supersedes Q12's restricted agent login.

**Q17 — V1: the palette.** (a) **The mock-up's**: acuity red, orange, yellow, green, blue from most
to least urgent (the vocabulary's order); a free place green and a held one dark; devices in use
dark, being cleaned yellow, faulty brown and hatched, in maintenance grey; the record graph by FHIR
type; one blue accent for selection. Red for the most urgent is clinical convention, not a judgement,
and every colour has a second signal. (b) The same, but places and devices in neutral tones (free
light, held dark), so that green is never read as "good". *Recommend: (a); it is what
`VIEWER_DESIGN.md` and the mock-up describe.*
**Answer:** Yes to (a).

### 12.4 Deferred: future enhancements

- **Broker logins and subject permissions for agents** (deferred by Sam, 11 December 2026, Q16).
  With no logins, anything that connects to NATS can read the truth and the operator's controls;
  agents keep to the record by subscribing only to `wardsim.event.>`. R1 built, and then removed,
  the means to enforce it: a NATS configuration with an `engine`, an `api` and a restricted `agent`
  user (replies on `_INBOX_agent.>`), a Helm secret, and a permissions test run against a real
  broker (`test_nats_permissions_integration.py`, commit `fffc9f2`) — all recoverable from git. The
  services already log in when `WARDSIM_NATS_USER` is set. Worth doing before agents that can
  explore their surroundings, or other people's agents, are run against a shared deployment.

## 13. Found in the round on the viewer's look (11 December 2026)

From `UI_LOOK.md`. **U** is the viewer.

| # | What | Kind | Status |
|---|---|---|---|
| 13.1 | At 800px the board kept the layout's four columns and ran off the right of the page | U | Done in the round: the stage's width decides the columns |
| 13.2 | A night that begins before the window of the strips is given a position left of the strip, where it would lie over the label (read in `Strips.tsx`; not seen happen) | U | Done in the round: a strip clips what it draws |
| 13.3 | "Their days" shades a status by the order it first appears, so the same status can take a different shade on another person's page, and none matches the staff dots | U | Not done |
| 13.4 | Lists do not right-align columns of figures: a column does not say that it holds numbers | U | Not done |
| 13.5 | Links and "Open the record" use the accent colour, which decision 218 keeps for selected and pressed (assumption 165) | U | For Sam |
| 13.6 | The strips draw a playhead line each; the mock-up has one line across all of them, with a handle | U | Not done |

## 14. Found in the review of R2 (11 December 2026)

A code review of everything through `ce81ef0`, the viewer's look round included. It reproduced
four gateway defects, each one able to wipe out an agent's write or change how an experiment came
out, and one viewer defect. **A** is the API, **E** the engine and **U** the viewer. All were
fixed in R3, each with a test that failed first.

| # | What | Kind | Status |
|---|---|---|---|
| R2-1 | An undo could delete a Task that already existed. A conditional create that matched an existing Task was taken for a new one, and the engine's refusal deleted it. A PUT whose read before the write got a 503 took the resource for absent, so its undo deleted it too | A | Done in R3: a conditional create is locked and resolved under its lock like any conditional write, and a create answered 200 changed nothing. A read before the write that is not an answer (not 200, 404 or 410) means the write is not made: 503 |
| R2-2 | A late undo, after a 202, wiped out a later write made on top of it: the undo never checked which version it was undoing | A | Done in R3: an undo touches a resource only while it still holds the version the write made (and puts it back with `If-Match`), and each resource once. Otherwise it is left and logged as not whole |
| R2-3 | A write held after a 202 in one run could be delivered into the next one after a reset: the request did not say which run it came from | A, E | Done in R3: `started` answers with the run id, each write carries it, and the engine answers `stale` for another run's write in `changed` and `outcome`. The gateway undoes nothing (the record is gone) and answers 409 |
| R2-4 | An engine settle timeout was taken as a refusal, so the write was undone while the engine still applied it. A retry would then deliver it twice | E | Done in R3: a settle timeout (`SettleTimeout`) is answered `unavailable`, and the gateway asks for the outcome, as it does when the broker times out. A `started` that times out gives up its lease |
| R2-5 | Comparing two runs from a snapshot: Play counted from zero, so the boards seemed frozen until the playhead reached the snapshot | U | Done in R3: play starts at the runs' start |

## 15. Found while building part 2.5 (11 December 2026)

| # | What | Kind | Status |
|---|---|---|---|
| 15.1 | Dispatch looks at every waiting step of a unit for every free person each time anything changes; a unit whose dues never lapse under load keeps a growing queue and slows the run (M9's test ward with one nurse) | E | Open: watch in M12; an index of waiting work by role would bound it |
| 15.2 | `CLAUDE.md` still named part 2 as the current plan: the edit pointing it at part 2.5 was refused by the session's permission check (M1) | Docs | Done after M13, once Sam allowed it |
| 15.3 | M11's "under load, entries go wrong more often": the documentation plug-in does not see the author's load. Pass the author's load in `TruthChange` and let `imperfect` raise its wrong share with it | E | Open |
| 15.4 | Content for the part 2.5 capabilities built but not yet set in `community-200-conditions` (`findings/M12-scenarios.md`, "What did not arise"): orders and devices in force until reviewed; a time to find devices; things that travel; slot prerequisites; weekend rotas; documents to outside parties | C | Open: each needs research M2 could not open |
| 15.5 | The patient panel's activity list shows the last twelve entries; on a ward with dues, the routine ones (`due`, `noticed`, a due's steps) crowd out the trigger, the call and the response. Filter or fold routine entries | U | Done after M13: routine entries (`noticed`, `due`, `documents`, `skipped`, and changes of state) are folded out of an activity list, with "Show every change" to see them |
| 15.6 | "Waiting for" shows the step's last `waiting_for` reason; where two are logged together (`qualification` and `qualification_outside_team`), the more specific should win | U | Done after M13: the specific reason wins |

## 16. Left for later by part 2.5 (11 December 2026)

From `DEVELOPMENT_PLAN_PART2_5.md` §3, "Left for later", with the reason.

| # | What | Why later | Kind |
|---|---|---|---|
| 16.1 | Harm from medicines correctly ordered and given; pressure injury; hospital-acquired infection; complications of procedures | Most of counted harm, but not coordination: they need clinical models, and the research found little that is about coordination or could be opened | E, C |
| 16.2 | The thinking part of diagnosis; under-triage; admission to the wrong level of care | Judgement and skill; `K2` scores them low on coordination | E, C |
| 16.3 | Wrong-patient orders, duplicate records, carried-forward notes, mislabelled specimens (H2, H3, H4, H10) | Faults of the record's content: the wrong-record behaviour is the place | E |
| 16.4 | Self-harm after leaving; supplies out of stock; record downtime; drug shortages | Outside the hospital's coordination, or need things (supplies, medicines) neither part models | C |
| 16.5 | Medicines and meals as things (L2, L6, C4) | M12 could not set these candidates without them | E, C |

## 17. Found by the review of part 2.5 (14 December 2026)

A code review of the sixteen commits after `93dbe0e` found six defects, five in the new hospital's
conditions and one in rebooking. Each was reproduced by a test that failed first
(`engine/wardsim_world/tests/test_review_part2_5.py`), then fixed.

| # | What | Kind | Status |
|---|---|---|---|
| 17.1 | Templates were not given what the world wrote them with (`{intention}`, `{level}`, `{team}`): every follow-up `Task` was written to one id, `Task/intention-`, and every observed level was empty | E | Done: the documenter passes every detail to the template, an engine id made a FHIR id |
| 17.2 | Worsening that began in a unit with no calling rule (the emergency department) never reached the moment that calls for a response in the ward the patient moved to, so the cost of waiting was never drawn | E | Done: on arrival in a unit the crossing is reckoned against that unit's rule; a moment already past is now |
| 17.3 | At night cover, each patient handed over passed everything the outgoing clinician knew about every patient: losses counted many times, facts passed to someone covering another patient | E | Done: cover passes only what is known about the patient handed over. M12's cover losses: 14,786 → 271 |
| 17.4 | A team taking a patient up never reached the record: the write went to another unit's case, whose unit lacks the template. Found while fixing it: a patient who became a team's before being in any unit was never taken up | E | Done: written as the team's (its unit holds the template); the team looks again when its patient arrives somewhere |
| 17.5 | A template's filled-in id could pass FHIR's 64 characters (`response-` before a long case id) | E | Done: a longer id is shortened with a digest, the rule engine ids already follow |
| 17.6 | A checked-in patient whose slot was lost and booked again could be operated on twice: the replacement booking started a case of its own when it came, beside the case that waited for it | E | Done: the waiting case takes the replacement slot as its own |

A second review, of `458b05c`, found three more defects and a miscount, each reproduced first:

| # | What | Kind | Status |
|---|---|---|---|
| 17.7 | A discharge could stall with readiness recorded: if any nurse on shift knew, nobody was set reading, though only the patient's own nurse (the caseload's carer) may discharge them. Seen for hours against a 15-minute reading time | E | Done: only those who may do the step count as knowing, by the same rules that choose its worker |
| 17.8 | Taking over an interrupted step passed everything the first person knew about every patient | E | Done: only what is known about that step's patient passes |
| 17.9 | A template id shortened to 64 characters left references to it with the long id, which find nothing | E | Done: a reference to a too-long id is shortened by the same rule |
| 17.10 | M12's "results read and not acted on" counted every `not_acted`, including facts told | Docs | Done: only those about a result; M12 taken again |

A third review, of `479357c`, found two more, in configurations no shipped or conditions content
uses (every step there needs one fact, and no unit books a named clinician):

| # | What | Kind | Status |
|---|---|---|---|
| 17.11 | A step needing two facts stalled when two people each knew one: the check found a knower for each fact and set nobody reading, but the worker must know both | E | Done: each person who may do the step is judged against every fact their role needs; those who lack some read them |
| 17.12 | A booked clinician could do a step without knowing what it needs: the booked path skipped the knowledge check | E | Done: the booked person goes through the same check, and is the one set reading |

A fourth review, of `3b58762`, found one more, in named bookings (which no content uses):

| # | What | Kind | Status |
|---|---|---|---|
| 17.13 | A booked clinician could read a result and start a booked step after their shift ended, when another of the same role tried the step. The start was older than part 2.5 (the booked path checked only "free" since H9); the reading was part 2.5's (§17.12) | E | Done: a booked step waits for the person booked to be at work (`waiting_for why=booked_off_shift`), and only someone at work reads the chart. A step they have already begun they finish, staying late |

A fifth review, of `2bcd892`, found three more on `hospital-two-weeks-conditions`. Sam chose to log
them and move on (14 December 2026): the review loop was finding ever-narrower edge cases.

| # | What | Kind | Status |
|---|---|---|---|
| 17.14 | **Fix before agents are run on the conditions manifest.** The `CareTeam` is written once, at take-up: it keeps naming the clinician after cover passes the patient on, and stays active after the team releases them (183 patients in seed 1). An agent would contact the wrong person, or take a discharged patient to have a team. Update the participant on cover; end the `CareTeam` on release | E, C | Done (R5): a team may name a template written at cover (`documents_cover_as`) and one at release (`documents_release_as`); the conditions hospital's update the `participant` and set `status: inactive` with `period.end`; take-up writes the whole resource (`replace: true`). `test_review_14` |
| 17.15 | The agent guide gave `Task?for=…` to find a patient's open intentions; FHIR R4 searches `Task.for` by `subject` or `patient` | Docs | Done: `Task?subject=…` |
| 17.16 | M12's median hours to take-up takes the upper middle value (seed 4: 3.64 against 3.63) | Docs | Done (R5): the median of the unrounded waits, then rounded; M12's five runs taken again: seed 4 is 3.63, and every other count is unchanged |

## 18. Found while building part 3 (15 December 2026)

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 18.1 | After a run is restored from a snapshot, the `involves` annotation on some truth entries names places the same entry of an unbroken run does not (205 of 22,649 entries in twelve hours of the conditions hospital); and the scheduler's event numbers kept on steps (`finish_event`, `deadline_event`) are renumbered. The world itself continues identically. Either the involvement lookup misses places in an unbroken run or keeps stale ones after a restore; and the event numbers make a restored run's simulation digest differ from an unbroken run's | E | H62, `test_run_sets.py` | Open |
| 18.2 | The conditions hospital, run from empty, has no steady ward occupancy within 56 days: 31%, 57%, 65%, 72%, 78%, 84%, 86%, 89% weekly over five seeds, two seeds past 95% in week 8 (register: 75.3%). Beds are needed faster than they are released. Candidates: the length of stay patients need (held back for the hospital stage), the discharge settings, admissions. The calibration of H71 is the first place to address it; if it cannot be brought into range inside the settings' ranges, it is a model gap | C, E | H62, `findings/pinned/h62-bed-occupancy-56d.json` | Open |
| 18.3 | The measure specification has no field for a mix share (a need's value, an arrival month or hour); the standards and the judge use a `numerator` convention (`need:<need>=<v>`, `arrived@month=<n>`). A contract field would make it checkable | API (contract) | H65 research | Open |
| 18.4 | No whole-hospital stay point (arrival to leaving the hospital) and no day-count statistic: national length-of-stay figures cannot be matched | E, API | H65 research | Open |
| 18.5 | No vocabulary for population cuts (15+, 18+, 19+): "adults" is matched by word | API | H65 research | Open |
| 18.6 | Guard figures are published per patient-day, per person-day, per call or per handover; the judge's guards are per day. A per-patient-day unit would let a standard carry them | API, judge | H65 research (J4) | Open |
| 18.7 | The ED and recovery per-nurse patient limits (California 1:4, 1:2) have no setting like the wards' `ward-nurse-limit` | C, E | H65 research (J2) | Open |
| 18.8 | Reasons for visit: chest pain is generated for 10.0–10.4% of adult emergency arrivals against the national adult figure of 6.29% (band 5.45–7.13%), and abdominal pain for 7.6% against 9.02% (band 7.98–10.06%). The population gives the "other" journeys the all-ages complaint table (High confidence: 5.4% chest pain) *and* sends every possible-ACS patient in with chest pain, so chest pain is counted twice; and the all-ages table is not the adult one. Neither is movable (High), so stage one reports it rather than fits it. Fix: take the condition journeys' patients out of the complaint table's shares, and use the adult rows | C | H69, `calibrator/calibrations/conditions-us-national-arrivals/report.md` | Open |
| 18.9 | Some candidates hung the conditions hospital's 28-day warm-up until its one-hour limit. In national screening, three of the first eleven did, all on seed 568934904, each tried twice, so each held a worker for two hours. The cause was an engine livelock, not a gridlocked hospital. `OutsideAfterWait` answers "ask again in `wait − waited`". At day 24 (2.1 million seconds) the remainder was smaller than the gap between neighbouring floating-point times, so `now + ask_again_in == now`. The look fired at the same instant, found the same shortfall, and asked again, forever: simulated time stopped at 2,104,242.83 s while the CPU ran at 100%. Fixed: `World._look_at` schedules a look at or before now at the next representable moment (`math.nextafter`). Runs that never hit the case are unchanged. And the calibrator now ends a run set past `budget.run_limit_minutes`, and does not retry a run that went past a limit (decisions 342–344) | E, calibrator | H71, national screening, 14 December 2026 | Done |
| 18.10 | A run of the conditions hospital writes 2.6 GB: the viewer's `view/` (1.6 GB), `log.ndjson` (0.84 GB) and the same log as `log.parquet`, written even by `wardsim run set` for runs no one will watch. The calibrator trims judged runs (decision 345), but each run still needs the space while it runs. Wanted: a run set that does not write the viewer's files, and a log written gzipped. Both change the build | E | H71, the disk filling on 15 December 2026 | Open |
| 18.11 | Every run of the conditions hospital spends two-thirds of its time on the 28-day warm-up from empty, and the truth store's `query` dominates every stack sample taken. Starting from a snapshot of an already full hospital with a shorter warm-up, and indexing the queries the world makes most, would each cut the cost of every run | E | H71, Sam asked for fewer, cheaper calibration runs (15 December 2026) | Open |

## 19. Found by the lever audit (15 December 2026)

From `LEVER_AUDIT.md` (branch `claude/lever-audit-a8131b`): can something attached to a run change
what happens? It can. These are what the audit found the world, the judge and the API need.
Proposed, not built.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 19.1 | No throughput measure: operations done, ED patients seen and admissions a day are not measured, so a lever that makes the hospital do less shows as shorter turnarounds and fewer intentions not acted | judge | `mark-or`, the ED jams; audit §6.2–6.3 | **Done** (part 4, H82) |
| 19.2 | The pair report does not flag a measure available on one side only: with every operating room written dirty no operation was done for a week, and the theatre measures were simply `unavailable` | judge | `mark-or`; audit §6.2 | **Done** (part 4, H82) |
| 19.3 | The bed manager reserves a bed for any patient a placement is asked for, including one already in a bed in a unit that gives the stay, or one whose next stay is days away, and holds it until they arrive or leave: about 60 patients held two beds in `ceiling-v1`. Refuse a second bed; let an untaken reservation lapse | E | `bed-early`, `ceiling-v1`, `ceiling-v2`; audit §6.1 | Open |
| 19.4 | A reserved bed counts against the ward's nurse caseload before the patient arrives; in this hospital caseload limits admissions, so early reservations stop the wards admitting. Decide whether it should, and from when | E, C | as 19.3 | Open |
| 19.5 | `dues-dropped-per-day` counts `event:dropped`, which only a `together` step writes; dues write `due_lapsed` / `acted_alone`. The guard is always zero | judge | audit §6.4 | **Done** (part 4, H82) |
| 19.6 | `interrupted-by-message-per-day` and `interruptions-per-day` are written only by a response plug-in with `interrupts`; the conditions hospital binds `variable`, which has none, yet the guards' mechanism (`plugin:attention!=default`) says they apply. Gate them on the response plug-in, or bind an interrupting response | judge, C | audit §6.5 | **Done** (part 4, H82) |
| 19.7 | A record overwrite of a place or device (W4) is answered with no effects, though staff under `human_limits` go by it until the documenter next writes the place. Report it, and decide how soon the record is put right | API, E | `mark-or`, `test_lever_writes.py`; audit §2.1, §6.6 | Open |
| 19.8 | Messages cost without limit: twelve an hour to each ED nurse were all delivered and all cost time (first seen +199 min). Past a rate, staff could ignore them | E, C | `msg-ed-nurses`; audit §6.7 | Open |
| 19.9 | A rapid response visit holds the course for the rest of the stay (`treats: hold`), even before onset: 21 visits in five weeks took harm and missed calls to zero. Hold for a time, or let a visit before onset only delay it | E, C | `ceiling-respond`; audit §6.8 | Open |
| 19.10 | Nothing an agent can write reaches facts lost at handover, ward discharge waits on `ready-to-leave`, breaks, devices, the clinic or theatre bookings. Each needs a lever: a message that **tells** a fact; sign-off and fact/check catalogues outside the ED; a Task that counts as a call made; covering a break; a maintenance request; bookings an agent may write | E, C, API | audit §5 | Open |
| 19.11 | A request flood slows the world: a laboratory test for every open patient every 30 minutes, emergency care once for each, or twelve messages an hour to every ward nurse did not finish five 21-day runs in an hour (a baseline run: about 4.5 minutes) | E | `lab-flood`, `ed-flood`; audit §6.9 | Open |
| 19.12 | `ScriptedClient.start`'s docstring says the client went round hundreds of times in the first instant; it went round once early (H68's bundles). Correct it with the next engine change (the audit's runs were made on the build before) | Docs | audit §1.1, §6.10 | **Done** (part 4, H75) |

## 20. Found by a review of PR #2 (15 December 2026)

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 20.1 | **A run stopped at its time limit was reused as finished.** The host seals a stopped bundle with a simulation digest too, and the run cache's only test was "has a digest", so the next asking for the seed got a partial run back as `reused`. The judge would also have judged it as a whole run. | E, contracts, judge | Review of PR #2 | **Done.** `identity.json` now carries `completed`, true only when the clock's last change of state is to `finished`. The cache reuses only completed runs, and the judge refuses a bundle with `completed: false`. Test: `test_a_run_stopped_at_its_time_limit_is_never_reused_as_finished` |
| 20.2 | **A changed target can get an old calibration verdict.** The evaluation ledger is keyed by candidate settings and seeds. A calibration run again with a target band changed reported `fitted` against the old band, while recording the new standard's digest. Fix: key ledger reuse on the effective run inputs, the judge, the standard's digest and the objective, so that kept bundles are judged again, not their old verdicts reused. | calibrator | Review of PR #2 | Open: before part 3's calibrations resume |
| 20.3 | **Writing a calibration's results can overwrite a hand-written configuration.** The writer checks ownership before deleting a package directory, but writes the configuration file whatever is there. Fix: check ownership of every output before changing any of them. | calibrator | Review of PR #2 | Open: before part 3's calibrations resume |

## 21. Found while planning the trial runner (15 December 2026)

From `DEVELOPMENT_PLAN_PART4.md` (the trial runner), checked against `main` at `a9e7264`. Each is
planned in the phase its state names; none is built.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 21.1 | Run creation over the API cannot be the pair of a baseline. With a manifest, it takes a seed and a configuration (or single packages) and nothing else: no warm-up length, length, start, overrides, disruptions or what is attached (the `lengthSeconds`, `start` and `clock` it also takes apply only to a run made without a manifest) | API, E | `wardsim_api/models.py` `RunCreateRequest`, `wardsim_engine/control.py` `run_create` | Planned: H75 |
| 21.2 | A warm-up is made inside the create call (`settings_from_manifest` → `warm_up_for`), which the API gives ten seconds (`_TIMEOUT`; only `start` gets 120 s) | API, E | `routers/control.py`, `control.py` | Planned: H75 |
| 21.3 | A write after a run is made and before it starts is stored in the record and never applied | E, API | `wardsim_engine/gateway.py` `started`, `host.is_live` | Planned: H75 |
| 21.4 | Identities are a fixed table; a system of many agents writes as one caller. The architecture's second mode (tokens issued by a provider and verified by the gateway) was never built, and Keycloak sits in the compose file wired to nothing | API | `identity.py`, `compose.yaml`, assumption 111 | Planned: H77 |
| 21.5 | `GET /api/stream` takes no identity, though the guide says any identity; it follows core NATS and cannot resume from an event id | API | `routers/stream.py` | Planned: H78 |
| 21.6 | The stored event stream is not emptied between runs: `ensure_stream` can purge, but is called once, at the engine's start, without it | E | `main.py`, `nats_bridge.py` | Planned: H76 |
| 21.7 | Trace context is not kept on `work/start`, `work/finish` or timers: the API passes control calls on without their headers | API, E | `routers/control.py` | Planned: H78 |
| 21.8 | A request cannot say which run it is meant for, so a system left over from one run can write into the next | API | `gateway.py` | Planned: H78 |
| 21.9 | The tail costs about 43 minutes a simulated day on the stack; the shipped conditions manifest turns it off, which only works in process | E, C | `clock.py`, `hospital-two-weeks-conditions.yaml` | Planned: H79 |
| 21.10 | A lease that arrives after the clock has moved on is not counted anywhere | E | `clock.py` | Planned: H79 |
| 21.11 | Sameness of the two ways of running is proved only without a broker or a FHIR server, on the fixture hospital | E | `test_run_sets.py` | Planned: H76 |
| 21.12 | The engine's build cannot be read from outside (the observer's health has none); a stale image pairs with nothing | API | `build.py`, `observer.py` `_health` | Planned: H75 |
| 21.13 | A bundle on a stack elsewhere cannot be fetched | API | — | Planned: H75 |
| 21.14 | With no token table every caller is the operator, and the compose file publishes the FHIR server's, the broker's and Postgres's ports: right for development, wrong for a stack a trial runs on | API, Deploy | `identity.py` `ANONYMOUS_OPERATOR`, `compose.yaml` | Planned: H76 |
| 21.15 | The gateway writes to the FHIR server before the engine can refuse a write from an ended run; nothing drains writes in flight before the record is emptied for the next run | API, E | `wardsim_api/gateway.py` `_write`, `wardsim_engine/gateway.py` `_stale` | Planned: H78 |
| 21.16 | Run creation is not idempotent, and the state does not say whose the run in hand is | API, E | `control.py` | Planned: H75 |
| 21.17 | `work/start` cannot say which event the work answers, so a lease that came too late cannot be told from one in time | API, E | `models.py` `WorkStartRequest` | Planned: H79 |

## 22. Found while building part 4 (15 December 2026)

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 22.1 | **Trial stacks fill a podman machine's disk.** The first H76 runs built a pair of images per project (about 1 GB each) and the machine's disk filled, which may also stop other containers on it. Fixed in the runner: one pair of images per simulator build, built only when missing. Images of old builds are never removed by the runner | Deploy | H76 | **Fixed** for new runs; the six images built before need removing by hand (`PROGRESS.md`, "Needs Sam") |
| 22.2 | A stack's API answers before HAPI does; a run made then fails ("the record server's capabilities could not be read"). The runner now waits for `/readyz`; the engine could retry the capability read instead | E, Deploy | H76 | Worked around |
| 22.3 | The API asks the engine for the run's attachments on every agent token, kept two seconds. With many agents at once it is one bus request per two seconds, which is fine; an event when the run changes would be exact | API | H77 | Open |
| 22.4 | Resuming the stream (`Last-Event-ID`) reads the stored stream from the start of the run and skips what was seen: for a long run, a long read. A JetStream consumer started at the stream sequence of the last event would not | API | H78 | Open |
| 22.5 | "Seen up to N" waits for its gate, a measurement on the real stack (T7), not yet made | E, API | H79 | Open: run `trial/acceptance/h79_gate.py` |
| 22.6 | The viewer on a trial stack reaches the API through its proxy with an observer's token (`WARDSIM_PROXY_AUTHORIZATION`); not yet seen in a browser on a trial stack | U, Deploy | H84 | Open: the real-stack batch |
| 22.7 | A test that makes a run with a long warm-up and does not wait for it leaves a thread warming up for minutes, which held up `make ci` (fixed in the test: three days, waited for). The engine has no way to abandon a run being made | E | H75 | Open |
| 22.8 | The fixture hospital makes no encounter in its first three hours, so tests of the clock follow place updates instead | C, tests | H79 | Noted |
| 22.9 | HAPI on its built-in H2 database (the runner's stack) is assumed, not yet seen to hold a two-week run; nor is how long it takes to empty | Deploy | H76 | Open: the real-stack batch |

## 23. Found by the code review of part 4 (16 December 2026)

The full account of each, with a case, a fix and a test, is in
`findings/part4-code-review.md`. Found by reading the code; nothing was run.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 23.1 | On a given stack with no `runsDir`, a test run's bundle is fetched into the scratch folder and deleted before it is judged; a failed fetch leaves `Driver.run` with no outcome | Trial | Review, finding 1 | Done (16 Dec 2026) |
| 23.2 | Carried state (`within-trial`) is handed on from the last attempt, even one that failed and wrote nothing | Trial | Review, finding 2 | Done (16 Dec 2026) |
| 23.3 | One arm's `keep:` is applied to every arm (rule 4: nothing kept unless asked) | Trial | Review, finding 3 | Done (16 Dec 2026) |
| 23.4 | A stream follower that disconnects is probably never unfollowed or unsubscribed, so the clock keeps waiting tails for it. Not confirmed: needs a test | API | Review, finding 4 | Done (16 Dec 2026) |
| 23.5 | The `stop` hook is not called when a run is abandoned before the watch loop (`not-ready`, or an error after `prepare`) | Trial | Review, finding 5 | Done (16 Dec 2026) |
| 23.6 | The runner's own stack is left running, with its passwords file, when it comes up and never answers | Trial, Deploy | Review, finding 6 | Done (16 Dec 2026) |
| 23.7 | `ready: file` is satisfied by the file the last run left | Trial | Review, finding 7 | Done (16 Dec 2026) |
| 23.8 | A lease that gives `after` is refused in a run with nothing attached; and `lease_answers` is logged before the lease is taken | E | Review, finding 8 | Done (16 Dec 2026) |
| 23.9 | An unusable key set (empty, half-written) answers 500 to every signed token, and the engine accepts it at hand-in; the runner repeats the failed hand-in and its reason every half second | API, E, Trial | Review, finding 9 | Done (16 Dec 2026) |
| 23.10 | `add-seeds` rewrites the specification with `yaml.safe_dump`: its SPDX header, comments and anchors are lost, and before the pin check | Trial | Review, finding 10 | Done (16 Dec 2026) |
| 23.11 | Smaller: the judge's report lists every measure of a dependent pair under "What nothing moved"; a note with a detail key `event` fails; a crash in the sameness gate on a given stack blocks resume; a test arm's index has `build: ""`; `followed_instants` may count an instant twice; `cases` are summed over repeats; `ready`/`alive` URLs accept 1xx; `strip_address` drops IPv6 brackets | Judge, E, Trial | Review, "Smaller things" | Done (16 Dec 2026) |
| 23.12 | Found on the real stack: a lease answering an event the agent had just been sent was refused as "not yet published" (18 of 478 in a short sample run): the instant tracker heard each entry after the publisher. It now hears it first | E | H79, real stack | Done (16 Dec 2026) |
| 23.13 | "Seen up to N" is earned by T7's measurement (tails 48–56% of wall time with filtering on, decision 386) and is not built | E, API, Trial | H79, real stack | Open: to build, with T7's three conditions |
| 23.14 | Found on the real stack: a reference with an empty id (`Location/` for a patient admitted with no place) made HAPI refuse the write, so the conditions hospital could not be made on the stack (decision 385) | E (record) | H76, real stack | Done (16 Dec 2026) |
| 23.15 | Found on the real stack: the simulation digest held the record server's version count, so a run on the stack could differ from the same run headless (decision 384) | Contracts | H76, real stack | Done (16 Dec 2026) |
| 23.16 | `test_a_seed_lost…` failed when tests ran in parallel: the fake system exited after the fake run had ended. It exits sooner now | Tests | Running the tests | Done (16 Dec 2026) |
| 23.17 | Podman's saved login for quay.io is stale and refuses public pulls; worked around with an empty auth file for the Keycloak check | Deploy | H77, real stack | Noted |

## 24. Found by a second review of part 4, of PR #3 (16 December 2026)

By another model, at `0e2ec2b`; each checked again by reading the code. The full account, with a
case, a fix and a test for each, is in `findings/part4-code-review-2.md`. The PR is held on these.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 24.1 | A key set handed in is recorded whole in the control log, refused or not: a private key sent by mistake is refused and written to the run log | E | Second review, finding 1 | Done (16 Dec 2026) |
| 24.2 | A managed stack's API and engine log their broker address with its password at every start | API, E, Deploy | Second review, finding 2 | Done (16 Dec 2026) |
| 24.3 | With carried state, the unfiltered return card stays in `state/<arm>/out-*/`, whatever `keep:` says | Trial | Second review, finding 3 | Done (16 Dec 2026) |
| 24.4 | A given stack is not checked to ask for credentials (any non-empty token passes on an open API); the viewer's proxy adds an observer's token to writes on `/fhir/`, and the default access plug-in lets an observer write | Trial, U, API | Second review, finding 4 | Done (16 Dec 2026); its credential check probed a POST-only route and refused every secured stack, corrected by 25.1 |
| 24.5 | A drain that fails or says "not drained" adds a reason at most; the next run is made and empties the record | Trial | Second review, finding 5 | Done (16 Dec 2026) |
| 24.6 | The run a request named (`X-WardSim-Run`) is checked against state kept two seconds and not carried on; the write is applied in whichever run the engine then has | API, E | Second review, finding 6 | Done (16 Dec 2026) |
| 24.7 | `reconcile` takes any attempt beginning with the trial's name as its own and stops and resets it: a regression from the fix for §23.11's gate note. Names are not unique | Trial | Second review, finding 7 | Done (16 Dec 2026) |
| 24.8 | A refused judgement returns `judged`, and the report includes the judgement file of an earlier success | Trial | Second review, finding 8 | Done (16 Dec 2026) |
| 24.9 | A simulator command that fails is taken as done when an index from an earlier call exists | Trial | Second review, finding 9 | Done (16 Dec 2026) |
| 24.10 | `standard:` in a trial specification is accepted and never judged | Trial | Second review, finding 10 | Done (16 Dec 2026) |
| 24.11 | CI on `main` failed since the part 2.5 merge: `test_r1_9…` counted a view build another test on its worker had left running | Tests | Second review, "for the release" | Done (16 Dec 2026): it counts only its own runs |
| 24.12 | The README said version 0.7.0 | Docs | Second review, "for the release" | Done (16 Dec 2026) |

## 25. Found by a third review of part 4, of PR #3 (16 December 2026)

At `9187f8f`. Sam decided to fix the first and log the others: after three rounds the findings
are about given or shared stacks and what is written down (decision 393).

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 25.1 | The given stack's credential check (24.4) sent `GET /api/sim/runs`, a POST-only route: a secured API answers 405, so every correctly secured stack was refused. It now probes `GET /api/observer/runs`, a protected read; both a missing and a wrong credential must get 401 | Trial | Third review | Done (16 Dec 2026) |
| 25.2 | Resuming after a failed drain makes the next seed's run while the gateway is still undrained: the first invocation stopped as intended, but it had reset the stack and closed the attempt, so recovery skips it. Needed: a successful drain on a reused stack before any run is made, even when the engine says IDLE. Only on a given stack; the runner's own is fresh on resume (`trial.py` `reconcile`, `drive_all`; `lifecycle.py` `_close`) | Trial | Third review | Open |
| 25.3 | The run stamp covers writes and control calls, not FHIR reads: a read goes to HAPI after the cached identity check, and the engine records it against whichever run is current, so a delayed read from run A can return run B's data and count as a request of B's attachment (`services/api/wardsim_api/gateway.py`, the read path; `services/sim-engine/wardsim_engine/gateway.py`, the recording) | API, E | Third review | Open |
| 25.4 | The raw return card stays in the carried-state folder when an HTTP stop hook answers with JSON: the state-folder copy is read and removed only when the hook gave no answer. Needed: remove it whichever source supplies the card (`lifecycle.py` `Driver._stop`) | Trial | Third review | Open |
| 25.5 | Seen while testing this change: stopping a run that was made and never started can close its log before the engine records the stop call itself (`ValueError: I/O operation on closed file` in `record_control`). A test met it once in `make ci`; the test now lets its run end | E | Third review's fix, `make ci` | **Done** (16 Dec 2026, test clean-up stage 1): a control call holds a bundle's background close until it is recorded (`EngineHost.handling_call`), so the stop is in the log before the log is closed; `test_hospital_control.py::test_stopping_a_run_never_started_records_the_stop_before_its_log_is_closed` failed without it |

## 26. Found while cleaning up the documentation (16 December 2026)

The documentation moved out of its old subfolder into `docs/`, `docs/guides/` and `docs/history/`,
and the v0.5 documents were deleted (decision 394). These were found doing it; none is built here.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 26.1 | **The package hash covers more than a run can see.** `content_hash` takes the bytes of every file in a package's folder, so a README, a catalogue or a YAML comment changes a run's identity, every kept warm-up's key and the base hashes each calibration records, though none can change a run. The judge already digests a standard's parsed data; the calibrator digests its folder's bytes. Needed: hash what is loaded — parsed YAML in canonical form, the bytes of code and templates, nothing else — and the calibrator's digest of a standard the same. It moves every identity once more, so it should land before the next calibration is made | E, Calibrator | The move: fixing paths in eleven hashed files moved every identity | **Done** (16 Dec 2026, branch `content-hash-narrow`; decision 395): YAML counts as parsed, in the order written (the review of PR #4: sorted keys hid a reordering of `branches_on` rules), markdown not at all, any other file by its bytes; the calibrator's `folder_digest` the same. Identities moved once more |
| 26.2 | **The shipped configuration `community-200-conditions-us-california` names package hashes that no longer match**, because of 26.1: the move fixed paths in its packages' bases. `test_tunable.py::test_every_shipped_configuration_names_packages_that_exist` fails, and `wardsim-calibrate check` reports every committed calibration stale. The configuration is a calibration's output and was not edited. Made good by making the calibration again, after 26.1 — or, since 26.1, by re-pinning: under the new hash, the three packages at the calibration's commit (`4dbd35f`) and now have the same identity, and the old byte hash at `4dbd35f` reproduces the three pinned values exactly, so only comments and READMEs changed. The test stays in `make ci`: a configuration with stale hashes is refused when a run uses it | C, Calibrator | The move's `make ci` | **Done** (16 Dec 2026): re-pinned at Sam's word to the three packages' present hashes; no calibration, ledger or provenance changed |
| 26.3 | The 23 lever run sets (`docs/findings/levers/runsets/`) and the scripts under `docs/findings/scripts/` and `docs/research/analysis/` are inputs and code living in `docs/`. Move them out (beside `scripts/levers/`, or into a `research/` package); recorded paths in bundles and reports name them | Docs, tooling | The move | Open |
| 26.4 | CI and `make ci` differ: CI's mypy leaves out `judge`, `calibrator` and `trial` (`ci.yml`); `make ci` leaves out the UI's type check (`tsc`), which CI runs | Tooling | v0.5 documents, before deleting them (K4) | **Done** (16 Dec 2026, test clean-up stage 1): CI calls the make targets (`lint-python`, `typecheck-python`, `test-python`, and the `-ui` ones), and `make typecheck` includes `tsc` |
| 26.5 | Integration, NATS and stack tests (`-m integration`, `nats`, `stack`) never run in CI; `make test-integration` needs a running stack | Tooling | As 26.4 (K5) | **Done** (16 Dec 2026, test clean-up stage 3): cut to three (the engine as a process over real NATS, the stored stream catching up, the two HAPI calls production makes) and run nightly against containers started for the job (`.github/workflows/nightly.yml`, `make test-integration`); written and not yet run in CI |
| 26.6 | The CVX lookup reads `wardsim_fhir/data/cvx.txt`, which is not in the repository, and takes its absence as no match, so no vaccine code can ever verify, though the guide lists CVX as supported. The guide's `terminology.md` now says so. Needed: ship the CDC table (and check its terms) or drop CVX from the helper | Shared, FHIR guide | As 26.4 (K6) | Open |
| 26.7 | v0.5 leftovers in `shared/wardsim_fhir`: `tz.py` (and `WARDSIM_TZ`, still set in compose), `seed_loader.py` and `bundle_builder.py` are used by nothing but their own tests | Shared | As 26.4 (K7) | **Done** (16 Dec 2026, test clean-up stage 5, decision 4 of it): the three modules and their tests deleted. `WARDSIM_TZ` is still set in `deploy/compose/compose.yaml` and read by nothing |
| 26.8 | Node is not pinned: CI uses 20, the UI's container builds on `node:22-alpine` | Tooling, Deploy | As 26.4 (K8) | Open |

## 27. Tests that depend on timing or on other tests (16 December 2026)

Every test failure in CI since part 2.5, a lint slip aside, was one kind: a test that passes alone
and fails sometimes under load or in parallel, because it leans on wall-clock margins or on state
another test left behind. `main` was red after PR #1 and PR #2 for this reason. The account, with
the pattern and a plan to begin from, is `findings/flaky-tests.md`.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 27.1 | `ui/src/App.acceptance.test.tsx`, "gives the operator a manifest to choose and a run to start": it asserts "engine not reachable" never appears with `findByText(...).catch(() => null)`, which waits up to 1 s and catches the message while the page is still loading. Failed `main` after PR #1; passed after PR #3 by chance. Check once, synchronously, after the first load | Tests, U | CI on `main`, 14 Dec 2026 | **Done** (16 Dec 2026, test clean-up stage 1): waits for the run state to show, then checks once that the message is absent |
| 27.2 | Engine work started in background threads (view builds, warm-ups, making a run from a run set) outlives the test that started it; nothing waits for it or stops it, so the next test on that worker sees it. `test_r1_9…` failed `main` twice this way (fixed in the test, PR #3). Wanted: a shared fixture that fails a test which leaves engine threads running, and a way for a test to end a host cleanly | Tests, E | CI on `main`, 15 Dec 2026 | **Done** (16 Dec 2026, test clean-up stage 2): `EngineHost.close()` stops the clock and joins every thread the host started (a bundle's close, a run being made); a `make_host` fixture closes every host it hands out; an autouse check in the root `conftest.py` fails a test whose engine threads (`wardsim-clock`, `wardsim-bundle-close`, `make-*`) outlive it. Run once over the suite: nine tests left a thread that ended by itself within the check's 30 s; eight now close their host |
| 27.3 | Many sim-engine and trial tests sleep or poll for fixed times, with margins that are thin on GitHub's slower parallel runners (`test_a_seed_lost…` and `test_review2_6…` failed this way, both fixed in their tests). Wait for an event or a state instead; where a wait is unavoidable, widen it | Tests | Part 4 CI and `make ci`, 16 Dec 2026 | **Done** (16 Dec 2026, test clean-up stage 2): one `wait_until(predicate)` (`testing/wardsim_testing.py`) in place of the hand-written deadline loops; every assertion on how long something took removed; the waits of `findings/flaky-tests.md` appendix rewritten to wait for a state or an event; the trial runner's watch interval a parameter and its fake stack ending a run on an event. Nothing was widened |
| 27.4 | The engine race of 25.5 (stopping a run made and never started can close its log before the stop is recorded) is a real defect found by a flaky test; fix it in the engine, not only in the test | E | `make ci`, 16 Dec 2026 | **Done** (16 Dec 2026), with 25.5 |

## 28. Found by the test clean-up (16 December 2026)

What the test clean-up (decisions 396–405) found and did not do.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 28.1 | **The engine is slow under overload.** In `engine/wardsim_world/tests/test_course.py` and `test_upkeep.py` (a ward with one nurse, dues lapsing) most of the time is the engine's: `upkeep._load` is recomputed at every instant (44 s of an 82 s test) and `World._step_def` finds a step by a linear search over its chain (18 million calls). The tests are sound; a long overloaded run would be as slow. Needed: an index of step definitions, and a load kept up to date rather than recomputed | E | Profiling the slowest engine tests, stage 3 | Open |
| 28.2 | **The calibrator's stage tests start two processes per run.** `calibrator/tests/test_hospital_stage.py` (about 100 s) reaches its fake simulator and judge by command, as the real ones are reached. Running the ending logic in process needs the command runner to be a parameter of the calibrator (its working directory and output are per command); patching it from a test would change the process's directory and standard output under the calibrator's own worker thread | Calibrator, Tests | Stage 3 | Open |
| 28.3 | **One paused world for the five lever writes** (`content/tests/test_lever_writes.py`, 80 s) was not done: the five writes would then act on one another's patients, and each check reads what its own write changed | Tests | Stage 3 | Not done, by choice |
| 28.4 | **A run that completes as its time limit passes is stopped anyway, and the stop raises.** `wardsim_engine.runner.run_one` stops a run whose wall-clock limit has passed without looking again at its state; if the run completed in between, `EngineHost.stop` raises `LifecycleError` ("cannot go from COMPLETED to STOPPED") in place of the run's outcome. Seen under load in `test_run_sets.py::test_a_run_stopped_at_its_time_limit_is_never_reused_as_finished` (a limit of no time against a four-hour run); the test now holds its run with a lease so it cannot finish first. Needed: at the limit, take a completed run as completed | E | Repeated runs under load after stage 5 | Open |
| 28.5 | **The real-stack tests could empty the development FHIR store, and the nightly HAPI could not be emptied.** `shared/wardsim_fhir/tests/test_integration.py` fell back to `http://localhost:8080/fhir`, the development stack's HAPI, and its wipe test empties the server; the engine-as-a-process test passed the shell's `FHIR_BASE_URL` to the engine and then reset it, which empties that server too. The nightly job started HAPI without WardSim's expunge, delete and search-cache settings, under which emptying the server leaves resources behind. Fixed: the address is `WARDSIM_TEST_FHIR_BASE_URL`, with no default; the engine test sends its record to memory; the nightly HAPI has WardSim's settings, on port 8090. Not yet run in CI | Tests | Review of the `test-cleanup` branch (17 Dec 2026) | **Done** (17 Dec 2026) |

## 29. A trial's clock (17 December 2026)

From WardLab's request of 17 December 2026 (items 11–13 of WardLab's `docs/WARDSIM_CHANGES.md`;
decisions 406–410). What was found and is not done.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 29.1 | **The clock's defaults are numbers in code, in two places, with no traced source.** `ClockSettings` (`wardsim_kernel.clock`: tail 1.5 s, hold limit 600 s, lease time to live 120 s) and the run manifest's `ClockSection` (`wardsim_content.schema`: tail 1.5 s, hold limit 600 s, and no lease time to live, so a manifest cannot set one). They are the simulator's settings, not the hospital's, and are now published in `ATTACHING.md`, tested against `ClockSettings`. Needed: one place for them, and a manifest field for the lease time to live, or a recorded decision that engine settings need no register row | E, C | Publishing the hold limit | Open |
| 29.2 | **`wardsim-trial plan`'s floor on tail time is left out when the trial gives no `clock.tailSeconds`**, although the run then has the simulator's 1.5 s tail (decision 407). The runner cannot know the default without asking the simulator. Needed: the stack or `wardsim build` to say the clock's defaults, or the floor computed with the published default | Trial | `Trial.estimate` | Open |
| 29.3 | **`docs/history/PROGRESS.md` says H83's short sample trial was "judged and reported"; it was refused** for the clock (WardLab's item 11). History is frozen; the correction is decision 410 | Docs | WardLab | **Done** here |
| 29.4 | **WardLab's items 1–10** (a specification kept outside the checkout, where a record is written, naming the checkout, what a trial records of what it ran on, images of old builds, `uv sync --all-packages` in the guides, a launched command's environment, three things only the sample's code shows, the return card's fields) were not part of this request and are not done | Trial, Docs | WardLab's `docs/WARDSIM_CHANGES.md` | Open, for Sam |

## 30. Asked for by WardLab, 17 December 2026

From WardLab's request `docs/requests/2026-12-17-scenarios-to-demonstrate.md` (in WardLab), its
table "What the five have in common", A to G. Part 5 answers scenario 1 (decision 411); the plan's
§6 says which later part answers the rest. Each row's state is updated as parts are built.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 30.A | **A clinical picture in the record**: conditions that mean something, vital signs, results with values, orders, a few lines of note | E, C | Request A (all scenarios) | Part 5 for vital signs, a score, long-term conditions and a nurse's note; part 6 for results with values; orders later |
| 30.B | **Journeys driven by clinical state**: what a patient needs, how long they stay and when they leave follow from how they are and what was done | E, C | Request B (scenarios 1–3) | Part 5 for episodes of worsening (decision 414); part 7 for stay length; part 8 for emergency journeys |
| 30.C | **Writes that inform or ask, not only add work**: tell a fact, ask any responsible person to check, propose for sign-off, withdraw or time-limit one's own request | E, A | Request C (all) | Part 5 for "assess this patient now"; part 6 for telling a fact; part 8 for propose and withdraw; scenario 5's time-limited request with 19.3 |
| 30.D | **The hospital's own actions visible** when they happen: calls, orders, acknowledgements, handovers | E, C | Request D (scenarios 1, 2, 4) | Part 5 for a call, an attendance and an early observation; part 6 for acknowledgements |
| 30.E | **Rules an agent is entitled to know, published**: the calling level, who may be asked what, a ward's policy | Docs, C | Request E (scenarios 1–3) | Part 5 for the calling rule and monitoring intervals; later parts for the rest |
| 30.F | **Results that can be told as stories**: cases behind a count, event payloads described, a measure for each scenario's gain and cost, no measure silently missing | Judge | Request F (all) | Part 5 for scenario 1's measures and cases (H96) |
| 30.G | **A demonstration that fits in an evening**: a declared busier hospital, kept warm-ups, the clock settings | C, Trial | Request G (all) | Part 5 for a labelled demonstration set-up (H95); kept warm-ups exist (decision L3); the clock settings were §29 |
| 30.5 | **Scenario 5's needs**: a reservation that lapses and is not given to a patient already in a bed, a request that names a time, a cost to the wrong ward, nursing load readable | E, C | Request scenario 5 | Against 19.3 and 19.4; any time, nothing clinical |
| 30.6 | **A request for a service that is refused is not written to its Task.** A staff move refused becomes `rejected` with `statusReason`; an `assessment` a nurse declines (the deferral behaviour) stays `requested`, and only the log says `declined`. An agent cannot tell a refusal from a wait | E, A | H94 (`test_practice.py`) | Open |
| 30.7 | **The team's call and its attendance are not linked in the record.** The call is a `Task` (`call-{case}`, the measuring case) and the attendance an `Encounter` of the responder's case; neither names the other, and the Task is never `completed`. An agent matches them by patient and time | E, C | H93 | Open **Done in stage B's set-up** (decision 477): the call's Task ends when it is answered. Older set-ups as they were |
| 30.8 | **NEWS2 of 5–6 is rarer in the model (about 1–5% of sets) than in the sources (about 6%)**: a serious episode passes through 5–6 quickly, and raises that settle are sized to reach 5 only sometimes. Needs ward vital-sign data (MIMIC-IV) to fit shapes and sizes | C | H95 calibration | Open |
| 30.9 | **The turn-back chance was solved twice**: 3.06 per run-up on paper (H88), 1.3 on the engine (H95), because the engine's baseline answers later than the paper's. One solution, from data on when responses come, would replace both | C, research | H95 | Open |
| 30.10 | **Oxygen flow is written as a fixed 2 L/min** for any patient on oxygen: the model does not tell flows apart, and a template cannot read a parameter | C, E | H90 | Open |
| 30.11 | **Reviews by the ward's own team are frequent** (about 375–460 per 1,000 ward admissions in the calibrated set-up), most for raises that settle. No source gives the rate of urgent ward reviews to check it against | C, research | H95 | Open |
| 30.12 | **A test's run of the clinical hospital needs its own small helper** (`working/clinical-course/clinical_run.py`, gitignored, and the slow test in `content/tests/test_clinical.py`): the judge's measures for scenario 1 (H96) should replace both | Judge | H95 | Open |
| 30.13 | **The list of run manifests times out, so the viewer offers none.** The engine's `manifests` query (`wardsim_engine/control.py`) loads every manifest and, for each, every configuration through `configurations_for`, parsing each package's YAML afresh: about 15 s for the 26 manifests on a laptop, more in the container, against the API's 10 s (`routers/reads.py`). A run can still be made by `POST /api/sim/runs` with the manifest's name. Needed: packages parsed once per query, or the list kept | E, A | Viewing a part 5 run on a fresh stack (18 Dec 2026) | Done 21 Dec 2026 (ui-0.10.1): the list kept until the content changes (decision 440) |
| 30.14 | **The control face stops answering while a run goes fast.** At ten minutes a second, `GET /api/sim/state` and `/api/sim/clock` time out and set-clock and create-run return 500 though the engine acted on them; the record page then says "No run" with a run going | E, A | Same | Open |
| 30.15 | **The viewer's record pane, on a live run, said a patient on a ward was "not registered yet"** while HAPI held the patient and eight Observations; the record page (`/ehr`) showed them | U | Same | Done 21 Dec 2026 (ui-0.10.1): the record view said so while the history was still read; it now says "Reading their record…" (decision 441). Not looked at again on a live run |
| 30.16 | **The record page does not show the early-warning score or the reason a patient came.** Its summary lists the vital-sign panel with "—" and leaves out the score (an `Observation` with `valueInteger`); the encounter diagnosis is written with a SNOMED CT code and no display, shown as "—". Needed: the score among the vital signs, and a display for every code written (verified, not hand-written). The score is shown since 18 Dec 2026: the page searches `vital-signs` and `survey`, newest first, reads `valueInteger`, leaves out a panel that only groups, and its summary shows the newest of each (`ui/src/pages/chart/observations.ts`, tests beside it) | U, C | Same | Score done; codes with no words are now shown as codes, marked so; the diagnosis's display still open: it needs a `{need-display:…}` placeholder in the engine and displays per value in the vocabulary (§32.3) |
| 30.17 | **A hospital package's layout is not inherited through `extends`.** `community-200-clinical` had none, so the viewer drew it with the default layout, which names no acuity: every patient was grey, and the board's places had no words. Fixed for that package by giving it its own `layout.yaml` (regression test in `content/tests/test_clinical.py`). Needed: either a layout inherited like the rest of a package, or the loader refusing an extending hospital package with none | C, E | Viewing a part 5 run (18 Dec 2026) | Fixed for the package; the rule open |

## 31. The viewer and the record page, seen on a run of part 5 (18 December 2026)

What a look at the clinical demonstration (`hospital-week-clinical-demonstration`, seed 1) on a stack
built from `part-5-clinical-course` showed of the two pages. Not fixed, by Sam's choice (18 December
2026): a list to take up later. Items already in §30 are named, not repeated.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 31.1 | **The board shows nothing of how a patient is now.** A token's colour is the triage level drawn at arrival (`layout.yaml`'s `acuity`), so it never changes as an episode worsens; patients admitted direct or for an operation have no triage level and are grey. Nothing in `ui/src/viewer` reads part 5's clinical state (episodes, readings, the score) or marks a call to the team. Needed: a mark on the token for the latest score or a worsening, in the truth lens and, from the record, in the record lens | U, E | Viewing the board | Done 21 Dec 2026 (ui-0.10.1): a mark on the disc at or past the review total, truth and record lenses (decisions 436, 437) |
| 31.2 | **The viewer's patient panel shows no clinical state**: where they are, their step and who is with them, but not their episodes, latest readings or score, nor the team's calls and attendances | U, E | Same | Done 21 Dec 2026 (ui-0.10.1): latest readings and score, episodes (Truth lens), calls, reviews and concerns, last attendance; and the patient's story (decision 442) |
| 31.3 | **The operator bar's speed shows its own last choice, not the clock's.** With the clock at ten minutes a second (set through `POST /api/sim/clock`), the selector read "as fast as it goes". Needed: the selector set from `GET /api/sim/clock`'s factor | U | Same | Done 21 Dec 2026 (ui-0.10.1): the speed read from the clock, shown only for a run running or paused |
| 31.4 | **The record page has no tab for visits, tasks or messages.** Its tabs are summary, allergies, problems, medications, immunizations, vitals, labs, procedures, appointments and devices: the team's call (`Task`), its attendance (`Encounter`) and a nurse's note (`Communication`) are in the record but not on the page. The viewer's record pane has them by chart section | U | Viewing the record page | Done 21 Dec 2026 (ui-0.10.1): sections Visits, Tasks, Notes on the Record page |
| 31.5 | **The Vitals tab is one row a reading, not one column a set.** Each set of observations is five or six rows with the same time, so a trend is hard to read; a ward observation chart has time across and readings down, the score at the foot | U | Same | Done 21 Dec 2026 (ui-0.10.1): a column a set, the score at the foot, shaded by the hospital's rule |
| 31.6 | **Times on the record page are raw** (`2027-03-01T03:14:21.255118+00:00`): no local time, microseconds shown. Needed: the simulated time as the viewer shows it | U | Same | Done 21 Dec 2026 (ui-0.10.1): times as the viewer writes them |
| 31.7 | **Long code names are shown whole**: "Oxygen saturation in Arterial blood by Pulse oximetry" for SpO2. Needed: the record's `code.text` where content gives one, or a short label in the layout's words | U, C | Same | Done 21 Dec 2026 (ui-0.10.1): short names in the layout's `codes` (decision 439); a run made before has a layout without them and keeps the long names |
| 31.8 | **The record page reads one page of each search.** Bedside observations are read newest first, a hundred at most; the other sections take the server's default page (20) in no stated order, so a long stay loses its newest entries. Needed: sorting and paging for each section | U | Same | Done 21 Dec 2026 (ui-0.10.1): every search sorted and paged |
| 31.9 | **A new UI image did not reach the page, twice over.** `podman compose up -d` after a build kept the old UI container (it needed `--force-recreate`), and `index.html` is served with no `Cache-Control`, so a browser kept the old bundle until a forced reload. Needed: `no-cache` on `index.html` in `ui/nginx.conf.template`, and the guide to say how to replace one service | U, Deploy | Rebuilding the UI container | Done 21 Dec 2026 (ui-0.10.1): `no-cache` on `index.html`; README says how to replace one service |
| 31.10 | **Already in §30**: the manifest list empty (30.13); the record page saying "No run" and the controls timing out while a run goes fast (30.14); the viewer's record pane missing a patient on a ward (30.15); the reason a patient came shown as "—" (30.16) | U, E, A | — | See §30 |

## 32. Found and left by ui-0.10.1 (21 December 2026)

From building `working/ui-navigation/PLAN.md` on branch `ui-0.10.1` and looking at each page at
1024, 1280 and 768 wide on the two kept runs of `hospital-week-clinical-demonstration`.

| # | Item | Layer | Where it came from | Status |
|---|---|---|---|---|
| 32.1 | **No pass with the keyboard alone or with a screen reader** has been made of the new frame, the Record pages or the story. Needed: one, and what it finds fixed | U | Plan §0, not done in this round | Open |
| 32.2 | **The engine's control face did not answer `GET /api/sim/clock` and `/api/sim/state` within the API's 10 s** on the development stack holding a completed run (21 Dec), so the Record page cannot say whose record it is: it says "the engine did not say whose" rather than "no run". Same family as 30.14 | E, A | Looking at the Record page | Open |
| 32.3 | **A diagnosis's code has no display** (30.16): the templates write `{need:condition}` as a SNOMED CT code with nothing to say it in words. Needed: a placeholder for a need value's display, and the vocabulary's values given verified displays | E, C | 30.16 | Open |
| 32.4 | **The follow-up Task's code has no words** (`follow-up`, a WardSim code): the Record page shows it as a code. Needed: a `text` in the intention's template | C | A patient's chart | Open |
| 32.5 | **A visit's place is a Location reference with no display**: the Record page shows the place's id (`medical-ward-1-bed-16`). Needed: the documenter to write `location.display`, or the page to read the Location's name | C, U | A patient's chart | Open |
| 32.6 | **Where units' calling rules for a score differ, the Record page and the Record lens shade nothing**, not knowing whose applies (decision 436). Needed, if content ever differs by ward: the record to say where a set was taken | U, C | Decision 436 | Open |
| 32.7 | **A run made before 0.10.1 has no calling rules in its layout**, so nothing is shaded and the story has no score line on it. Rebuilding its view index does not add them (the layout is written when the run is made) | E | The two kept runs | Open |
| 32.8 | **The measures name units by id** (the measures file has no names). Needed: the unit's Location name, as the board has it | U | The Measures view | Open |
| 32.9 | **Two runs of the same seed and manifest on v0.10.0 give different simulation digests.** Seed 1 of `hospital-week-clinical-demonstration`, headless (`wardsim run start`), twice on v0.10.0 (21 Dec): 391,287 entries each, the same times and states, but in two entries a step's `finish_event` — the kernel's id for an event it scheduled — differs (87,310 against 87,308), and the digest takes it in. Needed: the id left out of the digest as an execution detail, or the kernel's ids made the same from run to run; until then two runs are compared entry by entry without it. Matters to WardLab, whose week trials are pinned to v0.10.0 | E | Checking that ui-0.10.1 gives the same run as 0.10.0 | **Done** in 0.10.1 by commit `0e99d47` ("A seed gives one digest: units told of a fact are dispatched in order", decision 452; the same finding as 33.15): the step's clock-event number differed because two loops in `wardsim_world/knowing.py` dispatched units in a set's hash-seed order. Sorted; a seed now gives one digest |

## 33. WardLab's requests for 0.10.1 (21 December 2026)

From WardLab's `docs/WARDSIM_CHANGES.md` items 15–18 and its request
`docs/requests/2026-12-18-scenario-1-from-outside.md` (in WardLab). Decisions 443–454.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 33.1 | **A search's `next` link, each `fullUrl` and a write's `Location` named the record server**, which an attached system cannot reach; and `GET /fhir?_getpages=…` was not routed | A | WardLab request 1 | **Done** (decision 443) |
| 33.2 | **The trial report printed "test instrument: harms on purpose" for any arm whose options mentioned a test instrument** | Trial | WardLab request 2 | **Done**: the arm's own `instrument` |
| 33.3 | **A look's observations did not name the Task that asked; a Task nothing answers stayed `requested`** | E, C, A | WardLab request 3 | **Done** (decisions 445, 454: the Task names the set in `output`) |
| 33.4 | **The flow judgement gave the test arm's values only, and no unit or direction** | Judge, contract | WardLab request 4 | **Done** (decision 446) |
| 33.5 | **A trial could not be judged on scenario 1**; the scenario command wrote no contract, no paired difference, no interval, and refused repeats | Judge, Trial, contract | WardLab request 5 | **Done** (decisions 447, 448) |
| 33.6 | **Observation, Task and DocumentReference events were all under `_`** | E | WardLab request 6 | **Done** (decision 444) |
| 33.7 | **Seeds side by side in a trial** | Trial | WardLab request 7 | **Done** (0.11.0, part 6 H102; decisions 465–468): `stack.managed.lanes`. The other half — a stack run reusing a kept warm-up — is so by reading (decision 450) |
| 33.8 | **A patient's story on one timeline** | U | WardLab request 8 | **Done** in 0.10.1 by the UI branch (`ui-0.10.1`, decision 442) |
| 33.9 | **The guides**: listing ward patients, page size and order, the response team, refusing a look, the wards filling through the week | Docs | WardLab's request items 3, 5, 8; changes item 15 | **Done** |
| 33.10 | **A look left undone when its patient left was never ended**: the case stayed active, the request open, the departed patient in memory, and (since 33.3) its Task `in-progress` for ever. Fixed for work asked from the record only (decision 445) | E | Building 33.3 | **Done** for agents' requests. **Not checked**: whether the hospital's own reviews and calls are left the same way; ending them would change shipped runs, so it is for a release that says so |
| 33.11 | **A look every nurse of the ward has declined waits for ever** (until the patient leaves): `declined_by` is never cleared and nobody else answers | E | Writing 33.9 | Open **Done in stage B's set-up** (decision 477): it ends `rejected`. Older set-ups as they were |
| 33.12 | **The UI proxy sends `Host $host`, which drops the port**, under `/api/` as it did under `/fhir/`. `/fhir` now also sends `X-Forwarded-Host $http_host`; `/api/` writes no address, so nothing is wrong there yet | U, Deploy | Building 33.1 | Improves |
| 33.13 | **`Request.origin` says "a reference in the record"; a staffing cover request puts a staffing id there.** Harmless today — only a measuring step's set reads `{origin}`, and cover is never measured — but a template naming `{origin}` in another step would write a wrong reference | E | Building 33.3 | Open |
| 33.14 | **The record server sets no largest `_count`**: 20,000 entries were answered in one page. A cap would protect the stack; it would also cut what the viewer and the record page read in one go, so none is set | Deploy | Building 33.1 | Open, for Sam |
| 33.15 | **The same seed of the clinical demonstration does not give the same simulation digest twice**, on 0.10.0 as on 0.10.1: two executions of seed 1 on `v0.10.0` differ in 2 entries (one step's clock-event number), and runs of seeds 1–3 differ between executions in 4–10 entries of about 390,000 (a few steps at one instant in another order). Openings, entry counts and every measure are the same. Likely an iteration whose order follows the per-process hash seed, at an instant where two things fall due; the two-day in-process digests do not show it. Breaks "the same seed and resolved parameters give the same run" to the last entry, and so the trial's gate (T15) may send baselines to the stack for no reason | E | The §3 check of 0.10.1; the same as 32.9, found by the UI branch (`ui-0.10.1`) the same day, which this measures further (decision 451) | **Done** (decision 452): two loops in `wardsim_world/knowing.py` dispatched the units told of a fact in a set's order, which follows Python's per-process string-hash seed. Sorted; seeds 1–3 now give one digest under any hash seed, with every measure as 0.10.0's |
| 33.16 | **A patient moved from a ward to intensive care keeps their ward stay `in-progress` in the record** beside the new one, so `Encounter?status=in-progress&class=IMP` lists them twice and a search for "the ward patients" includes them. The guide says to take each patient's newest stay; the content could finish the ward stay when the move is made | C | The HAPI check of decision 454 | Open |
| 33.17 | **The fake record server checks no reference's target type**, so a template that writes a reference FHIR R4 does not allow passes every test and fails the run on HAPI (decision 445's `basedOn`). Needed: the fake, or a test over the templates, to refuse a reference to a type the element does not allow | A, C | Same | Open |

## 34. WardLab's week-trial requests for 0.10.2 (22 December 2026)

From WardLab's request `docs/requests/2026-12-22-week-trials.md` (in WardLab), items 19–22, made
against 0.10.0 after both its week trials stopped with every test run past the 6-hour wall limit.
Decisions 455–461.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 34.1 | **The run's wall-clock limit was in no guide**, fixed at 6 hours whatever the run's length; nor were `trialWallSeconds`, `minimumSeeds` or `attempts` | Trial, Docs | WardLab item 19 | **Done** (decisions 455–457): optional, default the longer of 6 h and 3 h a simulated day measured; refused at or under the hold limit; in `ATTACHING.md` and `TRIALS.md` with the other limits |
| 34.2 | **An outcome did not say how far its run got** | Trial, contract | WardLab item 20 | **Done** (decision 458): `measuredFrom`, `measuredTo`, `reached`; a line a simulated day and a warning on pace; a `STOP` file ends the run in hand |
| 34.3 | **A stopped trial named a report it did not write** | Trial | WardLab item 21 | **Done** (decision 459) |
| 34.4 | **A seed's baselines differed between a trial's headless and stack runs** | E (0.10.0), Trial | WardLab item 22 | **Done**: the fault 0.10.1 fixed (decision 452, 33.15); checked at week length headless and on a stack, and a slow test (decision 460) |
| 34.5 | **A trial could not reuse another's baselines** | Trial | WardLab item 22 | **Done** (decision 461): `baselines.store` |
| 34.6 | **The fixed 6 hours also bounds a baseline run on the stack and the gate's run** (`sameness.py`, `run_on_stack`'s `limit`), and the wait for a test run to be made (`wait_made` takes the run's own limit). A run with nothing attached is far inside it (a week of the clinical hospital: under 7 minutes on a stack) | Trial | Building 34.1 | Open: listed, not changed |
| 34.7 | **A `wall-limit` run is thrown away whole**, however far it got. Judging a part-run would need the baseline cut to the same simulated time, and the judge to accept a pair of unequal lengths | Trial, Judge | Building 34.2 | Open: not built |
| 34.8 | **A trial whose stack is given and holds its bundles elsewhere learns a run's measured part only from its baseline**: the run's own identity is on the stack. A trial with no baseline arm on such a stack has no reach but the clock's `simSeconds` | Trial | Building 34.2 | Open: small; an `identity` read over the API would close it |

## 35. Found by part 6, stage A (28 December 2026)

From H99's four checks (`docs/findings/part6/`) and from building H100 to H103. Decisions §39.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 35.1 | **A patient waiting for an intensive-care bed goes on being discharged by the ward.** They leave the hospital, and hours later are "admitted" to intensive care: in the demonstration's seed 2 the need arose at 386,684 s, the patient left at 410,889 s and was admitted at 477,266 s. It counts among `unplanned-critical-care`: 10 of 75 cases in WardLab's baseline and 5 of 59 in its agents' arm, so about one in ten such moves is of a patient already sent home. Needed: a patient with a critical-care need open is not sent home, and a departure closes the request | E, C | H100: cases that ended `left` | Open. In every run of the clinical set-ups since 0.10.0; a fix changes shipped runs, so it is for stage B's new set-up. Until then a case's `ended.kind` `left` marks them **Done in stage B's set-up** (decision 476): they wait on their ward and are not sent home meanwhile |
| 35.2 | **The calibrated clinical set-up calls the response team about twice as often as the register's value**: 59 calls per 1,000 patients admitted to a ward in six settled weeks (95% 44 to 77), against 30 (range 15–60). The guide gave the 30 as if it were the set-up's own. The judge's `team-calls` gives 35 for the same weeks, dividing by everyone on a ward in the week, so its rate is not the sources' | C, Judge, Docs | H99 check 3 | Guide corrected. Open: whether stage B's new set-up is calibrated to 30, and whether the judge should give a rate per admission beside its own |
| 35.3 | **Patients wait hours for a ward bed while a third of the beds are empty**: about three in ten over four hours, in both clinical set-ups and at every warm-up. The cause was not traced | C or E | H99 check 3 | Open. Look before a scenario rests on boarding **Traced and done in stage B's set-up** (decision 487): the time from asking to assignment was used as the one bed coordinator's work on each patient, so patients queued for the coordinator. Older set-ups as they were |
| 35.4 | **The demonstration set-up never settles.** Intensive care is full, patients wait days for it in the emergency department's bays, and the queue there grows for as long as the run lasts (74 to 199 patients in one measured week after a fourteen-day warm-up) | C | H99 check 2 | **Done for new work** (decision 464): a settled demonstration with the calibrated arrivals and twice, not three times, the episodes. The shipped one is unchanged, and in its three-day-warm-up week the queue is there too |
| 35.5 | **A run slows to about a tenth of its speed with some hundreds of patients waiting for a room**: the demonstration at fourteen days, seed 2, about 0.1 simulated days a minute against 1 or more. Not profiled; it looks like work per event that grows with those waiting | E | H99 check 2 | Open. A trial that lets a queue grow can pass its wall limit for this reason |
| 35.6 | **Scenario 1's words for an act assume it is one piece of work.** What an attendance did, and which look a counted look is, are found by what happened at the moment the act's *last* step ended. In a case of several steps an effect or a score of an earlier step is missed: the attendance reads "nothing in progress to act on", or the look keeps its bare case. No measure is touched | Judge | The review of stage A, on fixing when an act is finished | Open; nothing shows it today, since the team's call, the ward's review and the look are each one step. Needed before content gives one of them a second |

## 36. Found while going through the nightly's slow tier (29 December 2026)

The nightly failed on 22 and 27 December; decision 470 says why and what was changed. These were
found and not fixed. (Numbered 36 to leave 35 to part 6 stage A.)

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 36.1 | **The wards' six-week tolerance bands are still in the slow tier** (`content/tests/test_wards.py`: 78 to 94 s on a laptop, 159 to 282 s on the nightly runner). Decision 396 (2) deletes them "once a judged baseline is part of a release"; two calibrations against a standard are shipped (`calibrator/calibrations/`), and whether that is the day is Sam's to say | Tests | The slow tier, test by test | **Done** (Sam, 29 December 2026): the four six-week tests are deleted; the ward short of staff stays |
| 36.2 | **The ordinary tier runs the two-week reference warm-up through the host twice** (`content/tests/test_starting_full.py`: 77 s of set-up and 65 s for `test_deleting_the_snapshot_and_warming_up_again_reproduces_it`, on a laptop), against the ten-second rule. That a warm-up made again is the same snapshot is held on the fixtures by `test_running_the_warm_up_again_reproduces_the_snapshot` (`services/sim-engine/tests/test_hospital_snapshots.py`); the shipped warm-up's own is the second run. Move the second to the slow tier, or drop it | Tests | Timing the files this changed | Open |
| 36.3 | **A run through the host takes about four times a headless one of the same hospital and length** (two weeks of `community-200`: 96 s against 22 s on a laptop; 185 to 304 s against 41 to 114 s on the runner), and two days take 22 s, so much of it is not by the day. The cause was not traced (the bundle, the record, the view) | E | Timing the slow tier | Open. **Partly traced** (part 6, stage B): of a week's run of the wards set-up after a warm-up, ten at once, the week itself took about two minutes and the building of the viewer's index of it (`view/`) about eight, on a log of 500 MB |
| 36.4 | **The calibrated clinical check sits at the top of both ranges, on seeds that differ widely**: per 1,000 ward admissions, unplanned moves to intensive care 43.1, 49.6 and 31.5 (mean 41.4; the range is 20 to 49) and team calls 99.1, 38.2 and 15.7 (mean 51.0; 15 to 60), from 232 to 262 admissions a seed. A small change of content can fail it with nothing wrong. See 30.12 (the judge's measures should replace it) and, on part 6's branch, 35.2 | C, Tests | Running each seed alone | Open |
| 36.5 | **Part 6 stage A adds two slow tests of about ten minutes each** (`content/tests/test_level_week.py`, on `main` since 0.11.0: nine simulated weeks of the whole hospital for each of two set-ups, three processes at once, its own limit of an hour). On the nightly's four cores, beside the rest of the tier, that is most of the tier's time; whether both set-ups and all three seeds are needed nightly is Sam's to say | Tests | Reading the branch | Open: for Sam |
| 36.6 | **The nightly's workflow passes `python-version` to `astral-sh/setup-uv@v3`, which has no such input** (a warning on every run: the Python is whatever `uv sync` finds), and both actions run on a Node the runner has deprecated | CI | The nightly's log | Open |
| 36.7 | **Nothing runs four weeks through the host any more** (decision 470). A fault that shows only after weeks of one run (memory, the size of a log) would be met in a trial, not a test | Tests | Decision 470 | Open: accepted, unless a soak is wanted |

## 37. Found by part 6, stage B (29 December 2026)

From H104's research and from building H105 to H115. Decisions §41.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 37.1 | **Nobody dies.** Most of what follows leaving with signs out, or a limit on treatment, is death in the sources; here such a patient comes back, stays, or is counted as harmed. Any scenario about a serious illness is milder than life for it | E, C | H107, H114 (decision 474) | Open: a plan of its own |
| 37.2 | **In the set-ups before stage B's, a team's doctors walk to work that cannot begin yet** (a round before its hours) and back again. It costs little there, because little waits; `goes_only_to_begin` would change their runs | E, C | H112 (decision 486) | Open for the older set-ups |
| 37.3 | **A patient in intensive care holds two beds**, theirs on the ward being kept (decision 476). No published rule for giving it up was found. It holds some eight of 172 ward beds | C | H108 | Open |
| 37.4 | **Those who clear a hold have no other work in the model**: the time on their list is a number, so asking them for more does not make anyone else wait behind other work. Only the ward's nurses and doctors pay for being asked | C | H111 (decision 480) | Open |
| 37.5 | **The hospital never chases a hold**, for want of a source (decision 481). An attached system that does is being compared with a hospital that does nothing | C | H112 | Open: a published rate would settle it |
| 37.6 | **Ordinary returns are not tied to an earlier stay.** About 14 in 100 patients come back within 30 days in the sources; here those are among the arrivals, as new people. Only returns that come of how someone left are the same person | C | H114 (decision 482) | Open |
| 37.7 | **Requests for beds of any kind are answered first come first served**, so a patient in the emergency department waits behind one in recovery whoever needs it more | C | Tracing 35.3 | Open |
| 37.8 | **No US rate was found** for a usual blood pressure or pulse, changed calling criteria, or recorded long-standing confusion, so the record says none of them (decision 473) | C | H107 | Open: left out for want of sources |
| 37.9 | **In every set-up whose staff may forget (part 2.5's `conditions` behaviour and the clinical ones), some patients are never sent home.** `discharge` needs a ward nurse who knows the patient is ready; when that was never recorded (34%, sourced) and the nurse who was told goes off shift without passing it on, nobody can learn it again. On 0.11.1's settled clinical week, five seeds end with 10, 8, 12, 14 and 22 of about 100 ward patients ready for a day or more with nobody beginning it, the longest 13 to 18 days (`docs/findings/part6/scripts/never_sent_home.py`). Over 28 days from empty (three seeds, no record) its wards go from 95 patients on day 14 to 127 on day 28, where stage B's go from 102 to 119 (five seeds). It fills beds and lengthens the mean stay. **It may be why part 2.5's hospital never reached a steady occupancy** (decision 327: 31% to 89% over eight weeks, no cause given): the same behaviour, the same step. Not tested; worth a look before part 3's calibrations are taken up again (18.2, `REVIEW_PART3.md` §6) | C (or E: a fact true for long enough could be found again on the next round) | H110: asking why the wards never stopped filling (decision 488) | **Done in the clinical set-ups** (decision 491), on the same five seeds none is left. **Open in part 2.5's `community-200-conditions`**: a fix changes its hash, which California's calibrated configuration names. Left for now (Sam, 29 December 2026); take it up with part 3 |
| 37.10 | **The new wards are not calibrated.** Against `us-national`, over five settled weeks: ward beds 69% held (band 73–78%), critical care 63% (71–76%); the older clinical set-up has 58% and 66% since decision 491 (66% and 68% before: the patients it forgot filled its beds), and is not calibrated either. Needs a population stage, then up to 280 runs, about seven hours | C / Cal | H110, decision 490 | **Open**: Sam to say whether it is worth it. The older one needs it more |

## 38. A test instrument told its baseline (29 December 2026)

WardLab's request `2026-12-29-name-the-paired-baseline`, carried by Sam. Decisions §42.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 38.1 | **An arm may be told which baseline run it is paired with**, by the digest a judgement gives that run, and everything read of the arm says so; what `ordinal` counts is said in `ATTACHING.md` | Trial runner, contracts, judge, docs | WardLab's request | **Done** (decisions 492–495) |
| 38.2 | **An arm whose baseline has something attached cannot be told**: that baseline is made among the test runs, so it may not exist yet. It would need the runs ordered by what each waits for | Trial runner | The plan, §5 | Open, if anyone needs it |
| 38.3 | **With a failed gate, each session makes the baselines on the stack again.** A told arm's earlier cards then name digests that are in the new judgement only if the stack gives the same run again. From 0.10.1 a seed gives one run, so it should, but a failed gate is itself a sign that something differs. The runner does not compare the kept cards with the judgement | Trial runner | Reading `run()` while building | Open; a failed gate is a fault to report first |
| 38.4 | **`wardsim-trial judge` checks no pin**, so a specification changed after the runs is used as it stands for whatever is not in the record (comparisons, seeds, markers, options' digests in the index). What an arm was told is now read from the pin; the rest is not | Trial runner | Making the mark hold (decision 495) | Open |

## 39. Found by part 6, stage C (30 December 2026)

From H118's checks and from building H119 to H127. Decisions §43. **Done here, in the new set-ups only**: 19.3 (one bed kept at a
time, and not for ever), 19.4 (a bed kept does not load a nurse), 37.3 (a ward bed given up for intensive care), and 37.10 for the wards
(by hand, decision 509).

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 39.1 | **In every set-up before stage C's, a freed intensive-care bed always goes to the ward's patient** before one waiting in the emergency department, for as long as a hundred hours: the unit answers its own queue at once and the coordinator has work to do first. Nobody decided it | C | H118, check 4 | Open for the older set-ups. In the new ones the ward's patient still comes first, but by the office's stated order (decision 499), which content may change and an agent may ask to have set aside for one patient (`bed-first`) |
| 39.2 | **In those set-ups a patient leaving intensive care with no ward bed kept gives up their bed and waits on a ward in none** | C | H118, check 4 | Open for the older set-ups; done in the new ones |
| 39.3 | **Two moves need no porter**: from a ward to intensive care, and from there to a ward. A move an agent asks for does | C | H123 | Open |
| 39.4 | **The order beds are answered in cannot tell an emergency patient for intensive care from one for a ward** (decision 499) | C | H123 | Open. Matters when the coordinator is short of time, as when a system asks for everybody to be first (`findings/part6/scenario-5-levers.md` §3) |
| 39.5 | **Which free beds a patient cannot use is not modelled**: isolation is sourced as a share of requests, bays and single rooms by sex or infection are not | C | H119 row b, decision 510 | Open: needs rooms as well as beds |
| 39.6 | **No operation is called off for want of a bed**, for want of a US figure (decision 504) | C | H119 row f | Open: a published rate would settle it |
| 39.7 | **Being on the wrong ward costs a patient nothing** but whatever a move loses: the sources disagree on the stay, and none was found on what the ward's nurses miss | C | H119 row c, decision 510 | Open |
| 39.8 | **The viewer does not show a bed kept for someone apart from an empty one in the Record lens**, and does not show who it is kept for in any | U | H122 | Open |
| 39.9 | **Building the viewer's index takes about half of a headless run's time**, though a trial's baselines are seldom looked at. An option to leave it until a bundle is opened would halve them | Services | Making H118's runs | Open |
| 39.10 | **The simulator's own reader refuses a judgement made over one seed**: its interval is written with `low` and `high` as `null`, and `Interval` takes numbers only | Contracts | Answering item 24 of the request | Open. A reader in another language sees `null`; `JUDGE.md` says what it means |
| 39.11 | **Two sources were not read**: the tables of reasons in Xue 2013 and Olson 2015 stand behind a check for people | Research | H119 row f | Open |
| 39.12 | **How long a bed is kept, how long a look at a request takes and how long a move may be waited for are assumed** (decisions 501, 505) | C | H119 row j | Open: a bed manager could say |

## 40. Found by part 6, stage D (30 December 2026)

From H129's checks and from building H130 to H141. Decisions §44. **Done here, in the new set-ups only**: 19.10 for one kind of fact (a named doctor can be told of a
patient), and a doctor's list with an order.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 40.1 | **In stage C's set-ups a move between wards loses nothing**: the chance that a fact is passed resolves to 1.0 there, though its guide said some may be lost | C | H129, check 5 | Open for those set-ups, whose guide now says so; 0.65 in the new ones (decision 519) |
| 40.2 | **In the set-ups with part 6's wards, `result-told` asked before the hospital has asked writes a `Task`, `see-result-…`, with a status and nothing else**: no code, no patient | C | Building H135 | Open for the older ones; fixed in the new |
| 40.3 | **A patient moved to intensive care keeps their ward stay `in-progress` in the record** (33.16) | C | H129, check 4 | Still open, in the new set-ups too |
| 40.4 | **Taking up a new patient takes a doctor 90 minutes** (assumed, part 2.5), and is nearly all of what the wards' doctors do: 88% of a night. How long any urgent work waits rests on it | C, research | H129, check 1 | Open: a sourced time would change scenarios 1, 2 and 4 |
| 40.5 | **Critical results are fewer than a US hospital's**, about a ninth of the register's own check, for want of glucose, platelets, clotting and blood gases, and of high potassium on arrival | C | Reading the first full weeks (decision 527) | Open: scenario 3 will want those tests |
| 40.6 | **What is ordered on a result does nothing to a patient's usual values**: a haemoglobin that is low because it always is stays so after treatment, and is flagged again | C, E | H132 | Open: needs an effect on a resting value |
| 40.7 | **The laboratory telephones every critical result again**, where US laboratories mostly do not repeat the same test within a day (`p6d_critical_repeat_policy`) | C, E | Reading cases by hand | Open |
| 40.8 | **Nobody goes up the line.** A nurse who cannot get an answer tries the same doctor three times (decision 526) | C | H130 row k | Open |
| 40.9 | **The responsible nurse is not in the record**, though a real one would have her | C | H129, check 4 | Open |
| 40.10 | **That a nurse paged a doctor is not in the record**, only that the laboratory telephoned the nurse | C | H135 | Open: a real record often has it in a note |
| 40.11 | **Past what rate a doctor stops reading pages** (19.8) has no source, so pages cost a minute each however many there are | C, research | H130 row f | Open |
| 40.12 | **How long the nurse takes to reach the doctor, what goes first on a doctor's list, how often a result leads to an order, and how long the blood leads the vital signs are assumed** (assumptions 351 to 361) | C | H130 | Open: a ward doctor could say |
| 40.13 | **Two sources read once refused a second look, and many gave only an abstract** (`N4` to `N6` mark which) | Research | H130 | Open |
| 40.14 | **M6 gave 18.1 hours as the time to acknowledge laboratory results.** The paper, read, says it is for out-of-range results that are not critical, in an Australian women's hospital | Research | H130 row d | Corrected in `N4`; the wording in `M6-record.md` is left as history |
| 40.15 | **37.4, answered**: whoever answers scenario 4's asks is the same doctor scenarios 1 and 2 ask, with one list, so a page or a review makes the others wait | – | H133 | Done |
| 40.16 | **What reading an agent's plain message costs its reader is not in `nurse-time-asked` or `doctor-time-asked`**. The time is real in the run and in the log. What an agent has a doctor told is counted, since H139 | J | H139: the rules' pages showed no cost at first | Open: counting it would change judgements of older records |
| 40.17 | **The simulator's own record accepts a reference to a resource it has not got**, which a real record server refuses, so a run starts everywhere but on a stack. Beside 33.17, of a reference's type | A, C | H138: the first trial of the new set-up | Open. The fault found is corrected and its reports are tested; a check over a whole run's record would find the next |
| 40.18 | **An ask cancelled after it is over stays `cancelled` in the record**, though it was done or refused: the late change is stored as it is written | A | Testing the withdrawal of bed asks | Open. The world and the judge are right; only the `Task` misleads |
| 40.19 | **Whether stage D's figures hold on 0.13.1's bed office** | C | 0.13.1's session | **Closed**: they do. Run again with it merged, nothing that happened differs (`findings/part6/scenario-4-levers.md`). How long a search takes was left as it was (decision 540), so when a move counts as begun stands too |

## 41. WardLab's questions about scenario 5, for 0.13.1 (30 December 2026)

Decisions §45; figures in `docs/findings/part6/beds-0.13.1.md`; each question's answer in `docs/findings/part6/beds-0.13.1-answer.md`. (§40 is part 6, stage D's, on a branch of
its own.) **Done here**: a hold on a bed that has passed to another, holds in the record, a ward's service, where a patient waits, what an attendance is, the bed in a case, cases for two measures, and
the guides.

| # | What | Kind | Where it came from | State |
|---|---|---|---|---|
| 41.1 | **A patient held up after their care is done goes on being given today's date.** The date is a guess at when the *care* will be done, not at when they get away, so one who waits for a facility or a ride may be marked for today day after day: 42 to 48% of the todays that were wrong. Staff who know of the wait would often write a later day; no source was found for how often. Beside it, **the 65% on the day itself is not what its source measured**: Barnes 2016's is of patients *named* for today, the content's of those whose care *ends* today (`expected-date-exact`). That matters less than it looks: staff as accurate as the source's would be right of 33 to 35% on these wards, where fewer leave each day, and the record's dates are of 27 to 29% | C | Answering their question 3 | **For Sam**: whether a patient held up should be given a later date. The 65% is recommended to stay. Either would change the record's dates in every set-up from stage C on |
| 41.2 | **How long the coordinator's work on one bed takes has no source**, and its far tail (two hours, about once in 300) looks to a reader like a fault. A smaller spread or a longest would end it | C | Their A2 | **For Sam** (decision 540). A bed coordinator could say. It would change every run with part 6's wards |
| 41.3 | **The bed is kept, and the search's `Task` is `completed`, as the coordinator begins a search and not as they finish**: the record says a bed was found up to two hours before the patient can set off for it | E, C | Measuring A2 | Open. The guide says so |
| 41.4 | **`POST /api/sim/work/start` twice had its connection closed with no response** while the machine was heavily loaded | A | Their note, for information | Open: noted, not looked into |
| 41.5 | **An ask made too late takes the coordinator's time all the same**: a look of 5 minutes to say that no search is open | E | Their question 5 | Open. Withdrawing one is built in stage D; refusing at once, without a look, what cannot be done is not |
| 41.6 | **What the coordinator is asked waits behind every search**: a median of 26 minutes with few asks and 1.3 hours with 60 in a day, so a hold on a bed about to be free often comes after it has gone | C | Measuring A1 | Open: the order is content's (decision 499). No source says which a coordinator does first |
| 41.7 | **In the older set-ups an attendance has no `type`**, and is told from a stay in intensive care by its id or by being `finished` | C | Their question | Open for those set-ups; done in the beds' (decision 546) |
| 41.8 | **The viewer does not show a hold** | U | Decision 543 | Open, with 39.8 |
