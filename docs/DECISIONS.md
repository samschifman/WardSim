# WardSim Full Hospital: Design Discussion Summary

A record of what was discussed on 7 and 8 December 2026. Not a design and not a plan.

**Status marks**

- **[D]** Decided by Sam.
- **[P]** Proposed by Claude; Sam has not objected but has not explicitly confirmed.
- **[A]** Working assumption, stated to Sam as "unless you object".
- **[O]** Open.
- **[F]** Wanted in future; not phase one, but the design must not block it.

---

## 1. Goals

- **[D] Primary:** improve WardSim into a full hospital simulation that multiple agents can be run against, to see how they improve things. It should be as accurate as possible and contain the kind of complex problems that challenge agents.
- **[D] Secondary:** a UI and a way to record demos, so people can be shown what is happening. Not at the expense of the primary goal.
- **[D]** Build on WardSim. The `v0.5.0` tag preserves the current version. The new version may break existing scenario packs and tool names.

## 2. What the simulator is and is not

- **[D] No model inside.** The simulator contains no AI. A model may be swappable in later for specific parts (section 7).
- **[D] It does not judge.** An external judge, separate from both the simulator and the agent system, decides what is good, including token use and efficiency. The simulator supplies information to the judge.
- **[D] It does not restrict agents' decisions.** Guardrails on agents belong to the agent system. The simulator enforces only what an EHR would enforce for a clinician today: the caller gives an identity, and that identity must have access to the data requested. How much of this is in the first version is open (section 11).
- **[D] It does not decide how agents are organised.** One agent per cleaner or one for all cleaners is an agent-system choice. The simulator must work with either.
- **[P] It keeps a full record:** every event, read, and action, with simulated and wall-clock times, and the underlying truth, for the judge and the operator.
- **[D] It gathers data but makes no judgements.** Operational measures (waits, occupancy, cancellations) are recorded in neutral terms: counts, times, durations. No scores, no "good" or "bad". The numbers may drive behaviour inside the simulation later, for example something the hospital does when a case is cancelled. A UI may colour a cancellation red, but that is presentation; whether it counts against the agents is the judge's decision.
- **[P]** Following from that: the simulator records when things happened and does not compare them with targets for evaluation. A target stays inside the simulator only where simulated staff use it to decide what to do. UI thresholds live in UI settings.

## 3. The clock

- **[D]** A run must not take real time, and agents must not be hurt by time passing while they think.
- **[D]** When no agent work is in flight, the clock jumps to the next event. When work is in flight, the clock holds.
- **[D]** "In flight" is a counter. The simulator exposes a neutral "work started / work finished" API. It does not care who reports (a model gateway, a message bus, a rule engine). Agents do not have to report for themselves.
- **[D]** After the counter reaches zero, the clock waits a wall-clock tail of one to two seconds before moving, as a setting.
- **[P]** A maximum hold stops a stuck counter from freezing a run; the record notes when it fires.
- **[P]** Timers run in simulated time ("wake me at 14:30"), and waiting on a timer is not work in flight.
- **[P]** Agents never control the clock directly (no pause, step, or speed change), as in WardSim today.
- **[F]** A paced clock between holds, for smooth demos and recordings. WardSim's existing speed factor makes this a setting ("quiet speed") more than a new mechanism.

## 4. State and FHIR

- **[D]** The engine's memory is the truth. FHIR changes are written to HAPI in a batch at each event, before the event is published, so agents never see a record that lags the world for technical reasons.
- **[D]** Rebuilding the FHIR API inside the engine is ruled out as too much work.
- **[D]** No summarising of clinical data for now. The simulator must not decide which readings count as abnormal. If volume becomes a problem, apply one neutral summary to everything: average, minimum, maximum, standard deviation per period.
- **[P]** Add the times of the minimum and maximum to that fallback. Chart at realistic frequencies, which should keep volume down. Measure HAPI batch-write speed early.
- **[D] Preference:** agents act through FHIR, so the simulator can be described as 100% FHIR in and out. The concern is overhead: FHIR must cover the needed interactions without too much complexity.
- **[D]** The FHIR coverage check is done (`FHIR_COVERAGE.md`). No blocking gaps for the world face. The clock and operator controls are simulator plumbing and are not FHIR.
- **[D] Reads pass straight through to HAPI,** so agents have the full FHIR search API. **Writes are forwarded to HAPI and then reported to the engine,** which reacts before the response returns. A write that matches a trigger has an effect in the world; any other write becomes part of the record, as in a real EHR.
- **[D] Gateway first.** Agents call the simulator's address; a Python gateway sits in front of HAPI. Reasons: the FHIR server stays replaceable, and the project stays in one language. Building on HAPI's interceptors (Java) was considered and is not ruled out for later. Sam's remaining worry: the amount of work, and whether building around HAPI would have saved any.
- **[P]** The engine takes its input through a fixed internal contract ("a request started or finished", "this resource changed, from this to that, by this caller"), so the gateway could later be replaced or supplemented by a HAPI interceptor without changing the engine.
- **[P]** Phase one needs three write triggers: Communication, Task, and the Encounter location entry.
- **[P]** The record has two writers: the documentation plug-in, for the simulated world, and agents, through the gateway.
- **[D] Events:** our own event stream, carrying FHIR resources. FHIR Subscriptions are not built for the volume and detail wanted. **[P]** Agent-created Subscriptions in HAPI are blocked, since HAPI would notify agents behind the clock's back.
- **[D] Server timestamps:** HAPI stamps "last updated" in wall-clock time. Documented as a limitation for now.
- **[D] Staff rosters are in the record.** A hospital's resource scheduling system holds them; here it is treated as an extension of the EHR.
- **[D] Identity and access:** use what standards and HAPI supply and do not rebuild it. Research found HAPI has interceptors for access rules, search narrowing, and a standard audit trail, but no login or token service; an identity provider such as Keycloak is needed for that.
- **[D] Extensions are fine, even good, if documented.** The project must document how FHIR works in the simulator in a form agents can consume, with special attention to how agents interact and to every variation from the FHIR standard. All external interfaces need documenting.
- **[D]** That documentation is kept in the repository as FHIR implementation guide source if possible. It is not published as a formal guide for now.

## 5. People

- **[D]** All humans are individual actors in the simulation, whatever the overhead.
- **[P]** One kind of person for every role: an inbox, a task queue, a shift, an attention state, a response model. Behaviour is defined by role; individuals vary by a draw from a distribution, labelled as an assumption. No invented personalities.
- **[D] Location:** patients, beds, and equipment at room and bed level. A staff member's location is derived from their current task (with that patient, in that room) and is otherwise "on the unit". FHIR Location is a hierarchy, so finer detail later is a data change.
- **[D] The hospital runs without agents.** It does not need to do a good job: on its own it should have problems that agents can address, and those problems must reflect reality.
- **[D] Problems come from causes, not from drawn delays.** A discharge is never "delayed by N hours". It is late because a sign-off did not come in, the drugs were not delivered, transport was booked late. Each step is done by a particular person or service with its own queue and shift, and the delay is whatever the chain produces.
- **[P]** Randomness enters in two places only: how long a single step takes, and events from outside (arrivals, clinical need, sick calls, equipment failure). Areas not yet modelled causally use a drawn placeholder, marked in the register as "not yet addressable".
- **[P]** Build order for staff behaviour: simple rules first, then human limits (batched rounds, periodic board checks, interruptions, variable response times).
- **[D] Tuning is adjusting parameters and settings** until a no-agent run sits near the national figures. **The first judge can be one that helps tune the simulator,** comparing a no-agent run with the register. It does not have to be built first.
- **[D]** The order in which problem areas are built does not need deciding yet. The groundwork comes first; "emergency department first" is enough to prove it against.

## 6. How agents interact with the world

- **[D]** An agent can reach a person at any time, for example to ask a nurse whether they can switch floors or to ask a doctor for a sign-off. This happens within work started by an event that woke the agent, such as a discharge or overcrowding.
- **[D]** "Propose at any time" is in phase one.
- **[D]** Agents are not limited to choices a staff member already makes (follows from section 2).
- **[D]** Messages to simulated people use typed requests. The simulator may also match fixed phrasings by pattern. When it does not understand, it says so and lists what it can answer.
- **[D]** Agents act directly. Claude had proposed that every agent action be a proposal approved by the simulated person who owns the decision. Sam's answer on authority (section 2) replaced this: the simulator lets an agent act directly, subject only to EHR-style identity and access. Asking a person is available to agents, not required of them.
- **[D]** For now, simulated staff do not react when an agent does something unexpected. The one exception is when the agent tries to talk to a person: that follows the same question-and-answer logic as any other conversation.
- **[D]** That logic is deterministic: pattern matching (for example regular expressions) over a conversation tree that is not very deep.
- **[D]** MCP is dropped for now. It can return later if there is a good reason. Wrapping FHIR in tools is the agent system's job.
- **[F]** How the agent system decides when to wake agents (every state change, or a schedule), and what that costs. This is an agent-system and judge question. The simulator's part is publishing every state change as an event on named topics, and simulated-time timers.

## 7. Pluggability

- **[D]** The simulator should be built from modules so that parts can be swapped without breaking the rest. The named case: the logic that answers agents' messages, where a model could be swapped in later.
- **[D]** The consequence model is pluggable (section 9).
- **[D] Four layers,** each using only those beneath it. Sam reviewed the breakdown and likes it.
  - **Kernel** (knows nothing about hospitals): clock, randomness, truth store, recorder.
  - **World:** general capabilities only: facility, people, patients, work, demand, placement and booking, disruptions. Modules talk through events, not direct calls.
  - **Behaviour plug-ins:** arrivals, clinical course, staff rules, response, conversation, documentation, consequences, charting, clock pacing, access. Each has a simplest-possible default.
  - **Interfaces:** world face (FHIR), control face (clock, timers, operator), observer face (run log, truth).
- **[D]** Modules are packages in one engine process, not separate services. Revisit if performance requires.
- **[P]** No numbers in code: a run is a hospital definition, parameters, chosen behaviours, disruptions, and a seed. Every plug-in has a contract test.
- **[D] The architecture document describes what is built and how it functions,** not the order of building or how today's code is migrated. It is focused on the simulator's infrastructure. Order and migration live in `PLAN_NOTES.md`.
- **[D] The engine does not care what kind of unit it is running.** No engine code names an emergency department, an operating room, or any other unit or service. Units and services are content: a ward is described, not programmed, so new wards can be added easily. The world layer offers general capabilities only (work, facility, people, patients, demand, placement and booking, disruptions).
- **[D] Content packs may carry code.** Where description is not enough, a pack includes its own plug-in implementations. That code lives with the content, never in the engine.
- **[P]** Journeys ask for services, not units; the hospital definition decides which unit answers. A stand-in unit (a stub) answers a service after a drawn time and is marked "not addressable".
- **[D] Implementation choices** (Sam accepted the architecture draft's recommendations, 8 December):
  1. Scheduler: keep SimPy's event queue; write world logic as callbacks with explicit state, so snapshots work.
  2. Snapshots: explicit serialisation of each entity type.
  3. Run log: files per run in a portable bundle; Postgres keeps only the list of runs.
  4. Chains: our own data format, kept close to BPMN's ideas so chains can be exported as diagrams.
  5. Event envelope: the CloudEvents standard.
  6. Event stream as a reporter of work in flight: experiment before deciding.
  7. OpenTelemetry: used to link agent traces to the run log and for the simulator's own health; the run log stays our own.
- **[P]** Chains say what work exists (content); staff rules say who takes it and when (plug-in); parameters say how long (data). Shared services are units without beds, using the same step machinery.

## 8. Hidden truth

- **[D]** Yes. The world holds facts the record does not show. Undocumented things are part of why agents are needed and not just automation.
- **[P]** Simulated people and devices write the record as they document, with delay, omission, and error.
- **[P]** Kinds, in build order: stale record; wrong record; unrecorded facts held by people; undocumented local practice.
- **[P]** Divergence rates are assumptions in the register, exposed as settings, with a level zero where the record is always true.
- **[P]** A strict wall: agents see only the record and what people tell them. The operator, UI, and judge can see the truth.

## 9. Consequences of delay

- **[D]** Level A+ for now: delay has operational consequences only, where the link is mechanical and makes no clinical claim. Examples: a discharge that misses the afternoon cut-off happens tomorrow; a patient who waits too long in the emergency department leaves without being seen; a case that is not ready for its slot is cancelled and rebooked. The simulator also records when each time-critical step happened; comparing that with a target is the judge's job.
- **[D]** Each patient's clinical course (length of stay, need for intensive care, destination) is drawn at arrival and does not respond to delay.
- **[D]** The consequence model is a pluggable part with a hook for level B in future.
- **[F]** Level B: delay raises clinical risk for a few conditions, such as late antibiotics in sepsis or late surgery for hip fracture. It needs a focused research task first. The risk curves would be our assumptions, so any outcome result would be conditional on them.
- **[P]** Each patient has their own random stream, so the same patient has the same "luck" in two runs being compared. Operational curves, such as how the chance of leaving rises with the wait, go in the register.

## 10. Scope

- **[D]** Emergency department first, then outward.
- **[D]** Units: emergency department, operating rooms, post-operative unit, inpatient ward, ambulatory clinic, plus a small intensive care unit.
- **[D]** Runs of two to four simulated weeks to start, with the length adjustable later.
- **[P]** Runs start from a hospital that is already full.
- **[D]** Target setting: adult general acute-care community hospital, roughly 150 to 400 beds, United States data first, 2015 or later.
- **[A]** Nine researched journeys in detail, plus background patients with an acuity level and a length of stay.
- **[A]** One hospital of about 200 beds, defined in data and not in code.
- **[D] A pump is a device.** Channels are not modelled. The register row "pumps per bed" means whole devices per staffed bed; sources that count channels are set aside. A patient on several infusions needs several pumps. If channels ever matter, FHIR lets a device have child devices.
- **[A]** Scenario packs become scripted disruptions laid over the running world.
- **[A]** The existing UI keeps working; new views wait until the world model is solid.
- **[A]** Surgery, recovery, and transport values stay assumptions until restricted datasets arrive; the plan does not wait for them.
- **[A]** The plan follows the style of WardSim's current development plan and lives in the WardSim repository.

## 11. Open items

1. **Sam's review of the architecture draft** beyond the choices above.
2. **EHR-style access control:** how much in the first version. The mechanism is identified (section 4); the depth is not decided.
3. **Dataset applications** (PhysioNet credentialing, the MOVER agreement, a contact for the national surgical quality file) and whether to start them now.

## 12. Research position

- Parameter register, second version: 82 parameters; 15 high confidence, 12 medium, 23 low, 32 assumed. Emergency department values are the strongest, computed from the 2022 national survey file.
- Closest prior work: the Clinical Environment Simulator (Nature Medicine, 2026). It is built. From a later paper's description: one emergency department shift, one model acting as the physician, five-minute turns, durations from physician consensus, a model generating patient state, and a model as judge. Our plan differs on each point. The paper itself has not been read.
- EDSim is the nearest working open code; its per-acuity stage-time structure is a useful template.

## 13. Where things are

- Research: `research/` in this folder (parameter register, dictionary, derived tables, prior-art notes). The full research, including the first pass, raw inputs, and analysis scripts, is in the separate Agentic-Healthcare project folder.
- WardSim: local clone at `DEV/my_proj/WardSim`, version 0.5.1 in progress, `v0.5.0` tagged.
- FHIR mapping and HAPI findings: `FHIR_COVERAGE.md`.
- Architecture: `ARCHITECTURE.md` (draft 5; see §15.17 and §16).
- Plan notes: `PLAN_NOTES.md`.
- **[D] The simulator work moves to the WardSim repository** (8 December). The documents are copied to `docs/` there, and the development plan is written in a Claude Code session in that repository. This project returns to the wider question: the agent system, the judge, the white paper.
- Earlier design discussion of the agent system: `Tech Components - Discussion Notes.md`, `Working Model Snapshot.md`.

---

## 14. Decisions taken while writing the development plan (Sam, 8 December 2026)

Taken in the WardSim repository session that produced
[`DEVELOPMENT_PLAN_PART1.md`](./history/plans/DEVELOPMENT_PLAN_PART1.md). Each closes a question that plan needed an answer
to; the numbering matches that document's §2.

1. **[D] Migration: parallel build, then one retirement phase.** The new packages are built
   alongside `wardsim_sim`; v0.5 keeps running and `make ci` stays green throughout; a single late
   phase (H22) deletes the old path once the new one carries a real run with agents reading, acting
   and talking.
2. **[D] The gateway refuses on FHIR validity only.** Malformed or invalid writes are refused;
   anything structurally valid is stored, and the world's consequences are the agent's only
   feedback. **No domain validation in the simulator.** This deliberately gives up the explanatory
   rejections today's built-in command handlers produce (OR overlap, slot busy, surgical deadline).
   It follows from §2: the simulator does not restrict agents' decisions and does not judge.
3. **[D] The existing UI is not a priority.** Keep what is cheap to keep — run controls, clock,
   event timeline, the FHIR browser. Let the operating-room views, the metrics bar, the scorecard
   comparison and the scenario picker go, rather than porting them. New views are not in the plan.
   This replaces §10's **[A]** "the existing UI keeps working", which could not hold literally.
4. **[D] The depth of access control is deferred** (closes nothing of open item 2; moves it). Every
   phase before it assumes only that a caller presents an identity and that the identity is
   recorded against every read and write. The depth is decided once the world model is real. The
   seam is the Access plug-in and the recorded identity.
5. **[D] Of the research, only the analysis scripts come into the repository.** They take a raw
   input path on the command line and write only to `working/`, which is gitignored. **No raw data
   files are committed** — the HCUP, PhysioNet and MOVER agreements forbid redistribution. Each
   derived table carries a note naming its source, its licence or agreement, and how to re-download
   it.
6. **[D] The dataset applications wait for the operating-room work** (defers open item 3). To be
   raised again then. Surgery, recovery and transport values stay labelled assumptions until it
   matters. The general rule Sam gave: **no unit's specifics may affect the core simulator build.**
7. **[D] Starting from a full hospital gets its own phase, as a warm-up run producing a snapshot**
   (H19). This confirms §10's **[P]**. A no-agent run from empty brings the hospital to a normal
   busy state and saves a snapshot that later runs load, so occupancy, queue depths and in-flight
   work are consistent with each other from the first simulated minute.
8. **[D] Calibration is external, with the judge. The simulator holds no notion of what a national
   figure is.** The plan makes a best guess at parameters from the register and emits neutral
   measures; a judge then compares a no-agent run with the register and the parameters are tuned.
   There is no calibration command, no register comparison and no target anywhere inside the
   simulator. This sharpens §2 and §12, and requires two edits to `ARCHITECTURE.md`: drop the
   "Calibration check" row from §15, and rewrite §12's calibration paragraphs to name calibration
   as external.

**Later the same day, on how the work is done:**

9. **[D] Never commit or push without Sam's explicit approval.** Staging with `git add` is expected
   and encouraged — work is left staged for him to review. Merging a phase branch to `main` is also
   a commit and also needs approval. This replaces `CLAUDE.md`'s "commit and push regularly — after
   each meaningful sub-deliverable" line, which has been rewritten to match.
10. **[D] Build straight through; do not stop for small incremental reviews.** In Sam's words: "I
    have had problems in the past where the model builds a small amount of code, then asks for a
    review, and then builds another small amount of code. While I appreciate the idea that
    incremental building is good, this is not how I want to work." The development plan's phases
    are a **build order, not a schedule of review gates**, and each phase's acceptance list is a
    self-check to run and record. Stop only for a real blocker — the four kinds are enumerated in
    `DEVELOPMENT_PLAN_PART1.md` §0 — the clearest being a finding from an early check that contradicts a
    decision already recorded here, since Sam owns the architecture.
11. **[D] When a question comes up mid-build, assume, log it, and raise it at the review.** Take
    the most defensible answer, append it here with an **[A]** mark and the reasoning, add a row to
    `ASSUMPTIONS.md`, and carry on. The full list is presented at the review so Sam can see what
    was decided on his behalf and reverse any of it before it reaches history. Where an assumption
    would be expensive to unwind, prefer putting it behind a plug-in seam or a setting so the other
    answer stays a configuration change.

---

## 15. Content packages (Sam, 9 December 2026)

12. **[D] A run is defined by separable content packages plus a seed.** Sam: a hospital can be seen
    as a collection of wards and services with varying amounts of resource, so bundle a hospital's
    configuration — its settings and any custom code for its wards and services — into a package;
    put the patients and their cases in a second package; point the simulator at both plus a random
    number generator, with or without a seed, and let it play out.
13. **[P] Three packages, not two, bound by a run manifest** (Claude's answer to Sam's question of
    whether two packages and a seed capture everything). **Hospital** — what the building is and
    what it has. **Population** — who comes through the door and what they need. **Behaviour** —
    how realistically the people in it work and document. The **run manifest** names one of each
    plus the seed, the length, the start date, any disruption scripts, and the starting snapshot.
    Behaviour is separate because the human-factors numbers are about people in general rather than
    about this hospital or these patients; because the architecture already treats them as plug-ins
    rather than content; and because it is the sharpest experimental axis there is.
14. **[P] The service vocabulary is shared and owned by neither** hospital nor population. A
    population declares the services it requires, a hospital declares those it offers, and loading
    checks the second covers the first, putting a stand-in behind any gap. Two packages cannot agree
    on a vocabulary one of them owns.
15. **[P] A parameter may be set by exactly one package.** Two setting the same row is a validation
    error. A run manifest may override any row, and the override is recorded with the value it
    replaced. Register rows that fit in no package — length of stay, boarding time, leaving without
    being seen, discharge before noon, on-time starts — are **outcomes a run produces**, not inputs,
    which is consistent with decision 8.
16. **[P] A seed is optional to supply, never optional to have.** An unseeded run draws one and
    records it in the manifest copy written to the run bundle, so every run stays replayable after
    the fact. Each package's id, version and content hash are recorded too, and a replay or snapshot
    load against a changed package is refused rather than silently run.
17. **[D] The architecture document is updated as these decisions land.** Sam, 9 December: a change
    like this "might also mean updating the architecture document". `ARCHITECTURE.md` went to
    **draft 4** — §7.2 and §7.4 rewritten around packages, §11 rewritten around the run manifest,
    §15 gaining a package-separability test, and the two calibration edits from decision 8 applied
    (§12 rewritten as external, the calibration-check row dropped from §15). This supersedes the
    earlier plan of leaving those as recommendations in H0 for Sam to apply himself.

---

## 16. Changes after the review of the package design (9 December 2026)

An independent review of §15 assigned all 82 register rows to a package and tested the design
against the nine design rules. The three-package shape of §15.13 stood. The lines below are what
changed. **All are [P]: proposed by Claude, applied to `ARCHITECTURE.md` (draft 5) and
`DEVELOPMENT_PLAN_PART1.md` §5 at Sam's request, and not yet confirmed by him line by line.** None touches
a **[D]** line.

18. **[P] Three shared vocabularies, not one** (extends §15.14). Services, **patient needs** and
    **roles**, each versioned and owned by no package. A population draws needs and a hospital's
    chains read them; a hospital staffs roles and a behaviour package keys its parameters by them.
    Without the needs vocabulary, the first chain gateway that branches on "admit" or a triage level
    puts a field named for one unit into the engine.
19. **[P] Model parameters are separate from register rows** (replaces §15.15). A register row is a
    measured quantity; a model parameter is something the engine draws from. Each parameter has a
    general kind, and **the kind fixes which package may carry it**, so no precedence rule between
    packages is needed. Each register row has one role: input, stand-in input, comparison figure, or
    not modelled. Of the 82 rows: 22 are clean inputs, 9 are journey rows that must be split first,
    11 are stand-in inputs, 24 are comparison figures, 9 needed a ruling, 7 are not modelled or have
    no home. The table is in `DEVELOPMENT_PLAN_PART1.md` §5.3.
20. **[P] Rulings on the contested rows.** Length of stay, recovery stay and case duration are
    **population** inputs, as the medically necessary time; the measured admission-to-discharge
    figure is a comparison figure, since loading it and adding emergent delay counts the delay
    twice. `unplanned_absence_rate` is hospital. Interruption rates are behaviour, as a background
    rate only. `cases_per_room_day` is a comparison figure, not a hospital input. Readmission is not
    produced by a run and is not modelled. The curve of leaving against the wait is patient
    behaviour, carried by the population, and needs a register row it does not yet have.
21. **[P] The behaviour package is kept for one reason and its boundary restated** (amends §15.13).
    The reason is the experimental axis. "About people in general" is withdrawn: the figures differ
    by role and local practice, so a behaviour package declares the role vocabulary it is written
    against. **Any package may contribute implementations; the behaviour package binds them.** It
    binds staff rules, response, conversation, documentation and charting, and sets the consequence
    level. Arrivals and clinical course are bound by the population package; clock pacing and access
    are run-manifest settings.
22. **[P] Stand-ins are explicit.** A hospital package declares each stand-in with its drawn time.
    Loading refuses a gap and never invents a stand-in, because the invented one needs a number no
    package owns.
23. **[P] Volume belongs to the population.** The register holds arrival shares and no absolute
    level. The population states the level and the size of catchment it is written for.
24. **[P] Packages may extend one another; the resolved parameter set identifies a run** (amends
    §15.15–16). A manifest may still override any parameter, recorded. The resolved set, after
    extension and override, is written to the bundle with its own hash. The content hash is a
    package's identity; a version is a label.
25. **[P] Draws are named, not sequential.** Within a patient's stream each draw is keyed by what it
    is for, so "same luck" survives a change in the order of that patient's steps — which an agent
    acting, or a differently laid out hospital, will cause.
26. **[P] Snapshot compatibility is by package** (replaces the last sentence of §15.16). A changed
    hospital package or vocabulary version: refused. A changed population: allowed and recorded,
    because patients in the building carry their whole drawn course and the population governs only
    who arrives next. A changed behaviour: allowed and recorded, dropping saved state of any plug-in
    whose implementation changed. The warm-up runs for a stated length; the engine tests for no
    level of occupancy.
27. **[P] A surge within a run is a disruption script; a lasting change of case mix is a population
    package.** The documents had used "surge" for both.
28. **[P] Shared measures are defined between named points in the vocabularies,** so they mean the
    same thing in two hospitals. Unit definitions may add their own.
29. **[P] A target used by simulated staff takes one form only:** a time limit on a step, with an
    alternative path, in a unit definition. This is offered as the explicit distinction the open
    wording question between §2 and §14.8 asks for; that question is still Sam's.
30. **[P] No archive format.** `wardsim content pack` and `unpack` are dropped. Extension and
    overrides are built in H18 against real content rather than in H8.
31. **[P] The cost is stated.** Calibration is joint — a population tuned against one hospital is
    uncalibrated against another. The vocabularies become the central coupling. Adding a unit is
    coordinated edits across the vocabularies and packages; what holds is that none of it touches
    the engine.

---

## 17. How the plan is run: one review at the end (Sam, 9 December 2026)

Sam asked for the plan to be shaped so that it cannot be worked as a series of small steps with a
review after each, and answered three questions. These sharpen §14.9–§14.11 and, where they differ,
replace them.

32. **[D] One review, after H26.** The whole plan, H0 to H26, is built straight through and handed
    over as one change set. No review after a phase, a Part or a milestone. Sam chose this over
    three reviews or two.
33. **[D] Local checkpoint commits are allowed; nothing leaves the machine.** One branch for the
    whole plan, `full-hospital-expansion`, with a local commit after each phase passes its
    self-checks. **Never push, never merge to `main`, never tag** without Sam's explicit approval.
    This replaces §14.9's "never commit", which could not hold alongside a run of 27 phases: with
    no commits there is no history to review and no checkpoint to fall back to. It also sets aside
    the branch-per-phase convention for this plan.
34. **[D] An early-check finding against a recorded decision is not a stop.** Take the fallback the
    phase names in advance, keep the original behind a seam, log it flagged "contradicts a
    decision", put it first in the review, and carry on. Stop only if no workable fallback exists.
    This replaces the first of §14.10's blockers.
35. **[A] The only reasons to stop early** are something unsafe, outward-facing or irreversible, or
    no workable path at all. A failed acceptance check, a missing credential, deferred scope and
    infrastructure trouble are each logged and worked around (`DEVELOPMENT_PLAN_PART1.md` §0.4).
36. **[A] Three files carry the run:** `PROGRESS.md` (per-phase status, so a new session resumes
    without asking), `ASSUMPTIONS.md`, and `REVIEW_PART1.md`, written at the end as the hand-over.
37. **[A] Fallbacks named in advance for H1.** If one FHIR batch per simulated instant is too slow,
    record changes are buffered and flushed before any event is published to agents and before any
    gateway request is served — which keeps the purpose of §4's decision (agents never see a record
    that lags for technical reasons) while changing how often HAPI is written to. If the proxy
    cannot capture changes to the three trigger resources, change capture moves to a HAPI
    interceptor behind the same internal contract (§4 already leaves that open).

