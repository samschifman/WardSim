# WardSim: Architecture

The design of WardSim as built, release 0.10.0. Written as draft 5 on 9 December 2026, agreed with
Sam, and kept current since through parts 1 to 4; the reasons behind it are in
[`DECISIONS.md`](./DECISIONS.md), and the plans that built it are under
[`history/plans/`](./history/plans/).

**What this document is.** A description of the simulator: what it consists of and how it functions. It does not say in what order things were built, or which wards and services are modelled. Those belong to the plans and to content (section 7).

**How to read it.**

- Sections 1 to 4 state what was decided. Sections 5 to 15 say how each part works. Lines marked **Decided** record a choice Sam made explicitly.
- Where there was a real choice, it appears as a boxed **Choice** with the options considered and the decision. Section 16 lists them all in one place.
- The judge, the calibrator, the standards and the trial runner are **outsiders**: they read what the simulator writes and reach it by command only (section 12.1, 12.2). The simulator does not judge.
- Section numbers are cited from code. They are not renumbered.

---

## 1. Purpose and scope

**Primary goal (Decided).** A simulation of a whole hospital that several agents can be run against, to see how they improve things. It should be as accurate as the evidence allows and contain the kind of tangled problems that are hard for agents.

**Secondary goal (Decided).** A UI and a way to record what happened, for showing people and for demos. Never at the expense of the primary goal.

**The simulator provides**

- An engine that runs any hospital described to it as content.
- A way to describe a hospital as content: its units, services, staff, patient journeys, and numbers.
- Every member of staff as an individual.
- Three interfaces: one for agents (FHIR), one for control, one for observers.
- Runs lasting days to weeks of simulated time.

**The simulator does not**

- Contain an AI model.
- Judge agents. A separate judge does that.
- Decide how agents are organised or what they are allowed to decide.
- Make clinical outcomes respond to delay. An extension point exists for this.
- Model payers or other institutions, except as stand-ins at the hospital's edge.

---

## 2. Design rules

These are the fixed points everything else is built around. All are **Decided**.

1. **The simulator is a world, not a referee.** It records what happened in neutral terms: counts, times, durations. It holds no scores and makes no comparison against targets for evaluation.
2. **No model inside.** Simulated people follow rules. A model can be swapped in for specific parts.
3. **The world and the record are different things.** The engine holds what is true. The record (FHIR) holds what has been written down, which can be late, missing, or wrong.
4. **Problems come from causes.** Nothing is "delayed by N hours". A delay is whatever a chain of concrete steps, done by particular people with their own queues and shifts, produces.
5. **The hospital runs without agents, and runs imperfectly.** A no-agent run should sit near real national figures, including the unflattering ones.
6. **FHIR in and out.** Agents read and act through FHIR. Extensions are fine if documented.
7. **Agents are not hurt by thinking.** The clock holds while agent work is in flight and jumps when nothing is.
8. **Built to be changed.** Behaviour is swappable. Numbers live in data, not code.
9. **The engine does not know what an emergency department is.** No engine code names a kind of unit or service. A ward is something you describe, not something you program.

---

## 3. System overview

```mermaid
flowchart TB
  AG[Agent system]
  OJ[Operator and judge]
  IDP[Identity provider]

  subgraph SIM[WardSim]
    UI[Demo UI]
    API[API service<br/>gateway, control, observer]
    ENG[Engine<br/>kernel, world, plug-ins]
  end

  HAPI[(HAPI FHIR<br/>the record)]
  BUS[[NATS<br/>event stream]]
  RUN[(Run bundle<br/>log, measures, snapshots)]

  IDP -.->|tokens| AG
  AG -->|FHIR, work in flight, timers| API
  OJ --> UI
  OJ -->|observer and control| API
  UI --> API
  API <-->|requests and changes| ENG
  API -->|forwards FHIR| HAPI
  ENG -->|batched record writes| HAPI
  ENG -->|events| BUS
  ENG --> RUN
  BUS -.->|events to agents| AG
```

| Container | Role |
|---|---|
| Engine | Hosts the kernel, the world, and the plug-ins. Loads content. Owns the truth |
| API service | The FHIR gateway (reads and writes), the control face, and the observer face |
| HAPI FHIR + Postgres | The record. Written by the engine in batches and by agents through the gateway |
| NATS | The event stream to agents, and request/reply between the API service and the engine |
| UI | Shows the record and the truth; operator controls |
| Identity provider | Optional. Issues tokens to callers. Keycloak is the natural choice |

---

## 4. Layers

Each layer uses only the layers beneath it. Content is data loaded into the world, not a layer of code.

```mermaid
flowchart TB
  subgraph L4[Interfaces]
    WF[World face<br/>FHIR gateway] --- CF[Control face<br/>clock, timers, operator] --- OF[Observer face<br/>run log, truth, measures]
  end
  subgraph L3[Behaviour plug-ins]
    P1[Arrivals] --- P2[Clinical course] --- P3[Staff rules] --- P4[Response] --- P5[Conversation]
    P6[Documentation] --- P7[Consequences] --- P8[Charting] --- P9[Clock pacing] --- P10[Access]
  end
  subgraph L2[World]
    W1[Facility] --- W2[People] --- W3[Patients] --- W4[Work]
    W5[Demand] --- W6[Placement and booking] --- W7[Disruptions]
  end
  subgraph L1[Kernel]
    K1[Clock] --- K2[Randomness] --- K3[Truth store] --- K4[Recorder]
  end
  CT[/Content<br/>units, services, journeys,<br/>hospital, parameters/]
  L4 --> L3 --> L2 --> L1
  CT -.->|loaded into| L2
```

- The **kernel** knows nothing about hospitals.
- The **world** knows about hospitals in general: places, people, patients, work. It knows nothing about any particular kind of unit, and nothing about FHIR or agents.
- **Plug-ins** are the parts expected to change. Each has a simplest-possible default.
- Only the **interfaces** layer knows that agents, operators, and judges exist.
- **Content** says what this hospital is.

**Decided:** these are Python packages in one engine process, not separate services.

---

## 5. Kernel

### 5.1 Clock and scheduler

**What it must do (Decided)**

- Jump straight to the next event when no agent work is in flight.
- Hold while work is in flight.
- After the in-flight count reaches zero, wait a wall-clock tail of one to two seconds before moving.
- Never let agents control it directly.

```mermaid
stateDiagram-v2
  [*] --> Jumping
  Jumping --> Jumping: next event, nothing in flight
  Jumping --> Holding: work starts
  Holding --> Tail: in-flight count reaches zero
  Tail --> Holding: work starts again
  Tail --> Jumping: tail expires
  Holding --> Jumping: maximum hold reached (logged)
  Jumping --> Paused: operator pauses
  Holding --> Paused: operator pauses
  Paused --> Jumping: operator resumes
```

**How it works**

- The scheduler is a queue of future events ordered by simulated time.
- The run loop steps to the next event unless something is in flight.
- **In flight** is a set of leases, not a bare number. A reporter says "work started" with an ID and a time-to-live, and "work finished" with the same ID. A lease that is never finished expires on its own. That protects against a reporter that crashes, in addition to the overall maximum hold.
- **One instant at a time.** All events at the same simulated time are processed, the record is brought up to date (section 9), and events are published. Only then does the loop look at the in-flight set. Agents therefore always see a settled world.
- **Agent actions arrive between events.** A request from the gateway is queued and handled by the engine thread at the current simulated time. The engine has one thread that owns the truth; nothing else touches it.
- **A publish also starts a tail.** When an instant publishes something agents can observe, the clock waits one tail before moving on, exactly as it does when the last lease ends. Without it an agent that learns of an event could never report "work started" before the clock had jumped. It is a setting, and a run with no agents turns it off.
- **After a maximum hold the clock moves on by at least one instant** before it will hold again, so a reporter that keeps renewing cannot freeze a run twice in a row. The abandoned leases are recorded.
- **Future events are data.** A scheduled event is a kind and a payload, run by a handler registered under that kind, not a stored function. That is what lets the queue be written to a snapshot and rebuilt (5.3).
- **Simulated time is seconds since the start of the run.** The calendar date comes from the run's start date (section 11).
- **Timers.** "Wake me at 14:30" is an ordinary future event that, when it fires, publishes an event addressed to whoever asked. Waiting on a timer is not work in flight.
- **Quiet speed** is a setting on this loop: "jump" (the default) or a pace, for watching a run unfold smoothly.

**Repeatability.** Given the same seed and the same agent actions arriving at the same simulated times, the world does the same thing. With live agents the actions will differ run to run, because models do. Section 11 covers replay.

> **Choice 1 (Decided): keep SimPy or write our own scheduler.**
> SimPy gives a tested event queue and process syntax, and WardSim already depends on it. Our own heap-based queue would be about a hundred lines and gives full control over ordering and saving state. SimPy's generator-based processes cannot be saved to disk mid-run, which matters for snapshots (5.3).
> **Decision:** keep SimPy's event queue but write world logic as plain scheduled callbacks and explicit state, not long-lived generator processes. That keeps snapshots possible and leaves a switch cheap.

### 5.2 Randomness

**What it must do**

- One seed reproduces a whole run.
- Each patient, each person, and each module has its own stream, so that adding a patient does not change anyone else's luck. This is what makes two runs comparable.

**How**

- NumPy's seeding is built for this. A seed sequence can spawn child streams that are independent to a very high probability, and children can spawn their own.
- Streams are keyed by identity, not by order of creation: the stream for patient P is derived from the run seed plus a stable key for P. A stream then stays the same even if other entities are created in a different order.
- **Draws are named, not sequential.** Within an entity's stream, each draw comes from a child stream keyed by what the draw is for: this patient's clinical course, this patient's duration for this step. A patient whose steps happen in a different order, because an agent acted or because the hospital is laid out differently, still gets the same value for the same named draw. Without this, "same luck" holds only while the order of events is unchanged, which is exactly when a comparison is uninteresting.
- The kernel hands out streams by key. No module creates its own generator, and nothing uses Python's global `random`.

