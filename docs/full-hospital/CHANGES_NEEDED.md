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
not confirmed. Area: E engine, C content, A API and services, U viewer. None is fixed yet.

### 9.1 Engine (`engine/wardsim_world/wardsim_world/world.py` unless said)

| # | What | How sure |
|---|---|---|
| E1 | A patient waiting for an escort is retried only when an escort walks back or a shift starts (`_escort_next` is called at two places). An escort freed by a return from absence, a break ending, a handover ending or a finished step is never offered the patient; with an always-on shift the patient waits for ever | Ran |
| E2 | `open_unit` does nothing to a closure made with `hours` (`_on_reopen` returns early); and the reopen event of an earlier timed closure opens a later closure that has no end | Ran |
| E3 | A fault and a planned maintenance that overlap cancel one of the two for that device for the rest of the run (`_falls_due`, `_on_back`); the roster ahead still lists the maintenance | Ran |
| E4 | Staff moved "for N hours" who are off shift when the time is up never go home (the default move rule refuses the homeward move as off shift; nothing retries). `_going_home` is held outside the truth store, so a run resumed from a snapshot differs | Ran |
| E5 | `_on_finish` frees a thing twice when it is both used by the step and released by it, and `_free` now has effects: two cleanings logged, and a fault that fell due in use is overwritten by `cleaning`, so the device is back after the clean, not the repair | Ran |
| E6 | An interrupted step leaves its place and device held by the case for ever (the restart takes another); an interrupted step that `reserves` can never restart. H39 lets an agent's message reach this | Ran (place); read (reserves) |
| E7 | The order of log entries depends on `PYTHONHASHSEED`: `for kind in covered_kinds` iterates a set (line 2526). Same seed, different process, different sequence numbers. Latent in the shipped content (one kind a caseload). Also `held_places[0]` from a set | Ran |
| E8 | `Case.carers` goes stale once a case lets go of its caseload place: a later step may wait for a carer who has been moved, and `_room_for` exempts such a case from a closure | Likely |
| E9 | A reservation is released only when taken; a patient who leaves with one set holds the place for ever | Likely |
| E10 | A step asking two patient-comes services with travel: the second transit overwrites the first and an escort stays busy for ever | Likely |
| E11 | Numbers in code: answered messages retired after `6 * HOUR`; booking slots default to 60 s and 1 s; `OPEN_BAND_YEARS = 15` and the default age band in `wardsim_plugins/defaults.py`. Some new test fixtures use real names (`porters`, `bed`, `monitor`) | Read |
| E12 | `_noted_waits`, `_noticed` and `_misled` live outside the truth store: a resumed run logs them again; and a wait cause that recurs is logged only the first time | Read |
| E13 | No engine tests for closing and opening a unit, for `reserves`, or for booking sources | Read |

### 9.2 The view index, the engine service and the API

| # | What | How sure |
|---|---|---|
| A1 | `/api/observer/live` sends the whole state as one NATS reply; it passes NATS's 1 MiB default about one simulated day into a whole-hospital run (0.92 MB at 24 h measured). The reply is never sent and the API returns 500 after 10 s. Compose and Helm do not raise the limit | Ran (size); read (failure) |
| A2 | The view index of a run started from a snapshot is wrong: the builder starts from empty truth and the snapshot's state is not in the log (`kernel/view.py` `build`, `LiveBuilder`). Things appear only when they next change | Ran |
| A3 | Stop and reset build the index and write Parquet (twice) inside the control request; on a four-week run that passes the API's 10 s timeout and the operator gets a 500 | Read |
| A4 | `wardsim run index` deletes `view/` and then fails on a log whose last line is torn — the usual state after a crash — leaving no index and no clear message | Ran |
| A5 | Playback files are served `public, max-age=31536000, immutable`: a shared cache may replay truth to a caller with no token. "Finished" is judged by `measures.json`, which exists before the index is rewritten, so a half-written chunk can be cached for a year; and a rebuilt index changes files a client holds as immutable | Read |
| A6 | A NATS failure in `LiveView.publish_sync` is raised inside the engine's recorder for every log entry | Likely |
| A7 | The observer stream cannot be resumed (`Last-Event-ID` ignored) and drops silently (already in §7 as the durable stream); with A1 there is no way to recover | Read |
| A8 | The lookups miss record writes about staff, devices and places, appointments (patient in `participant.actor`) and every `agent_request` | Read |
| A9 | Every keyframe carries a pointer to every resource ever written, so keys grow with the run (2.07 MB at 108 h); the live builder holds it in the engine | Ran |
| A10 | The API's NATS retry covers only the first connection; after about two minutes of outage the client closes for good and nothing reconnects | Read |
| A11 | The documenter's `_checked` set is not in the snapshot | Likely |
| A12 | Smaller: playback follows symlinks out of the bundle; `X-WardSim-Request` is not in CORS `expose_headers`; a brace in a content name raises mid-run in `_describe`; `EventPublisher._writes` is never cleared | Read |

### 9.3 Content and the register

