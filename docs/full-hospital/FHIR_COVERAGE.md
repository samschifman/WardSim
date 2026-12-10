# WardSim Full Hospital: FHIR Coverage Check

Prepared 8 December 2026. Draft for review.

**Question:** can FHIR cover every interaction between agents and the simulated hospital, so the world face is 100% FHIR in and out, without too much complexity?

**Short answer:** yes for the world face. There are no blocking gaps. Sam's decisions on the open points are in section 5. The control face and observer face are not FHIR by design.

**Basis:** FHIR R4 (4.0.1) on HAPI 7.4, which is what WardSim runs today. Resource fit is from my knowledge of the specification, not from a fresh read of it. No terminology codes are proposed here; WardSim's rule is that every code is verified against a terminology server before use, and that still applies.

**Fit ratings**

- **Good:** a resource exists for exactly this, used as intended.
- **Good with our codes:** the resource fits; we must define a small code system of our own.
- **Workable:** fits with an extension or a slightly stretched use.
- **Not in the record:** deliberately absent, because a real EHR would not hold it either.

---

## 1. What agents read

Reads pass straight through to HAPI, so anything HAPI can search, agents can search. This table is about whether the information exists as FHIR at all.

| Need | Resource | Fit | Note |
|---|---|---|---|
| Who the patient is, problems, allergies | Patient, Condition, AllergyIntolerance | Good | Already in WardSim |
| Where the patient is and has been | Encounter (location list, each with status and period) | Good | Planned, active, reserved, completed are standard statuses |
| Emergency visit: arrival, acuity, outcome | Encounter (class, period, priority, discharge disposition), Observation for triage score | Good | Leaving without being seen is a discharge disposition |
| Admission from the emergency department | ServiceRequest (admission order), then a linked inpatient Encounter | Good | Waiting for a bed is visible as an order with no active inpatient location |
| Beds and rooms, and their state | Location (hierarchy; operational status covers occupied, unoccupied, housekeeping, contaminated, closed) | Good | The standard bed-status codes fit closely |
| Orders and results | ServiceRequest, DiagnosticReport, Observation, ImagingStudy | Good | |
| Medication: order, dispense, give | MedicationRequest, MedicationDispense, MedicationAdministration | Good | Gives the pharmacy steps their own records |
| Vital signs and assessments | Observation | Good | At realistic charting frequency |
| Operations and the OR schedule | Appointment, Schedule, Slot, ServiceRequest, Procedure | Good | Already in WardSim |
| Clinic visits and referrals | Appointment, Encounter, ServiceRequest | Good | |
| Care plan and discharge plan | CarePlan (can nest), Goal | Good | Matches the plan hierarchy from the wider design |
| Who is on a patient's team | CareTeam, Encounter participants | Good | Already in WardSim |
| Staff, their roles, and where they work | Practitioner, PractitionerRole | Good | |
| Who is on shift | Schedule and Slot per person | Workable | Real rosters live in workforce systems, not the EHR. A few tens of thousands of Slots for a four-week run |
| Absence (sick call) | Slot status, or a not-available period on PractitionerRole | Workable | |
| Equipment: what, where, status | Device, DeviceDefinition, Location | Good | The record of where a pump is can be wrong; that is the hidden-truth case |
| Equipment problems and recalls | Flag on the Device; Task for the repair | Workable | R4 has no recall resource. WardSim already uses Flag |
| Outstanding work | Task (owner, status, focus, timing) | Good | The backbone of every step chain |
| Messages | Communication | Good | |
| Expected discharge date; "medically ready" | Extension on Encounter, or an Observation | Workable | R4 has no planned end date on Encounter (R5 adds one) |
| Family and outside contacts | RelatedPerson, Organization, Practitioner | Good | |
| Where a staff member is right now | none | Not in the record | A real EHR does not know. Agents ask, or infer from Tasks in progress |
| Queue positions and waits | none | Not in the record | Derived by querying Encounters and Tasks |
| A summary bed board | none | Not in the record | Derived by querying Locations |