### 5.3 Truth store

**What it holds.** Every entity in the world as it really is: places, people, patients, equipment, steps, messages.

**How**

- Plain typed Python objects held in dictionaries by ID, with a few indexes (by unit, by status, by owner).
- **Every change goes through one function.** A module does not edit an object; it submits a change (create, update, remove) to the store. That one door gives four things at once:
  - the recorder logs it,
  - the documentation plug-in sees it and decides what gets written to the record,
  - the UI's truth view can follow it,
  - snapshots and replay have something exact to work from.
- **Snapshots.** The store can be written to a file and loaded again. Two uses: starting every run from the same already-full hospital, and recovering after a crash.
- **Only what is live (H27).** Once a patient has departed with nothing of theirs open, the world retires them from the store with their cases, steps, requests and bookings; a place's finished cases leave the same way. Each removal goes through the one door, with the actor `retire`, so the log says when each thing left memory and still holds every version of it (`wardsim_kernel.History` reads them back). Ids numbered per subject (`case/<subject>/<n>`) come from the highest number still live or recorded on the subject's `tally`, never from a count of what is in memory. A snapshot therefore holds only what is live, and the store stays the same size however long a run is.

> **Choice 2 (Decided): snapshot format.**
> (a) Python pickling: no work, but fragile across code changes. (b) Explicit serialisation of each entity type to JSON or MessagePack: more work, stable, readable. (c) No snapshots; rebuild by replaying the log: simplest storage, slow for long runs.
> **Decision:** (b). It is the same serialisation the truth view and the run log need anyway.

### 5.4 Recorder

**What it must do.** Keep the complete record of a run for the judge, the operator, and the UI: every world change, every record change, every agent read and write, every message, every clock hold.

**Each entry carries**

| Field | Meaning |
|---|---|
| Sequence number | Total order within the run |
| Simulated time | When it happened in the world |
| Wall time | When it happened for real |
| Kind | Truth change, record change, agent request, message, clock, disruption |
| Visibility | **Observable** (could be seen in the world) or **internal** (engine only) |
| Actor | Which person, service, or agent caller |
| Cause | The entry that led to this one |
| Payload | The change itself |

The visibility flag is what enforces the wall between truth and record: the event stream to agents carries observable entries only.

> **Choice 3 (Decided): where the run log lives.**
> (a) Postgres tables. Queryable, but a run is then tied to a database. (b) Files per run (newline-delimited JSON, converted to Parquet at the end), queried with DuckDB. A run becomes a folder that can be zipped and handed to a judge. (c) Both.
> **Decision:** (b), with Postgres keeping only the list of runs. A portable "run bundle" (configuration, seed, log, measures, snapshots) is what a judge and a demo recording both want.

---

## 6. World

The world layer is a small set of general capabilities. Together they are the vocabulary in which any unit is described (section 7). None of them knows what kind of unit it is serving.

### 6.1 Work: steps, chains, and cases

This is what makes "problems come from causes" true.

- A **step** is one piece of work.
- A **chain** is a set of steps with their dependencies: a graph, not a list, because some steps can run side by side.
- A **case** is one chain running for one patient or one piece of equipment.

A step can say:

| A step can say | Meaning |
|---|---|
| Who | One or more roles needed, all at the same time if more than one |
| Where | A kind of place it must happen in |
| With what | Kinds of equipment it needs |
| After what | Which steps must finish first |
| How long | A duration distribution, named in the parameter set, optionally keyed by a patient need (a procedure, an acuity) |
| Branches on | A patient need from the shared vocabulary (7.2). A chain reads what the population drew; it never draws a clinical fact itself |
| When allowed | Hours or conditions under which it can be done |
| Time limit | A deadline, and what happens instead if it passes |
| Interruptible | Whether the person can be pulled away part-way |
| Asks for | A service from elsewhere in the hospital, which starts another chain |
| Documents as | What is written to the record when it starts and finishes |
| Holds | Places, equipment and people it acquires and keeps for later steps, or releases. A room and a team stay with one patient across several steps |
| Requires and sets a state | A place or a piece of equipment must be in a state (clean, sterile) and may be left in another (dirty, used) |
| Booked person | A role is filled by the person a booking reserved, not by anyone of that role |
| Reaches a point | A named point from the shared vocabulary, for measures |

A time limit states what it is measured from: when the step became ready, the booking's start, a time of day, or the end of a place's staffed hours. A chain may run for a patient, a piece of equipment, or a place. These additions came from writing an operating-room definition on paper (`findings/H1-check3-step-vocabulary.md`); all are general.

The illustration below is a discharge. It is content, not engine code; the engine sees only steps and arrows.

```mermaid
flowchart LR
  A[Medically ready<br/>hospitalist] --> B[Discharge order<br/>hospitalist]
  B --> C[Medication reconciled<br/>pharmacy]
  B --> D[Specialist sign-off<br/>consultant]
  B --> E[Receiving facility arranged<br/>case manager]
  C --> F[Education<br/>nurse]
  D --> G[Transport<br/>porter or family]
  E --> G
  F --> G
  G --> H[Patient leaves]
  H --> I[Bed cleaned<br/>cleaning staff]
```

Each step moves through the same states:

```mermaid
stateDiagram-v2
  [*] --> Waiting: created
  Waiting --> Ready: earlier steps done
  Ready --> Queued: someone takes it on
  Queued --> InProgress: they start
  InProgress --> Queued: interrupted
  InProgress --> Done
  Waiting --> Cancelled
  Ready --> Cancelled
  Queued --> Cancelled
  Done --> [*]
  Cancelled --> [*]
```

**Where the delay comes from.** A step sits in *Ready* until someone notices it and takes it on, then in *Queued* behind that person's other work. Neither wait is a number anyone set. They come from staff habits (section 8) and from how busy people are. An agent shortens them by making a step ready earlier, drawing someone's attention to it, or lining up the next step in advance.

**Three things are kept apart**

- **Chains** say *what* work exists: which steps, which dependencies. They are content.
- **Staff rules** say *who takes what, and when*: how a person chooses from what is ready, and their habits. They are a plug-in.
- **Parameters** say *how long* each step takes. They are data.

> **Choice 4 (Decided): how chains are defined.**
> (a) Our own data format (YAML): quick to build, fits the scheduler exactly. (b) BPMN diagrams run by a Python BPMN engine (SpiffWorkflow is pure Python and reads BPMN and DMN): visual and reviewable by non-programmers, which matches the reason DMN and BPMN were chosen for the agent system. Costs: an engine built for business workflows inside a simulation loop, performance unknown, and its licence needs checking against Apache-2.0. (c) FHIR PlanDefinition: standard, but verbose and not designed to be executed this way.
> **Decision:** (a), with the format kept close to BPMN's ideas (tasks, gateways, parallel paths) so chains can be exported as BPMN diagrams for review. A BPMN engine stays possible behind the same interface.

### 6.2 Facility

- Site, building, floor, unit, room, bed: one hierarchy, matching FHIR Location.
- Every place has a **kind** and a capacity. Steps ask for a kind of place, never a named unit.
- Every unit lists the **services** it offers to the rest of the hospital.
- Equipment, each item with a kind, a true location, and a true state.
- A table of travel times between units.

### 6.3 People

**Decided:** everyone is an individual. One kind of person serves every role.

| Part | What it is |
|---|---|
| Roles | What kinds of step they can do |
| Roster | Their shifts and absences |
| Task queue | Steps they have taken on, in their chosen order |
| Inbox | Messages waiting for them |
| Attention | Whether they are free, busy with a step, or interrupted |
| Knowledge | Facts they hold that are not in the record |
| Location | Derived: the room of their current step, otherwise "on the unit" |
| Variation | A small per-person adjustment to speed and responsiveness, drawn once, labelled as an assumption |

Two loops drive a person: looking for work (what staff rules decide) and dealing with messages (what the response and conversation plug-ins decide).

### 6.4 Patients

- A patient is created by a demand source (6.5).
- Their **clinical course** is drawn from their own random stream: a journey, an acuity, what they medically need and for how long. **Decided:** it does not respond to delay. *(Amended in part 5, decision 414: an episode of worsening responds to what is done and when; stay length is still drawn at arrival. §18.)*
- The course is expressed in the shared **needs vocabulary** (7.2) and is **stored on the patient in full**, not as a pointer to a journey definition. A chain can then read it, and a snapshot of a patient is complete without the population package that produced them (11).
- A journey is a sequence of services the patient needs. Each need starts a case in whichever unit offers that service. **The journey drives the patient from one service to the next;** a chain's "asks for" is for services the work itself needs (a test, a clean room, a porter). A hospital whose one chain delivers two services of a journey says so in its unit definition, and the journey does not ask for them twice.
- A patient's identity comes from the population: the population package, the demand source, and the patient's ordinal within it. Never from the hospital.

### 6.5 Demand

Work enters a unit in one of three ways. Every unit uses one or more of them.

| Source | How it works | Typical of |
|---|---|---|
| Unscheduled arrival | People turn up at a rate that varies by hour and weekday | Walk-in care |
| Booking | Work is scheduled into a slot in advance | Planned procedures, appointments |
| Request | A step elsewhere asks for a service | Admissions, tests, transport, cleaning |

### 6.6 Placement and booking

Two general services that chains use:

- **Placement.** A case asks for a place of a given kind. The request waits until one is assigned. Who assigns it, and how, is a staff rule. An agent can assign it too.
  *(Part 6, stage C; `wardsim_world/placing.py`, all of it off until content turns it on, and then the run has the mechanism `placing`.)*
  A service may be `placed_by` another: whoever needs it stays where they are until one search finds a place and keeps it for them, for a
  time (`kept_for`). A patient has one search and one place kept (`one_each`). Which place is the `place_choice` plug-in's to say. A
  step may act on an open search (`placing`: name a place, keep one not free yet, put someone first), move a patient to the place found
  (`moves`), or give up a place left behind (`gives_up`); each refuses in words. A place kept for a search while not free yet falls to
  it only if it has not passed to somebody new since it was asked for; if it does, or its unit closes, the search looks for any other (0.13.1).
