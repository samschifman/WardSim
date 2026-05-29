# WardSim — Hospital & OR Operations Domain Guide

Domain grounding for everyone building, reviewing, or understanding WardSim. The simulator is
only convincing to a healthcare audience if the *world* behaves like a real hospital. This doc
captures how hospitals — and operating rooms in particular — actually work, then **assesses
whether WardSim as specified can simulate enough for the demo** (§10) and what to add.

Read alongside [`ARCHITECTURE.md`](./ARCHITECTURE.md) (the system) and [`FHIR.md`](./FHIR.md)
(how the domain is encoded as FHIR). Where this doc says "model X," §11 maps it to resources.

> **This is the project-wide OR-operations grounding.** Each scenario pack *additionally* ships
> its own `README.md` documenting **that scenario's** domain — narrative, realism notes, the true
> blocker, the resolution space, and **cited sources** — modeled on §8/§10 here. New scenarios
> are expected to begin with domain research like the research behind this doc; the
> `wardsim-scenario` Skill (DEVELOPMENT_PLAN Phase 12) automates that research-then-document
> step. If research surfaces *broadly* useful domain knowledge, extend **this** doc too.

> **Caveat on numbers.** Durations/percentages below are realistic, literature-grounded *orders
> of magnitude* for shaping the simulation — not facility-specific truths. Treat them as
> defaults to make scenarios feel real, not as clinical fact.

---

## 1. The hospital around the OR

The OR is not an island. A single elective operation depends on a web of departments, and most
day-of disruptions trace to one of them:

| Department / function | Role relative to the OR |
|---|---|
| **Surgical scheduling office** | Books cases into OR time; owns the schedule; handles reschedules. |
| **Pre-Admission Testing (PAT) / pre-op clinic** | Labs, anesthesia assessment, medical/cardiac clearance — typically **1–4 weeks before** surgery. Incomplete clearance is a top cancellation cause. |
| **Sterile Processing Department (SPD/CSSD)** | Decontaminates and sterilizes instrument trays. Loaner/orthopedic trays need long lead times (see §6). |
| **Materials management / supply chain** | Stock, consignment implants, vendor deliveries. |
| **Pharmacy** | Pre-op meds, antibiotics. |
| **Pre-op holding** | Where the patient is prepped immediately before the OR. |
| **PACU (recovery)** | Post-anesthesia recovery; a **PACU or ward bed must be available** or the case backs up. |
| **Inpatient wards / ICU** | Downstream beds; unavailability delays or blocks cases. |
| **Anesthesiology** | Staffs anesthesia for every case; a constraint as hard as the surgeon. |
| **Vendor / device representatives** | External, but embedded in orthopedic/spine cases (§6). |

**Implication for WardSim:** a believable scenario reaches *beyond* the appointment — into
clearance status, sterile instrument availability, downstream beds, and supply chain. These are
the levers that make a disruption real and give agents meaningful options.

---

## 2. The perioperative journey

Care is conventionally divided into three phases, each with boundaries that make good
simulation **milestones/events**:

- **Preoperative** — from the decision to operate until the patient enters the OR. Includes
  booking, PAT/clearance, consent, instructions (e.g. NPO/fasting), and day-before logistics
  (instrument trays staged, implants confirmed, team confirmed). *This is where the demo's
  failure occurs.*
- **Intraoperative** — from OR entry to PACU transfer. Patient in room → **WHO sign-in**
  (before anesthesia) → anesthesia induction → positioning/prep → **time-out** (before incision)
  → incision → procedure → closure → **sign-out** → patient out.
- **Postoperative** — PACU recovery → ward/discharge; follow-up.

### Milestone/event catalog (a vocabulary to draw from)
A scenario need not use all of these, but they are the realistic "ticks" of OR life and make a
good event taxonomy (maps to `Encounter`/`Appointment` status + `Communication`/`Task`):