---

## 18. Readiness review before development (9 December 2026)

A last read of `ARCHITECTURE.md` and `DEVELOPMENT_PLAN_PART1.md` end to end, with the toolchain checked.
Baseline `make ci` was green on `full-hospital-expansion`. These gaps were closed in the plan; all
are **[A]**.

38. **[A] One setting selects which engine the engine service hosts** (H3). Without it the v0.5
    engine and the new one would both answer the same control subjects during the parallel build.
    v0.5 is the default until H22 removes it.
39. **[A] Plug-in interfaces depend only on the kernel and plain data; the world calls them by
    inversion** (H7). This reconciles "plug-ins sit above the world" with the fact that world
    modules call plug-ins, and avoids an import cycle.
40. **[A] A patient's stable identity is the population package, the demand source and an ordinal**
    (H12). It must not come from the hospital, or the same population would not give the same
    patients to two hospitals.
41. **[A] H9 is built against a minimal worker and place,** since people and places arrive in H10
    and H11; checks that need real staff are re-run at H11.
42. **[A] The container build is wired to the new packages in H0,** not left until deployment.
43. **[A] The analysis scripts and raw inputs are on this machine,** at
    `~/DEV/my_proj/Agentic-Healthcare/research/pass2/` (`analysis/` and `tables/_inputs/`). H0 reads
    them there and copies only the scripts.
44. **[O] Before the branch is ever pushed, the derived tables under `research/` need checking
    against the data agreements** (HCUP in particular restricts publishing small cells). A local
    commit is unaffected.

---

## 19. Assumptions taken during the build

Each is also a row in `ASSUMPTIONS.md`, which carries the reasoning and what changes if it is wrong.

**H0 (9 December 2026)**

45. **[A]** Only the four research scripts that derive a table from raw data come into the
    repository; the six editorial assemblers and quote checkers stay in the research project.
46. **[A]** Run manifests live in `content/runs/`.
47. **[A]** The register gains `lwbs_wait_curve`, an assumed curve of leaving against the wait, with
    no source. It is the input H21 needs; `lwbs_rate` is its comparison figure.
48. **[A]** The research scripts use a separate, non-default `research` dependency group, and refuse
    to write anywhere but under `working/`.
49. **[A]** The engine service declares the four new engine packages as dependencies, so its image
    carries them.
50. **[A]** §18.44 is largely answered: the derived tables come from a public-use file, a public
    API, a public table and hand transcriptions of published documents. No licensed record-level
    data was used. Sam still confirms before any push.

**H1 (9 December 2026)** — findings in `findings/`. No fallback taken; no decision contradicted.

51. **[A]** One FHIR batch per simulated instant is viable and stays the design (§4 [D] confirmed
    by measurement). Bundles are merged to one write per resource, capped at about 50 entries, and
    sent side by side when an instant needs several.
52. **[A]** A setting, default off, lets a no-agent run skip HAPI and load the record into it when
    first needed. Flagged for the review because it qualifies "the record is always in HAPI".
53. **[A]** The gateway stays a Python proxy (§4 [D] confirmed). It refuses conditional delete,
    cascading delete, Subscriptions, administrative operations, non-transaction bundles at the
    base, XML Patch, asynchronous requests and method overrides, and any write form not on its
    tested list.
54. **[A]** "Nothing changed" is detected by comparing HAPI's version with the record view's.
55. **[A]** The step vocabulary gains seven general additions (holds; state on places and
    equipment; booking-bound people; deadline anchors; slot ownership and release; chains for a
    place; the gap-between-uses measure and measure filters). No pack code is needed for an
    operating room.
56. **[A]** A person held in a case past the end of their shift stays until released; the overrun
    is recorded.

**H2 (9 December 2026)**

57. **[A]** Publishing something agents can observe starts a tail, as the end of the last lease
    does. A setting; off for runs with no agents. Extends §3's tail to a second trigger.
58. **[A]** After a maximum hold, the clock advances at least one instant before holding again.
59. **[A]** Future events are stored as data (a kind and a payload) so the queue can be snapshotted.
60. **[A]** Simulated time is seconds since the start of the run.

**H3 (9 December 2026)**

61. **[A]** The new engine's service code is a fifth package, `services/sim-engine/wardsim_engine/`.
62. **[A]** Identities come from a configured token table. With none configured, every caller is
    the operator — the development default that keeps the existing UI working.
63. **[A]** The v0.5 control calls keep working against the new engine where they have a meaning
    (`start`, `set_factor`); `step` and `select_scenario` answer "not supported".
64. **[A]** The control-face clock reading is at `GET /api/sim/clock/reading`.
65. **[A]** Work may be reported as soon as a run has been created, before it starts.

**H4 (9 December 2026)**

66. **[D] Assume infrastructure performs acceptably and get on with development.** Sam, 9 December,
    mid-build: "You are spending a lot of time running tests. Would it be better to assume that
    HAPI will perform acceptably and go ahead with development?" From here on there are no live
    measurements or stand-up-a-server experiments unless something actually fails. Unit tests and
    `make ci` stay.
67. **[A]** Choice 6 is closed as **not adopted for now**, without the experiment. The explicit
    work-started and work-finished calls stand; the clock's in-flight probe is the seam if it is
    reopened.

**H5 (9 December 2026)**

68. **[A]** A named draw is the run seed plus a SHA-256 digest of its key. There is no call that
    returns "the next number".
69. **[A]** Stored entities are immutable (frozen dataclasses) holding plain data only; an update
    stores a changed copy.

**H6 (9 December 2026)**

70. **[A]** The new engine keeps its own one-table run list; the v0.5 tables go with v0.5 in H22.
71. **[A]** The run log is NDJSON; Parquet is written beside it when pyarrow is installed. DuckDB is
    not adopted until something queries a bundle.
72. **[A]** Two runs of one manifest must agree on every log entry except wall-clock time and the
    clock entries marked wall-dependent.
73. **[A]** A truth change is always internal. Run bundles go under `working/runs/`.

**H7 (9 December 2026)**

74. **[A]** A package's own plug-in code joins the registry through a named registration function;
    installed packages through the `wardsim.plugins` entry-point group.
75. **[A]** The default staff rule supplies the simplest named ordering rules itself.

**H8 (9 December 2026)**

76. **[A]** Named points are a fourth shared vocabulary.
77. **[A]** A duration that belongs to the patient is a need of type `duration`, drawn by the
    population and referred to by a chain as `need:<code>`.
78. **[A]** The parameter kinds and which package carries each are fixed in one table
    (`wardsim_content.schema.OWNERSHIP`).
79. **[A]** Content files are YAML with snake_case keys; unknown keys are refused.
80. **[A]** A hospital must offer, or declare a stand-in for, every service its own chains ask for.

**H9–H12 (9 December 2026)**

81. **[A] — against §7 [D], flagged for the review.** The world is one `World` class with a section
    per capability rather than modules that talk only through events. State is in the truth store
    and scheduling is by events; the sections call each other directly.
82. **[A]** A step is taken on only when everything it needs is there at once.
83. **[A]** The journey moves a patient from service to service; a chain's "asks for" is for
    services the work needs; a unit definition says when a chain covers several services.
84. **[A]** Of several units offering a service, the least busy answers.
85. **[A]** Urgency is the order in which the needs vocabulary lists a need's values.
86. **[A]** Per-person variation is a behaviour setting; absent, everyone is alike.

**H13 (9 December 2026)**

87. **[A]** Truth-into-record is a fifth library, `engine/wardsim_record`.
88. **[A]** The engine maps to FHIR only what is the same for every unit; what a step writes is a
    template in content.
89. **[A] — flagged for the review.** Rosters are in the record as each person's PractitionerRole
    with available hours and an absence flag, not as a Schedule and Slots per person.
90. **[A]** A place's or device's content-defined state is an extension; our own codes live under
    `http://wardsim.dev/fhir/`.

**H14 (9 December 2026)**

91. **[A]** The CloudEvents envelope is modelled directly as a contract; no package is adopted.
92. **[A]** Bus subjects are `wardsim.event.record.<ResourceType>.<created|updated>.<unit>` and
    `wardsim.event.timer.<topic>`.
93. **[A]** The v0.5 event contract stays until H22; a timer firing is an observable log entry.

**H15 (9 December 2026)**

94. **[A]** An agent's Task has an effect when its code names a service; it then starts that
    service's work like any request. Anything nothing can act on is stored with no effect.
95. **[A]** The engine answers the gateway only once the instant its reaction ran in has settled.
96. **[A]** With no engine answering, the gateway is a plain proxy. Only `$validate` may be invoked
    with a write method.

**H16 (9 December 2026)**

97. **[A]** Measures are computed from the run log, on request and once into the bundle at the end.
98. **[A] — flagged for the review.** OpenTelemetry trace IDs are recorded; the simulator's health
    is served by the observer face and not yet exported through OpenTelemetry (Choice 7 c).

**H17 (9 December 2026)**

99. **[A]** A replay reproduces the **world log** exactly — truth, record, agent writes, timers,
    disruptions, messages — and not the entries about real time, which it has no reason to have.
100. **[A]** A logged action is put back when the replay's world log reaches the point the
     original's had reached when it arrived. A replay is a new bundle; changed content is refused.

**H18 (9 December 2026)**

101. **[A]** The reference population is 110 adult emergency arrivals a day, stated in the
     population package. Everyone outside the seven researched conditions is a background journey
     by triage level.
102. **[A]** A patient's willingness to wait is a need the population draws, standing in for the
     register's curve until H21.
103. **[A]** Nursing care and observation are separate steps; only the first holds a nurse.
104. **[A]** Assumed step durations are **not fitted** to the register's length-of-stay figures. A
     no-agent run is quicker than the national figures and is recorded as such.
105. **[A] — flagged for the review.** H18 changed the engine: conditional steps, a unit taking
     only some patients, waiting for an earlier request, and two more truth-store indexes. Each is
     general and tested with invented names; the content commit itself touches no engine file.
     The plan's acceptance ("touches no file under `engine/`") is met only in that narrower form.
106. **[A]** An extension replaces whole unit definitions; it does not merge inside one.

**H19 (9 December 2026)**

107. **[A]** A snapshot is a named file, and every run that starts from one keeps a copy in its
     own bundle with a `startedFrom` record. A snapshot's identity leaves out which run made it.
108. **[A]** A run from a snapshot may have its own seed, starts at exactly the calendar moment
     the snapshot was taken, and carries simulated time on from it.
109. **[A]** A warm-up writes to no record server; the run that follows sends the whole record.
110. **[A]** While wards are stand-ins, "bed occupancy" is read as treatment-space occupancy.
111. **[A]** A seed given with a run request replaces the manifest's.

**H20 (9 December 2026)**

112. **[A]** Four declared purposes in our own code system; free text is matched against fixed
     phrasings from content, with nothing fuzzy.
113. **[A]** A person answers from first-hand knowledge — the truth of what their unit's catalogue
     lets their role speak about — never from the record.
114. **[A]** A reply is a Communication written when it is given, not through the documentation
     plug-in. A check and a sign-off are answered but have no effect on the world yet.
115. **[A]** The generated catalogue is committed in each hospital package and tested for staleness.

**H21 (9 December 2026)**

116. **[A]** A patient's chance of giving up a wait is a need of type *hazard*: supplied by the
     population, stored on the patient, named by the chain. Looked at once an hour.
117. **[A]** The waits for triage and for a bay can both end in leaving; the hours start again at
     the second.
118. **[A]** Level B's hook is a change to the patient's needs carried by a consequence. Unused.
119. **[A]** A time limit on a wait for a stand-in is refused by the content checks.

**H22 (9 December 2026)**

120. **[A]** The v0.5 engine, its contracts, MCP, the scenario packs and the scenario skill are
     removed; `v0.5.0` preserves them. The contracts package keeps only the run lifecycle and the
     CloudEvents envelope.
121. **[A]** The open events read path shows observable entries only. *(A leak, now closed.)*
122. **[A] — flagged for the review.** The UI was rebuilt to compile and pass its tests against
     the new API, and was not exercised against a live stack.

**H23 (9 December 2026)**

123. **[A]** Human limits: staff look for work every so often at moments of their own; a
     background rate of interruptions stretches interruptible steps. A 10-minute look and a
     one-minute interruption are assumptions; the rates are the register's.
124. **[A]** Plug-ins read their numbers from the run's parameters, handed to them once. A
     behaviour package binds the implementation and carries the values.

**H24 (9 December 2026)**

125. **[A]** The record lags by delay only: changes may be written late, new things never, and
     writes about one thing always land in order. Level zero is a share of zero.
126. **[A] — against a plan task.** A person's knowledge of what the record has not caught up
     with is derived from the truth of their own unit (H20), not stored on the person.
127. **[A]** Staff with human limits go by the record for work that needs a place in a state;
     the log notes when that passes over work the truth would allow.
128. **[A]** The truth-against-record view is on the observer face only.

**H25 (9 December 2026)**

129. **[A]** SUSHI is Apache-2.0 and is adopted for the guide's Shorthand (`make ig`).
130. **[A] — flagged for the review.** The Shorthand was not compiled and nothing was validated
     against compiled profiles: running SUSHI was refused in the session. Structural validation
     against the FHIR R4B models stands in.
131. **[A]** The guide is kept true by tests: its examples are run, its refusals and extensions
     are checked against the code, and its API reference is generated.

**H26 (9 December 2026)**

132. **[A] — flagged for the review.** The soak and the scripted-agent test run in one process;
     nothing was run against a live stack or a cluster.
133. **[A]** Content is mounted into the engine; run bundles and snapshots are on a working
     volume; the identity provider is Keycloak, present and unused.

**After H26 — the first live run (9 December 2026)**

134. **[A]** Several transactions of one instant are written to a FHIR server with what is
     referred to first; only resources that do not refer to each other go side by side.
135. **[A]** A run that cannot be created leaves the engine idle. Service images carry no
     development tools and start without the network.

**The research tables (9 December 2026)**

136. **[D]** §14.5 stands as written: **no derived table is committed.** They had been, by
     mistake, since H0; they were removed from the branch and from its history before any push.
     This closes §18.44 and supersedes §19.50. The scripts write them under `working/`.

---

## 20. The viewer and part 2 of the plan (Sam, 10 December 2026)

Taken while designing the viewer and before writing `DEVELOPMENT_PLAN_PART2.md`. All **[D]**:
Sam's decisions.

137. **[D]** Part 2 covers the viewer **and** every item in `CHANGES_NEEDED.md`, with the
     modelling changes first.
138. **[D]** **The FHIR record is the one place for descriptive data.** Use FHIR wherever it makes
     sense; do not repeat in the model what a FHIR resource holds unless there is a real need.
     `CHANGES_NEEDED.md` §0 and rule 4 of the part 2 plan say how this is applied.
139. **[D]** A patient's name, birth date and record number are in the `Patient` resource **only**.
     The truth does not carry them. A patient who has arrived and is not yet registered has no
     name anywhere, and the viewer says so.
140. **[D]** Part 2 runs under the same rules as part 1 (§14, §17) on the same branch,
     `full-hospital-expansion`, with one review at its end.
141. **[D]** The viewer has both a board and tables. (`VIEWER_DESIGN.md` §12.1)
142. **[D]** The board is schematic only. The layout file is shaped so coordinates could be added
     later. (§12.2)
143. **[D]** The replay index lives in the run bundle, as a `view/` folder that can be rebuilt
     from the log. (§12.3)
144. **[D]** Events that agents receive name the agent write that caused them. (§12.4)
145. **[D]** Outside markers arrive by `setMarkers` from an embedding page **and** from a sidecar
     file the viewer can be pointed at. WardSim stores none. (§12.5)
146. **[D]** The timeline has a wall-clock axis when agents are shown. (§12.6)
147. **[D]** The viewer replaces the current dashboard once live viewing works. Until then it is
     a page beside it. (§12.7)
148. **[D]** Within the viewer: the player, then seeing more, then the Record lens, then live.
     (§12.8)

Also Sam's, from the mock-up reviews, and recorded in `VIEWER_DESIGN.md`: the detail panel shows
whatever is selected and never something else; a trail in the panel is the way back; patients,
staff and devices each have a record page on one layout; agents and the judge stay outside the
simulator.

## 21. Assumptions taken during part 2 of the build

Numbered on from §20. Each is also a row of `ASSUMPTIONS.md`.

149. **[A]** *(H27)* Finished things are retired through the truth store's one door, as removals
     with the actor `retire`, scheduled as an event at the end of the moment. Not a silent drop
     outside the door: the log then says when each thing left memory, a snapshot needs nothing
     special, and the view index (H45) can tell "left the building" from the log alone. The cost
     is a removal entry for each retired entity, a few per cent of a log. *If wrong:* a store
     method that drops without logging, and the index infers departure instead.
150. **[A]** *(H27)* A patient is retired whole, and only once departed with nothing of theirs
     open; a patient in care keeps every case, request and booking, because a step may wait on
     what they asked for. A place's finished cases and done requests leave once none of its cases
     is running. *If wrong:* long inpatient stays keep their finished cases in memory until they
     leave — a few entities a day each — and finer retirement would need each wait to read its
     own requests rather than all of a subject's.
151. **[A]** *(H27)* Until the step that finds a patient's acuity is done, the patient counts as
     possibly the most urgent: above anyone whose acuity is known, and first come, first served
     among themselves. So triage happens in arrival order and ahead of other work for the same
     nurses. Real departments triage on arrival, usually with a nurse doing only that; here one
     role does both. *If wrong:* "unknown" counts as least urgent, or a step names its own place
     in the order; both are a change to the staff rule, not to content.
152. **[A]** *(H27)* The emergency department's wait for a bay counts its hours of possibly
     leaving from arrival (`hazard_from: point:arrived`), not from the end of triage: one wait,
     one clock, as the register's curve is from arrival. *If wrong:* remove the line; the leaving
     count falls by about one in two weeks.
153. **[A]** *(H28)* The NHAMCS figures part 2 needs (reasons for visit, age, sex) come from
     NCHS's **published** 2022 summary tables, not the public-use microdata: the raw file is not on
     this machine, and downloading it is an outward step the plan does not ask to stop for. *If
     wrong:* run the existing NHAMCS scripts on the microdata for a reason-by-triage table.
154. **[A]** *(H28)* Patients' ages are drawn from NHAMCS's bands for ages 15 and over, re-based
     to 100%; the first band is taken to start at 18, since the population is adults. *If wrong:*
     the youngest band is about a fifth too wide.
155. **[A]** *(H28)* With no published table crossing reason for visit with triage level, the
     reasons are drawn by their overall shares, the same at every level, except where a
     researched condition already gives a patient a reason. *If wrong:* abdominal and chest pain
     would lean to levels 2–3 and the remainder to 3–4.
156. **[A]** *(H29)* Patient and staff names are hand-chosen lists combined at random, not
     census or registry lists: every full name is then plainly invented, as the plan asks, and the
     lists need no licence. A record number is the source's position and the ordinal, unique by
     construction, not a random number that might collide. The `identifier` carries type `MR` and
     no `system`, because the guide's tests require every URL of ours to be defined and a
     `NamingSystem` has no `^url` in Shorthand. *If wrong:* larger public-domain name lists;
     a defined naming system.
157. **[A]** *(H31)* A patient under a caseload has one person responsible for them in the
     role, and that person does their work in the role: primary nursing. Before they hold a place
     of the caseload's kinds — at triage, say — anyone may. *If wrong:* a team model where anyone
     with room may do the step, the carer only counting against the limit.
158. **[A]** *(H31)* "Not staffed" is computed, not chosen: free places beyond the unit's spare
     caseload, the highest-numbered first, are marked. Which beds a real ward closes is a
     manager's choice the model does not make. *If wrong:* content names which beds close first.
159. **[A]** *(H31)* `call_in` shares the patients as `spread` does while it waits, and asks the
     unit's cover service once per shortfall; what answering means — a person arriving — is left
     to content and to H32's moves. *If wrong:* the rule holds patients uncovered until cover
     arrives.
160. **[A]** *(H32)* The FHIR shape of asking to move a member of staff (plan §10 item 1): a
     `Task` for the hospital's staff-move service, `for` the Practitioner, `location` the unit.
     `Task.location` is "where the task is performed", which is where they will work. The answer
     is the Task's status: `completed`, or `rejected` with a `statusReason`. *If wrong:* a
     `ServiceRequest`, or a `PractitionerRole` written by the agent; both would need a special
     case in the gateway, which this avoids.
161. **[A]** *(H32)* Someone busy, holding a case, absent or off shift is not moved; the default
     rule refuses with that reason. A move in the middle of a step would leave work half done.
     *If wrong:* a move waits until they are free, as a return home does.
162. **[A]** *(H32)* Where a person may work and where they belong are written as extensions on
     their `PractitionerRole` (`may-work-in`, `home-unit`), with `location` kept to where they
     work now. FHIR's `location` is where a role is held, not where it could be. *If wrong:* a
     second `PractitionerRole` per unit they may work in, `active` false until they are there.
163. **[A]** *(H33)* A nurse's breaks are modelled as the one break they actually get, in the middle
     of the shift, taken on 47% of shifts — not the scheduled meal and two rest breaks, which the
     sources say are seldom all taken. *If wrong:* `breaks-per-shift` 3 with shorter lengths.
164. **[A]** *(H33)* Handover pairs each free person leaving with one arriving, of the same role and
     unit, in order of their ids; someone busy at the end of their shift hands over nothing and is
     staying late. *If wrong:* a busy leaver hands over when they finish, holding an arriver idle.