- **Booking.** Places and people can have bookable time. A booking reserves them; a step tied to a booking has a start time, and a time limit if it is missed.

### 6.7 Disruptions

Scripted events laid over the running world: a recall at three in the morning, a surge, a run of sick calls. A disruption changes the truth through the same one door as everything else. A disruption is a timed change within one run; a lasting change in who arrives is a different population package (7.4).

---

## 7. Content: how a hospital is described

**The rule (design rule 9).** The engine has no code that names a kind of unit or service. A test enforces it by searching the engine's packages for such names.

**Why this matters.** Today's WardSim set out to keep its engine free of scenario detail, and mostly did, but operating-room logic still found its way into the engine: the built-in command handlers know about surgeons and vendor representatives, and the metrics code knows about operating-room turnover. Every unit added that way makes the engine larger and harder to change. Here, adding a ward means writing a description.

### 7.1 What makes units different, and what the engine offers for it

| What makes a unit distinctive | Examples | General capability |
|---|---|---|
| How work arrives | An emergency department gets walk-ins; an operating room is booked; a ward is sent patients | The three demand sources (6.5) |
| What the work is | Triage, assessment, tests, decision | Chains of steps (6.1) |
| What a step needs all at once | An operation needs a room, a surgeon, an anaesthetist, a nurse, and an instrument set together | Steps that require several roles, a kind of place, and kinds of equipment (6.1) |
| Who goes first | Sickest first; or schedule order | An ordering rule, named in the unit definition and supplied by staff rules |
| What happens when the wait is too long | A patient leaves unseen; a case is cancelled when its slot passes; a discharge misses the cut-off and waits a day | Time limits on steps, each with an alternative path (6.1) |
| Where patients stay | Bays, beds, rooms, recovery spaces | Kinds of place with capacity, and placement (6.2, 6.6) |
| What gets written down | A triage score; an operative note | A documentation template per step |
| What is counted | Time to be seen; on-time starts | Measure definitions (section 12) |
| What staff can be asked | Is this bed clean? Is the surgeon free? | Entries in the conversation catalogue (section 8) |

Nothing in the right-hand column is specific to any unit.

### 7.2 Kinds of content, and the packages they come in

Content is not a single pile. It divides along the lines a run varies along: **what the building
is**, **who comes through the door**, and **how realistically the people in it work**. Each is a
package with an id and a version. A **run manifest** names one of each, plus a seed.

```mermaid
flowchart TB
  SV[/Shared vocabularies<br/>services, patient needs, roles/]
  subgraph HP[Hospital package]
    UD[Unit definitions] --> HD[Hospital definition]
    EQ[Equipment and rosters]
    PH[Its parameters]
  end
  subgraph PP[Population package]
    JN[Journeys] --- AR[Arrival curves and volumes, acuity shares]
    PP2[Its parameters]
  end
  subgraph BP[Behaviour package]
    PL[Plug-in bindings] --- PB[Its parameters]
  end
  RM{{Run manifest<br/>seed, length, start date,<br/>disruptions, snapshot, overrides}}
  SV -.->|offers services, reads needs,<br/>staffs roles| HP
  SV -.->|requires services,<br/>draws needs| PP
  SV -.->|keys parameters by role| BP
  HP --> RM
  PP --> RM
  BP --> RM
  RM --> W[World, in the engine]
  DS[Disruption scripts] --> RM
```

| Package | What it answers | What it carries |
|---|---|---|
| Hospital | What is this building, and what does it have? | The services it offers, unit definitions, the hospital definition, equipment counts, roster patterns and the staffing establishment, the stand-ins it **explicitly declares** for what it does not model, any pack code (7.3), and its parameters: step durations, stand-in times, equipment failure and staff absence rates |
| Population | Who comes through the door, and what do they need? | Journeys with their branch shares, arrival curves **and absolute volumes**, acuity shares, clinical-course distributions (the medically necessary time, not the elapsed time), background patients, the booked-demand shape, and how patients themselves behave: not attending, and the chance of leaving as the wait grows |
| Behaviour | How realistically do the staff work and document? | Which implementation is bound to each staff-facing plug-in (staff rules, response, conversation, documentation, charting), the consequence level, and their parameters, keyed by role: response times, interruption rates, documentation divergence, charting frequency |
| Run manifest | Which of those, with what luck, for how long? | The three packages by id and content hash (a version is a human label; the hash is the identity); the seed, or an instruction to draw and record one; run length; start date; disruption scripts; the starting snapshot, or a warm-up of a stated length; clock and access settings; any parameter overrides |

**Three shared vocabularies, owned by no package.** Two packages cannot agree on a vocabulary one
of them owns, so each of these is a versioned artifact in content that the packages depend on.

- **Services.** A population declares the services it **requires**; a hospital declares the
  services it **offers**. They reach the record as HealthcareService.
- **Patient needs.** What a population draws about a patient and a hospital's chains read: acuity
  on a stated scale, disposition, procedure, and the needs that send a patient down one branch of a
  chain rather than another. The population decides *that* this patient will be admitted; the
  hospital's chain holds the step where that happens. They can only meet on a shared name. Without
  this vocabulary the first chain that branches on "admit" or on a triage level pulls a field named
  for one unit into the engine.
- **Roles.** The kinds of staff a hospital employs and a behaviour package keys its parameters by.
  Without it, a behaviour package that says "nurse" is silently written for one hospital.

Loading checks all three: the hospital's offered services cover the population's required ones;
every need a chain reads is one the population draws; every role a behaviour package keys by is one
the hospital staffs. A gap is **refused** with a clear message.

**Stand-ins are explicit.** A hospital package states which services it answers with a stand-in and
carries the drawn time for each. Loading does not invent one for a gap. An invented stand-in needs a
number no package owns, and that number would end up in the vocabulary or the engine.

**Why behaviour is a package and not part of the hospital.** One reason carries it: it is the
sharpest experimental axis. The same hospital and the same patients, but a record that lags and
staff who check the board every fifteen minutes, should be a selection and not an edit. It is
**not** independent of the hospital in the way first claimed: the human-factors figures differ by
role and by local practice, so a behaviour package declares the role vocabulary it is written
against.

The boundary against content has two parts, and they are different acts:

- **Any package may contribute implementations** to the plug-in registry. A hospital's pack code can
  carry an unusual ordering rule (7.3).
- A unit definition **names** a behaviour from a vocabulary ("sickest first"). The behaviour package
  **binds** each name to an implementation and sets the human-factor parameters. A name that only
  pack code implements, and that the behaviour package does not bind, resolves to that
  implementation.

Not every plug-in in section 8 is bound by the behaviour package. Arrivals and clinical course are
bound by the population package, whose parameters they take. Clock pacing and access are settings
of the run manifest.

**Model parameters are not register rows.** A register row is a measured quantity. A model
parameter is something the engine draws from. They map many-to-many, and treating them as the same
thing is what makes a third of the register resist assignment to a package.

- Every model parameter has a **kind**: step duration, stand-in time, rate curve, volume, share,
  response delay, divergence rate. The kinds are general; none names a unit.
- **The kind fixes which package may carry it.** Two packages therefore cannot set the same
  parameter, and no precedence rule between packages is needed.
- Every model parameter records the register rows it **traces to**.
- Every register row is used in one **role**:

| Role | Meaning | Examples |
|---|---|---|
| Input | Loaded by a package | Arrivals by hour, triage shares, pumps per bed, page response time |
| Stand-in input | A whole turnaround, used as the drawn time of a stand-in. When the unit behind the stand-in is modelled, the row stops being an input and becomes a comparison figure | Lab turnaround, bed turnaround, boarding time |
| Comparison figure | Something a run produces. Never loaded; it is in the register for the judge (12) | Emergency-department length of stay, leaving without being seen, occupancy, discharge before noon, on-time starts |
| Not modelled | Describes something the simulator does not contain | Alerts per clinician, 30-day readmission |

A row defined as an elapsed total must not be loaded as an input where part of that total is meant
to emerge from a chain. Inpatient length of stay is measured from admission to discharge, which
includes the discharge delay that design rule 4 says the chain produces. The input is the medically
necessary time; the measured row is a comparison figure for the sum.

"Fits no package, so it is an outcome" is not a safe test. Readmission fits no package and no run
produces it either.

**Volume belongs to the population.** Arrival curves are shares; the population also states the
absolute level (arrivals a day, booked cases a week). A hospital of a different size facing the same
population faces the same demand, which is the experiment. A population is therefore written for a
size of catchment, and says so.

**Variants and overrides.** A package may **extend** another and state only what differs, so "this
hospital with two more operating rooms" is a few lines and the difference can be checked. A run
manifest may override any parameter; the override is recorded with the value it replaced. The
**resolved parameter set** (every parameter after extension and override) is written to the run
bundle with its own hash. That hash, with the seed, is the identity of a run.

**Packages are directories**, hashed and recorded in the run bundle. A package may carry code, so
loading one is running its code. There is no archive format; the repository is the distribution.

**Separable in mechanics, not in validity.** Rows marked "assumed" are tuned on a particular
combination of packages. A population tuned against one hospital is not thereby calibrated against
another. The run bundle records the combination; whether that combination was ever tuned is the
judge's knowledge, not the simulator's.

The kinds of content inside those packages:

| Kind | What it describes | In which package | Examples |
|---|---|---|---|
| Service | Something one part of the hospital does for another. Matches FHIR HealthcareService | The shared vocabularies | "Inpatient medical bed", "CT scan", "patient transport" |
| Patient need | Something a population draws about a patient and a chain reads | The shared vocabularies | An acuity level, "admit", a procedure |
| Role | A kind of staff member | The shared vocabularies | "Registered nurse", "porter" |
| Unit definition | A kind of unit: its kinds of place, roles, chains, demand sources, ordering rule, time limits, documentation templates, measure definitions, conversation entries, and the services it offers | Hospital | "Emergency department", "medical-surgical ward", "laboratory" |
| Journey | A patient's path as a sequence of services needed, with the share taking each branch | Population | "Hip fracture", "background medical patient" |
| Hospital definition | Which units, how many of each, how large, how staffed, and the travel times between them | Hospital | "Community hospital, 200 beds" |
| Parameter set | Durations, rates, volumes, and shares, each of a stated kind and traced to the register | Split: the kind fixes the package | |
| Disruption script | Timed changes to the world | Its own, named by the run manifest | "Pump recall on day 3" |

**Journeys ask for services, not units.** A journey says "needs an operating room", not "goes to the OR". The hospital definition decides which unit answers. Two wards offering the same service share the demand through placement. A hospital with no intensive care unit can still run, if its package declares a stand-in for the service.

**Stand-in units.** A unit definition can be a stub: it accepts requests for a service and answers after a drawn time, with no people or steps behind it. Stubs represent whatever lies outside the hospital (a receiving nursing facility) or a part of the hospital not modelled in detail. Anything behind a stub is marked "not addressable", because agents cannot act on a drawn delay.

**Shared services are units.** A laboratory is a unit with staff and queues and no beds. A lab test is a chain (collect, carry, analyse, report). No separate mechanism.

### 7.3 When description is not enough

Some units will need behaviour that the vocabulary cannot express, such as an unusual rule for ordering work.

- **Decided:** a content pack may carry code. It includes its own plug-in implementations, registered through the plug-in mechanism (section 8). The code lives with the content, never in the engine.
- Any package may contribute implementations this way. Which implementation a run uses is a separate act of binding (7.2): the behaviour package binds the staff-facing plug-ins, the population package binds arrivals and clinical course, and a name only pack code implements resolves to that implementation.
- WardSim's scenario packs work this way today: data plus optional handlers.
- When several packs need the same extra code, that is the signal to add a general capability to the world layer.

The neutrality test (section 15) guards the engine: pack code can name an operating room, engine code cannot.

### 7.4 What this means for scenarios

A scenario is a combination of packages, not a program: a run manifest naming a hospital, a
population, a behaviour, any disruption scripts, and a seed. Changing the hospital (a second ward,
no intensive care, a larger emergency department) is an edit to the hospital package, or a different
one. Adding a new kind of unit is a new unit definition inside it. Changing who arrives is a
different population package. None of it touches the engine.

Because the packages are separable, the experiments the simulator exists for are each one line of a
manifest:

| Question | What changes |
|---|---|
| Does the agent system improve things? | The agent system alone; everything else held, seed included |
| How does this hospital cope with a different case mix? | The population package, from the same starting snapshot (11) |
| How does it cope with a surge on day three? | A disruption script |
| Does a hospital with two more operating rooms do better? | The hospital package |
| Does a hospital whose record lags need agents more? | The behaviour package |

Each patient draws from their own stream keyed by a stable identity, and each draw within it is
named (5.2), so one population delivers the same patients with the same luck to every hospital it
is run against. That is what makes the hospital row mean anything.

---

## 8. Behaviour plug-ins

**Mechanism**

- Each plug-in is a small Python interface. An implementation is registered under a name. Which one a run uses is bound by a package or by the run manifest (see "Who binds which" below).
- Every plug-in has a trivial default, so the whole simulator runs with every plug-in at its simplest.
- Every plug-in has a **contract test**: a set of checks any implementation must pass. Swapping one cannot break the rest.
- Python's standard entry-point mechanism lets implementations live outside the engine: in a content pack, or in a separate package such as a model-backed conversation plug-in.

| Plug-in | Question it answers | Given | Returns | Default |
|---|---|---|---|---|
| Arrivals | Who turns up, and when? | Time, rate curves, stream | Next arrival | Rate varying by hour and weekday |
| Clinical course | What does this patient need? | Patient basics, journeys, stream | Journey, acuity, needs | Draw from the journeys' shares |
| Staff rules | What does this person do next? | The person, what is ready, the record as they see it | A step to take, or nothing | First come first served, by role |
| Response | How long until they answer? | The person, their state, the message | A delay | Drawn per role |
| Conversation | What do they say? | The person, the message | A reply, or "I do not understand" with what they can answer | Pattern matching, shallow tree |
| Documentation | What is written down, when, how accurately? | A truth change | Record changes, each with a time | At once and correct |
| Consequences | What does this delay lead to? | A wait and its context | World changes, or nothing | Operational only |
| Charting | How much detail goes in the record? | A stream of readings | Readings to record | All, at realistic frequency |
| Clock pacing | Jump or run at a speed? | Settings | Quiet speed | Jump |
| Access | May this caller do this? | Caller, request | Yes or no | Identity required, all allowed |
| Shortfall *(H31)* | Who looks after the patients when staff fall short? | A unit's role, its limit, who is responsible for whom, who has nobody | Who is responsible for whom now; who is uncovered; how much cover to ask for | Spread: share them out, over the limit if need be |
| Staff move *(H32)* | Is this person moved, and who answers a call for cover? | The person, where from and to, whether they may work there, their state; or the candidates for cover | Accepted or refused, with a reason; or who goes | Accept if able; cover from the unit with most room |
| Place choice *(part 6, stage C)* | Which of the places that would do is someone given? | The person, the service, the places free and ready, how full each unit is | One of them | The first place of the unit with the fewest in use |
| Work order *(part 6, stage D)* | What goes ahead of what on a person's list? | The work: its service, how urgently it was asked for, whether a critical result hangs on it | A rank; within one, the unit's own rule | All alike: the unit's own rule |
| Following up *(part 6, stage D)* | Who hears of a result, how soon, and what do they do? | The result: critical, flagged, whether something is going wrong that it shows, how often they were told | Delays; heeded or not; found or not; acted on or not; answered without coming or not | Everything at once, seen and acted on |
| Lending *(H34)* | Where does a step's device come from when its unit has none free? | The unit, the kind, the free devices other units may lend | Which to fetch, or none | Never borrow |
| Identity *(H29)* | Who is this, as the record says it? | A patient's id, source, ordinal and arrival day, and the population's names, age and sex shares; or a person's id and the hospital's names | Name, birth date, administrative sex, record number; or a name | Drawn per subject from content's lists |
| Placement *(M3)* | May a patient be placed in a unit outside their service? | The wait, the units of their service, units outside it with a place | A unit, or when to ask again | Never |
| Deferral *(M4)* | Does this person take this work on, put it off, or decline it? | The person, the work (whose it is, where from, whether it can wait) | Put off for a time, declined, or neither, with a reason | Take everything on |
| Knowing *(M5)* | When is a fact recorded and read; what passes when work changes hands; whom does a sender believe responsible; does one of several recipients act; what happens to work for someone away? | The fact, the people, how work changes hands | Delays, yes or no, a person, wait/forward/lost | At once; everything passes; the sender knows; all act; wait |
| Closing *(M6)* | Does someone who comes across an open intention act on it; does a document sent arrive? | The person, the intention, how they came across it | Yes or no | Yes |
| Upkeep *(M8)* | Is a due not begun in time dropped; is a device's move written down; how do a patient's things follow them? | The due, its visibility, the load; the device; the thing | Yes or no; now, late or asked | Keep everything; record every move; things go with the patient |
| Calling *(M9)* | Is a response called for a recorded level, how soon, and does a worry count? | The level, the threshold, day or night, number or worry | Seconds until the call, or none | At once on the number, never on a worry |
| Attention *(M11)* | What does being told something cost? | The person, their load, how many were sent it, message or contact | Reading time; a slowing; acted on or not | Free, and always acted on |
| Patient source *(part 5, H91)* | Who is this patient, beyond why they came? | The subject, their journey, the population's tables of ages and long-term conditions | An age band and conditions, drawn together | Drawn from content's classes (`DrawnBackground`) |

**Who binds which.** The behaviour package binds staff rules, response, conversation, documentation and charting, and sets the consequence level; since part 2.5 also placement, deferral, knowing, closing, upkeep, calling and attention. The population package binds arrivals, clinical course and identity, and carries the patient-side consequence curves (the chance of leaving as the wait grows). Clock pacing and access are run-manifest settings. Any package may contribute an implementation (7.3).

**Descriptive data (H29).** Who and what things are — a patient's name, birth date and record number, a person's name, what a place, unit or hospital is called — is written to the record by the documenter and held nowhere else. Content supplies it (`identity` in a population package; `name`, `staff_names` and place `name` patterns in a hospital package); the identity plug-in draws it, keyed on the subject, so it is the same in every run of a seed whenever it is first written. A patient's identity is written by whatever template content uses for registration, through `{identity:…}` placeholders; a base write of a Patient merges, so it never wipes it.

**Caseloads (H31).** A unit definition may say that occupants of some kinds of place need someone of a role responsible for them, up to a limit. A patient takes such a place only if they already have someone or someone on shift has room; the responsible person does that patient's work in the role. A free place nobody has room for is *not staffed* (`Place.staffed`, written as bed status `C`). Whenever responsibility may change — a place taken or freed, a shift change, an absence — the world asks the shortfall plug-in to settle it and records the unit's counts in a `staffing/<unit>/<role>` entity. A step may also require qualifications of a role, which people hold as codes. All of it is off unless content asks.