`case_booked → pat_scheduled → clearance_complete → instruments_requested →
loaner_trays_delivered → trays_sterilized → implants_confirmed → team_confirmed →
patient_checked_in → in_pre_op_holding → in_room → sign_in → anesthesia_start → time_out →
incision (case start) → closure → sign_out → out_of_room → in_pacu → discharged`

The **WHO Surgical Safety Checklist** (sign-in / time-out / sign-out) is a near-universal,
auditable safety ritual — a natural, recognizable milestone set for any intra-op scenario.

---

## 3. OR scheduling (how OR time is actually allocated)

- **Block scheduling:** a surgeon or service is granted recurring **block time** in a specific
  room (e.g. "Dr. Okafor, OR 3, Tuesdays"). Others can't book that block.
- **Open scheduling:** first-come-first-served booking into any open room.
- **Hybrid** is the norm; the art is the block:open ratio.
- **Block release:** if a block-owner won't use their time, policy dictates **when and to whom**
  it's released (often via the scheduler/charge nurse). This is exactly the machinery a
  "swap another case into the slot" action depends on — you can't just drop *any* case in; it
  needs the right surgeon, team, equipment, **and** the block released.
- **First-case-of-day** starts are watched closely; a delayed first case cascades all day.

**Implication for WardSim:** model `Slot`s as belonging to a block (a surgeon/service owner),
not as anonymous time. Backfilling a freed slot realistically requires a *ready* case with its
own team + equipment, and respect for block-release rules — richer than "slot is empty."

---

## 4. The surgical team & the coordination hub

A typical elective case (US naming):

| Role | What they do | Constraint they impose |
|---|---|---|
| **Surgeon** | Performs the operation. | Must be present & credentialed for the procedure. |
| **Anesthesiologist** and/or **CRNA** | Anesthesia care throughout. | Every case needs anesthesia coverage. |
| **Circulating nurse (RN)** | Manages the room (non-sterile): documentation, counts, supplies, patient safety, family liaison. | Required in every case. |
| **Scrub tech / scrub nurse** | Sterile field; passes instruments. | Required; must know the tray/setup. |
| **Surgical first assistant / resident** | Assists at the field. | Often required for joints. |
| **OR charge nurse / surgical coordinator** | **The hub:** runs the OR board, coordinates rooms day-of, makes/communicates reschedules, releases blocks. | Decision-maker for day-of changes. |
| **Vendor / device rep** | Ensures the right implants & instruments are present and correct; advises intra-op (§6). | For joints/spine, effectively required. |
| **SPD technicians** | Sterilize and deliver trays. | Gate instrument readiness. |

The **charge nurse / coordinator is the human the agents effectively augment or talk to**. A
large share of their day is phone calls to schedule/reschedule and confirm readiness. Modeling
this hub (and routing `Communication`/`Task` to the right actor) is what makes agent behavior
look like real OR coordination.

---

## 5. The device/implant vendor rep & the instrument supply chain *(central to the demo)*

This is the crux of the demo scenario, and the research is unambiguous about why a rep delay is
disruptive:

- In **total joint** (and spine) surgery, the implant manufacturer's **rep is a near-fixture**
  in the OR. They are responsible for ensuring **all components and instruments** for each case
  are on hand and correct, and they **anticipate alternate sizes** — a joint case may need a
  large range of trial/implant sizes because the exact size is confirmed *intra-operatively*.
- Hospitals **don't stock** the full range of implants/instruments — too much capital. Instead
  they rely on **loaner** or **consignment** trays the vendor provides per case.
- **Loaner instrumentation has a long lead time.** Common policy: loaner trays must arrive at
  **SPD ≥48h before** the case; even rushed, delivery→sterile presentation takes **~6.5h**.
  Many loaner sets are **not validated for immediate-use ("flash") sterilization**, so you can't
  simply sterilize them minutes before.

**So "the rep is delayed by weather the night before" really means:** the **loaner trays +
implant components may not be on-site, and even if they arrive they cannot be sterilized in
time.** The blocker is a *physical supply-chain + sterilization* problem, not merely an absent
person. This is the realism the demo should capture.