## 2. What agents write, and what it means in the world

Writes are forwarded to HAPI, then reported to the engine. A write that matches a trigger causes something in the world. Any other write just becomes part of the record.

| Agent intent | What it writes | Fit | World effect |
|---|---|---|---|
| Message a person | Communication (recipient, category, payload) | Good with our codes | Delivered to that person's inbox; they answer in their own time |
| Ask a person something | Communication with a declared purpose | Good with our codes | Answered by the conversation plug-in; reply is a Communication linked to the question |
| Person did not understand | (reply) Communication with a "not understood" category and a list of what they can answer | Good with our codes | |
| Ask for work to be done (transport, cleaning, a check, a repair) | Task (code, focus, owner or requested performer) | Good | Joins that person's or service's queue |
| Ask for a sign-off or approval | Task (code for approval; status moves to accepted, rejected, completed) | Good | The person decides in their own time |
| Assign a bed | Encounter location entry with status "planned" or "reserved" | Good | The world tries to carry it out; the record shows "active" only when staff document the move |
| Change the OR or clinic schedule | Appointment, Slot | Good | As WardSim does today |
| Place an order | ServiceRequest, MedicationRequest | Good | Starts the lab, imaging, or pharmacy chain |
| Cancel or change any of the above | Update the same resource's status | Good | |
| Keep its own notes, plans, drafts | Any resource, for example CarePlan, DocumentReference, Task | Good | None. It is record only |
| Say who or what wrote something | Provenance | Good | None. Kept for the observer and the judge |

**Phase one needs only three triggers:** Communication, Task, and the Encounter location entry. The others arrive with the units that need them.

## 3. Events: how agents learn that something changed

This is the one area where FHIR's answer is awkward.

| Option | How it works | For | Against |
|---|---|---|---|
| A. Polling | Agents search for what changed | Nothing to build; pure FHIR | Chatty; and "changed since" relies on server timestamps, which are wall-clock (section 4) |
| B. Our own event stream with FHIR payloads | The simulator publishes events (as WardSim does on NATS and SSE); each carries the changed FHIR resource | Simple; WardSim already has it; the clock knows exactly what was delivered | The envelope is ours, not FHIR |
| C. FHIR Subscriptions served by the gateway | Agents create Subscription resources; the gateway, not HAPI, delivers the notifications | Standard FHIR in and out; the clock still knows what was delivered | More to build; R4 subscriptions are limited, and the newer topic-based form is a separate implementation guide |

HAPI's own subscription delivery is ruled out in every option: it would notify agents behind the clock's back.

## 4. Things that do not fit, and what to do

1. **Server timestamps are wall-clock.** Every FHIR resource has a "last updated" time set by the server. HAPI will set it to real time, not simulated time. Searches and history based on it will mislead. Clinical timestamps inside resources (when a reading was taken, when a message was sent) will be in simulated time and are correct. Agents need to be told to use those, and to get "now" from the simulator. I have not checked whether HAPI can be made to stamp simulated time; that is worth a short test.
2. **Typed requests need our own code system.** FHIR carries the message well, but the list of purposes (ask availability, ask for a check, ask a fact) is ours to define. WardSim already has custom code systems, so this follows existing practice. *Built in H20:* the code system is `http://wardsim.dev/fhir/CodeSystem/request-purpose` with four codes — `ask_availability`, `ask_fact`, `ask_check`, `ask_sign_off` — carried as a `Communication.category` coding. What is asked about is `Communication.about` (a `Location` or `Device`) with the extensions `about-fact` and `sign-off-for`. The reply is a `Communication` with `inResponseTo` set to the question, the person as `sender`, and the extensions `reply-understood`, `reply-fact` (name and value) and `reply-can-answer`. What each role can be asked is generated from content: `wardsim content catalogue <hospital>`.
3. **A few extensions.** Expected discharge date is the clear case. Each one is small, and WardSim already defines extensions.
4. **Some things are deliberately not in the record.** Staff location and queue positions. This is realistic and fits the hidden-truth decision, but it means "100% FHIR" describes the interface, not everything an agent might want to know.
5. **The clock and operator controls are not FHIR.** Reporting work in flight, setting a simulated-time timer, and reading the simulated time have no natural FHIR form. They are simulator plumbing on the control face.