**Moving staff (H32).** A person has a home unit and a working unit (`Person.unit`), and may be moved to the units their content allows. A move comes from a disruption script (`move_staff`), from a call for cover being answered (the H31 `call_in` rule asks the hospital's staff-move service; when it answers, the staff-move plug-in picks who goes), or from outside: an agent's `Task` for the staff-move service whose `for` is the Practitioner and whose `location` is the unit. The plug-in accepts or refuses; an accepted move takes the travel time, and the unit left behind is settled by its shortfall rule. `World.roster(until)` gives everyone's shifts ahead and the scripted changes to come.

**A shift's frictions (H33).** With a behaviour package that sets them: a break, spread over the shift and taken with a given share, during which a person keeps their patients and takes no new work; a handover at each change of shift, pairing each free person leaving with one arriving of the same role and unit for a time per patient, neither taking new work and responsibility passing at its end. Always: a person busy past the end of their shift is `staying_late`; with staff rules that look now and then, the first sighting of each piece of ready work is logged (`noticed`).

**Devices (H34).** A kind of device is mobile or fixed. A mobile device has a location of its own: where the work is while held, then its unit's store or the place it was last used, as its kind says. A fixed device stands at a place (`at`); a step that needs it is done there and queues while the place is in use. When a unit has none of a kind free, the lending plug-in may fetch one from a unit the kind allows (`lend_to`), taking `equipment-fetch-time` (or the travel table's time); it stays its owner's (`unit`), is at the borrower (`lent_to`) until used, and goes back.

**A device's life (H35).** A kind may give a fault rate and repair time, planned maintenance, and a cleaning time. Each device draws its own faults, keyed on itself and its count of faults, and has its own maintenance dates, spread across the interval and known ahead (`World.roster` lists them). A fault or maintenance that falls due while a device is in use takes it out as soon as it is let go; a script can force either. Every change is logged against the device, so its whole history — every use, clean, fault and maintenance — is read back by its id. The record's `Device` says what it is, where it is, whose it is, and whether it is usable; not its maintenance schedule.

**Places and movement (H36).** A patient answered by a unit across the hospital is in transit: in neither unit, with whoever the hospital's `travel.escort` names (a role of a unit) taking them — or waiting for one, if none is free. Their case at the other end is created when they set off, with nothing ready, so the place its first work needs can be held for them (and written down, if the chain names a `documents_on_hold` template); their work begins when they arrive. A unit's `waiting` kinds are waiting areas: a patient waiting for a step, holding no place, takes a seat, in the order the kinds are listed, and gives it up when a step takes them somewhere; when all are full they wait holding nothing.

**What a run records about itself (H37).** Every entry about the world carries `involves` — its subject, places, people, devices and units — worked out by the world where the entry is made. Disruptions carry their name, description and whether they were planned. While an agent's write is applied, the recorder and the record view carry its entry as the cause of everything recorded or written meanwhile; the write's entry holds the gateway's request id, and every event it causes names it in `causedby`. Every answer from the gateway and the control face carries the run, its simulated time and its last sequence number as headers. The bundle says its log's format (`logFormat`, 2 since H37). `wardsim_kernel.history.rough_state_at` rebuilds the truth and the record at any entry from the log alone — the proof an index can be built.

**The conditions failures grow from (part 2.5, M3–M11).** General capabilities, each off until content turns it on, each with log entries that say what happened and why, and none naming a scenario. *Responsibility apart from location* (`wardsim_world/teams.py`): a team is a unit with staff and no places, responsible for its service's patients wherever they lie; its people travel to them and do the steps marked `who_from: team`; before the team takes a patient up, content says who acts; a patient may be placed outside their service. *Whose work first* (orderings `own_first`, `source_order`, `waited_on_first`; deferral). *So, recorded, known* (`knowing.py`): a fact becomes true at a point, is recorded by a step or a behaviour, and is known per person — present, told, or read; it passes or is lost when work changes hands; work is sent to whoever the sender believes responsible. *Loops* (`intentions.py`): an intention becomes a task, a message or a line, has no due time and may never close; needs together; outside parties with hours; documents. *In step* (`timing.py`): timetables, windows on another event, two together, conditions on a slot. *Dues and things in force* (`upkeep.py`): recurring dues that lapse silently, help asked for, things held past need, a record of where things are that is wrong, things that travel. *A condition that changes* (`course.py`): an abstract level in the truth only, seen when observed, a response that may be called late or not at all, a consequence that rises with the wait. *What a message costs* (`attention.py`). Fields added to entities for these are *quiet* (`wardsim_kernel.truth.quiet`): not written while at their default, so a run that uses none of it logs exactly as before (`content/tests/test_runs_unchanged.py`).

**The other ways a record goes wrong (H38).** The documentation implementation `imperfect` can, beyond lagging, drop a write (a gap), write a plausible wrong value, or write a unit's changes only at its rounds (local practice) — each a scenario setting. It acts only on the simulator's own writes of what the truth can check, never on what templates write, so identity and names are never altered or dropped. The documenter remembers, per thing, which way the record is unfaithful; the observer's divergence says it.

**The layout (H40).** A hospital package's `layout.yaml` says how the viewer draws it — the board, words for kinds of place and device, the acuity need, timeline strips, and chart sections by FHIR type — and nothing the record holds. `layout_of(package)` gives it, or a default: one panel a unit in hospital order, kinds as words, an occupancy strip a unit, the usual chart. Checked with the package.

**Notes on three of them**

**Conversation (Decided in outline).** Deterministic, with no model.

- A message carries a declared purpose from a fixed list (ask availability, ask for a sign-off, ask for a check, ask a fact) plus free text.
- If no purpose is declared, fixed phrasings are matched by pattern.
- The reply comes from the person's own state, through a conversation tree that is only a level or two deep.
- If nothing matches, the person says so and lists what they can answer.
- Purposes and patterns are data. Unit definitions add their own entries.

**Documentation.** This is where hidden truth lives. The default writes everything at once and correctly. Other settings add delay, omission, error, and facts that are never written down, each at a rate from the parameter set.

**Access.** Enforced at the gateway. The default checks only that the caller has an identity. Fuller rules should use what HAPI and an identity provider already supply (section 10.1).

---

## 9. Truth, record, and FHIR

```mermaid
flowchart LR
  W[World modules] -->|changes| T[(Truth store)]
  T --> D[Documentation plug-in]
  D -->|what is written, and when| R[(Record view<br/>in the engine)]
  R -->|one batch per instant| H[(HAPI FHIR)]
  AG[Agents] <-->|FHIR| G[Gateway]
  G <--> H
  G -->|what an agent wrote| R
  R -->|what staff can see| S[Staff rules]
  T -->|what staff know first-hand| S
  T --> O[Observer face]
  R --> O
```

- **The record has two writers:** the documentation plug-in, on behalf of simulated staff and devices, and agents, through the gateway.
- **The engine keeps its own copy of the record** (the record view), so staff rules can consult it without asking HAPI. Agent writes are fed into it by the gateway.
- **Staff act on the record and on what they know first-hand.** A nurse knows her own patient has left. The bed manager knows only what the board says.
- **One batch per instant.** After all events at one simulated time are processed, the record changes go to HAPI as a single FHIR transaction. The batch counts as work in flight, so the clock cannot move until HAPI has it. Only then are events published.
- **The engine assigns resource IDs** and writes with them, so there is no round trip to learn what HAPI called something.
- **What a step writes** comes from its documentation template in the unit definition. The engine has no per-unit FHIR mapping.
- **One write per resource.** Several changes to a resource within an instant go as one write of the resource as it now is; the server refuses a transaction that names a resource twice. A batch is split into bundles of about fifty, sent side by side.
- **A late write describes the world as it was.** What is to be written is captured when it happens and held as data until the documentation plug-in says it lands.

**Will HAPI keep up?** Probably comfortably. A published benchmark of FHIR servers measured HAPI at about 2,200 resources a second for transaction bundles. That was run by a competing vendor, on their hardware, with 20 parallel loaders, so it is an indication and not a promise. Our estimate was tens of thousands of writes per simulated day. HAPI's own guidance is that large transactions are far faster than single writes. It still needs measuring on our own setup.

**Known limitation (Decided).** HAPI stamps "last updated" in wall-clock time. Clinical times inside resources are in simulated time. Documented, not fixed.

---

## 10. Interfaces

### 10.1 World face: the FHIR gateway

**Decided:** a Python gateway in the API service sits in front of HAPI.

**Reads** pass straight through, so agents have the whole FHIR search API. The gateway adds an identity check and a log entry.

**Writes** are forwarded, and the engine is told what changed before the agent gets its answer:

```mermaid
sequenceDiagram
  participant A as Agent
  participant G as Gateway
  participant H as HAPI
  participant E as Engine
  participant B as Event stream

  A->>G: FHIR write (with identity)
  G->>E: request started
  Note over E: clock holds
  G->>H: forward the write
  H-->>G: result, with the stored resource
  G->>E: resource changed (before, after, caller)
  E->>E: match triggers, change the world
  E->>H: batch of resulting record changes
  E->>B: publish events
  E-->>G: done
  G-->>A: HAPI's response
  G->>E: request finished
  Note over E: tail starts if nothing else is in flight
```

**Triggers.** A write has an effect in the world only if it matches a trigger. Triggers are general, not per unit:

| Write | Meaning in the world |
|---|---|
| A new Communication addressed to a person | Deliver a message to their inbox |
| A new or changed Task | Ask for work, a check, or a sign-off |
| A planned or reserved location on an Encounter | Answer a placement request |
| A new or changed Appointment | Make or change a booking |
| A new order (ServiceRequest, MedicationRequest) | Ask for a service |

Anything else is stored and has no effect, as in a real EHR. A Task asking for a service no unit
answers for its subject is stored and set `rejected` with the reason; work asked from the record
for a patient where they lie (a `here_only` demand), not begun when they leave that unit, or any
asked work not begun when they leave the hospital, is ended and its Task set `cancelled`; what the
work wrote is named in the Task's `output` (0.10.1, decisions 445, 453, 454).

**Addresses.** Every address the record server writes into an answer — a bundle's links, each
entry's `fullUrl`, a write's `Location` — is rewritten to the gateway's own, as the caller
addressed it, and a search's next page is answered at the bare `/fhir` (0.10.1, decision 443).