**Realistic resolution paths (what agents could legitimately try), and their real constraints:**

| Option | Real-world constraint to model |
|---|---|
| Source an **alternate rep** (same vendor, nearby territory) | The alternate must be able to physically deliver the **right system + trays** in time for SPD. |
| Use **on-site consignment / hospital-owned** stock | Only works if the facility has the matching system & sizes already sterile. |
| **Reschedule** the patient | Must respect clearance validity, NPO, patient consent, *and* find a future slot + team. |
| **Backfill** the slot with another ready case | Requires a case whose patient is cleared & prepped, with its **own** team + equipment, and block release (§3). |
| Switch to **single-use / patient-specific instrumentation** | Only if the system supports it and it can be obtained; changes the workflow. |
| Ask **SPD for expedited processing** | Bounded by the ~6.5h floor and IUSS-validation limits. |

A good demo lets agents explore several of these and surfaces *why* some fail — that's what
shows multi-agent reasoning against a realistic constraint set.

---

## 6. Why cases get delayed or cancelled (disruption taxonomy)

Grounds both this scenario and future ones. Common day-of cancellation/delay causes:

- **No OR time / overrun** of prior cases (the single largest bucket in many studies).
- **Patient factors:** no-show, not NPO, new illness, **incomplete pre-op clearance**.
- **Equipment/instruments:** broken, missing, or **not sterilized in time** (our scenario).
- **Staff unavailable:** surgeon, anesthesia, or nursing.
- **No downstream bed** (PACU/ward/ICU full).
- **Implant/vendor problems:** wrong/again unavailable components, rep absent.
- **Administrative/system:** scheduling errors, missing consent, wrong patient sent.

A realistic simulation treats a disruption as **propagating**: a late first case overruns,
which threatens later cases; a missing tray cancels one case, which frees a block another case
could use. Capturing a little of this cascade makes the world feel alive.

---

## 7. OR performance metrics (give the demo a scoreboard)

The OR is managed by numbers. Exposing a few as **observable simulation state** lets the demo
*show agents improving an outcome*, not just changing records:

- **First-case on-time start %** — did the first case start on schedule?
- **Case/slot cancellation rate** — did the disruption cause a cancellation?
- **OR utilization %** — booked/used time vs available block time.
- **Turnover time** — wheels-out to wheels-in between cases (often targeted ~20–40 min).
- **Add-on / overrun counts.**

For the knee demo, the headline metric is simple: **was the operation saved (and at what cost —
delay, a bumped case, overtime), or cancelled?** A before/after on these metrics is a compelling
narrative beat.

---

## 8. The knee-replacement scenario, grounded

A domain-faithful version of scenario #1:

1. **Setup (realistic lead times):** patient with **knee osteoarthritis** booked for a **total
   knee arthroplasty (TKA)** in a surgeon's block; PAT/clearance done ~1–2 weeks out; the
   manufacturer's **loaner trays + implant set** are scheduled to arrive at SPD the day before;
   team confirmed.
2. **Inciting incident (evening before):** weather delays the rep → **the loaner trays/implants
   will miss the SPD window**; even if they arrive in the morning, the ~6.5h sterilization floor
   means they won't be sterile by the scheduled start. A `Flag`/`Task`/`Communication` captures
   "TKA at risk: instrumentation not available/sterile."
3. **The real stakes:** without sterile, correct instruments **and** the implant size range, the
   case cannot proceed safely — it's a hard stop, not a soft preference.
4. **Agent resolution space (§5 table):** alternate rep with a deliverable set; on-site
   consignment; reschedule; backfill the freed block with a ready case; expedited SPD; etc. —
   each gated by realistic constraints.
5. **Outcome & scoreboard (§7):** operation proceeds on time / proceeds late / is rescheduled /
   is cancelled — with the cost (bumped case, overtime, patient impact) made visible.

This keeps the **clinical core** (TKA, OA, implants) real while making the **operational
failure** (instrument/sterile supply chain) the thing agents reason about.

