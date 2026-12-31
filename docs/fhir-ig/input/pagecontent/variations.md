# Variations from standard FHIR

Everything WardSim does that an ordinary FHIR R4 server would not, in one place.

## What the gateway refuses

Agents reach the record through a gateway. It answers each of these with an `OperationOutcome`:

| What | Status | The answer |
|---|---|---|
| Conditional delete (`DELETE /Patient?…`) | 422 | WardSim does not support conditional delete. Search for the resource, then delete it by id. |
| Cascading delete (`_cascade`) | 422 | WardSim does not support cascading delete. Delete each resource by id. |
| Creating or changing a `Subscription` | 422 | WardSim does not support FHIR Subscriptions. Changes are published on the WardSim event stream. |
| Operations that change things (`$expunge`, `$reindex`, …) | 405 | WardSim does not allow this operation. |
| A Bundle at the server base that is not a transaction or a batch | 422 | WardSim accepts only transaction and batch bundles at the server base. |
| XML Patch | 422 | WardSim supports JSON Patch and FHIRPath Patch only. |
| Asynchronous requests (`Prefer: respond-async`) | 422 | WardSim does not support asynchronous requests. |
| Method override headers (`X-HTTP-Method-Override`) | 422 | WardSim does not support method override headers. |
| Any other form of write the gateway cannot follow | 422 | WardSim does not support this form of write. |
| A caller with no identity, where identities are configured | 403 | An identity with access is required. |
| A write the simulated hospital did not take — it refused it, or did not answer and then said it never saw it — which is then not kept: the server is put back as it was before this write (A15, Q15). Never sent while the API has no connection to the engine. `Retry-After: 1` | 503 | The simulated hospital did not take this write, so it was not kept: nothing changed. Send it again. |
| A write made while one run was going, which reached the simulated hospital only after that run had ended — reset, and perhaps another run started. Nothing is undone: the record it was written to is gone, and an undo would write into the next run's record (R2-3) | 409 | The run this write was made in has ended, so the simulated hospital did not take it, and the record it was written to is gone. Read the record of the run now going before acting again. |
| A write after a run has been made and before its clock has started. It would be stored in the record and never seen by the simulated hospital, so it is not taken (part 4, assumption k). Before a run is made at all, a write is still stored, as before | 409 | A run has been made and its clock has not started: a write now would be stored in the record and never seen by the simulated hospital. Wait until the run has started. |
| A page of a search (`GET /fhir?_getpages=…`) the record server no longer holds: the run the search was begun in has ended and the record was emptied for the next, or the search expired (0.10.1) | 410 | This page belongs to a search the record no longer holds: the run it was begun in has ended, and the record was emptied for the next, or the search has expired. Search again. |
| A write the simulated hospital did not take that could not be taken back out of the record (Q15), or that was written over before it could be taken back (R2-2) | 500 | The simulated hospital did not take this write, and it could not be taken back out of the record: the record may hold it although the hospital never saw it. Read the resource before sending anything again. |

**When nobody can say (Q15).** If the engine's answer to a write is lost, the gateway asks the
engine whether it applied it: if it did, the write stands and is answered as usual; if not, it is
undone and answered 503. If even that goes unanswered, the write is **kept**, answered
**`202 Accepted`** with an informational `OperationOutcome` and the request id in
`X-WardSim-Request`, and delivered to the engine again until it answers; the engine applies each
request once. Do not send a write answered 202 again: read the resource, or watch the event stream
for events whose `causedby` names that request.

**What an undo touches (R2-1, R2-2).** An undo puts back only what the write itself changed, each
resource once, and only while the resource still holds the version the write made: a later write
on top of it — one made after a 202, say — is never wiped out; the undo is then logged as not
whole. A conditional create that matched a resource already there changed nothing, so nothing is
undone. If the gateway cannot read what a resource holds before a write, the write is not made
and is answered 503. A write whose answer from the engine is late — the engine is busy settling
it — is asked about, not undone.

A write that leaves a resource as it was (the same content again) changes nothing: it is stored as
the server stores it, its version does not move, and it is never undone.

The reason for all of them is the same: the gateway must know exactly what changed, so that the
change takes effect in the world before the agent is answered and so that the run can be replayed.

## What is different