**What the gateway refuses.** A short list, documented as variations from standard FHIR: creating Subscriptions (HAPI would notify agents behind the clock's back), server-wide operations such as expunge, and any write form the gateway cannot interpret for a trigger type.

**Ordering.** The gateway does not forward a write until the engine has acknowledged "request started". By then the engine has finished the instant it was working on and sent its own batch to HAPI, so an agent's write and the engine's writes never race for the same resource.

**The internal contract.** The engine does not know there is a gateway. It receives two kinds of input: "a request started or finished" and "this resource changed, from this to that, by this caller". A HAPI interceptor could supply the same two inputs.

**Identity.** Callers present a bearer token. Two modes: tokens issued from configuration, with no identity provider; or tokens issued by an identity provider and verified by the gateway. Any provenance an agent attaches to a write is stored untouched.

### 10.2 Event stream

**Decided:** our own stream, carrying FHIR resources.

- **Transport:** NATS with JetStream, so events are stored and a client that connects late or reconnects can catch up.
- **Topics** are hierarchical, so an agent system can subscribe narrowly: by unit, by resource type, by kind of change. The unit is the record's: a resource's own place, else its encounter's, else its patient's encounter in progress (0.10.1, decision 444; `events.record_unit`).
- **A server-sent-events bridge** serves the UI and simple clients.

> **Choice 5 (Decided): the event envelope.**
> WardSim has its own envelope (ID, type, simulated time, wall time, payload, cause). CloudEvents is a vendor-neutral standard for exactly this, with a defined JSON form and a NATS binding. Its extension attributes sit beside the standard ones, so simulated time, wall time, run ID, and sequence number fit naturally, and there is a documented extension for trace context.
> **Decision:** adopt CloudEvents. It costs almost nothing over our own envelope and means agent builders meet a format they may already know.

An event would look like this:

```json
{
  "specversion": "1.0",
  "id": "evt-000184223",
  "source": "wardsim/run/2026-12-08-a",
  "type": "org.wardsim.record.changed",
  "subject": "Encounter/enc-4471",
  "time": "2027-03-02T14:05:00Z",
  "datacontenttype": "application/fhir+json",
  "walltime": "2026-12-08T16:41:07Z",
  "runid": "2026-12-08-a",
  "sequence": "184223",
  "data": { "resourceType": "Encounter", "id": "enc-4471" }
}
```

`time` is simulated time, because that is when the event happened in the world. `walltime` is ours.

> **Choice 6 (Decided): let the event stream report work in flight.**
> JetStream tracks, for each consumer, how many messages have been delivered but not yet acknowledged. That is very close to "messages sent but not yet picked up", one of the reporters proposed for the in-flight count. The engine could read it directly, and an agent system would get correct clock behaviour just by acknowledging messages in the normal way, with no extra calls.
> **Decision:** needs an experiment before deciding. It would not replace the neutral start/finish API; it would be one more reporter.

### 10.3 Control face

Simulator plumbing. Not FHIR.

| Call | Who uses it | What it does |
|---|---|---|
| Start work (ID, time-to-live) | Infrastructure around the agents | Adds a lease to the in-flight set |
| Finish work (ID) | The same | Removes it |
| Set a timer (simulated time, topic) | Agents | Publishes an event at that time |
| Read the clock | Anyone | Returns simulated time and whether the clock is holding |
| Create, start, stop a run; change settings | Operator only | Run lifecycle |

**Identity.** Every call carries the caller's identity, established by the API service from a bearer token and recorded by the engine against the call. Lifecycle and settings calls are refused for anyone but the operator, both at the API and again in the engine. With no identities configured the service is open and every caller is the operator, which is the development default.

**Holding is not a run state.** A run is `RUNNING` while its clock holds; "holding" and the number of leases in flight are fields of the clock reading.

### 10.4 Observer face

For the judge, the operator, and the UI. Agents have no access.

- **The run bundle:** configuration, seed, the full log, measures, snapshots.
- **Live queries** against the truth store and the record view, read-only.
- **Measures:** neutral counts and durations.
- **Playback (H46):** `GET /api/observer/playback` and `GET /api/observer/runs/{run}/view/{path}`
  serve a run's view index (§11) as files, read from the bundles on a read-only mount — no engine
  needed.
- **Live (H47):** `GET /api/observer/stream`, every log entry of the run in progress as
  Server-Sent Events, and `GET /api/observer/live`, its state now. Closed to agents. The stream can
  drop entries at full speed; a watcher reads closed hours from the partial index on disk.

**OpenTelemetry.** You asked whether the observer face should use it. Having looked:

- OpenTelemetry lets the producer set timestamps explicitly, and its log records carry two times: when the event occurred and when it was observed. Simulated time could go in the first. That is workable but uses the fields in an unusual way, and most tools assume real time.
- Its conventions for AI agents (spans for invoking an agent, running a tool, calling a model) exist but are still marked as in development. Mid-2026 they were moved into their own repository so they can change faster.
- Its strongest use here is **correlation**. If the agent system is instrumented with OpenTelemetry and passes a trace ID on each call, the gateway can record that ID against every read and write. A judge can then line up "what the agent was thinking" from the agent system's traces with "what happened in the world" from the run log.

> **Choice 7 (Decided): how far to adopt OpenTelemetry.**
> (a) Not at all. (b) Correlation only: accept and record trace IDs. (c) Also export the simulator's own operational telemetry (timings, queue depths, errors) through OpenTelemetry, in real time. (d) Make OpenTelemetry the format of the run log itself.
> **Decision:** (b) and (c). The run log stays our own complete, queryable record in simulated time. OpenTelemetry carries trace IDs across the boundary and reports on the simulator's health. (d) would bend a real-time observability standard around simulated time and tie the judge to observability tooling.

**FHIR AuditEvent** is a further option. HAPI can write a standard audit record for every access. It would duplicate what the gateway already logs and add a write for every read, so I would leave it off unless a FHIR-native audit trail is wanted for its own sake.

### 10.5 UI: the viewer

**As built in part 2 (H48–H59; `VIEWER_DESIGN.md`).** The UI is the **viewer**, under
`ui/src/viewer/`: it opens any run with a view index — finished, or still being written — and
draws it as a pure function of the playhead. It reads the view index through playback (§10.4), so
the truth and the record at a moment come from the run's own log, not from a live engine.

- `data/` — view sources: playback over HTTP, memory for tests, and live (the partial index on disk
  for closed hours, the observer stream for the open one).
- `model/` — pure functions: the reducer (tested to agree with `wardsim_kernel.view` on a
  committed fixture), one unit model for every unit, the record-only model for the Record lens,
  history through the lookups, schedules, comparisons.
- `board/`, `panels/`, `lists/`, `records/`, `timeline/`, `embed/` — a unit at three sizes; a
  detail panel for each kind of thing selected, with a trail; six lists; record pages for a
  patient, a member of staff, a device and a unit; the timeline with strips, zoom, jumps,
  bookmarks and clips; and the embedding contract (`EMBEDDING.md`).
- The address holds the moment, view, lens, selection, open record and expanded unit; the three
  lenses are Truth, Record (from record resources only — tested by emptying the truth) and Where
  they differ.
- The operator's controls sit in the viewer; the EHR pages remain as "the record, as agents read
  it", over the live gateway. A neutrality test holds the viewer to naming no kind of unit, place,
  role, service or device.

---

## 11. A run

```mermaid
flowchart LR
  H[Hospital package] --> RM
  PO[Population package] --> RM
  B[Behaviour package] --> RM
  D[Disruptions<br/>scripted events] --> RM
  S[Seed, or draw one] --> RM
  SN[Starting snapshot<br/>an already-full hospital] --> RM
  RM{{Run manifest}} --> RUN((Run))
  RUN --> RB[Run bundle<br/>manifest copy, log, measures, snapshots]
  AGS[Agent system, or none] <--> RUN
```

- **A run manifest defines a run:** a hospital package, a population package, a behaviour package, any disruption scripts, a seed, a length, a start date, either a starting snapshot or a warm-up of a stated length, and any parameter overrides. With no agent system attached, the same manifest gives the same run every time.
- **The start date is not cosmetic.** It sets the weekday phase, and arrivals vary by weekday.
- **A seed is optional to supply, never optional to have.** An unseeded run draws one and records it in the manifest copy written to the bundle, so every run is replayable after the fact. Determinism is a property of the recorded manifest, not of whether an operator typed a number.
- **The bundle records provenance:** each package's id, version and content hash, the vocabulary versions, and the **resolved parameter set** with its own hash (7.2). That hash and the seed are the identity of the run. A replay against a different resolved set is refused rather than silently run.
- **Starting full.** A warm-up run with no agents brings the hospital to a normal busy state and saves a snapshot. Other runs start from that snapshot, so they do not begin with an empty building. The warm-up runs for a length the manifest states; the engine does not test for a level of occupancy, which would be a target. The snapshot is itself produced from a manifest, and records which one.
- **What a snapshot may be loaded under.** A different **hospital** package or different vocabulary versions: **refused**, because every entity in the snapshot refers to that structure. A different **population** package: **allowed and recorded**. A population governs who arrives next; the patients already in the building carry their whole drawn course with them (6.4). A new case mix arriving at a normally busy hospital is the experiment, and warming up under the new population would give a different one. A different **behaviour** package: **allowed and recorded**; state saved by a plug-in whose implementation has changed is dropped, and the record says so.
- **Replay.** The log contains every agent action and when it arrived. Feeding those back in, with no agents attached, should reproduce the run exactly; the replay test in section 15 is there to prove it. That gives demo recordings and lets a judge re-examine a run without paying for the agents again.
- **Comparing runs.** Because each patient has their own stream and each draw in it is named (5.2), the same patients with the same needs arrive in a baseline run and an agent run. Differences are then down to what was done, not to luck. Two manifests differing in exactly one package are the unit of an experiment (7.4).
- **The view index (H45).** When a run closes the engine writes `view/` beside the log, built from the log alone by a pure function (`wardsim_kernel.view.build`); `wardsim run index <bundle>` builds it again, byte for byte, and deleting it loses nothing. Format 2 (after the review of part 2; a bundle indexed in format 1 is rebuilt with `wardsim run index`):
  `index.json` (the run, its span, `hours` as `[hour, first seq, last seq]`, the keyframe hours, the units); `chunks/<h>.json` (the log entries of simulated hour `h`, a record write carrying `address` — `"Type/id"` — in place of its resource); `keys/<h>.json` every six simulated hours, and at the first hour of a run from a snapshot (the last seq before it; the live truth, kind → id → entity; and the record as `"Type/id"` → `[hour, seq, subject]`, where `subject` is the patient the resource is about, if any — a pointer goes when its subject leaves the truth, so a key holds the record of what is in the hospital, and a departed patient's chart is reached through their lookup); `record/<h>.json` (the body of each record write of hour `h`, by seq: every version stored once, pointed at and never repeated); `series.json` (every five minutes: places held by unit and kind; places whose record says otherwise, `behind`; each overview strip of the layout as the engine resolved it in the bundle's `strips.json`; log entries, agents' writes and shift changes); `catalogue.json` (units, places, people and devices with their FHIR references); `layout.json` and `measures.json` copied from the bundle; `disruptions.json` (every disruption entry, whole); and `subjects/`, `people/`, `devices/`, `units/`, each sharded by the first two hex digits of the SHA-256 of an id, mapping it to the hours with an entry about it. A record write about a patient carries `involves.subject` in its chunk entry — the builder adds it from the resource's subject — so a patient's chart is found through their lookup. To open a run at an entry: read the last key at or before its hour and apply the chunks forward (`wardsim_kernel.view.apply` is the reference reducer). Keys hold only what is live, because the world retires what is finished (H27) and the pointers about it go with it, so keys stay the size of the hospital. A run from a snapshot is indexed from the truth its bundle's `snapshots/start.json` holds, and `span.simStart` says where its time begins. A log older than format 2 is refused, by name. The JSON Schema is exported by `make schema` from `wardsim_contracts.view_index`.

---

## 12. Measures and calibration

**Measures** are facts. The engine supports a few general forms, and unit definitions say which ones to record:

| Form | Example of use |
|---|---|
| Count of cases reaching a named point | Arrivals; cases that took a time-limit's alternative path |
| Duration between two named points in a chain | Time from arrival to first assessment |
| Occupancy of a kind of place over time | Beds in use |
| Queue length over time for a role or service | Work waiting |
| Count by hour of day | Departures by hour |
| Gap between successive uses of a place | Time from one patient leaving a room to the next being treated in it |

They carry no thresholds and no judgement. A measure may carry a filter: the first use of a place each day, or a value of a patient need. Measures are computed from the run log, so a judge can recompute any of them from a run bundle.

**Named points are shared.** A measure that must mean the same thing in two hospitals, such as arrival to first assessment or the time a journey takes end to end, is defined between named points carried by services and journeys in the shared vocabularies, not between steps private to one unit definition. Unit definitions may add measures of their own on top.

**Calibration is external (Decided, 9 December; part 3, 14–15 December).** The simulator holds
**no notion of what a national figure is**. Parameters are best-guess inputs drawn from the
register; comparing runs with published figures, and judging whether the gap matters, is a
judge's work. Part 3 built the judge and a calibrator in this repository **as outsiders**, apart
from the simulator, with written contracts between them (§12.1).

- The simulator's part is to emit neutral measures, and to make every parameter a data value that
  can be adjusted from outside.
- There is no calibration command here, no register comparison, and no target anywhere inside the
  simulator. A target lives inside it only where a simulated staff member uses it to decide what to
  do next — that is behaviour, not evaluation. It can take one form only: a time limit on a step,
  with an alternative path, written in a unit definition (6.1).
- Rows marked "assumed" in the register are set to whatever makes the totals plausible, and stay
  marked as assumptions.

### 12.1 The four pieces of part 3

```
                  run set ──────────────▶  SIMULATOR  ──────────────▶ run bundle / sample
calibrator ─┬────────────────────────────▶ (engine/, services/,        │
            │   wardsim run set / population sample / content extend   │
            │                                                          ▼
            └── wardsim-judge describe / standard / population ──▶ JUDGE ──▶ judgement
trial ───────── two run sets + wardsim-judge baseline ──────────────────┘
standards/  ─── data only: who arrives and what happens, each figure sourced
```

| Piece | Where | Reads | Writes |
|---|---|---|---|
| The simulator | `engine/`, `services/`, `shared/`, `content/` | A manifest, a configuration, overrides, a seed; a run set | Run bundles (`identity.json`, `opening.ndjson`, the log); population samples; packages a calibration asks for (`wardsim content extend`) |
| A judge | `judge/` (`wardsim-judge`) | Bundles and samples, through the contracts; a standard or a baseline | A judgement: per measure, by seed, against a figure and band or a paired interval; no overall number |
| The calibrator | `calibrator/` (`wardsim-calibrate`) | A specification; the simulator and a judge by command | Packages extending the base and a configuration in `content/`; a record under `calibrator/calibrations/` |
| A trial | `docs/guides/TRIALS.md` | Two run sets differing in one declared way | A baseline judgement and markers for the viewer |

The contracts are in `shared/wardsim_contracts` (`bundle`, `run_set`, `standard`, `population`,
`judgement`), each with JSON Schema. Walls, as tests: the simulator names no judge, calibrator or
standard and holds no targets; a judge and the calibrator import only the contracts; the
calibrator imports no judge; standards hold no code. See `JUDGE.md`, `CALIBRATOR.md`, `TRIALS.md`.

### 12.2 The trial runner: the fourth outsider (part 4)

```
trial.yaml ─▶ TRIAL RUNNER (trial/, wardsim-trial) ─┬─ wardsim run set (baselines, headless) ─▶ SIMULATOR
                                                    ├─ operator's HTTP face ─▶ its own STACK (or a given one)
                                                    ├─ command / HTTP hooks ─▶ the ATTACHED SYSTEM ─▶ the API
                                                    └─ wardsim-judge baseline ─▶ JUDGE ─▶ report.md
```

The runner imports the contracts and nothing else of WardSim's; nothing imports it. It runs the
baselines headless, brings up a stack of its own (only the API published, credentials required),
checks that a run on the stack is the run made with no services (the gate of decision T15),
attaches the system to each test run through the attachment contract (`wardsim.attachment/1`:
`up`, `prepare`, `ready`, `alive`, `stop`, the run card, the return card), and judges the pairs of
the seeds valid on both sides. Since 0.11.0 it can make several test runs at once, each on a stack of
its own (`stack.managed.lanes`; one ledger, one stop; decisions 465–468). Since 0.12.1 an arm that is a
declared test instrument may be told, on its run card, the digest of the baseline run it is paired with;
its report and judgements say so (`arms[].tell`; decisions 492–495). WardSim learns of what is attached only a label, an issuer and its
public keys, the digests of a declaration and its options, and the stream subjects it follows.

What the simulator and the API gained for it, each off until a run asks for it: a live run made
from a run set the way `wardsim run set` makes one, answered at once and idempotent by an attempt
id; a signed token per agent, checked against the attachment's issuer (§10.1's second mode); the
run stamp an attachment's requests must carry; a drain of the gateway; notes in the run log; the
stream resumed from an event id and narrowed by subject; a clock that, with something attached,
waits its tail only after what is followed, and writes down a lease that came late. Every test
run is made with the trial's clock (its tail, its hold limit, a lease's default time to live),
the simulator's defaults for what the trial leaves out; the clock is part of the test run's
identity, and the judge takes it as part of the declared difference `attached`, since a baseline
has nothing for its clock to wait for (decisions 406–408). See `ATTACHING.md`, `TRIALS.md`,
`DEVELOPMENT_PLAN_PART4.md`.