165. **[A]** *(H33)* "Who has noticed" is logged for the first sighting of each piece of ready work,
     by anyone — what the viewer needs to say "ready for twelve minutes, seen by nobody". Later
     sightings by others are not logged, to keep the log from growing with every look.
166. **[A]** *(H34)* A fixed device is an `Equipment` that stands at a `Place`; needing it means
     doing the step at that place, so the place's queue is the device's queue. A borrowed device
     goes back to its owner as soon as it is let go, not kept for the next use. *If wrong:* fixed
     devices as places only; or a borrowed device kept until its owner asks for it.
167. **[A]** *(H35)* Plan §10 item 2: a device's maintenance schedule is in the truth and the roster
     (and so, from H45, the view index), not in the record; the record says only whether a device
     is usable. A fault or maintenance falling due while a device is in use waits until it is let
     go, rather than stopping the step. A device's owning unit is an extension, since
     `Device.owner` must be an Organization. *If wrong:* maintenance as `Schedule`/`Slot`
     resources; a fault that interrupts the step; an Organization per unit.
168. **[A]** *(H36)* A patient's case at a unit across the hospital is created when they set off,
     with nothing made ready, so a place can be held for them; their work and the case's `started`
     begin on arrival, so every measure means what it meant. An escort walks back after delivering.
     *If wrong:* hold the place against the request instead of a case; an escort who goes straight
     to the next job.
169. **[A]** *(H37)* The events an agent's write causes are those recorded while the write is
     applied — synchronously, in the same instant — and the record writes made then, even if sent
     at the instant's end. What follows later (a step begun an hour on) does not carry it: the
     cause chain in the log (`cause`) still links it for the observer. "Involves" is computed by
     the world, from the entity or note, as each entry is made. *If wrong:* follow `cause` chains
     for longer-range attribution on the observer face.
170. **[A]** *(H38)* "Local practice" is modelled as a unit that charts its changes only at rounds,
     keyed by unit id, so the package naming it fits one hospital. A gap or wrong entry is healed by
     the next whole write about the same thing. *If wrong:* local practice as fields a unit never
     writes; partial writes that leave a gap in place.
171. **[A] — engine change forced by content** *(H41)* Three general engine changes were needed to
     write wards and bed management: `Chain.patient_comes`, `Step.reserves` (a place held in another
     unit for a patient on their way), and a place-subject case working on its place in any unit.
     Without them a bed could not be found and held before the emergency department let the patient
     go. *If wrong:* bed management as a stand-in, as before.
172. **[A]** *(H41)* The hospital has five 32-bed wards (four medical, one surgical), a 12-bed ICU, a
     placement coordinator and two or three cleaners on each shift; ward nurses seven a shift, ICU
     nurses six. The staffing is sized to the caseload limits; the cleaners and coordinators are
     assumptions. *If wrong:* change the hospital definition; no engine change.
173. **[A]** *(H41)* A patient medically ready waits for a ward round (10:00-18:00) and then for their
     own arrangements (a drawn time, median four hours) before a nurse discharges them. The
     arrangements are the patient's world, so drawn with them (design rule 4). *If wrong:* a
     discharge-process step done by staff, which agents could speed up.
174. **[A]** *(H42)* An imaging examination does not move the patient in the model: it holds the
     imaging room, the machine and a radiographer for its time while the patient stays in their bay
     (`patient_comes: false`). The trip there and back, and the porter for it, are not modelled.
     *If wrong:* the patient travels to imaging and back with a porter, which needs a return leg the
     engine does not yet have.
175. **[A]** *(H42)* The porters are the hospital's travel escort; the emergency department no longer
     asks a separate transport service. A patient whose bed is held waits in the department, without
     their bay, until a porter is free. *If wrong:* the department keeps the bay until the porter
     comes, which needs the bay released at departure rather than at the end of the case.
176. **[A]** *(H43)* Session hours and how early a patient is asked to come belong to the unit's
     booking demand (`books.sessions`, `books.arrive_before`), not to the population: the
     package rules forbid hours and step times in a population. The population says how its
     patients keep appointments — punctuality, not coming, cancellations on the day.
177. **[A]** *(H43)* A booked patient's case begins on arrival and waits for the slot with
     `not_before: booked_start`; a booking made by hand for a named subject (part 1) still starts
     at its time. *If wrong:* a case starting at the slot loses pre-operative work done before it.
178. **[A]** *(H43)* Every slot on a list is the same length (160 minutes: the case mix's mean, a
     turnover and some slip). Lists therefore overrun more often than the register says. *If
     wrong:* book by each case's expected length — the fallback, logged in `CHANGES_NEEDED.md`.
179. **[A]** *(H43)* Only the patient-side and clinical share of day-of-surgery cancellations (3% of
     5%) is drawn; it reaches the patient before they set out. Cancellations for want of a bed,
     room or surgeon are left to emerge and do not yet.
180. **[A]** *(H43)* Four of the register's eight operating rooms run elective lists; the rest are
     not modelled. Emergency operations are not modelled yet.
181. **[A]** *(H43)* A booked patient appears in the record as a `Patient` participant of their
     `Appointment` only once they have arrived; before that the record has no patient to point at.
182. **[A]** *(H44)* "A ward closed" is a new disruption change, `close_unit` (with `open_unit`): the
     unit takes nobody new — no case may take a place there and its free places show as not
     staffed (bed status `C`) — while patients already there stay until they leave. It is closed
     to admissions, as for an outbreak, not emptied. A patient whose bed there was already held
     still arrives. *If wrong:* patients are moved out, which needs a transfer the engine lacks.
183. **[A]** *(H44)* The disruption library's times and sizes (two nurses, a factor of 1.5, eight
     hours) are scenarios chosen by whoever runs them, not register values; they trace to nothing
     and say so in `content/disruptions/README.md`.
184. **[A]** *(H44)* Run manifests for the whole hospital are new files (`hospital-*`); the part 1
     `ed-*` manifests stay, unchanged, because tests and findings name them — they now run the
     whole hospital too.
185. **[A]** *(H45)* Keyframes every six simulated hours, not every hour: a key is the size of the
     hospital (up to 3.7 MB at four weeks), and hourly keys would outweigh the log. A seek reads one
     key and up to six hourly chunks, 0.18 s with the record. *If wrong:* a shorter interval, set
     by `key_every_hours` and recorded in `index.json`.
186. **[A]** *(H45)* Chunk entries are kept whole — the log's own entries, with a record write's body
     moved to `record/` — so the viewer can apply changes backwards. The index is therefore a little
     larger than the log. *If wrong:* slimmer chunks, at the cost of backward steps.
187. **[A]** *(H47)* The observer's stream is on its own NATS subject, `wardsim.observerlog.entry`,
     outside `wardsim.observer.`, whose subjects are the observer face's requests. It is published
     whether or not anyone listens: about one message per log entry, a small cost beside writing the
     entry itself. A client joins by subscribing first and then asking for the state now, keeping
     only entries after the state's seq — so nothing is missed between the two.
188. **[A]** *(H48)* The hospital's layout as it was for a run is kept in the bundle (`layout.json`)
     by the engine at creation and copied into the index; `index.json` carries the seed and the
     start. A finished bundle can be watched without the content it was made from.
189. **[A]** *(H48)* The API waits at most five seconds for NATS at start-up, then runs without it and
     keeps trying every ten. Before, a missing NATS held the service's start for about two minutes,
     which made "playback with only the API and a bundle directory" untrue.
190. **[A]** *(H48)* A place's name, once read from its `Location`, is kept for the session and not
     read again: names are descriptive data, written once (rule 4). The state itself is always
     recomputed from the index.
191. **[A]** *(H52)* A record graph labels every node only up to 40; past that only the patient's star,
     with a key of types by colour and the selection ringed and named below. Labels on hundreds of
     nodes overlap however the layout is tuned (measured); dots alone do not.
192. **[A]** *(H52)* The index builder marks a record write with the patient it is about, read from
     the resource's `subject`, `patient` or `for` reference, so a chart is found through the lookups
     rather than by scanning. The log itself is unchanged.
193. **[A]** *(H54)* Night on the timeline is shaded from 20:00 to 06:00 by the run's clock. Shifts would
     be the hospital's word for it, and the bundle does not carry them; this is a shading only.
194. **[A]** *(H54)* The engine resolves each overview strip into what it counts when a run is created
     (`strips.json` in the bundle), as its measures do; the index builder counts from that. The log
     does not say which steps wait for a role, and the definitions are content.