| Standard FHIR | WardSim | Why |
|---|---|---|
| `meta.lastUpdated` is when the resource changed | It is **wall-clock** time, not simulated time | The FHIR server stamps it. Simulated time is on the event that announces the change (`time`), and in whatever dates the resource itself carries |
| Subscriptions notify clients | There are none; use the event stream | One stream, in one order, that can be replayed |
| A server validates what it is given | **No domain validation on writes.** A well-formed resource is stored whatever it claims | The record is something people write, and can be wrong. An agent that writes nonsense has made the record wrong, as a person could |
| `Prefer` decides what a write returns | `Prefer: return=representation` is **always** used, whatever you send | The gateway needs the stored resource to know what changed |
| The record is the system of record | The record is **what staff have written down**. It can lag the world, and nothing in it says so | That is how a real record behaves; it is the reason an agent is worth having |
| Everything known is in the record | Some things are **deliberately not in the record**: where a member of staff is at this moment, whether they are busy, what they intend to do next, the cause of a delay, a patient's whole future course. Ask a person, or infer | A real record does not have them either |
| A write returns when stored | A write returns when stored **and its effect in the world is in place**; the simulation clock does not move meanwhile | So an agent's next read is consistent with its last write |
| A server writes its own base address into links | Every address in an answer — a bundle's `self` and `next` links, each entry's `fullUrl`, a write's `Location` and `Content-Location`, the capability statement's `implementation.url` — is **the gateway's**, as the caller addressed it (behind a proxy, as `X-Forwarded-Host` and `X-Forwarded-Proto` say). A search pages 20 entries by default, sets no largest `_count`, and promises no order without `_sort` (0.10.1) | A system reaches only the gateway; the record server behind it is not reachable |
| Resource ids are opaque | Ids of things the simulator creates are its own ids with `/` written as `-` | Readable, and stable between runs of the same content |
| Whether anyone has seen a result is seldom in the record | In the set-ups whose wards have blood tests (part 6, stage D), every flagged result has a `Task` (`363109007`, `focus` the report, `owner` the doctor responsible now) that is `completed` when a doctor has seen it, or `cancelled` when it stopped mattering unseen | So that an attached system can find what nobody has looked at. A real hospital's system knows it, and rarely shows it in FHIR |
| Practitioners have names | Simulated staff have **no name** and no personal details | Nothing in the record is a real person |

## What takes effect, and what is only stored

Only four kinds of write change the world. Everything else is stored and read back, and nothing
happens.

| Write | Effect |
|---|---|
| A new `Communication` with a `Practitioner` as recipient | Delivered to that person, who replies |
| A new `Task` with a coding from the service code system | A request for that service; if no unit answers it for its subject, the Task is set `rejected` with the reason in `statusReason.text`. Work asked for a patient where they lie, not begun when they leave that unit — or any asked work not begun when they leave the hospital — is ended and its Task set `cancelled`, with the reason. What the work wrote is named in the Task's `output` (0.10.1). Where a service heeds it, `restriction.period.end` is when the request is no longer wanted (part 6, stage C) |
| A `Task` for a service, its `status` changed to `cancelled` by whoever wrote it (part 6, stage D) | The request is withdrawn, where the service allows it and nobody has begun. From anyone else, or once begun, nothing is withdrawn: the `Task` is set back to `in-progress`, and says why. For any other service the change is stored and nothing happens |
| An `Encounter` gaining a `location` with status `planned` or `reserved` | The patient is given that place, if they are waiting for one of its kind and it is free |

## Every extension, and why it exists

All under `http://wardsim.dev/fhir/StructureDefinition/`.

| Extension | On | Why standard FHIR was not enough |
|---|---|---|
| `state` | Location, Device | A state from a list the content defines (cleaned or not, set up or not). FHIR has a bed status on Location and nothing general, and nothing on Device |
| `not-addressable` | HealthcareService | Says a service is a stand-in: answered after a drawn delay, with nobody to act on. FHIR cannot say a service exists but cannot be influenced |
| `home-unit` | PractitionerRole | The unit a member of staff belongs to while they work in another for now (H32). `PractitionerRole.location` is where they work; FHIR has no element for where they would otherwise be |
| `may-work-in` | PractitionerRole | Another unit a member of staff may be moved to (H32). FHIR's `location` is where a role is held, not where it could be |
| `owning-unit` | Device | The unit a device belongs to while `location` is wherever it is now (H35). `Device.owner` is an Organization; a unit is a Location |
| `about-fact` | Communication (a question) | `Communication.about` names a resource but not which fact about it is wanted |
| `sign-off-for` | Communication (a question) | What a sign-off is asked for; the names are content's |
| `reply-understood` | Communication (a reply) | A machine-readable "I did not understand", so an agent need not parse a sentence |
| `reply-fact` | Communication (a reply) | Each fact given, as a name and a value |
| `reply-can-answer` | Communication (a reply) | What this person can be asked, when they did not understand |

## Every code system of our own

All under `http://wardsim.dev/fhir/CodeSystem/`.

| Code system | Codes | Used in |
|---|---|---|
| `request-purpose` | Fixed: `ask_availability`, `ask_fact`, `ask_check`, `ask_sign_off` | `Communication.category` |
| `role` | The roles vocabulary of the loaded content | `PractitionerRole.code` |
| `service` | The services vocabulary of the loaded content | `HealthcareService.type`, `Task.code` |
| `place-kind` | The kinds of place the loaded hospital names | `Location.type` |
| `equipment-kind` | The kinds of equipment the loaded hospital names | `Device.type` |
| `qualification` | The qualifications vocabulary of the loaded content | `Practitioner.qualification`, `PractitionerRole.specialty` |
| `triage-level`, `disposition`, `reason-for-visit` | Belong to the content packages `community-200` and `community-adults`, not to the engine | Their `Encounter` templates |
| `inpatient-service` | Belongs to the content package `community-200-beds` (0.13.1), not to the engine: which patients a ward is for, `medical` or `surgical` | `HealthcareService.specialty` |
| `condition-level`, `intention` | Belong to the content package `community-200-conditions` (part 2.5), not to the engine. `condition-level#level` is an abstract level: the simulator models a patient's condition as one number, not as physiology, so no vital-sign code would be true | Its ward `Observation` and `Task` templates |

Standard codes are used wherever one exists, and none is used until it has been verified on a
terminology server: see [Coding and terminology](terminology.md).