| # | What | How sure |
|---|---|---|
| C1 | `disruptions/sick-call.yaml` and `staff-moved.yaml` fire at 07:00 exactly, when the outgoing night shift is "working now": the people taken are night staff, and the day shift is never short | Ran |
| C2 | The `community-200-fast-track` and `-stand-ins` hospitals are full copies without `absence_reasons` or `may_work_in`: `sick-call` raises on them and `staff-moved` moves nobody | Ran |
| C3 | Sizes and staffing of every new unit have no register row (porters, scientists, cleaners, ward and critical-care nurses, theatre staff, clinic). Radiographers (3 day, 1 night for five rooms) and ED pumps (12) disagree with rows 130–131 and 107 | Read |
| C4 | `inpatient-length` drops the +0.5 day shift of the fit it cites (median 3.17 d, not 2.67) | Read |
| C5 | `start-slip` has mean 7.9 min against the 4.9 of the row it cites (the row is itself inconsistent); imaging faults and maintenance give about 99% uptime against the row's 97%, and are applied to X-ray with no row; `specimen-transit` sigma 0.6 against an IQR that implies about 1.0 | Read |
| C6 | H41 and H42 asked for ward equipment, ventilators and mobile imaging devices; none exists, though the critical-care description mentions ventilators | Read |
| C7 | `shift-frictions` applies bedside-nurse handover and break figures to every role in whole-hospital runs | Read |
| C8 | Tests that cannot fail for what they name: `test_disruptions.py` checks only that the event was logged; `test_imaging_lab_transport.py` accepts 10–90 and 20–240 min; `test_operating_suite_and_clinic.py` accepts on-time 0.35–0.8 | Read |
| C9 | Stale words: the README says five 32-bed wards and two codes; `package.yaml` says every other service is a stand-in; the `ed-two-weeks*` manifests now run the whole hospital. Register rows with weak sources or garbled values (`monitors_per_bed_by_unit`, `imaging_equipment_uptime`, `icu_admission_share`, `record_rounds_interval`, `staying_late_minutes`); the `lab_turnaround_by_test` citation should be checked | Read; citation not checked |

### 9.4 The viewer (`ui/src/viewer`)

| # | What | How sure |
|---|---|---|
| U1 | Record bodies are cached by address, not by version (`ViewerPage.tsx` `locations`): under Record and Where they differ, statuses stay as first read, and seeking back shows later bodies. Breaks "the picture is a function of the playhead" | Read |
| U2 | Every list is one `ListView` at one place in the tree, with no key: search, filter, sort and page carry from Patients to Staff and between a record page's sections; `initialSort` applies only on first mount | Read |
| U3 | A list's filter is kept as an index into options rebuilt from the rows, so it changes meaning as the playhead moves | Read |
| U4 | `state.seq` is 0 at any moment with no entry since the keyframe (keys carry no seq): the axes show "seq 0", embed events carry 0, and `useResources` does not refresh between two such moments | Read |
| U5 | A failed fetch is cached for good and the error is never cleared; a live run caches the absent `series.json` and `disruptions.json` and never asks again | Read |
| U6 | Watching live, only the timeline and the embed `seek` leave "following": previous/next, bookmarks, strips and "go to this moment" change the address but not the picture; a shared `?live=1&t=` opens at the head | Read |
| U7 | The playhead is rounded to whole seconds each tick, so slow rates are wrong (rate 1 plays at 2x) and "1 min/s" runs slow | Read |
| U8 | While playing, the whole state is rebuilt 20 times a second (clone of the key, replay of up to six hours, every unit's model) with a `replaceState` each time; the measured seek (81 ms) is longer than the tick (50 ms), and Safari limits `replaceState` to 100 in 30 s | Read; browser limits likely |
| U9 | Memory grows without bound in `LiveViewSource` and `HttpViewSource` | Read |
| U10 | A clip's limit never leaves the address: playing from after the clip jumps back to its end | Read |
| U11 | `ComparePage`: no error handling ("Opening both runs…" for ever on a bad id), a clock that is not elapsed time, never stops at the end | Read |
| U12 | Under the Record lens, request, event and disruption selections and the staff and device record banners still show the truth | Read |
| U13 | A case's subject is taken to be a patient everywhere but the place panel; cleaning and turnover cases have a place as subject, so rooms appear as patients "not registered yet" | Read |
| U14 | Staff qualifications and device kind and owner are read from the truth, not `Practitioner.qualification` and `Device` (§0); the staff list and rosters never show the Practitioner's name | Read |
| U15 | The patient graph is rebuilt and laid out again on every render, so on every click | Read; not seen in a browser |
| U16 | With a record page or panel open while playing, history and names empty and refill on every tick | Likely |
| U17 | A staff record's schedule row moves the playhead, and a work row selects the patient, not the task (design §4.4) | Read |
| U18 | "Changed since — pause to see the latest" shows on the first tick of every play (array identity); following live, lists re-sort under the reader | Read; live likely |
| U19 | Embedding: no `ancestorOrigins` and no referrer skips the client allow-list and gives an allowed embedder no `ready`; `NaN` accepted in `seek` and markers; `event.source` not checked | Likely |
| U20 | `index.format` is not checked; `recordId` shortens long ids without the engine's hash suffix; the Difference-lens test asserts only the caption; no test seeks back then forward or lands on a key hour | Read |