## 5. Decisions (Sam, 8 December 2026)

1. **Events:** our own event stream, carrying FHIR resources. FHIR Subscriptions are not built for the volume and detail wanted.
2. **Wall-clock timestamps:** documented as a limitation for now.
3. **Staff rosters:** in the record. A hospital's resource scheduling system holds them; here it is treated as an extension of the EHR.
4. **Identity and access:** use what standards and HAPI already supply, and do not rebuild it. Findings are in section 6.
5. **Extensions are fine, even good, but must be documented.** The project needs documentation of how FHIR works in the simulator, written so agents can consume it, with special attention to how agents interact and to every variation from the FHIR standard. All external interfaces need documenting.

## 6. What HAPI already supplies for identity, access, and audit

From HAPI's documentation, checked 8 December 2026.

| Need | What HAPI has | What it does not have |
|---|---|---|
| Access rules | An authorisation interceptor: rules by resource type, operation, and patient compartment | It does not identify the caller. We supply the code that turns a token into a set of rules |
| Narrowing searches to what a caller may see | A search-narrowing interceptor, designed to work with the authorisation one | |
| Per-request data policies | A consent interceptor | |
| Audit trail | An interceptor that writes a standard AuditEvent for each create, read, update, delete, and search, following the IHE Basic Audit Log Patterns guide | |
| Logging in and issuing tokens | Nothing in the open-source server | An identity provider is needed. Keycloak is the usual choice, with extra configuration for the SMART on FHIR scopes |
| Adding our own code | Custom interceptors can be loaded into the stock HAPI image through configuration | They are written in Java |

**What this suggests**

- Identity comes from an identity provider (Keycloak), not from anything we write.
- Access rules, when wanted, are HAPI's authorisation interceptor with a small rule-builder of ours.
- The audit trail can be HAPI's own AuditEvents. That is a standard, FHIR-native record of every agent read and write, and a candidate source for the observer face.
- **A design option to evaluate:** HAPI's interceptors can also run code when a resource is created or changed. The "forward the write, then tell the engine" step could therefore be a small HAPI interceptor that calls the engine, with agents talking to HAPI directly and no separate gateway. That means some Java in a Python project, but less of our own proxy code. Not decided.

## 7. Notes for later

- **Marking agent-written content.** Agent writes pass through the gateway untouched, so any provenance or AI-authorship marking an agent adds is preserved. Relevant to the AI Transparency on FHIR work.
- **Observer face.** Not FHIR by requirement, but FHIR has fitting resources if wanted: AuditEvent for every access, MeasureReport for operational measures. To be considered alongside OpenTelemetry when the observer face is designed.
- **Transport** has its own resource in R5. In R4 it is a Task, which is fine.
- **Volume.** About 30 resource types in total. HAPI supports all of them; the count affects seeding and documentation effort, not the engine.

---

## Part 2: descriptive data, written (H29)

Sam's decision of 10 December 2026: the record is the one place for who and what things are.

| What | Resource and elements | Written when | Codes |
|---|---|---|---|
| Who a patient is | `Patient.name`, `birthDate`, `gender`, `identifier` (type `MR`) | When their registration is documented — in the reference hospital, the emergency department's `arrival` template | `http://terminology.hl7.org/CodeSystem/v2-0203#MR`, verified on tx.fhir.org |
| A member of staff's name | `Practitioner.name` | When the hospital is first written | — |
| A place's name | `Location.name` (`Bay 3`), from the unit definition's place name | Likewise | — |
| A unit's and the hospital's name | `Location.name` | Likewise | — |

Names are drawn by the identity plug-in from lists in content and put together at random. The
simulator's model of the world holds none of it; a test dumps that model through a run and
fails if any of it appears.
