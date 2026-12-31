# Agent guide

Organised by what you want to do. Every request body on this page is exercised by a test
(`content/tests/test_agent_guide.py`), so the examples cannot drift from the simulator.

**Base addresses**, on a default local stack: FHIR at `http://localhost:8000/fhir`, everything
else under `http://localhost:8000/api`. **Identity:** send `Authorization: Bearer <token>`. Tokens
and their roles (`agent`, `operator`, `observer`) are configured by whoever runs the stack
(`WARDSIM_IDENTITIES`). With none configured the service is open, for development.

Words in double braces — `{{patient}}` — are ids you find by reading; see *Find things* first.

## One identity per agent, in a trial

When your system is attached to a run by the trial runner, each of your agents can have an
identity of its own, with nothing registered in advance. WardSim only checks a **signed token**:

- the token is a **JWT** (RFC 7519), signed with a key pair (RS256, ES256, EdDSA and the like;
  never a shared secret);
- its `iss` is the issuer your attachment declares, and its signature checks against the
  **public** keys your attachment says where to find (a key set, RFC 7517, at an address or in a
  file the trial runner reads);
- it has an `exp`; an `aud` is checked only if your attachment declares one;
- the agent's id is `sub`, or the claim your attachment names.

A valid token is a caller with the role `agent`, named `<label>:<agent id>` in the run log, where
`label` is your attachment's. A new agent needs no call to WardSim: issue a token with a new id.
A token can never be the operator's or an observer's, and one that claims a role is refused. You
make and keep your own private key; WardSim never sees it and never calls you for identity. Keys
are read when first needed and again when a token names a key not yet seen, so you may make a key
at start-up and rotate it during a run.

Use one stable id per agent everywhere, in the characters of a FHIR id, and send messages as
`Device/<that id>`: replies then come back to it. WardSim does not check the sender (it does not
restrict agents); the trial's report counts writes whose sender is not their caller.

## Joining your logs to WardSim's

In a trial, every request your agents make names the run (`X-WardSim-Run`, from the run card);
one without it, or naming another run, is refused, so a process left over from the last run can
never act in the next. Put these on every log line and trace of yours, and the two sides' logs
join:

| Identifier | Made by | Where it appears in WardSim |
|---|---|---|
| Trial, arm, ordinal, attempt | the trial runner | the run card; notes in the run log |
| Run id | WardSim | every answer's `X-WardSim-Run`, every event's `runid`, the bundle |
| Agent id | you | the `actor` of every log entry you cause, as `<label>:<agent id>` |
| Simulated time, sequence | WardSim | `X-WardSim-Sim-Time`, `X-WardSim-Sequence`, every event |
| Event id | WardSim | `evt-<run>-<sequence>`: record which event woke an agent |
| Request id | WardSim's gateway | `X-WardSim-Request` on a write's answer; `causedby` on the events it causes |
| Trace context | you | `traceparent` and `tracestate`, kept verbatim on writes, reads, leases and timers |
| Lease id | you | `<agent id>/<your own id>`; never begin it `gateway:` |
| Timer topic | you | `<label>.<agent id>.<purpose>` |
| Wall-clock time | both | `walltime`; in UTC, and never used to order across the two sides |

## Every answer says where the run stands

Every answer from `/fhir` and `/api/sim` carries three headers: `X-WardSim-Run` (the run),
`X-WardSim-Sim-Time` (its simulated time, ISO 8601) and `X-WardSim-Sequence` (the last entry of
its one order, as events number them). Stamp your own traces with them as they happen.

An answer to a write also carries `X-WardSim-Request`: the id that every event the write causes
names in `causedby`. By it you know your own echo.

## Find things

Everything is ordinary FHIR read and search.