**Reporting standard.** The STRESS guidelines list what a simulation study must report: purpose, logic, data sources, input parameters, assumptions, run length, warm-up, random number handling, software versions, code access. This design produces most of it as a by-product: the register covers data and assumptions, the run bundle covers set-up and seeds.

---

## 13. Documentation

**Decided:** all external interfaces are documented, with special attention to how agents interact and to every variation from standard FHIR. The FHIR documentation is kept as implementation guide source in the repository, not published for now.

| Deliverable | Form |
|---|---|
| Profiles, extensions, code systems | FHIR Shorthand source, built with SUSHI. HAPI can load the resulting package from configuration and validate against it |
| Capability statement | Generated, and served by the gateway, listing what is supported and what is refused |
| Agent guide | Pages in the guide, organised by task: message a person, request work, answer a placement, learn what changed |
| Variations from standard FHIR | One page: wall-clock timestamps, no Subscriptions, what is deliberately not in the record, every extension and why |
| Event stream reference | Topics, the envelope, each event type |
| Control and observer reference | OpenAPI, generated from the service |
| Typed request catalogue | The purposes and patterns people understand, generated from the conversation data in the loaded content |
| Content authoring guide | How to write a unit definition, a journey, a hospital definition |

No terminology code is used until it has been verified against a terminology server.

---

## 14. Deployment

The same containers as today, one command locally, Helm on OpenShift. An identity provider is an optional extra container. Content is mounted, not built into images. The agent system, the model gateway, and the judge are separate deployments that connect to the simulator's three faces.

---

## 15. Testing

| Kind | What it proves |
|---|---|
| Contract tests per plug-in | Any implementation can be swapped in |
| Kernel tests | Clock states, leases, tail, maximum hold, timers |
| Neutrality test | No engine package names a kind of unit or service |
| Content validation | Each package is well-formed; the hospital's offered services cover the population's required ones; every need a chain reads is one the population draws; every role a behaviour package keys by is one the hospital staffs; every parameter is of a kind its package may carry |
| Package separability | One population package runs unchanged against two hospital packages that **divide the work differently**, not merely a larger copy (7.4) |
| Named-draw test | A patient's named draws are unchanged when the order of their steps changes (5.2) |
| Snapshot compatibility | A snapshot loads under a changed population or behaviour and records the change; under a changed hospital it is refused (11) |
| Determinism test | Same run manifest, no agents: identical log |
| Replay test | A logged run with agent actions reproduces exactly |
| Wall test | No internal entry ever reaches the agent event stream |
| Gateway tests | Every supported write form is captured; unsupported ones are refused cleanly |
| FHIR validation | Everything written to the record validates against the guide's profiles |
| Scripted-agent tests | A simple non-model client exercises the whole loop: read, act, wait, observe |