195. **[A]** *(H56)* The live viewer reads every closed hour from the partial index on disk and only the
     open hour from the observer stream, because the stream drops entries at full speed (found in
     H56's end-to-end check). A watcher may see the open hour briefly wrong; it is put right when
     the hour closes, and the finished run is exact.
196. **[A]** *(H56)* The dashboard's own pages go; the EHR pages stay, as "the record, as agents read
     it", reached from the viewer. The plan says to keep what the viewer reuses; the viewer's record
     pages read the index, and the EHR pages read the live FHIR server, which is a different thing
     worth keeping.
197. **[A]** *(H58)* Two runs are compared by the truth's changes in order, an hour at a time, leaving out
     the clock's handles for scheduled events (`*_event` fields): they number the clock's bookkeeping,
     which an agent's timers shift, and are not the world. The first change that differs is the
     divergence.

## 22. The fixes after the review of part 2 (R1, 11 December 2026)

Sam's answers to the questions of `CHANGES_NEEDED.md` §10.3 are recorded there, beside each
question; these are the choices taken while carrying them out.

198. **[A]** *(R1, E14)* The version the record server will give a write is worked out by the engine:
     one more than the server holds, since every write changes the resource; an agent's writes arrive
     with their version. Known without asking, a replay with no server logs the same versions; the
     server's answer corrects it if it ever counts otherwise.
199. **[A]** *(R1, A9)* Format 2 keys hold the record of what is in the hospital: a record pointer
     carries the patient it is about and goes when that patient leaves the truth. The Record lens
     therefore takes one fact from the truth — that someone has left — and nothing of what they were;
     the lens test empties the truth to that.
200. **[A]** *(R1, A3)* Stop and reset answer at once and the bundle is finished on a thread of its
     own, building the index again from the log — not from the live builder, as §10.4 said: the
     result is the same byte for byte, and the engine's live builder stays a view, not the source.
201. **[A]** *(R1, A1, A7)* The open hour is appended to `view/open/<hour>.ndjson` and flushed every
     second; joining and resuming are both "everything after a seq, from the files, then live".
     `entries_after` lives in `wardsim_contracts`, which the kernel now depends on.
202. **[A]** *(R1, A16; Q12 answer (a))* One `agent` NATS login is shared by every agent: it reads
     `wardsim.event.>` and the `WARDSIM_EVENTS` consumer API, with replies on `_INBOX_agent.>`, never
     on the services' `_INBOX.>`. Per-agent logins would tie the broker to the API's identities.
203. **[A]** *(R1, A19)* While paused, the clock runs work handed to it at the current instant and
     settles it; it holds the allowed time at now, so a jump it had decided on does not happen.
204. **[A]** *(R1, C1)* A move planned for a shift by a script (`rostered_at`) is not put to the
     move rule's "on shift and free" test — the person is sent before the shift — but "may work
     there" still applies.
205. **[A]** *(R1, C5)* Hoffman's late starts are modelled with starts before the slot counted as on
     time (a case cannot start early here): half on time, half late by an exponential of mean 9.8
     minutes, so the mean over all cases keeps Hoffman's +4.9. The SD is narrower than the source's.
206. **[A]** *(R1, C6; Q5a)* The new devices exist, are written to the record, fail and are
     maintained, but no step uses them: which patients need a ventilator, a ward pump or a bedside
     X-ray is not in the register. Using them waits for that research.
207. **[A]** *(R1, Q5b)* The device library carries each kind's code, name and standard code; the
     defaults for a device's life stay with each hospital's units, because those numbers trace to
     the hospital package's register rows, not to a shared vocabulary.
208. **[A]** *(R1, U18)* Following live, a list holds still and takes the latest rows every ten
     seconds, so it neither re-sorts under its reader nor goes stale; a held list that held nothing
     takes what comes (found in the browser check).
209. **[A]** *(R1, U21)* New seeds are drawn below 2^53 and seeds travel to browsers as decimal
     strings, so older seeds stay exact too.
210. **[A]** *(R1, U17)* A shift or a task selected in a staff record has a panel of its own — when,
     how long, by whom, for whom, and the moment — as VIEWER_DESIGN §4.4 says.

## 23. The fixes after the review of R1, and Sam's look at the viewer (R2, 11 December 2026)

Sam's answers to Q15–Q17 (`CHANGES_NEEDED.md` §12.3) are recorded there. These are the choices
taken while carrying them out.

211. **[A]** *(R2, R1-1)* The gateway reads each resource a write names, under that resource's lock,
     before writing: the before state is what was read, not the version before the server's answer.
     This replaces H1's "read the history after the write"; the lock removes the race that finding
     guarded against. A write that leaves the version as it was changed nothing: the engine is told
     with no changes (so every write is in the log), and it is never undone.
212. **[A]** *(R2, Q15)* The engine remembers the outcome of the last 10,000 writes by request id.
     Asked about one it has not seen, it marks it refused for good, so a delivery that arrives late
     cannot apply what the gateway has undone. A write answered 202 is delivered again every two
     seconds until the engine answers yes or no; a "no" then undoes it.
213. **[A]** *(R2, R1-3)* A conditional write is resolved by a search before it is locked, and locked
     by what it matches and by its condition; two identical conditional creates are then one after
     the other.
214. **[A]** *(R2, R1-5)* "Empty" is shown, not assumed: every resource type the server's
     CapabilityStatement lists is counted, and any count that fails or gives no total refuses the
     run. Emptying moved from building the world to making the run, so a run made without a manifest
     empties too.
215. **[A]** *(R2, R1-10)* A run is finished for the viewer when its finished index holds the run's
     measures, which the build copies in last. The run list says "Preparing…" until then and asks
     again every five seconds.
216. **[A]** *(R2, R1-12)* A gap the observer stream cannot fill after its tries is sent as a `gap`
     event and the stream ends; the browser's own reconnection resumes from the last entry it has.
217. **[A]** *(R2, V1)* The palette is the mock-up's (Sam, Q17 (a)). The acuity ramp follows the
     vocabulary's order, which the engine now writes into the run's layout (`acuityValues`); with
     more than five values they are spread over the ramp. Place states are coloured where content
     names them: `dirty` tan and hatched; a free place with work in hand yellow.
218. **[A]** *(R2, V2)* One accent colour means "selected" or "pressed" and nothing else. What is
     selected is ringed, raised and bold, and says `aria-current` (marks) or `aria-selected` (rows).
219. **[A]** *(R2, V5)* On a record page a pick grows the trail from whose record it is, and "Back to
     the patient" is always shown; each selection opens the panel at its top, its trail in view.

## 24. The viewer's look and feel (11 December 2026)

One round on how the viewer looks (`PROMPT_UI_LOOK.md`; what was done is `UI_LOOK.md`). Nothing it
shows or does changed.

220. **[A]** *(UI)* The viewer's type is Atkinson Hyperlegible at 15px, as the mock-up's, from the
     package `@fontsource/atkinson-hyperlegible` (SIL OFL 1.1), imported by the viewer's stylesheet
     and served with the page. Nothing is fetched from outside at runtime.
221. **[A]** *(UI)* On the board a patient is a disc in the acuity's colour with its numeral, and a
     place is a square of fixed size. The patient's id is not drawn on the board: it is the
     tooltip and the accessible name, and is drawn in an expanded unit's tables and in the detail
     panel. A patient with no acuity is a grey disc; what waits that is not a patient is a square.
222. **[A]** *(UI)* A held place is white with a dark border and its holder's disc; a place held
     with nobody in it stays dark. Free stays green (decision 217). A wait's age is a ring behind
     the disc, the same continuous shade as before.
223. **[A]** *(UI)* A unit draws its places smaller as it grows dense: more than 30 places for each
     column of the layout it spans, 26px; more than 60, 22px. The numbers are the look's, not the
     hospital's.
224. **[A]** *(UI)* A patient newly drawn is ringed in ink for under a second. It is an animation on
     an element drawn anew, keeps no state, and is off under `prefers-reduced-motion`. The ring is
     ink, not the accent, which stays for what is selected or pressed (decision 218).
225. **[A]** *(UI)* Narrow pages: the stage's own width decides the board's columns (a container
     query), so an open detail panel counts; under 900px the detail panel lies over the stage.
     The compare page's note is no longer in the colour kept for "the record says otherwise".

## 25. The fixes after the review of R2 (R3, 11 December 2026)

`CHANGES_NEEDED.md` §14. Sam asked for all five fixed.

226. **[A]** *(R3, R2-1)* A conditional create (`If-None-Exist`, or `ifNoneExist` in a bundle) is
     locked by its condition like any conditional write. Every write locks its conditions first,
     then resolves them under those locks, then locks the resources they match and the ones it
     names, all in sorted order, so no two writes wait on each other in a circle. A create the
     server answers 200 found a resource that was already there, and changed nothing.
227. **[A]** *(R3, R2-1)* The gateway takes a resource for absent only when the server says so
     (404 or 410). Any other answer to the read before a write means the write is not made: 503,
     and nothing is written. A search behind a conditional write that the server will not run
     (a 4xx) is left for the server to refuse.
228. **[A]** *(R3, R2-2)* An undo puts back each resource once, to what it held before the write,
     and only while the resource still holds the version the write made (for a delete: while it
     is still gone). The PUT that puts it back carries `If-Match` on the version just read. A
     resource written over since is left and logged, and the undo is not whole: answered 500
     "uncertain" when the agent is still waiting, logged when the write was answered 202.
     Blocking every later write while one is held was rejected, because agents would stall
     behind a 202 for as long as the engine was silent.
229. **[A]** *(R3, R2-3)* A write carries the run it was made in, which is the id `started`
     answered with (none when no run was live). The engine refuses another run's write in
     `changed` and `outcome` with `stale`, which the gateway does not undo, because the record it
     was written to has been emptied for the new run and an undo would write into it. The agent
     gets 409. A gateway that does not say its run is taken at its word.
230. **[A]** *(R3, R2-4)* A write the engine could not settle in time (`SettleTimeout`, a
     `LifecycleError`) is not refused: the work is still queued and may yet be done. The engine
     answers `unavailable`, and the gateway asks for the outcome. Because the engine thread runs
     in order, that question is answered after the queued work. A `started` that times out gives
     up the lease it took.

## 26. Part 2.5: the conditions real hospital failures grow from (12 December 2026)

`DEVELOPMENT_PLAN_PART2_5.md`, phases M1–M13. Sam's decisions first, then those taken during the
build.

231. **[D]** *(Sam)* **No scenario is written into the engine.** Nothing under `engine/`,
     `services/` or `shared/` names a scenario, a speciality, a medicine, a test, or a rule of any
     particular ward. Each phase adds a general capability with invented names in its tests. The
     neutrality scan refuses the words of the stories (`SCENARIO_WORDS`, M1).
232. **[D]** *(Sam)* **Conditions are set in content.** Which wards, which rules, who looks after
     whom, what is due when and when a service runs are said by hospital, population and
     behaviour packages, with numbers traced to register rows.
233. **[D]** *(Sam)* **Not only discharge.** The second round of research covered the whole of
     care; the plan builds the fourteen mechanisms of `research/findings/K/K2-…`, and M12 checks
     the spread by stage.
234. **[D]** *(Sam)* **Part 2.5 comes before part 3** (the judge and the calibrator), because it
     changes how the hospital behaves and a calibration made before it would have to be redone.
235. **[D]** *(Sam)* Part 2.5 is built on the same branch, `full-hospital-expansion`, with a local
     `M<N>:` checkpoint commit a phase; nothing pushed, merged or tagged.
236. **[A]** *(M1)* **"Byte-identical" is held by a test, not by care.** `test_runs_unchanged.py`
     hashes every log entry of eight shipped runs (the whole hospital under each behaviour, and
     the fast-track emergency department; two days each, documenter attached) and compares them
     with digests taken at `93dbe0e`. Two days covers every unit's chains, shifts, handovers and a
     booking day; a run of weeks would take minutes a phase for little more.
237. **[A]** *(M1)* **New fields on existing entities are quiet.** A field declared with
     `quiet()` (`wardsim_kernel/truth.py`) is left out of the serialised entity while it holds its
     default, so entities that never use a part 2.5 capability serialise exactly as before, and so
     do logs, snapshots and their hashes. The alternative, new entity types for every piece of new
     state, would have scattered one patient's state over several entities.
238. **[A]** *(M1)* **The log names "outside the patient's service", never "off service".** The
     plan asks both for a log event `placed_off_service` and for a scan that refuses
     "off-service" in the engine. The scan wins, being the rule: the event is
     `placed_outside_service`, which says the general relation (the unit does not offer the
     patient's service) without the hospital phrase.
239. **[A]** *(M1)* **The harness is test support in `wardsim_world`, beside `bench`.** It reads only
     log entries (payload plus simulated time), so what it finds a reader of any run bundle could
     find. A failure is whatever the world wrote down as having happened; the cause is the
     entry's `cause`, `why` or `reason`.
240. **[A]** *(M1)* The second section numbered 11 in `CHANGES_NEEDED.md` (found after R1) is §12;
     the look round is §13 and the review of R2 §14. "§11" stays the off-service story, which M13
     closes. References in the documents and three test comments were changed with it.
241. **[A]** *(M3)* **A team is a unit with staff and no places.** Its people are the team; the
     hospital's `teams` list says which service and needs make a patient the team's, until when,
     how the team takes them up (a chain of the team's unit) and who acts before then. Reusing the
     unit means a team's people have shifts, breaks, handover, qualifications and moves already;
     only where they are (`Person.at`) is new.
242. **[A]** *(M3)* **A patient becomes a team's at the decision to admit**: when a step that
     reserves a place of the team's service becomes ready, or when that service is asked for,
     whichever comes first. That is the start of the stretch with no acting owner.
243. **[A]** *(M3)* **A step says per role where its person comes from** (`who_from`: `unit`,
     `team`, `team_or_unit`), beside `requires`. A unit's own rule the team cannot meet is a
     `requires` on a `team_or_unit` role: the team does it if it holds the qualification,
     otherwise the unit's own staff, and the log says `qualification_outside_team`.
244. **[A]** *(M3)* **Outside the patient's service** means a unit that offers the service asked
     for but whose `only_if` does not take the patient. The placement plug-in is asked only when
     no unit that takes them has a place; `never` is the default, then `after_wait` and
     `preference`. The patient keeps their needs, service and team.
245. **[A]** *(M3)* A team member travels to the unit of the work they choose (the travel table)
     and stays there afterwards; the next step elsewhere means travelling again. A patient's list
     passes at a change of shift to the member on shift with fewest patients (`team_cover`).
246. **[A]** *(M3)* A new plug-in, `placement`, appears in every run bundle's list of bound
     plug-ins (as `default`). The run log of a shipped manifest is unchanged; the bundle's
     manifest gains that one line.
247. **[A]** *(M2)* The research re-verification ran as a separate task with the plan's brief and
     its rule (a row cites only a source opened); 59 sources behind publisher walls were not used.
     A browser check on PubMed Central was not got around. The draft rows were merged whole; their
     package in `register-roles.csv` is a first reading for M12 to settle.
248. **[A]** *(M4)* **Orderings stay names a unit or step gives**, implemented by the staff-rules
     plug-in, as before: `own_first`, `source_order`, `waited_on_first` join `first_come` and the
     rest. Whether anyone waits on a step is worked out only for a rule that asks, because it is
     the one costly fact.
249. **[A]** *(M4)* **"Own" is general**: to a team's member, a patient of their team; to a unit's
     staff, any patient not placed outside the unit's service. Nothing else marks a patient as
     another's.
250. **[A]** *(M4)* **Putting off and declining are a plug-in family of their own** (`deferral`),
     asked once for each person and step when they first choose it, by a draw named for both. A
     decline is for good for that person; a put-off lasts the time given. Neither is told to the
     asker beyond the log entry naming them: a reply to the asking unit is M5's sent-on work.
251. **[A]** *(M5)* **Facts belong to patients**, declared by the unit where they become true, at a
     point. A fact is recorded by a step that names it or by the knowing behaviour; it is never
     recorded before it is true.
252. **[A]** *(M5)* **People read when the work comes up**: a step that needs someone to know a
     recorded fact sets those who would do it reading, after the behaviour's delay. No reading on
     a timer: the next look is the plan's "when their next step for that patient comes up", and
     rounds are timetables (M7).
253. **[A]** *(M5)* **One plug-in family, `knowing`, holds the six questions** (when recorded, when
     read, what passes, whom a sender believes, whether a recipient of several acts, what happens
     to work for someone away), because they are one behaviour: how information moves among
     people. Each defaults to the world before part 2.5.
254. **[A]** *(M5)* A cover who does not know the team's patients (`cover_knows_patients: false`)
     receives none of the previous holder's knowledge: each fact is logged lost.
255. **[A]** *(M6)* **An intention is an entity of its own** (`intention/<subject>/<n>`), not a step,
     so it can outlast every case and the stay. It is retired with nothing: it stays in memory for
     the run, as the plan's "open for the rest of the run" needs.
256. **[A]** *(M6)* **A line is read by whoever starts a step for the patient** (of the line's role,
     if it names one) and closed by the closing plug-in. A line is not read on a timer; a round
     that reads the record is a timetable (M7) with a step.
257. **[A]** *(M6)* **An outside party is a stand-in with hours, "not yet" and places**, not a new
     kind of unit: it has no staff or places by definition, which is what a stand-in already is.
     Its answer comes at the first moment inside its hours at or after the drawn delay.
258. **[A]** *(M6)* The rota a message is addressed by names someone on shift if there is one,
     otherwise the first of the role, who may be away when it arrives.
259. **[A]** *(M7)* **A timetable is a list of `hours` parameters**, each giving the days and the start
     time of one recurring moment: the parameter kind already carries days and times, so no new
     parameter form was needed.
260. **[A]** *(M7)* **A window has one event**: a timetable's moment or another step's finish. Two
     tasks "together" on two people's timetables are two steps, the second with a window on the
     first, each with its own allowed hours: they fall apart exactly when the hours miss.
261. **[A]** *(M7)* **No "at risk" mark is written for a slot or step.** What it depends on (facts,
     documents, timetables, other steps) is in the record or the content as it stands, which is
     what the plan asks for; a computed warning would be the simulator judging.
262. **[A]** *(M7)* A slot lost for an unmet condition is booked again for the same time a day
     later. A patient already checked in waits for the new slot in the same case.
263. **[A]** *(M8)* **Each falling-due is a small case** of a chain the world makes from content's
     `Due` (`due:<name>`), with one step, worked by the unit's staff like any work. Its urgency is
     its visibility, so the more visible go first; the least visible are the ones left waiting
     past their limit and, under the `least_visible` rule, dropped.
264. **[A]** *(M8)* **Help asked for and not given in time is done alone** whatever the plug-in:
     the patient does not wait for a rule to decide; the consequence, if any, is content's.
265. **[A]** *(M8)* **"Held past need" is two steps in content**: one marks the need ended, a later
     one (a review, on a round, M7) releases. The world only logs the gap and links who waits.
266. **[A]** *(M8)* Finding a device takes time only where the behaviour package gives a time to
     find one, so the shipped runs, which give none, are unchanged.
267. **[A]** *(M9)* **The level is a number with no units**, rising linearly while worsening; a
     response holds it or lowers it. The plan asks for abstraction on purpose; linear is the least
     that shows "worse the longer nobody looks".
268. **[A]** *(M9)* **Waiting costs from when the level truly reached the unit's calling level**,
     not from when someone saw it: a patient nobody observes is as exposed as one whose call went
     unmade. The chance each hour is the content's rate times the hours waited, capped at one.
269. **[A]** *(M9)* **A patient taken in hand does not call again** unless their level rises above
     where it was when they were treated.
270. **[A]** *(M9)* Night is outside the day's hours a unit's `calls` names; the calling behaviour
     is told which it is. Fewer staff at night are the hospital's shifts, as before.
271. **[A]** *(M10)* **A reduced day is shifts with days**: a shift names the days it runs, and a
     unit staffs a weekday shift and a weekend shift with different numbers. No separate "service
     factor" was added: how much a service does follows from who is there.
272. **[A]** *(M10)* **A patient's regular is the team member who first took them on**; anyone
     else of the team is covering. Only work marked `can_wait` may be put off under cover.
273. **[A]** *(M11)* **Reading is owed, not taken at once**: a message's reading time is added to
     the receiver's next step, so a person mid-step is not pulled off it (interruptions remain the
     response plug-in's, H39). A direct contact does take both people at once.
274. **[A]** *(M11)* **An agent's message counts and costs, but is always answered**: whether a
     person acts on what they are told applies to what the hospital's people send each other
     (facts, intentions). Making agents' asks go unanswered would change the agent interface; it is
     for the review.
275. **[A]** *(M11)* Each "acted on" draw is named for the receiver, what it is about and the
     moment, so messages under the same load are not one draw.
276. **[A]** *(M12)* **The conditions are new packages that extend the shipped ones**, so every old
     manifest is untouched and its runs byte-identical; the new manifest sits beside them. The
     behaviour extends `shift-frictions`, because handover loss needs a handover.
277. **[A]** *(M12)* **Shared vocabularies gained entries without a version change**: additions only,
     used only by the new packages; nothing an old package names changed meaning.
278. **[A]** *(M12)* **The ward with its own rule is `medical-ward-4`**, given a definition of its own
     with a physician of its own holding a registration the teams do not (the content stands in for
     a speciality ward; the engine knows none). Marked Assumed: no source measured such a rule.
279. **[A]** *(M12)* **The level is written with a content code system of WardSim's own**
     (`condition-level`), not LOINC: it is an abstract level, and a real vital-sign code would claim
     a physiology the simulator does not have.
280. **[A]** *(M13)* **The viewer reads part 2.5 from the world's entities and the log, generically**:
     field names the engine defines (`team`, `outside`, `knows`, `course`, `need_ended`,
     `load_times`) and log entries it writes (`waiting_for`, `observed`, `due_lapsed`). Every new
     event already appears in activity lists in plain words; the panels add only what a reader needs
     at a glance. Who knows, the true course and load show under the Truth lens only.
281. **[A]** *(M13)* The viewer duplicates the world's formula for the true level so the panel can
     show it at any playhead; the formula is one line and the test pins it.

## 27. The fixes after the review of part 2.5 (14 December 2026)

`CHANGES_NEEDED.md` §17. Sam asked for all six fixed, and for `.claude/launch.json` to be taken out
of the commit that had added it (it is a local file, and was put back to its earlier version).

282. **[A]** *(R4, 17.1)* The documenter gives a template every detail the world wrote it with,
     beyond the fixed ones; a value that is an engine id (it has a `/`) becomes a FHIR id.
283. **[A]** *(R4, 17.2)* A worsening patient's crossing is reckoned again whenever they arrive in a
     unit, against that unit's rule, until it has happened; only the latest reckoning counts.
284. **[A]** *(R4, 17.3)* Handing a patient to cover passes only what is known about that patient.
285. **[A]** *(R4, 17.4)* A team's taking-up is written as the team's own (its unit holds the
     template), against the patient's nearest case, or none if their work has not begun.
286. **[A]** *(R4, 17.5)* Every filled-in template id passes through the same shortening as engine
     ids. No shipped run's ids changed (`test_runs_unchanged.py`).
287. **[A]** *(R4, 17.6)* A slot booked again for a case that waits for it is that case's at once:
     its due moment starts nothing.
288. **[A]** *(R4, 17.7)* Whether someone knows enough for a step is asked only of those who may do
     it, by the rules that choose its worker (`World._may_do`: a caseload's carer, a qualification);
     only they are set reading the record.
289. **[A]** *(R4, 17.8)* A step taken over part-way passes what the first person knew about that
     step's patient, and nothing else.
290. **[A]** *(R4, 17.9)* A reference in a template whose target id is longer than 64 characters is
     shortened by the same rule as ids, so it always matches the resource it names.
291. **[A]** *(R4, 17.11)* Knowing enough for a step is judged per person: someone who may fill the
     role must know every fact the step needs of it. Those who lack some are set reading them.
292. **[A]** *(R4, 17.12)* For a role a booking names, the booked person is the only one who may
     fill it, so the only one judged and set reading; and they must know, like any worker.
293. **[A]** *(R4, 17.13)* **A booked step waits for the person booked to be on shift**; it is not
     handed to someone else, and is not started from home. One they have already begun they finish
     after their shift, as anyone busy at a shift's end does (H33). This changes what named bookings
     have done since H9, which no content uses.
294. **[A]** *(R5, 17.14)* What the record says of a patient's team follows the team: a team may name
     a template of its unit written when cover passes a taken-up patient on (`author` is who has
     them now) and one written when it lets them go. Neither is written for a patient never taken
     up, whose record holds nothing of the team. The engine names no resource: the conditions
     hospital's templates update the `CareTeam`'s `participant` and end it (`status: inactive`,
     `period.end`). Take-up writes the whole resource, so a patient taken up again starts a new
     period with no end.

## 28. The viewer's look, second pass (Sam, 14 December 2026)

295. *(UI; Sam, 14 December 2026)* **What is free is drawn empty, not green.** Sam found the first
     pass of the look drab and the green of free places unappealing, and chose, of four sketches, a
     blend: a free place is a white square with a light outline; free staff and free devices are
     hollow with a dark outline; panels are white on a lighter ground; the acuity ramp keeps its
     order and numerals and takes brighter shades. This replaces "free is green" in decisions 217
     and 222. Colour is kept for patients and for states that draw attention (being cleaned, left
     dirty, faulty, in maintenance, "the record says otherwise"). `UI_LOOK.md`, "A second pass".

## 29. Part 3: judges, a calibrator, and trials (14–15 December 2026)

Sam's decisions for part 3 (`DEVELOPMENT_PLAN_PART3.md` §3), recorded in H61 as **[D]**; then the
assumptions the plan makes and those the build made, as **[A]** (each also in `ASSUMPTIONS.md`).

296. **[D]** *(Sam, 11 Dec)* A judge is built in this project. It needs no agents and no AI (a).
297. **[D]** *(Sam, 11 Dec)* Judges are separate from the simulator and use only its public faces;
     the simulator's rule against judging stands (b).
298. **[D]** *(Sam, 14 Dec)* A judge is measures, a reference and a comparison. The calibrator is a
     client of a judge, not part of one; so is a trial. Judge and calibrator are separate tools at
     the top of the repository with clean interfaces between simulator, judge, calibrator and
     trial. Different judges may be written (c).
299. **[D]** *(Sam, 11 Dec)* A judge measures outcomes, not behaviour; side effects are caught by
     measuring widely (d).
300. **[D]** *(Sam, 11 Dec)* Calibration is to national standards, and to regional ones as well (e).
301. **[D]** *(Sam, 11 Dec)* A calibration's result is stored as named content packages beside the
     base ones, committed, and a run chooses one by name at run time (h).
302. **[D]** *(Sam, 14 Dec)* Calibration is run rarely and trials often; a calibration is never
     based on a trial (k).
303. **[D]** *(Sam, 14 Dec)* The configuration calibrated is the conditions hospital
     (`community-200-conditions`, `community-adults-conditions`, behaviour `conditions`) (l).
304. **[D]** *(Sam, 14 Dec)* A calibration works on averages over repeated runs, changing settings
     and testing whether the averages move the right way (p).
305. **[D]** *(Sam, 14 Dec)* The population is calibrated separately and first, without running a
     simulation; then the hospital, with the population fixed (q).
306. **[D]** *(Sam, 14 Dec)* Start with the United States nationally and California as one region;
     more regions and countries, some with other measures or another judge, must be easy (u).
307. **[D]** *(Sam, 14 Dec)* The calibrator pushes averages; it scripts nothing. Standards are
     outcome goals, not care paths (v).
308. **[D]** *(Sam, 14 Dec)* Runs are two weeks to start with; length and the number of runs behind
     an average are optional settings with defaults (w).
309. **[D]** *(Sam, 14 Dec)* A calibration never strives for a complete match; partly fitted is fine;
     inside a band every value is equally acceptable (x).
310. **[D]** *(Sam, 15 Dec)* **Ranges** (A1): every tunable value has a numeric range in content,
     written from the register's text where it gives one; an Assumed value without one may move
     from half to twice itself within its type's limits; Medium and High values do not move.
311. **[D]** *(Sam, 15 Dec)* **Staffing may move; physical capacity may not** (A2).
312. **[D]** *(Sam, 15 Dec)* **The search is capped** (A3): about thirty values shortlisted by
     reasoning, screened, and at most about twelve tuned; the budget is set after a timed run.
313. **[D]** *(Sam, 15 Dec)* **Sources** (A4): openly accessible ones; a paywalled source goes on
     the wanted list unless Sam obtains it.
314. **[D]** *(Sam, 15 Dec)* Part 3 is built on `part-3-judges-calibrator`; `CLAUDE.md` says so (A5).
315. **[D]** *(Sam, 15 Dec)* **Four large local commits** (H61–H64, H65–H67, H68–H70, H71–H73);
     `make ci` once before each; targeted tests only after significant changes (A6).
316. **[A]** The plan's assumptions g, i, j, m, n, o, r, s, y and z (§3 of the plan) are taken as
     written, each open to Sam at the review.
317. **[A]** *(H61)* **The simulator's build identity** is its version and a digest of the Python
     source of the six packages that make a run (`wardsim_engine.build`): a commit says nothing of
     uncommitted changes, and a version alone nothing during development.
318. **[A]** *(H61)* **What the simulation digest covers.** Entries of kind truth, record, message,
     disruption, agent request and timer, without `seq`, `wallTime` and `cause`, numbers to ten
     significant figures; the run's lifecycle, the clock's pacing and the operator's calls are
     execution details. Package ids and hashes are in the run's identity as asked, not in the
     digest.
319. **[A]** *(H61)* **The opening state** is one `create` entry per entity of the start snapshot's
     truth, in a stable order, in `opening.ndjson`. The snapshot's other parts (pending events,
     plug-in state) are the engine's and stay out of the contract.
320. **[A]** *(H62)* **No message broker here.** `nats-server` is not installed, so "the host path"
     in the both-ways test is the host driven through the control face in process, with the
     manifest's own clock — what the bridge calls. The two give the same simulation digest.
321. **[A]** *(H62)* **`scripts/soak.py` stays** as the tool that measures the engine (memory,
     time, sizes); `wardsim run start` and `run set` are how runs are made.
322. **[A]** *(H62)* **A restored run continues the same world**, entry for entry, except the
     scheduler's own event numbers kept on steps (`*_event`), which a restore renumbers, and the
     recorder's `involves` annotation for the viewer, which after a restore names places an
     unbroken run's entry does not (`CHANGES_NEEDED.md` §18.1). The test compares the world
     without those two.
323. **[A]** *(H63)* **Booking by expected length**: a booking is the quantile of the case's own
     duration distribution that the share of cases finishing within their booking calls for (63%,
     from the one opened source, Low), plus the room's turnover (the register's assumed median,
     35 minutes). Turned on in `community-200-conditions` only.
324. **[A]** *(H64)* **Physical capacity stays a literal** in the hospital definition, so no
     address can reach it: decision A2 is kept by construction. Staffing became `staff_count`
     parameters in `community-200-conditions` only — the configuration calibrated — with the same
     values; `community-200` is untouched.
325. **[A]** *(H64)* **Ranges written for Low values** where the register's Range column gives
     numbers (CT exam median 8–45 min, maintenance 182–365 days, clinic visit median 15–30 min,
     inpatient stay sigma 0.9–1.1, interruptions per hour by role, message response median 1–30
     min, radiographers 4–6 by day and 1–3 by night, the operating-list booking quantile 0.50–0.75).
     A Low value whose row gives no number stays fixed. **The inpatient stay's median** may move
     from 1.6 to 3.17 days: the need for a bed cannot exceed the stay as lived that its fit came
     from, and half of it is the floor A1 gives an Assumed value.
326. **[A]** *(H64)* **Addresses** are `<kind>/<parameter>[@<key>]/<field>[/<entry>]`. A run set may
     override a parameter whole or by address, not both at once.
327. **[A]** *(H62)* **The warm-up is 28 days**, and the uncalibrated conditions hospital is
     recorded as having no steady occupancy within 56 days (31% to 89% over eight weeks; register
     75.3%). The plan's check failed; its fallback — use what was measured, report it — is taken:
     28 days is where occupancy first reaches the register's level, and the climb after it is
     the calibration's to remove (`CHANGES_NEEDED.md` §18.2). Checked again in H71.
328. **[A]** *(H65)* **"Adults" in a standard** covers a source's 15+, 18+ or 19+ cut, each
     figure's note stating which: the simulator's adults were drawn from NHAMCS's 15+ rows. An
     all-ages figure is never adults, so it is not comparable (rule 8).
329. **[A]** *(H65–H69)* **A mix share's numerator** is written `need:<need>=<a>|<b>` or
     `arrived@month=<n>` (also `@hour`, `@weekday`): a patient's need or arrival time, not a
     point passed. The judge reads this convention; a contract field for it is proposed
     (`CHANGES_NEEDED.md` §18.3). Over a sample, which has no points, the judge's setting says
     which needs mean a point will be passed (`bed-requested`: disposition admit or critical care).
330. **[A]** *(H66)* **A rate, a count or a level is never `too_few`**: none seen over the window
     is a value. Only durations and shares (of cases) need a fewest number of cases, which the
     least of the seeds must reach.
331. **[A]** *(H66)* **Guards are rates a day of events the engine already notes**, each with
     the mechanism it depends on (`dues`, `calls`, `facts`, `plugin:placement!=default` …). No
     new fact was needed in the log.
332. **[A]** *(H70)* **The search is a pattern (compass) search**: from the starting point, each
     tuned value is tried a step up and a step down in turn (on all tuning seeds, the same for
     every candidate), the first that ranks better is taken, and a round that moves nothing
     halves every step. Whole steps for counts; a value in a group that keeps its sum moves with
     the others rebalanced in proportion. Considered: Nelder–Mead (needs d+1 points before it
     moves; noisy averages mislead its reflections), Bayesian optimisation (a model and a
     library; harder to make deterministic), random search (spends the budget without learning
     direction). A pattern search is deterministic given its seed, bounded, needs no
     derivatives, and its cost per round is known before it starts.
333. **[A]** *(H70)* **Screening** probes each value halfway toward each bound; a value "has an
     effect" if a probe moves some required measure by a tenth of its band or more, "no
     observable effect" otherwise (dropped), "no valid probe" if no feasible move exists (kept).
     The search takes those with the largest effect, up to the stated number.
334. **[A]** *(H70)* **Stopping.** A round that moves nothing refines the step; a round that moves
     but gains less than the stated amount counts toward the stated number of rounds; the
     search also stops when every step is at its smallest, when every required measure is inside
     its band, or when its share of the budget is spent.
335. **[A]** *(H70)* **Revision**: if no validated candidate passes the margin, the search runs
     again from the starting point with the half of the tuned values that had the largest
     effect, up to the stated number of revisions; validation seeds are reused.
336. **[A]** *(H70)* **Resume replays.** A calibration is a fixed procedure; every evaluation is
     kept in a ledger by the candidate's digest and seed set, and running again replays the
     procedure taking what the ledger has. So a stopped calibration resumed, or one resumed with
     more budget, reaches the result of one run straight through, and nothing is run twice.
337. **[A]** *(H70)* **The calibrator writes packages through the simulator's own command**
     (`wardsim content extend`), so it imports nothing of the content library; the configuration
     file it writes is plain YAML.
338. **[A]** *(H71)* **Screening on two seeds** in the national calibration, not the default
     three: two runs per value per seed with a shortlist of 24 is 96 runs, against 144.
339. **[A]** *(H71)* **The critical-care stay is judged, not required**, in the national
     calibration: two-week runs give too few critical-care stays to compare (21 on one seed of
     five, against the figure's 30), and a required measure that is too few puts every candidate
     out (rule 9). Longer runs would let it be required, at a cost in runs (plan §7).
340. **[A]** *(H71, H72)* **The calibrations' budgets** were set from H67's timing (15–18
     minutes a run with about nine at once): the national one 280 runs at seven at once (about
     seven hours), the regional one 180 at five at once, run side by side.
341. **[D]** *(Sam, 15 Dec)* **The NHAMCS 2022 ED public-use file may be downloaded**, into
     `working/` and never committed. Its adult (18+) ED stays by disposition, leaving before
     being seen and boarding become what-happens figures of `us-national` (source row
     `nhamcs-2022-puf`), added after the running calibrations finished so their standard did not
     change under them.
342. **[D]** *(Sam, 15 Dec)* **The national calibration was stopped part-way through screening,
     to be run again after a fix.** Three of its first eleven candidates hung on one seed
     (568934904). The cause was an engine fault, not the hospital: a look scheduled for a moment
     the clock cannot tell from now (CHANGES_NEEDED 18.9). The regional calibration was left to
     finish, since none of its runs hung. The fix changes the build, so the national
     calibration starts again on the new build.
343. **[A]** *(H71)* **A look is never scheduled at or before now**; it goes to the next moment
     the clock can represent. A run that never asked for such a look is unchanged, byte for
     byte. Alternatives rejected: comparing the placement wait with a tolerance would also move
     looks in runs that never hung, and so change runs that are pinned.
344. **[A]** *(H71)* **The calibrator ends a run set that goes past `budget.run_limit_minutes`
     and does not try it again**, nor a run past the simulator's own limit: the same seeds and
     values run the same way. A run that failed for another reason is still tried once more. The
     national specification sets 60 minutes; runs take 10–20.
345. **[A]** *(H71)* **A calibration trims each run once it is judged.** It keeps the identity
     and the measure files, with `log.ndjson` and `opening.ndjson` gzipped, and removes `view/`,
     `log.parquet` and `snapshots/` (`budget.trim_runs`, on by default). The bundle contract
     reads `<name>.gz` in place of `<name>`. A run of the conditions hospital is 2.6 GB as
     written and about 0.1 GB trimmed. Both calibrations stopped at 00:27 on 15 December when
     the disk filled (456 GB of runs). Neither the contracts nor the calibrator are part of the
     build identity, so runs already made are still reused.
346. **[D]** *(Sam, 15 Dec: "consider if it could be done with less iterations")* **A screening
     effect is a move past the seeds' own spread**, not a tenth of a band. The spread is that of
     each probe's seed-by-seed difference from the starting point, pooled over every probe, as
     a two-sided 95% limit for a mean over the screening seeds, and never less than a tenth of a
     band. On the regional calibration's screening, ward occupancy's limit is 0.59 band-widths
     (seeds differ by about 2 points). The two lengths of stay, ward-round review and ICU
     admission time pass it. On critical-care occupancy, whose limit is 0.1 band-widths (half a
     point), only the intensivist count passes it. That is five values tuned, against twelve
     before. Supersedes assumption 221.
347. **[D]** *(Sam, 15 Dec)* **A required figure screening shows no value can move toward its
     band is out of reach.** The report names it, the search's distance leaves it out (and so
     does "every figure inside", which stops the search), and the ending is still judged on every
     required figure. The regional calibration's critical-care occupancy (51.6% against
     70.4–75.4%) is moved past the noise only by the intensivist count, and that moves it away.
     Before, the search spent its budget there.

## 30. The lever audit (15 December 2026)

Taken while auditing whether something attached to a run can change what happens
(`LEVER_AUDIT.md`), on the branch `claude/lever-audit-a8131b`. Numbered L1… so they do not clash
with part 3's numbering while both are open; each **[A]** is also in `ASSUMPTIONS.md`.

L1. **[A]** **The audit ran on the shipped, uncalibrated conditions hospital.** No calibrated
    configuration was committed when it began; the question is whether anything moves, not by
    how much against a standard.
L2. **[A]** **What an attached thing is told is part of a run's identity only when something is
    attached.** The effective specification carries `attachOptions` (with a digest of the script
    and the modules beside it that it imports) then and only then, so every unattended run keeps
    its identity and shipped runs stay byte-identical.
L3. **[A]** **A kept warm-up is opt-in** (`WARDSIM_WARM_UP_CACHE`), keyed by build, packages,
    manifest and seed; tested to give the same run as one warmed afresh.
L4. **[A]** **A moved measure is taken as proof that a lever's writes took effect**, though the
    gateway names none: a record overwrite has no effect to name (`LEVER_AUDIT.md` §6.6).
L5. **[A]** **The final ceiling asks for rapid response and early beds, not places.** Holding
    places made the ED worse (`ceiling-placements`); earlier ceilings that asked beds too widely
    are kept as findings (`ceiling-v1`, `ceiling-v2`).
L6. **[A]** **A lever that does not finish in an hour is retried once**, at a quarter of the
    intensity or with two hours, then reported as it stands.
L7. **[D]** *(Sam, 15 Dec)* **The re-runs of three levers made before the scripts were
    reformatted were cut.** Their results stand; the difference is formatting only.

## 31. Part 3 frozen and merged part-done (Sam, 15 December 2026)

348. **[D]** *(Sam, 15 Dec: "We can freeze part 3 work where it is, create a PR and merge, and then
     return to part 3 on a new branch in the future")* **Part 3 goes to `main` part-done**, with
     the lever audit merged in, so that a **trial runner** is built next on its own branch from
     `main`.
     - **Why.** It avoids a branch cut from two branches. H71's hand-run trial and H73's
       `TRIALS.md` would be redone once a trial runner exists.
     - **What is left.** `REVIEW_PART3.md` §6 lists it; it is carried over to a later branch.
     - **The review.** Part 3's one review is therefore taken at the freeze, and it looks for
       blockers only.
     - **The national calibration.** It finishes from its own copy, on the build of `4dbd35f`.
       The audit changed the engine, so its result is stale. Its final check is run again on the
       current build when it is picked up.

## 32. Part 4: the trial runner (15 December 2026)

The plan is `DEVELOPMENT_PLAN_PART4.md` (phases H74–H85), on the branch `part-4-trial-runner`.
Its decisions are numbered T1–T15 in its §3; here they follow on from 348. T1–T5 are Sam's brief;
T6–T15 are his answers to the plan's ten questions, given after a second model's review of it.

349. **[D]** *(Sam, 15 Dec)* **T1. The trial runner lives in WardSim**, as an outsider like the
     judge and the calibrator.
350. **[D]** *(Sam, 15 Dec)* **T2. WardSim knows almost nothing about what is attached**: nothing
     about models, tokens, cost, how many agents there are or how they are organised. An attached
     system may have no model. It does its own monitoring.
351. **[D]** *(Sam, 15 Dec)* **T3. Logs on both sides must be correlatable**, through shared
     identifiers and naming conventions that are written down.
352. **[D]** *(Sam, 15 Dec)* **T4. WardSim ships one sample system**: small, deterministic, no
     model, drawn from the lever audit. No model or agent logic enters WardSim.
353. **[D]** *(Sam, 15 Dec)* **T5. Everything already decided stands**: the simulator does not
     judge or restrict agents; agents see only the record; they cannot control the clock, choose a
     run or reset; the clock holds through a neutral start/finish API and a short tail.
354. **[D]** *(Sam, 15 Dec)* **T6. Identity couples the two sides as little as it can.** WardSim
     only verifies a signed token per agent. What is shared is three facts: the token is a JWT;
     where the issuer's public keys are; which claims name the issuer and the agent. The system
     owns its keys and chooses its issuer; WardSim never makes or holds a secret of the system's,
     never calls it, and needs no call to learn of a new agent. Keycloak is kept under its profile
     as a tested example issuer; nothing requires it.
355. **[D]** *(Sam, 15 Dec)* **T7. The clock.** Subject filtering is built first and is the
     default. "Seen up to N" is as neutral as start and finish and fits T5; it is opt-in per
     attachment and is built only if H79's real-stack measurement earns it: with filtering on,
     tail waiting is still more than a fifth of a run's wall time, or any lease arrives late at
     the default tail. If built: an acknowledgement names its exact subscription; a repeated
     acknowledgement changes nothing; and every lease from an attachment's identity says which
     sequence it answers, whether or not "seen" is built.
356. **[D]** *(Sam, 15 Dec)* **T8. The sample** is the audit's `bed-early`, rewritten: harmful on
     purpose, a test instrument, labelled so everywhere it appears. A short run of it is the
     guide's first tutorial.
357. **[D]** *(Sam, 15 Dec)* **T9. A run that went wrong** is invalid and its seed is left out on
     both sides. `attempts: 1` by default. A seed counts for an arm only when every repeat asked
     for is valid. Completion by arm stands beside every paired result, which describes only the
     seeds that completed. An interruption of the runner itself, verified from the ledger, is run
     again without counting against the system, and inside the trial's wall-clock budget.
358. **[D]** *(Sam, 15 Dec)* **T10. The seed** is kept out of the run card and in the trial
     record. This is a clean interface; the system's builder can still know the seed.
359. **[D]** *(Sam, 15 Dec)* **T11. Carried state** is off by default. For arms treated as
     independent, "off" means a fresh session of the system for each run or an explicit reset,
     declared; an empty folder is not enough for a system that stays up. Within a trial, state is
     carried in a fixed recorded order and the report gives no interval. Bringing state in from
     another trial is deferred until there is a use for it.
360. **[D]** *(Sam, 15 Dec)* **T12. The stack.** The runner's own stack is the default: only the
     API reachable, credentials required, the FHIR server and broker private. A supplied stack
     must be declared dedicated to trials; what the runner cannot verify about it is reported as
     declared, not verified.
361. **[D]** *(Sam, 15 Dec)* **T13. Throughput first.** `CHANGES_NEEDED.md` §19.1, §19.2, §19.5
     and §19.6 are built here. Throughput, completion by arm and measures available on one side
     only come before any outcome comparison.
362. **[D]** *(Sam, 15 Dec)* **T14. Names and places**: `trial/`, `wardsim-trial`,
     `samples/early-beds/`, `ATTACHING.md`, part 4, H74–H85, branch `part-4-trial-runner`.
363. **[D]** *(Sam, 15 Dec)* **T15. Baselines.** Equivalence on the real stack is a hard gate.
     Headless baselines are used only where it has been established for the build and
     configuration in hand; if it fails, both arms run on the stack and no cached headless
     baseline enters that comparison.

Assumed by the plan (its §3, letters a–t); each is also in `ASSUMPTIONS.md` (229–238):

364. **[A]** *(a)* **In an agent's token, `exp` is required; an audience is checked only if the
     attachment declares one; the agent's id is the `sub` claim unless the attachment names
     another.** The fewest facts a system must share (T6). Changes if a system's provider cannot
     issue such a token.
365. **[A]** *(j)* **Seeds run one after another.** Parallel seeds are described (plan §4.6) and
     not built: each would need its own stack, and only the system can say whether it can run
     that many copies of itself.
366. **[A]** *(k)* **A write before the clock starts is refused.** Today it is stored and never
     applied, which leaves the record saying something the hospital never saw.
367. **[A]** *(l)* **The record gets no `Provenance` or `AuditEvent` for an agent's write**: the
     run log is the audit trail, and each would be one more observable event to wait on. Changes
     if Sam wants the record itself to say who wrote.
368. **[A]** *(m)* **On a trial stack the broker and the FHIR server are not reachable from
     outside the stack's own services**; an attached system uses the HTTP stream. If a system
     needs the broker, the stack offers a login that may read `wardsim.event.>` and nothing else.
     The development stack keeps NATS without logins (Sam, Q16 of part 1). Changes if Sam wants
     trial stacks open as the development one is.
369. **[A]** *(p)* **A request from an attachment's identity must name its run
     (`X-WardSim-Run`)**; one that does not is refused. Callers from the table are not asked for
     it. A system left over from one run cannot write into the next.
370. **[A]** *(s)* **Of what a system says about itself, only structured provenance is kept by
     default**: a commit and image digests, each checked for its form. Its output, free-form
     version and claims, its return card's free text and its links are kept only if the
     specification asks: free text can carry a secret into the record.
371. **[A]** *(t)* **A system that stays up across runs and declares no reset cannot be an arm
     treated as independent**: `check` refuses it (T11).
372. **[A]** *(n)* **The clock settings a test run is made with are part of its run specification
     when something is attached, and never when nothing is**, so baselines keep their identity
     (as decision L2 did for what an attached thing is told).
373. **[A]** *(o)* **The runner does not publish to a package index.** From outside the checkout
     it is installed from a path or a git address. Changes if Sam wants a release.

Assumed while building part 4 (each also in `ASSUMPTIONS.md`):

374. **[A]** *(H75)* **A write before the clock starts: refused when?** Only once a run is made (or being made); before any run, a write is stored as before. Assumption k is about a run that exists; refusing in IDLE would change the development stack's behaviour.
375. **[A]** *(H75)* **What does a run made from a run set put in its bundle about the caller?** The attempt id, in the manifest kept with the bundle (provenance), never in the run's identity. Reconciliation can match a bundle to its attempt; the same run stays the same run.
376. **[A]** *(H76)* **How many images does a trial stack build?** One pair per simulator build, tagged by it, built only when missing. The podman machine's disk filled when each project built its own.
377. **[A]** *(H77)* **Which signing algorithms are accepted?** Asymmetric only (RS, PS, ES, EdDSA); a shared secret is refused. A shared secret would need WardSim to hold the system's secret (T6).
378. **[A]** *(H79)* **Until the gate is measured, is "seen" built?** No: filtering and the plain tail stand; "seen" is built only if the measurement earns it. T7 builds it only on the measurement; the measurement needs the stack.
379. **[A]** *(H79)* **Does a stream opened by an attachment without `?subject=` follow anything?** No: its declared `follows` say what the clock waits after. One place to say it; a stream that reads everything need not make the clock wait after everything.
380. **[A]** *(H80)* **Where does a launched system write its return card?** Beside its run card (the folder of `WARDSIM_RUN_CARD`), or in its state folder with carried state. The runner has no server; that folder is the system's own and outside the record.
381. **[A]** *(H82)* **What is "discharges a day"?** `departures-per-day`: patients leaving the hospital (the `departed` point). The forms count points; `departed` is the one every patient passes on leaving.
382. **[A]** *(H84)* **How does the viewer reach a stack that asks every caller for a credential?** Its proxy adds an observer's token the runner makes, only when the browser sends none; in development nothing is added. The browser needs no token; the observer face shows no truth to agents.
383. **[A]** *(code review, finding 2)* **Which run's carried state is handed on?** The output of the last attempt of the arm whose outcome may be judged (`ran` or `ran-degraded`), found from the ledger; a failed, abandoned or interrupted attempt's folder never is. A degraded run still ran the hospital through, and its system wrote its state as it ended; a run that never started wrote nothing to trust.
384. **[A]** *(real stack, H76)* **Is a record entry's `version` part of "the same run"?** No: it leaves the simulation digest, like `seq` and `wallTime`. It is the record server's own count, and depends on how writes were batched to it: two changes to one place in one instant may reach HAPI as one write or two. Seen on the stack (fixture seed 2: same run, a version one lower from 7h34m on). Digests sealed before this differ from new ones; a bundle's stored digest is compared only with one of the same build.
385. **[A]** *(real stack, H76)* **What does a template write for a reference with nothing to point to?** Nothing: a reference whose id is empty (`Location/{place}` for a patient admitted with no place yet) is left out, with the list entry that holds it, and a list left empty. HAPI refuses `Location/` (HAPI-0508), which stopped the conditions hospital being made on the stack; the in-memory record had carried it since part 2.5. The runs of the shipped manifests are unchanged.
386. **[A]** *(real stack, H79)* **Is "seen up to N" earned?** Yes, on the first of T7's two conditions: with filtering on, the short sample trial on the stack spent 48% and 56% of its wall time in tails at a 0.5 s tail (T7's bar: a fifth), and the default 1.5 s could only make it more. No lease was late. Measured from the short trial rather than `h79_gate.py`'s one-day run, to save the warm-up (Sam, 16 December 2026: shorter checks). By T7 it is now to be built, with its three conditions; it is not built yet (`CHANGES_NEEDED.md` §23.13).
387. **[A]** *(second review, finding 5)* **What does the runner do when the gateway will not drain after a run?** Asks twice; then stops the trial with the reason before the next run is made. The run that ended keeps its outcome: not draining is a state of the stack, not of that run. A write in flight would land in the next run's record, which is what H78's drain exists to prevent; recreating the record server is left to whoever runs the stack. The same in `reconcile`.
388. **[A]** *(second review, finding 6)* **How is the run a request named tied to where it takes effect?** The API carries the run it checked on the caller (`caller.run`) to the engine, and the engine's gateway and control face refuse (`stale`) any call whose run is not the run in hand. The two-second cache (§22.3) can then admit nothing into the wrong run.
389. **[A]** *(second review, finding 7)* **Which runs on a stack are a trial's own?** Only those whose exact attempt ids its record holds: the ledger's, and the gate's and baselines' written to `own-attempts.json` before each is made, under an id the record makes once (`record-id`). A trial's name is not unique.
390. **[A]** *(second review, finding 10)* **Judge each arm against a standard, or refuse `standard:`?** Refuse it at `check`, until judging against a standard is built: accepted and never judged, a trial says less than it seems to.
391. **[A]** *(second review, finding 3)* **May carried state be in the trial record?** Yes, as the system's own, under `state/`, which the record's `.gitignore` names; a return card found there is read and removed, so only the filtered copy is kept. A system writes its card beside its run card.
392. **[A]** *(second review, finding 4)* **What may the viewer's proxy token do, and what must a given stack do?** The proxy adds its observer's token to reads (`GET`, `HEAD`) only, and the engine's gateway refuses any write by an observer whatever the access plug-in says. A given stack must refuse a call with no credential and one with a wrong credential (401) before a trial uses it; that is then reported as verified.
393. **[D]** *(Sam, 16 Dec)* **After three review rounds of part 4, what next?** The findings had narrowed to given or shared stacks and to what is written down. The third round's first finding (the given stack's credential check refusing every secured stack) is fixed; the remaining three are logged, not fixed (`CHANGES_NEEDED.md` 25.2–25.4), and there is no further review round. The next step is building agent systems against WardSim, fixing what that turns up.
394. **[D]** *(Sam, 16 Dec)* **How is the documentation laid out, now that parts 1 to 4 are merged?**
     `docs/` holds what is current: `ARCHITECTURE.md`, `DOMAIN.md`, `DEPENDENCIES.md`,
     `VIEWER_DESIGN.md`, `FHIR_COVERAGE.md`, the records (`DECISIONS.md`, `ASSUMPTIONS.md`,
     `CHANGES_NEEDED.md`), `research/` and `findings/`, with an index in `docs/README.md`.
     `docs/guides/` holds the guides (attaching, trials, the judge, the calibrator, STRESS,
     embedding, the viewer's look). `docs/history/` holds the plans, the reviews, the prompts, the
     viewer's mock-up and screenshots, and `PROGRESS.md`, frozen; a new, short `PROGRESS.md` starts
     with the next plan. `docs/fhir-ig/` is untouched. The nine v0.5 documents, `docs/FHIR.md` and
     `dev_prompts/` are deleted; they are at the tag `v0.5.0`. No section of `ARCHITECTURE.md`,
     `DECISIONS.md`, `CHANGES_NEEDED.md` or `VIEWER_DESIGN.md` is renumbered and no assumption
     changes its number, since code cites them. Paths in the eleven hashed content and standards
     files were fixed too, so every content identity moved (`CHANGES_NEEDED.md` §26.1, §26.2).
     A test keeps the links true (`content/tests/test_doc_links.py`).
395. **[D]** *(Sam, 16 Dec; the form **[A]**)* **What does a package's hash cover?** What the
     simulator reads, not what people read. Sam questioned keeping the hashes at all after the
     documentation move made every identity move; they stay, because warm-up keys, trial pins and
     calibrations' staleness depend on them, and without them two different hospitals could be
     compared silently. **[A]** The form: each file's relative path and, for YAML, its parsed data
     as JSON **in the order it is written** (comments and layout do not count; order does: a step
     takes the first `branches_on` rule that matches, and sorted keys let a reordered hospital reuse
     an old warm-up, found by the review of PR #4); any other file by its bytes, which
     covers code and templates a package may carry and anything a plug-in may read; markdown
     (`.md`, `.markdown`, `.rst`) left out. A YAML file that does not parse counts by its bytes.
     The calibrator's digest of a standard (`folder_digest`) is the same, written again because the
     calibrator imports only the contracts. Unknown files count by their bytes rather than being
     left out: a false alarm is better than a silent wrong comparison. Every identity moves once
     more. `test_every_shipped_configuration_names_packages_that_exist` stays in `make ci`: a
     configuration whose hashes are stale is refused when a run uses it, so the test guards that
     shipped content can run (`CHANGES_NEEDED.md` §26.1, §26.2).

## 33. The test clean-up (16 December 2026)

The plan is `working/test-review/PLAN.md` (not committed), carried out on the branch
`test-cleanup` in six stages. CI on `main` had gone red again and again from tests that lean on
wall time or on what another test left behind (`findings/flaky-tests.md`, `CHANGES_NEEDED.md`
§27). Decisions 396–398 are Sam's; 399–405 were taken while doing it.

396. **[D]** *(Sam, 16 Dec)* **Six answers to the plan's questions.** (1) A slow tier that does
     not run on pull requests: multi-week whole-hospital runs and whole calibrations run nightly on
     `main` and before a release. (2) The wards' tolerance bands (`content/tests/test_wards.py`)
     go to the slow tier now, and are deleted once a judged baseline is part of a release: the
     judge does that job against a standard. (3) Shipped configurations pinning package hashes is
     not a test (`test_every_shipped_configuration_names_packages_that_exist` is gone);
     `wardsim-calibrate check` reports a stale calibration. This replaces the last sentence of
     decision 395. (4) The dead v0.5 modules in `shared/wardsim_fhir` (`seed_loader.py`, `tz.py`,
     `bundle_builder.py`) and their tests are deleted; `terminology.py` stays, with about ten
     tests. (5) The tests that need a real stack are cut to three (the engine as a process over
     real NATS, the stored stream catching up, the two HAPI calls production makes) and run
     nightly against containers started for the job. (6) The documentation link check is out of
     pytest, in a quick job of its own (`scripts/check_doc_links.py`, `make check-links`), and
     does not fail on paths named in `CHANGES_NEEDED.md` and `findings/`.
397. **[D]** *(Sam, 16 Dec)* **The rule for whether a test stays.** All three must hold: it fails
     for a defect someone would meet (a run that changes, a record that is wrong, a refusal that
     should have happened, a contract another system relies on); it cannot fail for anything
     else (time passing, another test, the machine, a reworded sentence, a renamed CSS class, a
     list meant to grow); and nothing cheaper already covers it. What it keeps without argument:
     shipped runs unchanged; the same seed gives the same run, in any process; the gateway's
     capture tests; every example in the agent and attaching guides works; the record is
     well-formed FHIR; the engine names no kind of unit; the Record lens shows nothing from the
     truth; the walls around the outsiders; the UI reducer agreeing with the Python one.
398. **[D]** *(Sam, 16 Dec)* **The slow tier.** A `slow` pytest marker, deselected by default;
     `make test-slow`; `.github/workflows/nightly.yml` runs it and the real-stack tests nightly on
     `main` and by hand. Nothing in it is deleted; it is moved. What is in it, and how to run it
     by hand, is in `CONTRIBUTING.md` ("The tests"). A new test of more than ten seconds goes in
     it or is justified in its commit.
399. **[A]** **How does a stopped run's log record the stop (25.5)?** A control call holds a
     bundle's background close until it is recorded (`EngineHost.handling_call`); a run that
     completes is unchanged. The close waits for every call in flight, not only the stop: an
     entry of any call before the close belongs in the log.
400. **[A]** **How is a host ended?** `EngineHost.close()` joins what the host started (a run
     being made, a bundle's close) and the clock's thread (`KernelClock.join`, added for it); it
     does not reset what was in hand. The trial runner's watch interval is a parameter whose
     default is the 0.5 s it was. These, and 399, are the only changes to product code, apart
     from decision 396's deletions.
401. **[A]** **What does the thread check allow?** It fails a test whose engine threads are still
     alive after it, after waiting up to 30 s for one that is ending: a clock writes its last
     entry, or a stopped run's bundle closes, a moment after the state a test waits for. The wait
     is for the thread to end, so no thread ever reaches the next test.
402. **[A]** **The module-wide patches** (`view.build`, `RunBundle.log`, `warmup.MemoryBackend`)
     stay patches, not values given to each host: that would change product code beyond 399–400.
     The thread check makes them safe: only the patching test's own threads can reach them.
403. **[A]** **The ceilings.** `wait_until` waits up to 120 s by default; a test that hangs fails
     after 600 s (pytest-timeout) and a UI test after 15 s; Testing Library waits up to 4 s for a
     state. They are ceilings for a loaded machine, never margins: reaching one is a failure.
404. **[A]** **Which duplicate run digests go?** `wrong-record` and `gappy-record` in
     `test_runs_unchanged.py`: their logs' digest was `human-limits`' exactly, which stays (the
     plan said "three record-fault cases"; the third equal digest is `human-limits`').
405. **[A]** **Not done, and why** (`CHANGES_NEEDED.md` §28): one paused world for the five lever
     writes (they would act on one another's patients); the calibrator's stage tests in process
     (its command runner would have to become a parameter); the engine's slowness under overload
     that makes `test_course.py` and `test_upkeep.py` slow (an engine change); and the run-set
     runner stopping, at its time limit, a run that has just completed (28.4, found under load;
     an engine change, so its test now holds its run with a lease).

## 34. A trial's clock, judged (17 December 2026)

WardLab's request of 17 December 2026 (`docs/requests/2026-12-17-trial-clock-settings.md` in
WardLab, items 11–13 of its `docs/WARDSIM_CHANGES.md`): an attached trial could be judged or on
time, not both. A test run made with a clock setting carries it in its run specification
(decision 372), and the judge let an `attached` pair differ only in `attached` and
`attachOptions`, so every trial that set `clock:` was refused, WardSim's own sample included. A
trial that set none was judged, but its test runs had the run manifest's clock, and the shipped
manifests set no tail: every lease came late and every run was `ran-degraded`. The hold limit was
named in the guide but its default, how it counts and how a trial sets it were not. Built on the
branch `trial-clock-settings`; nothing of WardLab was changed.

406. **[A]** **May an `attached` pair differ in its clock?** Yes, when one of its two runs has
     nothing attached; when both have something attached their clocks must be the same, and under
     any other declared difference a clock is refused (`judge/wardsim_judge/pairs.py`
     `AGAINST_NOTHING`). Safe because a run with nothing attached never carries a clock and its
     clock waits for nobody, checked in the code: `settings_for_run_set` gives it `UNATTENDED`
     and `clock_in_spec=False`; `effective_run_spec` writes `clock` only `if attached and clock`;
     the headless `predicted_spec` passes no clock at all. The clock decides how long the
     simulator waits for what is attached, so it belongs to the declared difference, as what the
     attached thing is told does (`attachOptions`, decision L2). Repeats of one side must still
     be the same run in every field. A test (`trial/tests/test_judged_with_a_clock.py`) takes a
     pair made by the runner with a clock setting through the real judge; with the judge as it
     was, it fails with WardLab's refusal word for word.
407. **[A]** **What clock does a test run have when the trial names none?** The simulator's own
     defaults (a 1.5 s tail, after a publish too; a 600 s hold limit; a 120 s lease time to
     live), never the run manifest's. The runner sends the trial's clock with every attached
     run, empty if the trial gives none, and the control face takes a clock given empty as "the
     simulator's for every field" and makes it part of the run's identity. The contract already
     said "defaults are the simulator's own" (`TrialClock`); the code gave the manifest's, and the
     shipped manifests set `tail_seconds: 0` and `tail_after_publish: false` because they are
     written for runs with nobody to wait for. This is WardLab's "a default above zero whenever
     an arm has something attached". Not done in the engine for every attached run: a headless
     run set with the scripted client or a script attached keeps its manifest's clock, so its
     runs stay as they were. Runs of the shipped manifests are unchanged; a trial's test runs
     with no `clock:` are not, and their identity now carries the clock.
408. **[A]** **What is the hold limit, and is it a contract?** Yes, published in
     `ATTACHING.md` with the tail and the lease time to live, and their defaults: the longest one
     unbroken hold may last, in wall-clock seconds, from the first lease taken while the clock was
     free until no lease is in hand; one limit for every lease and gateway write together;
     **renewals count towards it** (a renewal moves its lease's expiry, never the hold's start),
     as the kernel clock has always done (`KernelClock`, `_hold_started`). A trial sets it with
     `clock.maxHoldSeconds` and says `count` with `limits.holdLimit: count`; both fields existed,
     only the judge's refusal made setting it cost the judgement. The published defaults are
     tested against `ClockSettings` so the guide cannot drift.
409. **[A]** **How does a runner test reach the real engine without importing it?** Through a
     stand-in for the stack's HTTP face over the engine in process (`testing/engine_stack.py`),
     given to the test by a root `conftest.py` fixture, `engine_stack`. The runner talks to it
     with its own `StackClient` as it talks to a real stack, and the run is made from the body the
     API forwards (`RunCreateRequest`, `None`s left out). Rule 1 (the runner and its tests import
     the contracts and nothing else of WardSim's) is kept; a real stack needs podman and image
     builds, too much for `make ci`. The stand-in has no broker or FHIR server, and starts a run
     with something attached only once its system has called, so a quick run is never `silent`
     by a race.
410. **[A]** **`PROGRESS.md`'s H83 line says the short sample trial was "judged and reported".**
     It was refused: at the time a refused judgement was still printed as judged (second review,
     item 8), as WardLab found. `docs/history/PROGRESS.md` is frozen, so it is corrected here
     and in `CHANGES_NEEDED.md` 29.3, not there.

## 35. Part 5: a patient who changes (17 December 2026)

WardLab's request of 17 December 2026 (`docs/requests/2026-12-17-scenarios-to-demonstrate.md` in
WardLab) asked for five scenarios that pass five tests: something to gain, earned from the record,
no one-line rule best, doing it badly costs, no trick wins. Part 5
(`docs/history/plans/DEVELOPMENT_PLAN_PART5.md`, phases H86–H98, branch
`part-5-clinical-course`) answers its scenario 1, catching the patient who is getting worse.

411. **[D]** *(Sam, 17 Dec)* **The milestone is scenario 1.** WardLab builds an agent system
     against it; the other scenarios and a demonstration of a guideline system (such as
     Carewright) follow in later parts (the plan's §6).
412. **[D]** *(Sam, 17 Dec)* **Eleven standing rules for clinical modelling**, binding this part
     and every part after it (the plan's §2): clinical data in the record is standard FHIR with
     verified codes and no WardSim code system or extension for it; who the patient is is apart
     from why they came, through a patient source that is a seam; state has many dimensions and
     many kinds of episode; anything done may have a declared effect; what the hospital does
     shows in the record when it does it; the engine names nothing clinical; determinism, with
     state worked out when someone looks and every draw named by patient and purpose; off until
     content turns it on; the simulator does not judge and is not tuned for agents to win; every
     number traces to the register; what is assumption is said to be assumption.
413. **[D]** *(Sam, 17 Dec)* **The plan's seven questions, as answered.** (1) Part 2.5's abstract
     level (`course.py`) is left working beside the new model and retired in a later part.
     (2) The main consequence of a patient nobody catches is an unplanned move to intensive
     care, a real countable event that uses a bed; a harm event is kept beside it, labelled as
     our assumption wherever reported. (3) Decision §9 is amended (414). (4) No clinician's
     review is a gate; the best assumptions the sources support are made, said to be
     assumptions, and the model is labelled as not clinically reviewed. (5) No dataset that
     needs a signed agreement (MIMIC-IV, eICU) is downloaded; the research notes where one would
     tighten a number. (6) One kind of short note is in the milestone: a nurse's concern,
     assembled from phrases in content; no model writes text in WardSim. (7) The patients are
     the seven conditions the population already names, plus trouble that begins in hospital
     (infections acquired after admission and sepsis from them, pressure injuries, injury from
     care given wrongly or missed), plus long-term conditions drawn together as they occur in
     real patients, with a course that makes sense with them.
414. **[D]** *(Sam, 17 Dec)* **Decision §9 amended: an episode of worsening responds to what is
     done and when.** Stay length is still drawn at arrival until the part that builds
     scenario 2. Everything else in §9 stands.
415. **[D]** *(Sam, 17 Dec)* **No clinician's review is a gate, and no restricted dataset is
     downloaded** (413, answers 4 and 5). Research is desk research from published literature
     and what the project holds; Synthea is read about, not run.

416. **[A]** *(H88)* **How many hidden dimensions, and which?** Five: breathing, circulation, awareness, temperature, glucose; 0 at rest, 1 at the level needing intensive care.
     *Why:* Four are what NEWS2 reads; the fifth is what a bedside glucose reads. Fewer make every episode alike; more cannot be sourced (L8 §1).
     *If wrong:* Add or merge dimensions in content; the engine knows none by name.
417. **[A]** *(H88)* **May NEWS2 be put in content?** Yes, unchanged, with the RCP's acknowledgement in content and the guide.
     *Why:* The RCP states no copyright restriction if acknowledged and unchanged (L1 §3, High; software use from the e-learning FAQ, Medium).
     *If wrong:* Use the same table named as our own unvalidated score.
418. **[A]** *(H88)* **Who answers worsening besides the response team?** The ward's own doctors, at 5–6 or a single 3 (NEWS2's urgent ward-based response), as a second responder.
     *Why:* With the team alone, calibration left 90% of serious episodes unanswered, a baseline worse than any source: gain made by the model (L8 §9.1).
     *If wrong:* Drop the second responder; the baseline gets much worse and the gain is not found but made.
419. **[A]** *(H88)* **What does a late response cost? (where harm rests)** A response turns an episode back on the ward with a chance falling in a straight line with how far along its run-up it is (1.0 at onset, about 3 lost per run-up); otherwise it holds it while intensive care is arranged.
     *Why:* Solved to two sourced figures: 0.29 of responses to serious episodes end on the ward, late calls have 1.7 times the odds of intensive care (Low, observational; MERIT found no benefit) (L8 §7).
     *If wrong:* The gain a reader of the truth shows shrinks; its direction stays. The largest assumption of part 5.
420. **[A]** *(H88)* **How many episodes are serious, and how readily do staff call?** Solved so the calibrated baseline gives 45 unplanned moves to intensive care and 30 team calls per 1,000 admissions, 0.37 of calls for patients with nothing serious.
     *Why:* No source gives the serious share or the per-look chance of a call; three sourced outcomes fix them (L8 §5, §8).
     *If wrong:* Re-solve on the engine's calibrated set-up (H95).
421. **[A]** *(H88)* **Can anyone reach a sudden episode?** No: it reaches the intensive-care level within minutes of onset.
     *Why:* 0.35 of events give no warning in vital signs (`p5_event_no_prodrome_share`).
     *If wrong:* A reader of the truth gains more.
422. **[A]** *(H88)* **What does 0.25 of night observations taken (against 0.73 in the afternoon) mean?** A scheduled night observation (00:00–05:59) is missed, left to the next interval, with 1 − 0.25/0.73.
     *Why:* The figure is a share of scheduled observations taken; read as relative to the afternoon.
     *If wrong:* Use 0.75 missed: nights much worse.
423. **[A]** *(H88)* **What is the consequence of state left high?** A dimension at its intensive-care level for 30 minutes asks for an unplanned move to intensive care, which takes a bed; a harm event is logged beside it, labelled assumed.
     *Why:* Decision 413 (2); 30 minutes has no source.
     *If wrong:* Change the time; or count harm only.
424. **[A]** *(H88)* **How long does a response hold an episode it does not end?** Two hours, while intensive care is arranged.
     *Why:* No source; the team's attendance (35 min) plus arranging a bed.
     *If wrong:* Longer holds make a late response cost less.
425. **[A]** *(H88)* **How are long-term conditions drawn?** L5's five-class mixture, age band by journey, classes tilted by journey; diabetes treatment and carbon-dioxide retention drawn after; the patient's age for the record follows the drawn band.
     *Why:* No open inpatient class table exists; the fit is within about five points of HCUP figures (L5 Q2).
     *If wrong:* Replace the class tables with a published or fitted one; the seam is the patient source.
426. **[A]** *(H88)* **What links readings to the hidden state, and how noisy are they?** Weights and the shape of a serious episode (quick at first, then steady) fitted so it reaches NEWS2 5 near its onset and 7 about a third of the way along its run-up; noise within the device standards.
     *Why:* Between-observation change in a stable patient was not found (L3); lead times from `p5_news_lead_time_h`.
     *If wrong:* Refit when ward vital-sign data are available.
427. **[A]** *(H88)* **H88's fourth test: does a blunt rule do worse than baseline?** Recorded as met in team load and waits, not in moves to intensive care; not tuned to make it so.
     *Why:* On paper the ward's own doctors answer most worsening, so a saturated team costs time, not outcomes; H97 tests the nurse-time cost of assessments in the engine.
     *If wrong:* If H97 also shows no cost in outcomes, say so to WardLab.
428. **[A]** *(H88)* **Where does the clinical model live?** Dimensions, episodes, backgrounds and readings in the population package; scores, intervals, calling and effects of steps in the hospital package; calling shares in the behaviour package.
     *Why:* Who the patient is and what happens to them is the population's; what the hospital measures and does is the hospital's.
     *If wrong:* Move a part between packages; the loader checks names across them.
429. **[A]** *(H97)* **How are scenario 1's scripts run?** Headless, with `wardsim run set` and
     scripts attached as `attached: [script]`, as the lever audit was, and judged with the new
     `wardsim-judge scenario-1`; not through `wardsim-trial` against a stack of its own.
     *Why:* the question is what the hospital does under each rule, which the headless runner
     answers with the same engine and the same writes an agent makes; a real stack needs podman,
     image builds and HAPI for each of six arms of five seeds, and part 1's §0.45 says not to
     stand up servers to measure. *If wrong:* run the same run sets through the trial runner; the
     scripts and run sets carry over.
430. **[A]** *(H96)* **Where do scenario 1's measures live?** In their own module and command
     (`wardsim_judge/scenario1.py`, `wardsim-judge scenario-1`), with what they need to know of the
     hospital in `wardsim_judge/scenarios/scenario-1.yaml` (shipped in the judge's wheel; moved
     there from `judge/scenarios/` after the review, decision 431), not among `judge/measures/`.
     *Why:* adding them
     to the judge's measure definitions would change the identity of every judgement made with
     them, and their cases do not fit the judgement contract's form without changing it. *If
     wrong:* move them into the measure definitions and the contract, and make every judgement
     again.
431. **[A]** *(after H98)* **What the outside review of part 5 changed.** A review of the four
     commits by another model found thirteen faults; each was confirmed in the code and fixed,
     with a regression test, and H97 was run again. Of what each fix decided:
     - *An unplanned move to intensive care is counted when the patient is admitted there*, at
       the moment the need arose; every need, met or not, is its own measure
       (`critical-care-needed`). *Why:* a need with no bed by the end of the run is not a move.
     - *Harm is logged beside each unplanned move* (`also_is`), as decision 423 always said, as
       well as for severe low glucose. *Why:* the content had left it out, so "harm" meant low
       glucose alone. *If wrong:* harm and moves would be one measure; keep them apart in content.
     - *Time already at a level counts* when anything else changes: a consequence's deadline is
       reckoned from when the stretch at the level began, not from the latest change.
     - *An occurrence added during an exposure leaves the exposure running.*
     - *Only an observation may be missed outright* (`due-missed-share`); other dues — a call for
       help — keep their own wait, lapse and fall. *Why:* the share was found for observations
       (L2, `p5_observations_missed_share`). *If wrong:* give each due its own share in content.
     - *A step that measures writes its panel once*, with the readings.
     - *The judge reads episodes already under way from the opening state; each serious episode
       is a case; each sign is matched to the first response at or after it* (a response before
       the sign and none after is listed, not timed); *staff time is the part of each stretch
       inside the measured period*; *a pair is checked as every paired judgement is*
       (`pairs.check_pair`); *the scenario's definition ships in the judge's wheel*.
     - *The runner script runs the baseline first and fails when a run or a judgement fails.*
432. **[A]** *(after H98)* **What the second outside review of part 5 changed.** Eleven findings
     (`working/part5-code-review/FINDINGS.md`), each read against the code. Eight held and were
     fixed with a regression test; three did not hold as written:
     - *1, a missed call repeats at the same score: not a fault.* The call draw is named by
       patient, unit, level and reason, not by the moment, so a call missed at a level stays
       missed until the level changes. That is what the source counts: patients who meet the
       criteria and are never called (`p5_criteria_met_never_called`, 0.69, per patient), and
       the share was set with the draw so named. A draw per observation would make "never
       called" vanish over a stay and break the calibration. Only the docstring, which said
       "the moment", was wrong; it is corrected. *If wrong:* name the draw by the moment and
       solve `call-miss-share` again per observation.
     - *8, an effect that did nothing counts as a response: kept, the wording fixed.* The
       measure is time to a response — the team or the ward's doctors at the bedside — and what
       came of it is in the counts of moves and harm. The definition now says "whatever came of
       it" instead of "acted on the patient's state".
     - *2, no second call after the team's hold lapses: not a fault.* The only hold in the
       content is the one while intensive care is arranged after a response that did not turn
       the episode back (decision 424); when it runs out the patient goes on to intensive care,
       as meant. Letting the same score call again once it ran out was tried: the team was
       called back every two hours, each call held the episode afresh so it never reached
       intensive care, and calls in the calibrated set-up rose to 155, 80 and 24 per 1,000 over
       three seeds against the sourced 15–60. Reverted; the docstring now says why. *If wrong:*
       if content gives a hold that is not a bridge to intensive care, let that one lapse.
     - *3:* a call is answered only by the service called; a review only by the review's.
     - *4:* an effect's draws are named by the episode's kind (a patient has each kind once),
       never by its place in the patient's list.
     - *5:* a consequence due while the patient is between units waits and is reckoned again
       when they reach one; for a patient already in a unit that answers the service it asks
       for, nothing is asked and nothing is logged as a move or as harm
       (`consequence_already_there`).
     - *6:* whole-number scores are written as integers (`valueInteger: 7`). Checked
       against HAPI on 18 December 2026, on a stack built from the branch: stored as `valueInteger`.
     - *7:* scenario 1's measures refuse a run set with repeats rather than read the first.
     - *9:* rates are per 1,000 patients on a ward in the measured period — admitted in it, or
       admitted before and still in care when it opened — and count those patients only.
     - *10, 11:* putting packages together refuses a score a unit names that the hospital does
       not define, a step's effect no episode kind responds to, a reading a score reads that
       the population does not define, a banded value no part of a score takes, and a
       parameter a consequence draws that nobody sets.

## 36. The UI's navigation, the Record restyled, and a patient's story (21 December 2026)

`working/ui-navigation/PLAN.md` (parts A–E and D2, Sam's answers of 21 December 2026), built on
branch `ui-0.10.1`. Its record is `docs/history/ui-0.10.1.md`.

433. **[D]** *(Sam, 21 Dec)* **The hospital's calling rule is served with a run's layout.** The
     engine writes into `layout.json` each unit's `calls` that adds up a score (`unit`, `score`,
     `review`, `call`) and, for each score, the codes its template writes the total under
     (`scores`), read from content by `wardsim_content.calling_rules_of`. The viewer and the Record
     page shade by these and name no score or number. The run's log, its truth and its record are
     unchanged: only what the viewer is served gains these keys. A run made before 0.10.1 has
     none, and nothing is shaded on it.
434. **[D]** *(Sam, 21 Dec)* **One frame.** Every page has the same bar, drawn with the viewer's
     header classes: WardSim and Runs lead to the run list, Record to `/ehr`, then what the page is
     as a trail whose parts but the last are links, then the clock where there is one. In embed
     mode nothing of it is drawn. A dead address and a run that is not there say what was not
     found and lead to the runs. The Mantine shell (side bar, white header, status bar) is gone.
435. **[D]** *(Sam, 21 Dec)* **One name, "Record", and the Record pages in the viewer's look.**
     No "EHR" on screen; the route `/ehr` stays. Every page under `/ehr` is drawn with the viewer's
     stylesheet: its tokens and type, its list table, pills with counts, banner. Mantine, its
     themes and PostCSS preset are removed from the UI, which nothing else used. The viewer's own
     button is "Open their record in this run": the record of the run being replayed, at the
     playhead; the Record page is what the record server holds now.
436. **[D]** *(Sam, 21 Dec)* **A score is shaded by the hospital's own published rule** — one
     shade from the total at which the ward asks for a review, a stronger one from the total at
     which it calls the team — with the figure always in bold beside the shade. It restates the
     rule; it judges nobody. The one exception to the viewer's "nothing says good or bad", written
     in the stylesheet's first comment. The single-part trigger (`part_level`) is not shaded: a
     total does not show which part scored. Where units' rules for a score differ and the page
     cannot tell whose applies (the Record page, the Record lens), nothing is shaded.
437. **[A]** **Where a patient's latest score comes from on the board.** Truth lens: the world's
     last measured score (`clinical.last`), by the rule of the unit they are in. Record lens: the
     record's newest score Observation among the newest four Observation writes about them, by
     the rule every unit shares. A mark is drawn only at or past the review total, so the board
     is not covered in figures. *If wrong:* draw every patient's figure.
438. **[A]** **Made, Length and Ended on the run list** come from the bundle as it is:
     `made` is when its `manifest.json` was written (UTC); `lengthSeconds` is the simulated span
     its view index covers after any warm-up (a stopped run is as long as it went); `ended` is
     `completed` or `stopped` once the identity has a simulation digest, else `null`. *If wrong:*
     write the times into the bundle when the run is made and ends.
439. **[A]** **Short labels for bedside readings come from the layout's words**: a `codes` list in
     `community-200-clinical/layout.yaml` names each code its ward templates write ("Respiratory
     rate" for LOINC 9279-1), and the package check refuses a code no template of the package
     writes. Not `code.text` in the templates, which was tried first: a run's log carries the
     bodies it writes to the record, so that changed seed 1's simulation digest, and the ward
     unit files are being changed on another branch. The layout is read by the viewer only, so a
     run is the same with or without it. The bedside search reads the `exam` category too, where
     the awareness scale is filed.
440. **[A]** **The manifest list is kept until the content changes** (CHANGES_NEEDED 30.13):
     the engine works it out once and answers again from memory while the number of content files
     and the newest one's time stay the same.
441. **[A]** **30.15's cause.** The viewer's patient record view said "Not registered yet" while
     the patient's history was still being read through the lookups, which on a live run is slow:
     the empty list it began with was taken for an empty record. It now says "Reading their
     record…" until the read is done. Not seen on a live run since: the development stack was
     not given a new run for it.
442. **[D]** *(Sam, 21 Dec; D2)* **A patient's story** in the viewer's patient record view, its
     first section: time across, from their first entry to the playhead; their score at each set
     as a stepped line over the hospital's bands; a mark for each note, each `Task` with the
     identity that wrote it (from the log's `actor`, which the record does not hold), each
     attendance — a visit written finished and either begun and ended together or written by
     someone who came — and, under the Truth lens only, the start of each episode; the same in
     words below, each moment a link that moves the playhead. Lane names come from the layout's
     chart sections.

## 37. WardLab's requests for 0.10.1 (21 December 2026)

From WardLab's `docs/WARDSIM_CHANGES.md` items 15–18 and its request
`docs/requests/2026-12-18-scenario-1-from-outside.md`, reviewed and planned in
`working/wardlab-0.10.1/PLAN.md`, built on the branch `wardlab-0.10.1`. Sam's answers (21 December
2026): request 5 whole; a `Task` nothing answers becomes `rejected`; the guide is made to match the
hospital, and the hospital is not changed; the patient's story (request 8) goes to the UI branch.

443. **[A]** **Whose address is in an answer?** The gateway's, as the caller addressed it: the
     request's scheme and `Host`, or `X-Forwarded-Proto`, `X-Forwarded-Host` and
     `X-Forwarded-Prefix` when a proxy sets them, and `/fhir`. Rewritten on the parsed answer's
     known fields — a bundle's links, each entry's `fullUrl` and response `location`, a capability
     statement's `implementation.url`, and the `Location` and `Content-Location` headers — and only
     an absolute address on the record server's base path; never by replacing text in a body.
     `GET /fhir?_getpages=…` is answered, and the UI's proxy forwards the bare `/fhir` with the
     caller's host. A page asked for after the record was emptied for a new run, which the record
     server answers `410` ("Search ID … does not exist and may have expired", seen on the running
     server), is the gateway's own `410` refusal (`page_gone`). The default page size (20) is
     pinned in both compose files and the Helm chart; the record server sets no largest `_count`
     (20,000 were answered whole when asked of it), and none is pinned, so nothing an agent or the
     viewer does today is cut short. *Why:* a system attached to WardSim reaches only the gateway;
     the record server's address is unreachable from outside the stack. *If wrong:* configure the
     record server's own address (`hapi.fhir.server_address`) to the gateway's and drop the
     rewrite; that cannot follow a caller who uses another name for the same stack.
444. **[A]** **Where is an event about a patient filed?** By the record: a resource with a place
     of its own by that place's unit, as before; otherwise by its `encounter` (or
     `context.encounter`) if that names a place, else by its patient (`subject`, or a `Task`'s
     `for`) — the unit of the patient's newest `Encounter` in progress that names a place; else
     `_`. The publisher keeps a map of patient to unit from the Encounter writes that pass it,
     seeded once from the engine's copy of the record, so no event costs a search. Applied to
     every resource with no place, not only the three WardLab named (Observation, Task,
     DocumentReference): a `Condition` or a `Communication` about a patient is filed the same way.
     The simulation digest does not cover events, so no run's digest moves. *Why:* the rule is
     general, and a follower of one ward wants everything about its patients. *If wrong:* narrow
     the rule to the three resource types in `events.record_unit`.
445. **[A]** **How does a look name what asked for it, and what becomes of a Task nobody can
     answer?** The documenter's context gains `{origin}` — the record reference that asked for
     the work a measuring step does (`Request.origin`, `Task/<id>`) — given only when there is
     one, and passed as written; the clinical wards' panel and score carry
     `basedOn: [{reference: '{origin}'}]`. A reference that is a placeholder alone with nothing to
     put in it is left out, with what holds it (a new template rule; no shipped template had such
     a reference), so a set nobody asked for is written exactly as before. A `Task` with a service
     coding and a subject the hospital knows, that no unit answers for that subject, is set
     `rejected` at once with `statusReason.text` "No unit answers '<service>' for a patient where
     this one lies." (Sam's answer 4). A `Task` with no service coding, or for a subject the
     hospital does not know, is left as written. **Found by building, not in the plan:** a look
     already asked for when the patient left the ward was never ended — the case stayed active and
     the request open for ever (seen in a run of the practice fixture), keeping the departed
     patient in memory. Now work asked for from the record (a request with an origin), to be done
     to the patient where they lie (`patient_comes: false`), not begun when the patient leaves
     that unit, is ended: its steps cancelled, its request closed with the outcome
     `cancelled:The patient left the unit before it was done.`, and its Task set **`cancelled`**
     (not `rejected`: nobody turned it down) with that reason. Only such requests: the hospital's
     own work is untouched, so a run with nothing attached is as it was (checked, §3 of the plan).
     *If wrong:* `rejected` for both, a one-word change in `triggers.py`.
     **What a real record server did with it** (review of 0.10.1, 21 December 2026): on a stack
     of its own (HAPI v7.4.0 on H2, NATS, the engine and the API from this branch at 0e99d47),
     a clinical demonstration run started, and a `Task` for `assessment` written for a patient
     lying on a ward. HAPI refused the instant's whole transaction — `422`, "HAPI-0931: Invalid
     reference found at path 'Observation.basedOn'. Resource type 'Task' is not valid for this
     path" — the record writer raised, and **the run failed**. The same answer came to one
     `PUT` of such an Observation. FHIR R4 lets `Observation.basedOn` name only a CarePlan,
     DeviceRequest, ImmunizationRecommendation, MedicationRequest, NutritionOrder or
     ServiceRequest; the fake record server the tests use checks no target type, so nothing
     showed it. Replaced by decision 454: the link is now the Task's (`output`), and the same
     steps on the same kind of stack then gave a `completed` Task whose `output` names the panel
     and the score, no refused write, and a run that went on. The first `Task` written in that
     check, for a patient whose newest stay was in intensive care, was `rejected` as it should
     be; that patient's ward stay was still `in-progress` beside it (`CHANGES_NEEDED.md` 33.16).
446. **[A]** **Which way is each flow measure the worse?** Data, on each of the 44 definitions
     in `judge/measures/community-200.yaml` (`worse`), and on `DescribedMeasure`, never on
     `MeasureSpec` (which a standard's figure must match field by field). Higher: the waits, the
     delays, the turnarounds, the shares that left unseen, cancelled, ran late or stayed long in
     recovery, and every guard counting harm, work missed, interruptions or intentions open.
     Lower: the share of first cases on time. Neither, where it is not plain: throughput,
     arrivals, occupancy, lengths of stay, the shares admitted, clinic bookings not attended,
     devices out of service, and all 24 who-arrives measures (the default). A judgement against a
     baseline gains `baselineBySeed`, `unit` and `worse`; `bySeed` stays the test side's, now said
     in the contract and in `JUDGE.md`. The report's "guards that moved the wrong way" follows
     `worse`; for a judgement written before 0.10.1, with none, up is read as worse, as before.
     The measures' digest changes, so a judgement's `identity` does too. *If wrong:* change the
     word in the definition; nothing else.
447. **[A]** **A scenario's judgement, and its directions.** `wardsim.scenario-judgement/1`, a
     contract that names no scenario (a name is a string), written by a general
     `wardsim-judge scenario --name <scenario>`; `scenario-1` is its short form, and its older
     output (no contract name) is gone. The paired interval is `pairs.paired_interval`, the
     flow judgement's own code, moved into a function both use. Repeats of a seed are averaged
     with their within-seed spread, as the flow judgement does, instead of refused: nothing was
     measured to say the spread is large. The units and directions of scenario 1's eleven
     measures are data in `wardsim_judge/scenarios/scenario-1.yaml`: higher is worse for
     `sign-to-response`, `unplanned-critical-care`, `critical-care-needed`, `harm-assumed` and
     `team-calls-needless`; `serious-episodes` and `ward-admissions` are neither (nothing attached
     changes them); `team-calls`, `team-busy`, `looks-asked` and `nurse-time-for-requests` are
     neither, described as costs. The judge states a direction; it sets no target. The cases that
     differ between the arms are given for every measure with cases, for each seed run once on
     each side. *If wrong:* restore the refusal of repeats in `scenario_judging.judge_scenario`;
     change a direction in the data.
448. **[A]** **How the trial runner judges a scenario.** `TrialSpec.scenarios` (empty by
     default, so every existing specification is unchanged); for each comparison and each
     scenario, the judge's `scenario` command on the pair's indexes, writing
     `judgements/<pair>.<scenario>.json` and `.md`, and a section of `report.md` after the flow
     judgement's. A refusal is recorded as the flow judgement's is: the trial ends `refused`, and
     the flow judgement stands. `wardsim-trial check` runs the judge's `describe` and refuses a
     scenario it does not list (and says so if the judge cannot answer). *If wrong:* let a
     refused scenario leave the trial `judged`, with the refusal in the report only.
449. **[A]** **The scenario guide made true to the hospital** (Sam's answer 3). The response team
     is two response nurses each shift and an attendance takes one, so a third call waits; the
     guide said "one team; a second call waits". A ward nurse may decline a look: the behaviour
     package `clinical` binds `deferral: by_rate` with `decline-share` 0.1 for a patient lying
     outside the ward's own service (an outlier) — **the plan said no code path refuses one; it
     was wrong**. A declined look is not ended; another nurse may do it, and it waits until one
     does or the patient leaves. The hospital is not changed in 0.10.1. *If wrong:* change the
     content in a later release, with the unchanged-runs digests taken again and said.
450. **[A]** **A stack run and a kept warm-up.** Read from the code, not run: the trial's own
     stack mounts the record's `warm-ups/` folder as the engine's `WARDSIM_WARM_UP_CACHE`, the
     folder the headless baselines keep theirs in; a warm-up's key is the build, the package
     digests, the manifest and the seed, and a test run's clock is given apart from its manifest,
     so the key is the same; the build check refuses a stack of another build first. So a stack
     run starts from the warm-up its seed's headless baseline kept. Said in `TRIALS.md`. Seeds
     side by side (the rest of WardLab's request 7) are left for 0.11, as the plan says. *If
     wrong:* the first stack run of a trial would show a warm-up of its own in the engine's log;
     then compare the two keys.
451. **[A]** **Are a seed's runs unchanged from 0.10.0? The check, and what it found.** Seeds 1
     to 3 of `hospital-week-clinical-demonstration` were run headless (`wardsim run set`, no
     warm-up cache) on the tag `v0.10.0` and on this branch. **What a run does is unchanged**: the
     openings are identical, every run has the same number of entries, all 68 flow measures and
     every scenario-1 value and case are identical on every seed, the two-day log digest of the
     clinical demonstration (now pinned in `content/tests/test_runs_unchanged.py`) is 0.10.0's,
     and a second run of seed 1 on this branch has exactly the simulation digest of 0.10.0's first.
     **But the simulation digests of a seed are not stable from one execution to the next, on
     0.10.0 as here**: two runs of seed 1 on `v0.10.0` itself differ in 2 entries; the branch's
     first runs differ from 0.10.0's in 9, 4 and 10 entries of about 390,000, each a few steps
     at one instant taken in another order, or a step given another clock-event number. That is
     the signature of something iterated in an order that changes between processes (a set of
     strings, whose order follows Python's per-process hash seed) at a moment two things fall due
     together; not found in this session (`CHANGES_NEEDED.md` 33.15, and 32.9, found by the UI branch the
     same day: the event ids differ between executions, and where two steps fall due at one
     instant the order they are taken in can follow them). So the honest answer to
     WardLab: 0.10.1 changes nothing a seed does with nothing attached, and 0.10.0's own digests
     of the clinical demonstration were not reproducible to the last entry either. Found and
     fixed the same day: decision 452.
452. **[A]** **Why a seed's digest varied, and the fix.** Logging every event the clock scheduled,
     in two executions of seed 1, put the first difference at one instant where a physician learnt
     a fact: `Knowledge.learn` dispatched `{*units of the patient, the person's unit}` in a set's
     order, and `Knowledge.record` its units likewise. A set of strings iterates in an order that
     follows Python's per-process hash seed, so which unit's work started first — and the clock
     events' numbers, and in time the order of steps — changed from one execution to the next.
     Both loops now go in sorted order. Checked: seeds 1–3 under two fixed, different hash seeds
     give the same three digests; every flow measure and every scenario-1 measure and case on those
     seeds is 0.10.0's; the pinned two-day digests are unchanged; a regression test in
     `test_knowing.py` picks unit names whose set order is not sorted and fails on 0.10.0's code.
     No other loop over a set in `engine/` or `services/` decides an order (the others test
     membership). The full-run digests of 0.10.1 are therefore one value per seed, which matches
     none of 0.10.0's executions in particular: across the two releases, compare runs by their
     measures, not their digests. *If wrong:* a variation seen again means another such loop; the
     same logging finds it (`KernelClock.schedule_event`).
453. **[A]** *(review of 0.10.1)* **Which asked work is left behind when a patient moves.** Only
     work tied to where they lay: a case whose answering demand — found by its unit, service and
     chain — is `here_only` (a look), on a unit they are no longer in. When they leave the
     hospital, every record-asked case not begun is left behind, with the reason "The patient
     left the hospital before it was done." Before, any record-asked case on another unit with
     `patient_comes: false` was ended at any arrival of the patient anywhere, so a pending call
     for the response team — answered on the team's own unit — was cancelled when the patient
     came back from imaging or moved ward, and they were never attended (found by the review).
     *If wrong:* make the rule a declared property of the demand (`ends_when_left`) instead of
     reading `here_only`.
454. **[A]** *(review of 0.10.1)* **How the record ties a look's set to the Task that asked.**
     The Task holds it: once an asked-for set is in the record, the documenter tells its
     listeners the asker (`origin`) and the resources of the set that no other of them
     references — for the clinical wards the panel and the score, not the readings the panel
     holds — and the trigger merges `Task.output` entries, `type.text` "Produced" (no code, so
     none is hand-written) and `valueReference` each resource, without naming any twice.
     Written in the same instant's batch as the resources, after them, so the Task never points
     at what is not there; a set the documentation plug-in writes late is named when it lands,
     and one it never writes is never named. `basedOn` is gone from the three ward templates,
     which are again as on `main`; the template rule for a placeholder reference to nothing
     (decision 445) is removed, since nothing uses it. *Why not an extension on the Observation:*
     `Task.output` is standard FHIR, says what the work produced, and needs nothing defined.
     *If wrong:* define an extension in `docs/fhir-ig` and write it from `{origin}` in the
     templates.

## 38. WardLab's week-trial requests for 0.10.2 (22 December 2026)

From WardLab's request `docs/requests/2026-12-22-week-trials.md` (in WardLab), items 19 to 22,
made against 0.10.0 after its two week trials stopped with every test run past the six-hour wall
limit. Planned in `working/wardlab-0.10.2/PLAN.md` by reading `v0.10.1`; built on the branch
`wardlab-0.10.2`, cut from the tag `v0.10.1`. Everything is in the trial runner, its contract and
the guides; nothing in `engine/` or `services/` changed (the check of decision 460 found no fault).
`CHANGES_NEEDED.md` §34.

455. **[A]** **A test run's wall-clock limit, and its default** (item 19). The setting already
     existed, `limits.runWallSeconds`, fixed at 21,600 s and named in no guide; it keeps its name
     (WardLab asked for a setting: it is one). It becomes optional: **not given, it is the longer
     of 6 hours and 3 hours per simulated day of the measured part**, days as a fraction (60 hours
     measured gets 7.5 hours; a week 21 hours; two weeks 42 hours). "Measured" is the trial's
     `run.length`, else the run manifest's `length`, read from its file (the field every run
     manifest must have); the warm-up is not counted. Neither readable: the 6-hour floor. The two
     constants are `RUN_WALL_FLOOR_SECONDS` and `RUN_WALL_SECONDS_PER_SIMULATED_DAY` in
     `trial/wardsim_trial/limits.py`. The limit in effect is written to `plan.json` and printed by
     `check` and `plan`. What it counts is documented as it is: from the moment the runner asks
     the stack to make the run (`Driver.run`'s `began`) until the runner looks and finds it past,
     so making the run, its warm-up, `prepare` and the wait for `ready` are inside it. *Why 3 hours
     a day:* WardLab's model-driven system took over 6 hours for under 2 of 7 days; a limit that
     grows with the run keeps a week from being cut off by a limit sized for a day, and a slow
     system still sets its own. *If wrong:* change the two constants; nothing else reads them.
456. **[A]** **A wall limit not above the hold limit.** The hold limit is `clock.maxHoldSeconds`,
     or the simulator's own when not given. A `runWallSeconds` given and not above it is
     **refused** by `check` (and `load`), naming both fields; a default not above it is a **note**
     from `check` and at the start of `run`. The simulator's default hold limit is not hand-copied
     into the runner: the contract carries it as `SIMULATOR_MAX_HOLD_SECONDS` beside
     `TrialClock`, and `services/api/tests/test_attaching_guide.py` holds it to the kernel's
     `ClockSettings` (the runner imports the contracts only, rule 1). *If wrong:* make the
     refusal a note too.
457. **[A]** **Setting the wall limit costs nothing of the judgement.** `limits` was already in no
     run set, no pin and nothing sent to the stack; now tested: a trial that sets it has the same
     run sets and the same pin as one that does not, a record made without it is resumed with it
     and judged against the same baselines (`test_trial.py`), and the real-judge trial
     (`test_judged_with_a_clock.py`, as WardLab asked) sets it and is judged. Nothing needed
     fixing.
458. **[A]** **How far a run got** (item 20). `wardsim.trial-outcome/1` gains, additively,
     `measuredFrom`, `measuredTo` and `reached`: simulated seconds as the bundle's identity counts
     them (zero is the start of the warm-up, or of the run with none). **The plan was wrong about
     where to read it**: the stack's `GET /api/sim/state` carries no simulated time (the
     `simSeconds` it cited is the clock reading's); the runner reads `GET /api/sim/clock`, which
     the API already serves, so no API change was needed. The measured part comes from the run's
     own identity (written when the run is made) when its bundle is on this machine, else from the
     trial's baseline's; a completed run's reach is its `measuredTo`. A `wall-limit` reason says
     it in words ("… (75600 s) at 5 d 7 h of 7 d"); the report's section 7 has a "Reached"
     column, and section 1 says how far a left-out seed's run got. While a run is in hand the
     driver, given the trial's `log` and a time source of its own (so no test waits on a real
     clock), logs a line for each whole simulated day of the measured part passed — arm, seed,
     day of days, wall time so far, projected, the limit — and warns once a run when the
     projection passes the limit; no projection before one simulated day, or a tenth of the run
     if sooner. **Changed with it: a `STOP` file now ends the run in hand**, as an interrupt
     always did (`interrupted`: not charged, run again on `resume`); before, it ended the trial
     only after the run in hand, so the warning's advice would have cost the rest of the run's
     wall limit. *If wrong:* let `STOP` wait for the run in hand again, and say "interrupt" in the
     warning.
459. **[A]** **A stopped trial's report** (item 21). A trial stopped by a `STOP` file, an interrupt
     or its own wall limit writes `report.md` with section 1 (seeds asked for, each comparison
     "not yet judged", each left-out seed's outcome and reach, completion by arm) and section 7
     (each run's outcome, reach, wall time and requests), and a first line saying it was stopped
     before it was judged and that `wardsim-trial judge` judges what there is. The judge is not
     called and no earlier judgement is removed. **When a comparison already has a judgement from
     an earlier session** (a trial judged, then `add-seeds` stopped, or `resume` run with a `STOP`
     file left in the record), **its `report.md` is left as it was** and the log says so: the
     review of 0.10.2 found the stopped report overwrote it, claiming nothing was judged while
     `judgements/` still held the judgement (regression test in `test_trial.py`). Chosen over
     rewriting the stopped report to name each earlier judgement and its seeds, as the simpler of
     the two; the judged report still says what was judged, and `judge` brings it up to date. `run`, `resume`, `add-seeds` and `judge` name
     the report only when the file exists. Reproduced first on 0.10.1's code: the stack check of
     decision 460, stopped, printed "the report is …" with no report written.
460. **[A]** **Does one seed give one run at week length? The check, and the slow test** (item 22).
     **Item 22's cause was the fault 0.10.1 fixed (decision 452), not a property of the stack**:
     WardLab's two 0.10.0 week trials' *headless* runs differed too (seeds 1, 2, 3 and 5), each
     seed drawing from a small set of digests that headless and stack runs shared. On 0.10.1's
     code, `hospital-week-clinical-demonstration`, seed 4 (the seed whose headless and stack
     digests differed in both trials), warm-up 3 days, length 7 days: headless under
     `PYTHONHASHSEED` 0 and 12345 gave one digest (`cabc68b98b54…`, about 225 s each); the trial's
     own headless baseline, a third process, gave it again; and the gate on a managed stack of the
     runner's own (`wardsim-trial-check0102`) gave it too: `sameness.json` `same: true`. So no
     fault in the engine was found, and nothing in `engine/` or `services/` changed. The same
     check settled decision 450 by sight: the gate's stack run was made from the warm-up the
     headless baseline kept (made 11 s after it was asked; the cached file was not written again).
     **The slow test** (`content/tests/test_same_week_in_any_process.py`, `@pytest.mark.slow`) runs
     the clinical demonstration from empty for six simulated days under hash seeds 1 and 7 at
     once and compares digests. With `v0.10.0`'s `knowing.py` in place, six days from empty under
     those hash seeds gave two digests for **seed 2** and one each for seeds 1 and 3 (the set's
     order happened to agree), so the test uses seed 2; it fails on 0.10.0's `knowing.py` and
     passes on 0.10.1's. *If wrong:* a gate that fails on 0.10.1 or later is another such loop;
     decision 452's logging finds it.
461. **[A]** **Baselines shared by a store, not by naming a trial** (item 22). WardLab asked to
     reuse one trial's baselines in another. An optional `baselines.store` (a folder relative to
     the specification) puts the headless runs and warm-ups at `<store>/headless-runs` and
     `<store>/warm-ups` in place of the record's own; the runner's stack mounts the store's
     warm-ups. **Reuse stays the simulator's**, by a run's whole identity (build, run
     specification digest, seed; sealed and completed), so the runner never trusts another
     trial's record — which is why it is a store and not "name an earlier trial". The store is not
     in the pin; `provenance.json` names it and says, per baseline seed, made or reused (kept in
     `baseline-sources.json`, first word standing). The gate still runs once a trial; a failed
     gate sends baselines to the stack as before, unshared, and the log says so and names
     `sameness.json`. **Two trials may use one store at once**, read from the code: the
     simulator writes each run under its own run id and reuses one only once sealed and
     completed, and a warm-up is written to a `.part` file and moved into place; the worst case is
     one run made twice. So no lock file. *If wrong:* add a lock in the store and refuse a store
     another runner holds.

## 39. Part 6, stage A: foundations (28 December 2026)

Plan: `docs/history/plans/DEVELOPMENT_PLAN_PART6.md` §3, phases H99 to H103, on the branch
`part-6a-foundations`, cut from `main` at 0.10.2 (`1371b9c`). Record: `docs/PROGRESS.md`; findings:
`docs/findings/part6/`. No run of a shipped manifest changed. `CHANGES_NEEDED.md` §35.

462. **[A]** **A scenario is a module the judge finds by name** (H100). `wardsim_judge/scenario1.py` is
     now `wardsim_judge/scenarios/scenario_1.py`, with its data beside it. The package lists its own
     modules, so `scenario_judging.py`, `describe` and the command name no scenario; each module
     satisfies one interface (`ScenarioModule`: `load_scenario`, `measure_bundle`, `DESCRIPTIONS`,
     `ASSUMED`). A module, not a language of measures in YAML: there is one scenario, and a general
     form guessed from one would be wrong for the second. **Its eleven measures of WardLab's two kept
     trials are 0.10.2's to the last digit** (`findings/part6/scripts/same_measures.py`), and a test
     holds a small pair to a judgement 0.10.2's own code wrote. Its data file gained what a case's
     detail needs, so the digest that names the measures in a judgement differs from 0.10.2's though
     no measure does. *If wrong:* put the detail's data in a file of its own.
463. **[A]** **What a case says** (H100). Additive on `wardsim.scenario-judgement/1`, every field
     optional: `troubleBegan`, `recordHeld`, `acts` (each with `askedBy`, `ready`, `started`,
     `finished`, `takers`, `meanwhile`, `outcome`), `ended`. Taken: **what pointed to it** is the first
     of each sort after the trouble began (a score up on the last one before it; a score at the sign
     level; a nurse's note; a capillary glucose below 72 mg/dL, the register's level 1), listed apart,
     since the first is weak: a well patient's score rises too. **Needless** is an act with no
     `troubleBegan`, the rule the needless-calls measure already had, now shown for looks too.
     **Who asked** is the identity whose write made the request, by `cause`, else by `origin`; what
     staff ask for next is the hospital's (H99 check 4). **Meanwhile** is what an act's takers worked on
     between it being ready and begun; it claims no cause. A judgement of five week-long seeds grows
     from 0.4 to 3 or 4 MB. *If wrong:* the fields are optional; drop one without a new contract.
     *After the review of stage A:* an act is **finished** when no step of its case is left to do, not
     when every step begun has ended; a step cancelled before it began holds nothing open. And a
     scenario's data **must** name its response and its request service among `acts`: their requests are
     cases themselves, so the data is refused, naming the field, rather than the case left bare. A case
     without its story would look like one with nothing to tell.
464. **[A]** **Two settled set-ups beside the shipped ones, and the demonstration's is neither as
     busy nor as sick** (H101; H99 check 2). Both warm up fourteen days. Calibrated: the same packages,
     `hospital-week-clinical-settled`. **The shipped demonstration never settles**: its wards level
     off, but intensive care is full, those waiting for it hold the emergency department's bays, and the
     queue there grows for as long as the run lasts. The plan named the course for this case (question 6):
     keep the chances of an episode, take the calibrated arrivals. **Run, that did not settle either**,
     since it is the episodes that fill intensive care. Taken: the calibrated arrivals and **twice** the
     calibrated chances of a serious episode, where the 0.10 demonstration has three times them
     (`community-adults-clinical-demonstration-settled`). Two was the first value tried and was judged by
     whether the hospital settles, never by what any arm gains. "Level" is said of the mean of several seeds, since single weeks move by up to four
     patients in ten either way, and of **both** the wards and the emergency department: the wards alone
     looked level while the queue grew. The bounds the slow test holds (15% on the wards, 15 more patients in the
     emergency department, seeds 1 to 3) are in `content/runs/level-weeks.json`. The shipped manifests
     are unchanged. *If wrong:* the chances are four parameters of one
     package, the warm-up one line. **Confirmed by Sam, 29 December 2026: twice, not three times.**
465. **[A]** **Seeds side by side: one stack a lane** (H102; WardLab request 7, `CHANGES_NEEDED.md`
     33.7). `stack.managed.lanes` (default 1). Each lane has a compose project of its own (the first the
     specification's, so a record made before is resumed on the same project), a port, a folder of
     bundles and a `Driver`; runs are taken from one queue in the usual order. What is the trial's stays
     one: the ledger, changed and saved under a lock; the stop; the limits (the trial's wall limit
     counts wall time once, not once a lane). Each ledger entry says its `lane` (additive; an older
     entry is the first's). **The count is in no run set, declaration or pin.** The headless baselines
     are made that many at once by the command's `--parallel` and not by the run set's `parallel`, which
     is written into every index and is part of the pin's digest: WardLab's three kept trials give the
     same pin under this code as under 0.10.2. No more stacks are started than runs left to make. A
     lane that fails lets the others finish the run in hand, which has been paid for, and then the trial
     stops with its reason. The warm-up's partial file is named at random: two containers can share a
     process id on one mounted folder. *If wrong:* one lane is the default, and is the code path as before.
466. **[A]** **The gate is made on the first lane's stack only** (H102). The gate asks whether this build,
     configuration and content on a stack is the headless run. Every lane's stack is made from the
     same images, compose file and content folder; what could differ between two is only their port and
     project. `check_build` asks every lane its build. A gate a lane would cost a run a lane to ask the
     same question again. *If wrong:* `gate` takes a stack; call it for each.
467. **[A]** **What more than one lane refuses, and one departure from the plan** (H102). Refused by
     `check`, each naming its field: `within-trial` state; a `prepare` that does not stay; a `ready` file
     or URL; an `alive` URL; a `stop` or `reset` by HTTP; `apiFromSystem`, one address that would send
     every lane's system to one lane's stack; a `parallel` the author gave that is below the count. A
     given stack has no `lanes` field. **The plan also refused keys at one fixed path. Taken: refused
     only with no `up` hook.** `ward-watch`, which the plan names as the supported form, and this
     repository's sample both declare a fixed key file; `up` makes it once a trial and each run only
     reads it, so two at once share nothing they write. With no `up`, each run would write its own in
     the same place. `up` and `down` need no lane: they are called once a trial, whatever the lanes.
     *If wrong:* a system that rewrites its keys at `prepare` would have a lane's tokens refused, which
     the log shows; refuse keys files outright.
468. **[A]** **A lane's stack left by a runner that died** (H102). A session with fewer lanes would leave it
     running for ever. The record lists the projects it has brought up and not taken down
     (`stacks-up.json`, written before each is brought up); the next session takes down those it does not
     open again, by the exact project names it wrote. *If wrong:* `podman compose -p <project> down -v`.
469. **[A]** **What is the same for a patient in every arm is published with its figures, and held by a
     test** (H103). `SCENARIO_1.md`; from H99's first check. The guide had said nothing an agent does
     changes when an episode begins, which is wrong for those that come from exposure. The regression
     test compares when every arrival episode is **due**, begun or not, over two days with every ward
     patient looked at hourly: only five begin in two days, too few to rest on. It is in the slow tier:
     two runs of the whole hospital, about a minute side by side. *If wrong:* the guide says how to pair.

## 40. The nightly's slow tier (29 December 2026; branch `nightly-slow-tier`)

The nightly failed on 22 and 27 December. Numbered 470 to leave 462–469 to part 6 stage A.

470. **[A]** **Why the nightly timed out, and what the slow tier holds now.** **The cause:** no
     wait that never ends and nothing left running. Two tests ran past the 600 s that stops a
     hung test (`pyproject.toml`), a ceiling sized for the suite: three seeds of fourteen days of
     the clinical hospital one after another (`test_clinical.py`: 284 s on a laptop; 386, 532 and
     over 600 s on the runner), and four weeks through the host after a two-week warm-up in one
     fixture (`test_starting_full.py`: 314 s; 376, 504, 590 and over 600 s). On 27 December the
     two-week run through the host also passed its own `wait_until(…, timeout=300)` at 304 s, and
     because that test made its host without `make_host`, the failure left the clock's thread
     running. The runner takes 1.4 to 3.4 times a laptop's time and differs by 1.6 times from one
     night to the next; the job's own 120 minutes were never near (11 to 24 minutes).
     **Each slow test, held to decision 397:**
     (a) *Four weeks from the snapshot* asserted where the run began (the fixtures' test of the
     same, `test_the_bundle_records_where_the_run_began`, and
     `test_a_manifest_names_its_snapshot_and_the_command_makes_it`, in
     `services/sim-engine/tests/test_hospital_snapshots.py`) and two bands that
     `test_community_200.py` holds over two weeks. What was its own is that the *shipped* manifest
     runs from the *shipped* warm-up's snapshot to an end: kept, cut to two days.
     (b) *Two weeks from a run manifest* asserted what the bundle says the run was made from
     (`test_hospital_manifest.py`, on the fixtures) and a count of arrivals the next test holds.
     Its own: the shipped manifest runs through the host and every measure the unit names is
     measured. Kept, cut to two days, its host from `make_host`.
     (c) *The log rebuilt at fifty moments of two weeks*: every kind of entry the two weeks wrote
     (entry kind, entity kind, change, event, status left: 77 of them) is written on the first
     day. Kept at three days.
     (d) *Each reason's share* ran two weeks of the hospital to count what the population drew. A
     population sample is a run's patients one for one (`test_population_sample.py`), so the
     shares are counted from a sample in under a second, in the ordinary tier; that the record
     says the reason drawn is asserted on the three-day run that was already there.
     (e) *The calibrated clinical set-up*: kept as it is asserted; its three seeds run as three
     processes at once.
     (f) Two of the population stage's three tests take 6 s and 1 s: the ordinary tier.
     (g) Kept as they were: six days of the clinical hospital under two hash seeds (decision 460:
     the fault shows only past day four), arrivals by hour and the department's shape over two
     weeks, the calibrator end to end, a whole population calibration, a stuck run that hangs,
     and the wards' six weeks (decision 396 (2) says when those go; it is Sam's to say whether
     that day has come).
     **The ceiling:** `make test-slow` gives each test 1500 s, not 600: the slowest left is 172 s
     on a laptop, and the runner has taken 3.4 times a laptop's time. The tier on a laptop: 19
     tests in 321 s before, 16 in 182 s after; the longest single test 314 s before, 172 s after.
     **What is lost:** nothing now runs four weeks through the host, so a run that only fails
     after weeks (memory, a log too large) is no longer caught nightly; a trial is where that
     shows. *If wrong:* put the manifest's own length back in `test_starting_full.py`'s `made`.
471. **[D]** *(Sam, 29 Dec)* **The wards' six-week tolerance bands are deleted**, as decision
     396 (2) said they would be: occupancy, length of stay, the hour of discharge and why a
     patient waits for a bed, in `content/tests/test_wards.py`. The judge does that job against
     a standard. The file keeps its one other test, a shipped ward short of staff holding its
     free beds as not staffed. This replaces what decision 470 (g) says of the wards.

## 41. Part 6, stage B: the wards made richer, and getting home (29 December 2026)

On `part-6b-wards-and-home`, cut from 0.11.1. Research: `docs/research/findings/M/`; what is sourced and
what is not, row by row: `M7-what-is-sourced.md`. Everything is in new packages
(`community-200-wards`, `community-adults-wards`, `clinical-wards`) and off elsewhere: no run of a manifest
shipped before moves, but for the four clinical ones, by decision 491.

472. **[A]** **A nurse's concern is one judgement a patient and shift** (H106), as the two studies that
     measured it collected it. Looking again draws nothing again, so ten looks give no more notes than one.
     It comes at the start of a shift or during it; half are written (assumed: nobody measured unprompted
     notes); one in ten asks for the ward's review, one in forty brings the response team, set so that worry
     is behind about a quarter of calls. The words are authored, by the sources' own categories, and
     weighted by what is wrong and by the patient's long-term conditions. *If wrong:* `calls.concern.per`
     back to `look`.
473. **[A]** **What the record says of a patient's own limits** (H107): an order limiting treatment (a
     standard `ServiceRequest` in US Core's portable-medical-order category), by age; and an oxygen target
     for patients who retain carbon dioxide. **Left out**, each for want of a US rate: changed calling
     criteria, a usual pulse or blood pressure, a note of long-standing confusion (which changes no score),
     the 94–98% target everyone else has, doctors' notes.
474. **[A]** **A patient with a limit on treatment is sent to intensive care 0.39 times as often**; the rest
     are treated on the ward, and what went wrong fades over twelve hours as it does after intensive care.
     **Nobody dies in this model**, though most of what follows leaving unstable, or a limit, is death in
     the sources. It is the largest thing the model leaves out, and every guide says so.
475. **[A]** **The response team is intensive care's own nurses** (H108), as most hospitals' are. Their
     patients wait while they are gone. The sources say a team is seldom short, so it is not made scarce.
476. **[A]** **A patient waits on the ward for an intensive-care bed and comes back to it** (closes 35.1): they
     set off when a bed is free, their ward bed is kept, and they are not sent home meanwhile. Before, they
     left the ward at once and could be discharged while waiting. Keeping the ward bed holds two beds for a
     patient in intensive care; the alternative, giving it up, needs a rule nobody was found to publish.
477. **[A]** **What was asked for ends in the record** (H109): the hospital's own call and review Tasks close
     when they are answered (30.7); a look every member of staff on shift has declined ends `rejected`
     (33.11); a second ask while the first is open is `rejected` with the reason. Only in the new set-up.
478. **[A]** **Fit to go is the care done and no sign out of its limits for 24 hours** (H110): the validated
     rule's five signs and alertness, on what was measured. For patients who retain carbon dioxide the oxygen
     limit is 86%, theirs being lower by nature. The length of the care is the same draw the old set-up
     used for the whole stay.
479. **[A]** **How a doctor errs** (H112): one draw a patient and day for calling care done with up to a day to
     run (0.15; 0.30 when asked), and one for letting signs pass that are out (by how many). Asking
     again on the same day changes nothing. The signs' shares are set to the sourced 18.7% leaving with one
     out; the rest is assumed. **Asking is therefore not free**: an attached system that asks about everyone
     sends more home too soon.
480. **[A]** **Named holds at the sources' shares** (H111). Three lists with three denominators cannot be merged:
     therapy, advice and tests are taken from what doctors said stood in the way of possible discharges;
     an insurer, a facility and the family as their shares of recorded delays times the 17.9% of stays with
     one. Each is work in a queue and an open order or task in the record; no reason for delay is written, since
     real ones seldom are. Outside parties cannot be hurried. The staff who clear holds have other work that
     is not modelled: it is time on a list, which being rung about ends.
481. **[A]** **The hospital does not chase.** No source says how often one does. This favours an attached
     system, and `SCENARIO_2.md` says so.
482. **[A]** **Who comes back** (H114): only returns that come of how they left, since the ordinary ones are
     among the arrivals: by signs out (the 5.0% at 7 days times the sourced odds), by care not done (0.16 a day,
     assumed, set to the share of returns doctors judged too soon), and because an episode nobody ended went
     on. A returning patient is a new patient of the run who is the same person in the record.
483. **[A]** **The judge's `scenario-2` leads with `fit-days`**, which counts everyone fit and not only those who
     got away, and gives `before-noon` no direction: no study read shows a benefit.
484. **[A]** **What scenarios share is in every scenario judgement, under `shared`, and in a trial's report
     once** (H115): staff time by who asked, the team's time, beds. An additive field of
     `wardsim.scenario-judgement/1`. *Rejected:* a third scenario named for costs, which a trial could forget to
     name.
485. **[A]** **A hospital has no switch for a scenario** (H115). Both are always there; a trial chooses what it is
     judged on. That the two meet (a patient getting worse is not fit; one nurse does what three asked for,
     in turn) is tested to exist, and not tuned.
486. **[A]** **A team goes only where it can begin** (H112; `goes_only_to_begin`, set on both teams of the new
     set-up). Found by running it: a round that waits for its hours, or for the patient to be fit, still
     stood on the team's list, so its doctors walked between wards all night to work that could not start,
     and what could start waited three days. The set-ups before this one have the same rule and rarely meet
     it, because little there waits; they are left as they are (`CHANGES_NEEDED.md` §37).
487. **[A]** **The bed coordinator's work is not the time to get a bed** (closes 35.3 in the new set-up).
     `bed_assignment_time` (median 30 minutes) is from asking to being given a bed; the content used it as one
     person's work, so with some 24 requests a day the one coordinator was busy most of the time and
     patients queued for them beside empty beds: that was most of the wait downstairs, and nobody going home
     sooner could have shortened it. The new set-up gives the work a median of 10 minutes (assumed) and lets
     the wait come of the beds.
488. **[A]** **A nurse sends a patient home on the written order, not on remembering being told** (H110; new
     set-up only). Since part 2.5 a ward's nurse must know that a patient is ready. In a sourced 34% of stays
     that is never written down, and what one nurse was told can be lost when the shift changes, so some patients
     could never be sent home by anybody: after three weeks 8 to 22 of the clinical set-up's hundred ward
     patients had been ready for a day or more with nobody beginning it, some for over two weeks. Here a doctor writes an order, which every nurse can read, and the discharge waits for that.
     When a doctor says a patient is fit, whether and when it is recorded stays as it was.
489. **[A]** **In scenario 1, a response is somebody coming to the patient** (H109). The new set-up gives the
     treatment a stay in intensive care is as an effect on the patient's state, and the judge counted any effect as
     a response, so being admitted there days later read as an answer to the first sign. The scenario's
     definition now names the effects that are none (`not_a_response` in `scenario-1.yaml`). The set-ups before
     have no such effect: the old set-up's five-seed judgement is the same as before the change.
490. **[A]** **The calibrator was not run for the new set-up** (H110), though the plan asked for it. No calibration of the clinical
     set-ups it extends exists to start from. It would need its population stage first, then, at part 3's budget, up to 280 runs: about
     seven hours of this machine (`calibrator/calibrations/conditions-us-national/specification.yaml`). It would aim at two figures, and
     five settled weeks against `standards/us-national` already say where they are: ward beds 69% held (band 73 to 78%), critical care 63% (71 to 76%), the
     latter between 40% and 96% by seed, so five seeds could hardly steer by it. The stay itself was set by hand to the sources' figures
     (`guides/SCENARIO_2.md`). `CHANGES_NEEDED.md` 37.10.
491. **The older clinical set-ups are corrected too: nobody there is forgotten either** (Sam, 29 December 2026: "Fix it
     there too"; `CHANGES_NEEDED.md` 37.9). In `community-200-clinical`'s three kinds of ward, `discharge` no longer needs a
     nurse who knows the patient is ready. It waits, as in `community-200`, for the round and the patient's own
     arrangements. There is no written order there, and none was added. When readiness is told and recorded is as it was,
     but knowing it no longer holds up a discharge. **This changes the runs of the four clinical manifests**
     (`hospital-two-weeks-clinical`, `hospital-week-clinical-demonstration` and the two settled ones), so runs on
     either side of 0.12.0 are not to be compared. The pinned two-day digest did not move: two days from empty are too short to show it.
     Five settled seeds, before and after: ready a day or more with nobody beginning it, 8 to 22 patients, now none; ward beds held, 66%, now
     **58%, further below the national band (73 to 78%)**, because the forgotten patients had been making up for wards that
     are too empty. Scenario 1's measures move little against their spread between seeds. The slow test of the sourced ranges
     then failed by a hair, 60.7 team calls per 1,000 admissions against 60. Over twelve seeds the mean is 41 with the correction and 47 without
     (paired difference −5 ± 11), and one set of three of them in six would fail, so **the test now takes six seeds, 1 to 6; its limits
     are unchanged**. **[A]** `community-200-conditions` (part 2.5) has the same fault and
     is **not** changed: the question put to Sam was about the clinical set-ups, and part 3's calibrated configuration for California names that
     package by its content's hash.

## 42. A test instrument told its baseline (29 December 2026; branch `trial-tell-baseline`)

WardLab asked that a declared test instrument be told which baseline run it is paired with. It had been
guessing the seed from the card's `ordinal`, which two lanes broke. Everything is in the contracts, the
trial runner, the judge's notes and the guides; the simulator is not touched. The defaults are the plan's, each
Sam's to change. `CHANGES_NEEDED.md` §38; what was checked first is in `PROGRESS.md`.

492. **[A]** **It is built, as an option on the arm: `arms[].tell: [baseline]`.** The card of a told arm carries
     `baseline: {digest}`, the simulation digest its judgement gives the baseline of the same seed. The
     instrument acts on the baseline's cases either way: an option that is off by default, pinned and
     written on every figure makes that visible, where refusing it would leave a guess. It is on the arm,
     not in the system's declaration, because whether a system is told is the experimenter's choice. It is a
     list, so another thing told later needs no new field. The seed stays out of the card, and so does any
     path (T10 stands). *Rejected:* `attached.tellBaseline`, as WardLab suggested.
493. **[A]** **`check` refuses the option where one baseline run could not be named before the test run**: nothing
     attached; the test of no comparison; more than one baseline arm; a baseline arm with something attached,
     whose runs are made among the test runs. Changing the option is a changed pin. Only a told arm has a `tell`
     in its pin, so the option itself refuses no trial pinned before it. (A release does, this one too: the pin
     holds the simulator's build, whose name has the version in it. A trial begun on 0.12.0 is finished on 0.12.0.)
494. **[A]** **A told run whose seed has no baseline is not made**, and the log and the report say why. The seed could not be
     judged in the pair. No ledger entry is written, so the run is made if a later session has the baseline.
495. **[A]** **The mark follows the runs, not the specification.** The index of a told arm says `told`, from the pin,
     so a file changed after the runs cannot take the mark off with `wardsim-trial judge`, which checks no pin. The
     judge reads it from each side's own index into `reference.told`, by side (`{"test": ["baseline"]}`): a
     told arm can also be the baseline of another comparison, and a bare list would not say which side was
     told. The report, the judgements' notes and `check` use the same words. Every new field is left out when it is
     empty, so cards, indexes, pins, judgements and their identities are what 0.12.0 wrote for an arm not told.
     That needs `exclude_if`, so `wardsim-contracts` now asks for pydantic 2.12 or later (the lock already had 2.13).

## 43. The right bed at the right time (part 6, stage C; 30 December 2026; branch `part-6c-beds`)

Built to `docs/history/plans/DEVELOPMENT_PLAN_PART6C.md` (H118 to H128). Sam's eight questions there are answered by its defaults,
each his to change. The model is `docs/findings/part6/scenario-5-model.md`; the research,
`docs/research/findings/N/`; the record, `docs/PROGRESS.md`; what is open, `CHANGES_NEEDED.md` §39.

496. **[A]** **New packages, not a change to the wards'.** `community-200-beds`, `community-adults-beds` and `clinical-beds`
     extend the wards set-up, with two manifests, `hospital-week-beds` and `hospital-week-beds-demonstration`. Every shipped
     manifest gives the run it gave. A unit's patch may now also `add` to a list, so the new wards are a few lines and not copies.
497. **[A]** **Who gets which place is a plug-in, `place_choice`**, with a contract test. Its default is the rule there was:
     the unit with the fewest taken, then the first place by name. Contents of a request (a place, a unit, a time) are the
     engine's to honour before it is asked.
498. **[A]** **Every way to a bed is one search by one office** (`placed_by`), and a patient has one search and one place kept at a
     time (closes 19.3). A patient stays where they are until a place is found. Before, intensive care answered its own queue the
     instant a bed was clean and the office always came second (H118, check 4).
499. **[A]** **The office's order follows the one US ranking found, as far as it can**: theatres, then those leaving intensive care
     (assumed; the source does not say), those from home or a ward, the emergency department last, the longest wait first in each. Low
     confidence: other sources rank otherwise. The source puts whoever needs intensive care first of all; the order here is by where a
     patient is, so one in the emergency department ranks with the rest of it. Only minutes of one coordinator's time are at stake, since the
     two kinds of bed are not the same beds. It is the behaviour package's to change.
500. **[A]** **The wrong ward comes of having no bed, not of a clock.** If no ward of the service has one free, another service's
     is taken at once; if one is being cleaned, the patient waits for it up to four hours. The published sources support the first
     and not the fixed four hours (`p6c_wrong_ward_trigger`).
501. **[A]** **A place is kept for twelve hours**, then let go and looked for again. No source was found. The arithmetic for somebody
     setting off at once gives under four, but the bed of a patient in theatre is asked for before the operation.
502. **[A]** **A place kept for someone does not load a nurse** in the new set-up (19.4), and does in the old: `counts_kept` on a
     caseload is content's. An empty bed takes no nursing; nothing was found that says it does.
503. **[A]** **A patient gives up their ward bed as they reach intensive care** (37.3), and has one found when they can leave. No source.
504. **[A]** **No operation is called off for want of a bed.** Plan H123 asked for it by its research row. No US figure exists
     apart from an upper limit of 22%, and what sources there are have the case go ahead and the patient wait in recovery. So the
     judge has no measure of it: one that could only read nought would look like a finding.
505. **[A]** **An agent asks, the coordinator acts and may refuse, in words.** Four services: `bed-choice`, `bed-hold`, `bed-first`,
     `bed-move`. Each takes the coordinator a look (median 5 minutes, assumed), out of the time everyone's beds wait for. A Task's
     `restriction.period.end` is when it is no longer wanted. What can be refused at once is; the rest after the look.
506. **[A]** **A move between wards is a handover.** What the nurses who had them knew passes on by the same rule as at a change of
     shift, and can be lost. It is a nurse's work at each end, a porter's and a cleaner's; each such request says which move it is
     `part_of`, so the judge gives its time to whoever asked for the move.
507. **[A]** **What the record says of a bed, where a hospital names its states of getting ready**: `O` only with a patient in it; `U` empty,
     kept for someone or not; `H` waiting for cleaning or being cleaned; `C` as before. A bed kept is an `Appointment` with the
     patient and the bed. A reader who takes `U` alone for free will be refused, which the guide says.
508. **[A]** **An expected day of leaving is written, and wrong as often as published** (LOINC 94664-0): for half of patients, right to the
     day for 24% four days ahead and 34% the day before. It is a guess drawn about the truth; the truth is nowhere in the record.
509. **[A]** **The wards were filled by hand, not by the calibrator**: arrivals by the emergency department and from home are raised
     together, within the range the register gives a figure it calls an assumption. One stage of the calibrator is about seven hours for a
     figure that one number sets. Critical care was looked at and not steered.
510. **[A]** **Left out for want of a source, or because one would settle nothing**: which free beds a patient cannot use (isolation is
     sourced as a share of requests, 18 to 23%, but this hospital's bays and single rooms are not modelled); beds closed on a short
     shift beyond what a nurse's limit already does; staying longer for being on the wrong ward (the sources disagree).
511. **[A]** **The judge gives a direction only where the sources do.** Waiting, moves, facts lost, idle beds and beds kept for nothing are worse higher;
     days on the wrong ward are described. `shared` gains coordinators', porters' and cleaners' time, all of it and the part an attached
     system asked for; an older judgement has none of the six and still loads.

## 44. Nothing falls through the cracks (part 6, stage D; 30 December 2026; branch `part-6d-results`)

Built to `docs/history/plans/DEVELOPMENT_PLAN_PART6D.md` (H129 to H141). Its questions are answered by its defaults, each Sam's to change.
The model is `docs/findings/part6/scenario-4-model.md`; what the hospital did before, `docs/findings/part6/results-as-they-were.md`; the
research, `docs/research/findings/N/` (N4 to N7); the record, `docs/PROGRESS.md`; what is open, `CHANGES_NEEDED.md` §40.

512. **[A]** **New packages, not a change to the beds'.** `community-200-results`, `community-adults-results` (and its demonstration) and
     `clinical-results` extend stage C's, with two manifests, `hospital-week-results` and `hospital-week-results-demonstration`. Every
     shipped manifest gives the run it gave. A hospital's and a population's own file may now be patched as a unit's can, so that a
     package says only what is different.
513. **[A]** **A result is a reading of the patient at the moment the blood is taken.** Its value comes of the same hidden course as a vital
     sign's, by weights content gives; its flag, of content's limits. Its luck is named by the patient, the occasion and the reading,
     and by nothing else: who asked, who is busy and what an agent did cannot change it.
514. **[A]** **Two troubles that a blood test shows and a vital sign does not are taken out of the ones with no warning**: a slow bleed and
     failing kidneys. H129 found that nearly all trouble the score misses here is `sudden-collapse`, which nothing shows. Register row
     260 says 0.68 of moves for bleeding and 0.76 of those for kidney and electrolyte trouble came with a score under 5. So their
     share, 0.27, is taken off sudden collapse and given to the two, so that moves to intensive care stay about as many. (Over five calibrated weeks they came to
     22.1 per 1,000 admissions against the beds set-up's 16.8, a difference of 5.3 ± 10.2: not shown to differ, and left as it came.)
515. **[A]** **Who is told, how soon, and who then acts is a plug-in, `following_up`**, with a contract test. Its default is that everything
     is dealt with at once, so a unit with tests and no such behaviour loses nothing. `clinical-results` binds one by rate.
516. **[A]** **What goes first on a person's list is a plug-in, `work_order`**, defaulting to what there was: all alike, first come first
     served. The new set-up puts first a critical result and what is asked for as `stat`; then reviews, what was ordered on a result and what is
     asked for as `urgent` or `asap`; then the rest, results that are only flagged among it; then the laboratory's routine tests for the wards.
     (Flagged results were last of all in the first runs, before any rule was tried, and waited two to three times the published 3 hours to be looked at.) The research found that night doctors do the urgent first and
     then the oldest, but no figures (`p6d_doctor_call_order`).
517. **[A]** **A page does not interrupt.** Whoever is told reads it in a minute and goes on; what it asks for joins the front of their list.
     The plug-in that would interrupt exists and is not bound: no source gave how often a doctor leaves what they are doing.
518. **[A]** **The share told the wrong doctor (row 483) is not set by a number.** The nurse tells whoever is responsible at that moment, as
     the rota has it, so here it is nearly always right. An agent can be wrong, by reading the record late, and is not told so.
519. **[A]** **A doctors' sign-out passes on each thing held in mind at 0.80**: a result awaited, one to act on, a test to repeat. Rows 451 and
     452 are of conditions left out (0.33, 0.22); 0.80 is between. One lost is found only by someone looking at the record. In this
     set-up a move between wards loses what a change of shift does (0.65); in stage C's it lost nothing, though its guide said otherwise.
520. **[A]** **No wrong statement is made at a sign-out.** The one rate found is of medicines (7 to 8% of those written), and the wards' medicines
     are not modelled.
521. **[A]** **The record says what a doctor decided, and nothing says what is going wrong.** A visit writes a progress note: something changed or
     nothing did. An acknowledgement is a `Task` on the report, owned by the doctor responsible, as `M6` §2.14 has it. A real record rarely shows
     one so plainly, and the FHIR guide lists it as a variation.
522. **[A]** **An agent may tell, ask for a review, have the nurse speak, and withdraw.** A telling is a page to a named doctor: the outcome
     says they read it, not that they acted. To one off duty it is refused, without saying who is on. A review may be answered without coming
     when the patient was seen in the last two hours, is no worse, and has nothing new to look at: half the time, assumed.
     Only whoever asked may withdraw, and only what nobody has begun.
523. **[A]** **A review asked for from outside stops the hospital's own**, while it is open and, as any attendance does, after it at that score.
     That is what it does today; the guide says it is what a needless review costs.
524. **[A]** **A disruption, `no-night-doctor`**: the medical wards' one night doctor is away and nobody replaces them. It is labelled as one.
525. **[A]** **The judge counts a trouble once, from the first result that shows it.** Several results of one bleed are one wait. Which results
     show one is the truth, from the log. Needing intensive care is counted by scenario 1 and not again. Needless tellings and reviews are
     worse higher by what they are; how many were asked for is described only.
526. **[A]** **Left out for want of a source, or by plan**: past what rate a doctor stops reading (19.8); results telephoned to the wrong
     ward; imaging; microbiology; a second doctor going up the line; the responsible nurse in the record.
527. **[A]** **Critical results are fewer than a US hospital's, and were left so.** Five calibrated weeks have 23, 0.005 a ward patient-day; the register's own check
     is 0.05 (0.02 to 0.15, assumed). The values are as the sources have them (haemoglobin under 7 in 0.8% of results, against 0.9%); what is missing is the tests not
     modelled (glucose, platelets, clotting, blood gases, cultures), and the limit used for haemoglobin is the US median, 6.0, where older surveys have 7. High potassium
     is rarer too (0.3% of stays reach 6.0, against 1.3% with those found on arrival). It was found before any rule had been run. Nothing was changed: the register row says it is a check and not an input.
528. **[A]** **A trouble already being treated calls for nothing.** A result that shows one while treatment holds it is a flag like any other, for the doctor who reads it and for the judge.
     A patient who has gone to intensive care and is not expected straight back has left the ward for what was waiting there. Both were found by reading cases by hand.
529. **[A]** **The demonstration has 130 emergency arrivals a day and twice the two troubles, not 140 and three times.** As first made its queue for intensive care grew all week in
     four seeds of five, from about 10 patients waiting to 18, with every bed held: a jammed hospital, in which `bed-wait` was 2,810 hours against stage C's 1,096 and new patients waited 8 hours for a
     doctor. A demonstration is meant to hold level, and Sam settled the same question the same way before (29 December 2026: twice, not three times). Changed before any rule had
     given a result on it. **It is still not a level week**: the emergency department is (43 patients at the start, 48 at the end, seeds 1 to 3; the first version went from 75 to 112), but the wards fill (124 to 153), and
     the queue for intensive care grows in seeds 2 and 3, as both do in stage C's demonstration. The calibrated set-up is level, and is now in the test that holds it so.
530. **[A]** **The four bed asks may be withdrawn as scenario 4's asks may**, in stage C's set-ups too, by whoever asked and before the coordinator has begun. A coordinator who has not begun loses no time. A move that is still waiting for a bed has not begun. A withdrawn move
     ends its search in the record as well. With nothing attached no run changes. Asked for on 30 December 2026.
     Looked at again with 0.13.1 merged: decision 540 left how long a search takes as it was, so when a move counts as begun stands. A bed held for a move (decision 543) is given up when
     the move is withdrawn, and the record of the hold is `cancelled`; without that it would have stayed `pending`.

## 45. The bed office corrected (0.13.1; 30 December 2026; branch `bed-office-corrections`)

WardLab's questions about scenario 5 on 0.13.0. What was found, with the figures: `docs/findings/part6/beds-0.13.1.md`; the answer to each point,
`docs/findings/part6/beds-0.13.1-answer.md`; what is open, `CHANGES_NEEDED.md` §41. Numbers 512 to 539 are part 6, stage D's, on a branch of its own.

540. **[A]** **How long a search takes is left as it is, and is said.** The plan was to have the coordinator work only the minutes of work a
     search takes, and to let the rest of a request's wait to assignment (register `p6c_bed_search_time`, mean 1.07 h) pass by itself. It rested on a misreading:
     the set-up already draws the work alone (`p6_bed_assignment_work`, median 10 minutes, assumed) and not the 1.07 h, which is a figure to compare with. A search of
     two hours is that distribution's far tail and what interrupts it: 7 of 2,033 searches in ten weeks. Adding the 1.07 h would put in as a cause what the queue
     already makes, and count it twice. So this is the fallback the plan names. **Sam's question on it was put to him from the misreading**, so it is his to put again: 41.2.
541. **[A]** **A hold is for a bed as it was when it was asked for.** The request keeps who lay in the bed then. If, when the coordinator comes to it, the bed is
     someone new's, or its ward is closed, the hold is refused with why. If that happens to a hold in force, the hold falls at once and any other bed that would do is found. A bed
     its patient has left, or that is being cleaned, is still held. A `bed-choice` needs a bed that is free then and there, and was refused already.
542. **[A]** **While a hold stands, the patient is given no other bed**, though one comes free. It is what was asked for, and an asker who could not rely on it would have
     to ask again; a hold that can no longer be met is what decision 541 ends.
543. **[A]** **A hold is in the record from when it is agreed to**: an `Appointment`, `held-…`, `pending`, then `fulfilled`, or `cancelled` with why. Before, the Task's `completed` was all, and
     nothing said that a hold had ended.
544. **[A]** **A ward says whose patients it is for, in the bed request's own words** (`HealthcareService.specialty`, code system `inpatient-service`), where a hospital's file names the code
     system (`services_say_who_they_are_for`). SNOMED CT has general medicine and general surgery; they are not used, since a ward for surgical patients is not claimed to be one of general surgery.
545. **[A]** **Where a patient waits is an `input` of the search, not its `requester`**: FHIR R4 lets a `Task.requester` be a person, an organisation, a device or a patient, and
     not a place. The `display` stays as it was.
546. **[A]** **The response team's attendance says what it is (`Encounter.type`) in the beds packages only.** In the older set-ups it would move the digests of runs that are to stay as they are.
547. **[A]** **A judge's case names the bed and the place, and each measure that is a sum has the cases behind it**: `usable-bed-idle` for each patient who waited while a bed stood ready, with three beds at
     most named; scenario 2's `ward-bed-wait` for each wait its median is of. The lists are not cut short: what differs between two sides is worked out from them. No measure's value changes.
548. **[A]** **Withdrawing an ask is not in this release.** It is built with part 6, stage D, for these asks too; to build it twice would be to merge it twice.