| To find | Search |
|---|---|
| The site and its units | `GET /fhir/Location?partof:missing=true` is the site (`physicalType` `si`); `GET /fhir/Location?partof=Location/{{site}}` its units (`physicalType` `area`) |
| The places of a unit | `GET /fhir/Location?partof=Location/{{unit}}` — each has a `type` coding in `…/CodeSystem/place-kind` |
| Whether a place is in use | `Location.operationalStatus`: `O` occupied, `U` unoccupied, `C` closed — free, but nobody on the unit has room for one more patient (HL7 v2 table 0116). In the set-ups with a placement office for every bed, also `H`: waiting to be cleaned, or being cleaned; and there **a bed kept for someone reads `U`**, with a `booked` `Appointment` naming the patient and the bed |
| Devices | `GET /fhir/Device?location=Location/{{place-or-unit}}` — `definition` names its kind's `DeviceDefinition` (`GET /fhir/DeviceDefinition`: every kind the hospital has, with its SNOMED CT code; R1), `type` in `…/CodeSystem/equipment-kind`, `deviceName` what staff call it, `location` where it is now (a bed, or a unit's store), the `owning-unit` extension whose it is. `status` is `inactive` while it is out of service for a fault or maintenance. Planned maintenance is not in the record |
| Where a member of staff may work | `PractitionerRole.location` is where they work now; the `home-unit` extension, if present, the unit they belong to; each `may-work-in` extension another unit they may be moved to. While absent, `notAvailable` says why and since when |
| Who can do what | `Practitioner.qualification` and `PractitionerRole.specialty`, in `…/CodeSystem/qualification` |
| The state of a place or a piece of equipment | the extension `…/StructureDefinition/state`, if its unit defines states |
| The staff of a unit, and their roles | `GET /fhir/PractitionerRole?location=Location/{{unit}}` — `code` is in `…/CodeSystem/role`; `availableTime` is their shift; `active` is false while absent |
| The services offered | `GET /fhir/HealthcareService` — `type` is in `…/CodeSystem/service`. One with the `not-addressable` extension is a **stand-in**: you may ask for it, but there is nobody behind it to act on. In the set-ups with a placement office for every bed, a ward's `inpatient-stay` has a `specialty` in `…/CodeSystem/inpatient-service`: whose patients the ward is for, in the word a bed request uses (0.13.1) |
| Patients | `GET /fhir/Patient?active=true`. Once registered, a patient has a `name`, `birthDate`, `gender` and an `identifier` of type `MR` (HL7 v2 table 0203) — their medical record number. Before registration is written they have only an id; under a stale record that may be a while after they arrived |
| What a person, place or unit is called | `Practitioner.name`; `Location.name` (a place's is what staff call it, such as `Bay 3`) |
| Why a patient came | `Encounter.reasonCode`, in `…/CodeSystem/reason-for-visit`, from their registration; a `Condition` (SNOMED CT) once a clinician has seen a patient with one of the researched conditions: `GET /fhir/Condition?subject=Patient/{{patient}}` |
| What is booked | `GET /fhir/Appointment?service-type=…/CodeSystem/service|elective-surgery` (or `outpatient-visit`): an operating list or a clinic, a day ahead. `start` and `end` are the slot; `status` is `booked` until the patient comes, then `arrived`; `noshow` if they never came; `cancelled` if called off on the day. The `HealthcareService` participant says which unit; a `Patient` participant appears once they have arrived — before that they are not in the record. An operation is a `Procedure` (SNOMED CT `387713003`) with the operating room as `location` |
| What has been charted about a patient | whatever the hospital's content writes — in the reference hospital an `Encounter` per emergency visit: `GET /fhir/Encounter?subject=Patient/{{patient}}` |

### What a hospital with part 2.5's conditions adds

Only under a hospital whose content turns them on (in the reference content,
`hospital-two-weeks-conditions`); the plain hospital writes none of them.

| To find | Search |
|---|---|
| Who is responsible for a patient, apart from where they lie | `GET /fhir/CareTeam?subject=Patient/{{patient}}` — written when the team takes the patient up; before that nobody is acting for them, and the record has no `CareTeam`. Its `participant` is whoever has them now: it changes when cover takes over at a change of shift. When the team lets them go its `status` becomes `inactive` and its `period` ends; add `&status=active` to find only a team still responsible. A patient may lie in a unit of another service: compare the `CareTeam` with the `Encounter`'s `serviceProvider` |
| What has been observed of a patient's condition | `GET /fhir/Observation?subject=Patient/{{patient}}` with code `…/CodeSystem/condition-level#level`: an abstract level (no physiology), as it was when someone looked. A ward calls for a response at a level its content names |
| Whether a patient has been declared ready to leave | an `Observation` coded `…/CodeSystem/condition-level#ready-to-leave` — written when it is recorded, which may be late, or never |
| What is intended and not yet done | `GET /fhir/Task?subject=Patient/{{patient}}&status=requested` (FHIR R4 searches `Task.for` by `subject` or `patient`) — a follow-up meant to happen later. Nothing owns it and nothing marks it overdue: it is open until someone acts on it (`completed`) |

What you cannot read, by design: who knows what; how many messages a person has had lately; and a
patient's true level between observations. You see the record.

**Pages.** A search answers **20 entries a page** unless `_count` asks for another number; the
record server sets no largest `_count` (20,000 is answered whole, slowly), so ask for what you
need. **The order of entries is not promised** without `_sort` (`_sort=date`, `_sort=-_lastUpdated`
and the like). Every address in an answer is the gateway's, the one you called: a bundle's
`self` and `next` links, each entry's `fullUrl`, and a write's `Location`. Follow `next` as it
is written, until there is none:

```
GET /fhir/Observation?subject=Patient/{{patient}}&_count=50
→ Bundle.link: [{relation: self, …}, {relation: next, url: "http://localhost:8000/fhir?_getpages=…&_getpagesoffset=50&_count=50&…"}]
GET http://localhost:8000/fhir?_getpages=…&_getpagesoffset=50&_count=50&…
→ … the next 50, and a next link while there are more
```

A page belongs to the run its search was begun in. Asked for after that run has ended — the
record is emptied for the next — it is refused with **410** and an OperationOutcome saying so:
search again.

A record id is the simulator's own id for the thing with `/` written as `-`: the place
`ed-1/treatment-bay-3` is `Location/ed-1-treatment-bay-3`.

**The record can be behind the world.** If it matters, ask a person.

## Message a person

Write a `Communication` addressed to their `Practitioner`. Declare what you are asking as a
`category` from `http://wardsim.dev/fhir/CodeSystem/request-purpose`:

<!-- example: ask-availability POST Communication -->
```json
{
  "resourceType": "Communication",
  "status": "completed",
  "category": [
    {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/request-purpose", "code": "ask_availability"}]}
  ],
  "sender": {"reference": "Device/my-agent"},
  "recipient": [{"reference": "Practitioner/{{nurse}}"}],
  "payload": [{"contentString": "Are you free?"}]
}
```

Or ask about a thing they can see: name it in `about`, and the fact you want in the `about-fact`
extension.

<!-- example: ask-fact POST Communication -->
```json
{
  "resourceType": "Communication",
  "status": "completed",
  "category": [
    {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/request-purpose", "code": "ask_fact"}]}
  ],
  "sender": {"reference": "Device/my-agent"},
  "recipient": [{"reference": "Practitioner/{{nurse}}"}],
  "about": [{"reference": "Location/{{bay}}"}],
  "extension": [
    {"url": "http://wardsim.dev/fhir/StructureDefinition/about-fact", "valueString": "status"}
  ],
  "payload": [{"contentString": "Is this bay in use?"}]
}
```

You may leave the category out and simply say one of the fixed phrasings the person understands
— "Are you free?" is understood by anyone. The [request catalogue](request-catalogue.md) lists,
for the loaded hospital, what each role can be asked and in which words.

**The reply** is a new `Communication` with `inResponseTo` pointing at yours, the person as
`sender`, and you as `recipient`. It arrives after a delay, in the person's own time: someone off
shift answers when they are back. Follow the event stream for it (below), or search
`GET /fhir/Communication?recipient=Device/my-agent`.

| In the reply | Meaning |
|---|---|
| `payload[0].contentString` | What they said, as a sentence |
| extension `reply-understood` (boolean) | False if they did not understand; the sentence says so |
| extension `reply-fact` (repeats; `name` and `value`) | Each fact they gave — what **they** know, not what the record says |
| extension `reply-can-answer` (repeats) | If not understood: what this person can be asked |

## Request work

Write a `Task` whose `code` is a service from `http://wardsim.dev/fhir/CodeSystem/service`, `for`
the patient it concerns (or with `focus` a place, for work on a place):

<!-- example: request-work POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "patient-transport"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

WardSim sets the Task's `status` to `in-progress` when the request is taken up and to `completed`
when it has been answered. A Task for a service that no unit answers for its subject — a service
the hospital does not offer, or a look at a patient asked of a ward they do not lie on — is
stored and set at once to **`rejected`**, with `statusReason.text` saying why in plain words; it
has no other effect (0.10.1: before, it was left `requested`). Work asked for a patient where they
lie (a look) that nobody had begun when the patient left that unit, and any work asked for a
patient that nobody had begun when they left the hospital, is ended, and its Task set to
**`cancelled`**, with the reason in `statusReason.text`. Work that comes to the patient wherever
they are (a call for the response team) is not ended by their moving between units. When the work
writes something to the record, the Task names it in **`output`** (`type.text` `Produced`,
`valueReference` the resource), once it is there (0.10.1). A Task without a service coding, or for
a subject the hospital does not know, is just a Task: stored, and left as written.

**In the clinical set-ups (part 5)** two such services concern a patient who may be getting
worse: `assessment` asks the nurse of the ward the patient lies on to look at them now (a set of
observations and their NEWS2, written like any other; your Task's `output` then names the panel
and the score), and `rapid-response` calls the response team. What the record holds about vital signs, the score, calls, attendances and a nurse's
concern, the hospital's own calling rule, and what is measured, are in the guide to scenario 1
(`docs/guides/SCENARIO_1.md` in the repository). The clinical model is not clinically reviewed.

**In the set-ups with part 6's wards (0.12.0)** more can be asked for a patient on a ward:
`discharge-review` (their doctor comes to see whether they can go), `discharge-chase` (a nurse rings
round about what they are waiting for) and `result-told` (their doctor is told a result is back). What
stands between a patient and home is in the record as open orders and tasks. Two more things end a
Task as `rejected`: asking again for one of these while the first is open
(`'discharge-chase' is already open for this patient.`), and every member of staff on duty having
declined it (a look too). What each costs, and what is read, are in the guide to scenario 2
(`docs/guides/SCENARIO_2.md`).

**In the set-ups with a placement office for every bed (part 6, stage C)** a bed coordinator can be
asked four things about a patient's bed: `bed-choice` (a ward or a bed, named in `location`),
`bed-hold` (one not free yet), `bed-first` (this patient before the rest) and `bed-move` (to another
ward). `restriction.period.end` says until when it is wanted. The coordinator looks, does it or
refuses, and the Task ends `completed`, or `rejected` with the reason. Examples, costs and every reason for
refusing are in the guide to scenario 5 (`docs/guides/SCENARIO_5.md`).

**In the set-ups whose wards have blood tests (part 6, stage D)** a named doctor can be told of a patient (`doctor-told`, the doctor in
`owner`, your words in `code.text`), the patient's own team asked to come (`ward-review`), and the patient's nurse asked to speak to
the doctor responsible (`doctor-spoken-to`). `priority` counts: `stat`, `urgent` and `asap` go ahead on the doctor's list. A doctor off duty
is not told: the Task ends `rejected`, *They are not on duty*. A doctor may answer a review without coming, and the reason says so. **You may withdraw your own
ask** while nobody has begun it: patch its `status` to `cancelled`. So may the four asks about beds, wherever a placement office answers them. What results look like in the record, and what each ask costs, are in the guide to
scenario 4 (`docs/guides/SCENARIO_4.md`).

**A request after the run has ended** is not carried out. One that names its run (`X-WardSim-Run`, as
every attachment's must) is answered `409`, "the run … has ended", whatever it asked; no write in it is stored,
and no Task it posted will ever be answered.


**To move a member of staff** (where the hospital's content offers a staff-move service): write a
`Task` for that service whose `for` is the `Practitioner` and whose `location` is the unit they
should go to. Someone behind the service accepts or refuses. When it is answered, the Task becomes
`completed` and the person travels there, or `rejected` with the reason in `statusReason`.

## Answer a placement

Some steps wait for a patient to be given a place: a bay, a bed. Staff do this by a rule; an
agent can do it too. Add the place to the patient's `Encounter.location` with status `planned` or
`reserved`:

<!-- example: answer-placement PUT Encounter/{{encounter}} -->
```json
{
  "location": [
    {"location": {"reference": "Location/{{bay}}"}, "status": "reserved"}
  ]
}
```

*(The example shows only the element you add. Send the whole Encounter as you read it, with this
entry added to `location` — a PUT replaces the resource — or use a JSON Patch.)*

It takes effect only if the place is free in the world, is of the kind the patient is waiting
for, and the patient really is waiting for one. Otherwise the write is stored and nothing
happens: WardSim does not validate what you write against the world, and the record then says
something that is not so — as a real record can.

## Learn what changed

Subscribe to the event stream instead of polling: `GET /api/stream` is server-sent events, one
per change to the record and one per timer that fires. See [Event stream](event-stream.md).
FHIR Subscriptions are not supported.

Every event carries the changed resource. Filter by its `subject`, which names the resource
type, whether it was created or updated, and the unit.

## Hold the clock while you think

Simulated time jumps forward whenever nothing is happening. So that a slow agent is not left
behind, **tell WardSim when you start work and when you finish**; the clock holds in between.

<!-- example: work-start POST /api/sim/work/start -->
```json
{"id": "my-agent-thinking-1", "ttlSeconds": 60}
```

<!-- example: work-finish POST /api/sim/work/finish -->
```json
{"id": "my-agent-thinking-1"}
```

In a trial, say which event the work answers: `"after": <sequence>`, the event or timer that woke
it (its `sequence`), or the latest you had seen. An attachment's lease without it is refused; in
a run with nothing attached, `after` is accepted and ignored. If
the clock had already left that event's instant when the lease arrived, the lease is written down
as **late**: your agent missed its moment, and the trial's report counts it. On a trial stack the
clock waits its short tail only after an instant that published a subject you follow (your
attachment's `follows`, or `?subject=` on the stream), so follow what you wake on.

The hold is a lease: it ends at `work/finish`, or when `ttlSeconds` of real time run out, and the
same id renews it. There is a limit to how long the clock will hold for anyone, the **hold
limit**: one unbroken hold, from the first lease until none is in hand, renewals included, lasts
at most 600 seconds of real time by default. Past it every lease in hand is abandoned and the
clock moves on. A trial sets its own (`clock.maxHoldSeconds`; the attaching guide,
`docs/guides/ATTACHING.md`, says how). A write through the FHIR gateway holds the clock by itself
until its effect is in place; you need a lease only for thinking.

To be woken at a simulated time, set a timer. Waiting on a timer does **not** hold the clock.

<!-- example: timer POST /api/sim/timers -->
```json
{"at": "2027-03-01T08:00:00+00:00", "topic": "check-the-queue"}
```

`GET /api/sim/clock/reading` gives the simulated time and whether the clock is holding.

## What you cannot do

Start, pause, speed up or reset a run; choose what is run; read the truth, the run log or the
measures. Those belong to the operator and the judge. And nothing here scores you: WardSim
records what happened and compares it with nothing.