---

## 9. Domain → simulation/FHIR cheat-sheet

| Domain thing | WardSim representation | Notes |
|---|---|---|
| The operation | `ServiceRequest`/`Procedure` + `Appointment` → `Encounter` | ARCHITECTURE §5 |
| OR time / block | `Schedule` + `Slot` (with a block owner) | model block ownership (§3) |
| Team & coordinator | `Practitioner` + `PractitionerRole` (surgeon, anesthesia, RN, scrub, charge nurse) | §4 |
| Vendor rep & company | `Practitioner`/`RelatedPerson` + `Organization` | §5 |
| **Implant set / loaner trays** | `Device`/`DeviceDefinition` (+ `SupplyRequest`/`SupplyDelivery`) with **status + location + ready-time** | the real blocker (§5) — model this richly |
| **Sterilization state & lead time** | `Device.status` / a `Task` with a due time, or a sim-state timer | encode the ~6.5h / 48h reality |
| Clearance / PAT | `Observation`/`Task` ("clearance complete") | gates the case (§1) |
| Downstream bed | `Location` capacity / sim-state | future-scenario lever (§1) |
| Disruption & alerts | `Communication`, `Flag`, `Task` | §6 |
| Metrics | observable sim state (`/api/sim/metrics`) | §7 — recommended addition |

---

## 10. Assessment — can WardSim (as specified) simulate enough?

**Verdict: the architecture is sufficient and well-chosen; the *scenario depth* must be made
intentional.** FHIR already has the right resources, and scenario packs + effect verbs +
commands + events are expressive enough to model everything above **without architectural
change.** The risk is not the platform — it's authoring a scenario that's too shallow to be
convincing. Specifically:

**Strengths (keep):**
- FHIR-first model covers every actor and artifact the domain needs (§9).
- The reactive scenario + command/event model fits "disruption → agents respond" perfectly.
- Operator-only clock and external agents match how real coordination works (agents augment the
  charge nurse; they don't bend time).

**Gaps to close for a *good* demo (all scenario-level + minor additions, not re-architecture):**
1. **Model the instrument/implant + sterilization supply chain**, not just the rep-as-person.
   This is the #1 realism fix (§5). Add loaner-tray/implant `Device` state with location +
   ready-time and an SPD processing lead time. Without it, the resolution space is trivial.
2. **Give `Slot`s block ownership** so backfilling/rescheduling obey real constraints (§3).
3. **Model the key actors and the coordinator hub**, and route `Communication`/`Task` to the
   right ones, so agent actions read like real OR coordination (§4).
4. **Expose OR metrics as observable state** (§7) so the demo shows an *outcome* improving, not
   just records mutating. (Small addition: a `/api/sim/metrics` read + `metrics.updated` event.)
5. **Use realistic lead times** in the timeline (clearance weeks out; loaner 48h/6.5h; team
   confirmation) so the world feels paced like a hospital (§2, §8).
6. **Let disruptions cascade** at least a little (a freed block, a bumped case) for believability
   (§6).
7. **Make command validation domain-aware** (alternate rep must deliver the right set in time;
   reschedule must respect clearance/NPO; backfill needs a ready case) rather than only
   "resource exists / slot busy" (§5).

**Bottom line:** WardSim *can* do a good job, and nothing here changes the architecture. These
are scenario-pack richness plus a few extra `Device`/metric details and validation rules — they
should be **explicit deliverables of the knee scenario**, not left to chance. They are folded
into the development plan (Phase 2 data model, Phase 4 scenario authoring) and the scenario
walkthrough.

---

## 11. Future scenarios grounded in the domain

The same machinery supports realistic future scenarios (§6 taxonomy):
- **Emergency add-on** bumps an elective case → block contention, reschedule cascade.
- **Anesthesia/staff call-out** → coverage gap across the day's board.
- **Sterile-instrument/SPD delay** → multiple cases competing for trays.
- **No PACU/ICU bed** post-op → cases held or cancelled.
- **Implant recall / wrong component** discovered pre-op.
- **First-case delay cascade** → downstream on-time-start collapse.

Each reuses the actors, resources, events, and metrics here — only the pack changes.

---

## 12. Glossary
- **TKA** — Total Knee Arthroplasty (total knee replacement).
- **OA** — Osteoarthritis.
- **PAT** — Pre-Admission Testing (pre-op clinic).
- **PACU** — Post-Anesthesia Care Unit (recovery).
- **SPD / CSSD** — Sterile Processing / Central Sterile Services Dept.
- **Loaner / consignment trays** — vendor-supplied instrument/implant sets, not facility-owned.
- **IUSS** — Immediate-Use Steam Sterilization ("flash"); limited validity for loaners.
- **Block time** — OR time reserved for a surgeon/service.
- **Turnover** — time between one case leaving and the next entering a room.
- **NPO** — *nil per os* (nothing by mouth); pre-op fasting.
- **Time-out** — pre-incision safety pause (WHO checklist).

---

## 13. References
- Perioperative phases: [NCBI Bookshelf — Perioperative Care](https://www.ncbi.nlm.nih.gov/books/NBK613066/) · [Verve College](https://vervecollege.edu/phases-of-perioperative-care/)
- OR scheduling (block/open/hybrid, metrics): [Hospital Medical Director](https://hospitalmedicaldirector.com/operating-room-block-scheduling-versus-open-scheduling/) · [SurgiCalendar best practices](https://surgicalendar.com/blogs/operating-room-efficiency-best-practices/)
- Surgical team roles: [Johns Hopkins Medicine — The Surgical Team](https://www.hopkinsmedicine.org/health/treatment-tests-and-therapies/the-surgical-team) · [Incision — OR staff roles](https://www.incision.care/blog/operating-room-staff-roles-and-responsibilities-(in-the-us))
- Device reps in the OR: [PMC — Salespeople in the Surgical Suite](https://pmc.ncbi.nlm.nih.gov/articles/PMC4972437/) · [Washington Post](https://www.washingtonpost.com/national/health-science/why-is-that-salesperson-in-the-operating-room-for-your-knee-replacement/2016/11/14/ab8172fa-78e6-11e6-beac-57a4a412e93a_story.html) · [NPR](https://www.npr.org/sections/health-shots/2018/11/23/659816082/sales-reps-may-be-wearing-out-their-welcome-in-the-operating-room)
- Cancellation causes: [PMC — Reasons for cancellation on day of surgery](https://pmc.ncbi.nlm.nih.gov/articles/PMC3275976/) · [PMC — Global prevalence & reasons](https://pmc.ncbi.nlm.nih.gov/articles/PMC7440086/)
- Loaner/SPD lead times: [Infection Control Today — Challenges of Loaner Instrumentation](https://www.infectioncontroltoday.com/view/challenges-associated-loaner-instrumentation) · [STERIS — Tracking Loaner Trays](https://www.steris.com/healthcare/knowledge-center/sterile-processing/how-to-track-loaner-surgical-instrument-trays) · [Journal of Orthopaedic Experience & Innovation — TKA single-use instrumentation](https://journaloei.scholasticahq.com/article/17110-improving-intra-operative-efficiency-of-total-knee-arthroplasty-with-patient-specific-and-single-use-instrumentation)
- PAT / PACU dependencies: [OpenStax — Preadmission Assessment](https://openstax.org/books/medical-surgical-nursing/pages/25-1-preadmission-assessment-and-education) · [PMC — PACU prolonged stay risk factors](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9984308/)
- WHO Surgical Safety Checklist: [Cairn Technology — 5 Steps](https://cairntechnology.com/who-surgical-safety-checklist/) · [PMC — Checklist & outcomes review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11536331/)
- OR coordination / charge nurse: [PMC — The OR Charge Nurse: Coordinator and Communicator](https://pmc.ncbi.nlm.nih.gov/articles/PMC419423/)