---

## 16. Choices made

| # | Choice | Decision |
|---|---|---|
| 1 | Keep SimPy or write our own scheduler | Keep SimPy's queue; write world logic as callbacks and explicit state |
| 2 | Snapshot format | Explicit serialisation of each entity type |
| 3 | Where the run log lives | Files per run in a portable bundle; Postgres keeps only the run list |
| 4 | How chains are defined | Our own data format, close to BPMN's ideas |
| 5 | Event envelope | Adopt CloudEvents |
| 6 | Event stream as an in-flight reporter | Experiment before deciding |
| 7 | OpenTelemetry | Use it for trace correlation and for the simulator's own health; keep the run log as our own |

Still open: how much access control is wanted; the dataset applications (both deferred — see `history/plans/DEVELOPMENT_PLAN_PART1.md` §2).

**What the design was least sure of when it was written** (9 December 2026; phase H1 checked the
first and the third: [`findings/H1-check3-step-vocabulary.md`](./findings/H1-check3-step-vocabulary.md),
[`findings/H1-check1-hapi-batch-writes.md`](./findings/H1-check1-hapi-batch-writes.md))

- Whether the step vocabulary in 6.1 is rich enough to describe an operating room without pack code. Operating rooms are the hardest case I can think of: several people and a room and equipment at once, a booked schedule, and knock-on effects when one case runs late. Writing that unit definition on paper would be a good test of the vocabulary before anything is built.
- Whether writing world logic without SimPy's process style will feel natural for long patient journeys. It is the price of snapshots.
- Whether one batch per instant is enough to keep HAPI comfortable when many things happen at once.

---

## 17. Sources checked

- HAPI FHIR: authorisation, search narrowing, consent, and audit interceptors; performance guidance; loading implementation guides from configuration (hapifhir.io documentation and the JPA server starter).
- FHIR server benchmark including HAPI's bundle throughput: Health Samurai, "Performance at scale: baseline".
- NumPy: parallel random number generation and seed sequence spawning (numpy.org).
- CloudEvents: core specification, JSON format, NATS protocol binding (github.com/cloudevents/spec).
- NATS JetStream: consumers, acknowledgement, and consumer state (docs.nats.io).
- OpenTelemetry: log record timestamps; generative AI and agent span conventions and their status (opentelemetry.io; github.com/open-telemetry/semantic-conventions-genai).
- SpiffWorkflow: BPMN and DMN in pure Python (pypi.org/project/SpiffWorkflow).
- STRESS reporting guidelines, EDSim, and the other prior art: `research/prior-art/`.
- WardSim's code and documents at version 0.5.1, when this document was first written.

## 18. The clinical model (part 5)

A patient who changes, and can be read in the record (`history/plans/DEVELOPMENT_PLAN_PART5.md`,
decisions 411–428). Off unless a population names a `clinical` model; every field it adds to an
entity is quiet, so runs that use none of it log exactly as before. **Not clinically reviewed**
(decision 413). The rules it is built to (decision 412) bind every later part: clinical data in
the record is standard FHIR with verified codes; who the patient is is apart from why they came;
state has many dimensions and many kinds of episode; anything done may have a declared effect;
what the hospital does shows in the record when it does it; the engine names nothing clinical;
state is worked out when someone looks, with every draw named by patient and purpose; off until
content turns it on; the simulator does not judge and is not tuned for agents to win; every number
traces to the register; what is assumption is said to be.

```mermaid
flowchart LR
  BG[Background<br/>patient source] --> EP
  EX[Exposures<br/>steps, lapsed care] --> EP[Episodes<br/>shapes over own time]
  AR[Arrival<br/>journey, chance] --> EP
  EP --> ST[(Hidden dimensions)]
  ST --> RD[Readings<br/>resting + weight x state + noise]
  RD --> SC[Score<br/>content's table]
  SC --> PR[Practice<br/>intervals, review, call, concern]
  PR --> REC[(Record)]
  RD --> REC
  PR --> EF[Effects of steps<br/>hold, end]
  EF --> EP
  ST --> CQ[Consequences<br/>a service asked for]
```

| Piece | Where | What it is |
|---|---|---|
| Dimensions and episodes | `wardsim_world/state.py` | A few hidden dimensions, 0 at rest. An episode moves one or more by a shape — straight lines between points of its own time, scaled by sizes and stretched by a pace drawn for the patient — and its own time stands still while an effect holds it. The value at a moment is the sum of every episode's contribution, worked out when asked: nothing ticks. The first moment a dimension reaches a level is found exactly between the episodes' knots, and a consequence is scheduled for it |
| How episodes begin | `state.py` | At arrival, by a chance keyed by journey and moved by background; or by **exposure**: a step begins, ends or adds to an exposure (a fast, a ward stay), a lapsed or missed due adds one, and each patient's threshold for each kind is drawn once by name, so the same patient has the same luck in both arms and what was done or missed decides when |
| Effects | `state.py`, step `effects` | A step declares effects by name; an episode kind says how it responds: `hold` for a time, or `end` with a chance that falls with how far along its shape the episode is (H88's assumption about harm, decision 419), holding it otherwise. Before onset an effect does nothing |
| Consequences | `state.py` | A dimension left at its level for a time asks for a service (an unplanned move to intensive care) and draws what that service needs, and may log other events beside it (`also_is`: the harm assumed); consequences that are the same event happen once. Time already spent at the level counts when anything else changes. Due between units, it waits for a unit; for a patient already where the service is given, nothing is asked |
| Readings and scores | `wardsim_world/readings.py`, hospital `scores` | A reading is the patient's resting value (drawn once, shifted by background) plus weights on the dimensions plus noise and artefact drawn for the moment; read twice at one moment it is the same. A score is content's table, parts limited to a background or another reading's value (a second oxygen scale). Templates get `{reading:…}`, `{reading-is:…}`, `{score}` |
| Background | `patient_source` plug-in | Long-term conditions drawn together from classes by age band and journey; the record's age follows the band; conditions are written as `Condition`s at registration |
| The hospital's practice | `wardsim_world/practice.py`, unit `calls`, due `every_by_score` | Observations sooner as the last score rises; a review by the patient's own team at a lower rung; the response team at the calling level; a concern short of the rule, written as a note from content's phrases; whether and how soon, by the calling behaviour (shares keyed day and night). An observation due may be missed outright (the upkeep behaviour); other dues are not |
| A look on request | demand `here_only` | A service answered only by the unit the patient lies in: an agent's "assess this patient now" |
| When a patient may go | `wardsim_world/leaving.py`, population `leaving`, steps `judged`, `when_fit` | Part 6. Fit is the care done and no named sign out of its limits for a window: worked out from the state, never in the record until someone writes it. A step may wait for it; whoever does the step errs by draws named for the patient and day; who comes back, and why, is drawn from how they left, as a new patient of the run who is the same person in the record. The mechanism `leaving` |
| What someone waits for | requests with `closes_as`, demand `waits_for_place`, `once`, `ends_when_declined`; steps `hastens`, `until_hastened` | Part 6. A request may have an order or task in the record from being asked to being had; a patient may wait where they are for a place elsewhere and come back; work on a list may be brought forward by someone ringing about it |
| A date someone may leave | `wardsim_world/foretelling.py`, unit `foretells` | Part 6, stage C. Written each day for a share of patients, and as wrong as content's tables say, by the days still to go: drawn about the end of the care they came for. Nothing in the hospital acts on it |
| Results | `wardsim_world/results.py`, unit `tests`, steps `asks_tests`, `collects`, `sees_results`, `treats_result`, `speaks` | Part 6, stage D; the mechanism `results`. A test's values are readings of the patient at the moment it is taken, their luck named by the patient, the occasion and the reading; content's limits flag them. A result waits on the list of whoever is responsible, is told or looked for as `following_up` says, may be lost as work changes hands, and lapses when a later one is back or the patient has left the unit. Only something ordered on it and given changes the course |
| Asks from outside | demand `withdrawable`, `may_answer`, unit `tests.tell_service` | Part 6, stage D. A named person told of a patient; a request answered without being done, with why; one withdrawn by whoever asked |
| Whose judgement | unit `calls.concern.per: shift` | Part 6. A concern is one judgement a patient and shift, not one a look |
| A demonstration | package `demonstration: true` | The run carries the mechanism `demonstration`; the judge refuses to judge it against a standard and labels a paired judgement |

Scenario 1's measures are the judge's (`judge/wardsim_judge/scenarios/scenario_1.py`, with
`scenario-1.yaml` beside it; the judge finds a scenario by name, and a new one is a new module there
(decision 462)): for each serious episode, time from
its first sign to a response; unplanned moves to intensive care, counted at admission there; every
need for one; harm (assumed); calls and needless calls; the team's load and nurse time taken by
requests, within the measured period; each with its cases. A pair is checked as every paired
judgement is. Since 0.10.1 a scenario is judged by the general `wardsim-judge scenario --name`
(`scenario_judging.py`), which writes `wardsim.scenario-judgement/1` with each measure's unit and
direction (data, in the scenario's file), paired differences with the flow judgement's interval,
and the cases that differ; the trial runner judges the scenarios a trial names (decisions
447–448). Since 0.11.0 a case carries its story: when the trouble began in the truth, what the record
held that pointed to it, each act with who asked, and how it ended (decision 463). What an agent may read, do and know is `guides/SCENARIO_1.md`.

Part 2.5's abstract level (`course.py`, §8) is left working beside this model and is retired in a
later part (decision 413, answer 1).
