# WardSim — Hospital Operations Domain Guide

Domain grounding for everyone building, reviewing, or authoring content for WardSim. The simulator
is only convincing to a healthcare audience if the *world* behaves like a real hospital. This doc
captures how hospitals work: the operating room first (§1–§9, written for v0.5 and still the
deepest section), the emergency department (§14) and the whole hospital (§15).

Read alongside [`ARCHITECTURE.md`](./ARCHITECTURE.md) (the system) and the
[FHIR guide](./fhir-ig/README.md) (how the domain is encoded as FHIR). **Read it before authoring
content.** Content must be researched and realistic: every number a package uses traces to a row
of [`research/parameter-register.csv`](./research/parameter-register.csv), and each content
package's own `README.md` documents the domain it models and its sources
([`content/README.md`](../content/README.md)). If research surfaces *broadly* useful domain
knowledge, extend **this** doc too.

> **What changed since v0.5.** Sections 7b, 8 and 10 described v0.5's operating-room scenario, its
> scoring and an assessment of the v0.5 design; they are reduced to a note here, and the full text
> is at the tag `v0.5.0`. The simulator does not judge: comparing what a run did with a target is
> a judge's work, outside it ([`guides/JUDGE.md`](./guides/JUDGE.md)).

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

**Implication for WardSim:** a believable hospital reaches *beyond* the appointment — into
clearance status, sterile instrument availability, downstream beds, and supply chain. These are
the levers that make a disruption real and give agents meaningful options.

---

## 2. The perioperative journey

Care is conventionally divided into three phases, each with boundaries that make good
simulation **milestones/events**:

- **Preoperative** — from the decision to operate until the patient enters the OR. Includes
  booking, PAT/clearance, consent, instructions (e.g. NPO/fasting), and day-before logistics
  (instrument trays staged, implants confirmed, team confirmed). *This is where v0.5's
  operating-room scenario failed.*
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
- **Block allocation:** surgeons typically hold **1–3 full-day blocks per week** (most commonly
  2 days); the rest of their week is clinic, admin, and call. 60–85% of total OR time should be
  blocked, with the remainder open-scheduled. A trauma center may block only ~60% to keep rooms
  available for emergencies.
- **Utilization target:** 75–85% of block time should be used. Below that, blocks sit idle;
  above that, rooms run overtime. Nationally, OR utilization averages only 60–65%.
- **Block release timing:** unused block time is auto-released at a deadline (typically 48–72h
  before surgery day for general surgery; 2–4 weeks for joint replacements; 6:00 AM day-of for
  trauma/cardiac). Voluntary release can happen months in advance (vacation, conference).
- **Day-of-week preference:** surgeons doing inpatient procedures prefer Mon–Wed blocks so
  patients discharge before the weekend, avoiding weekend rounding.

**Implication for WardSim:** model `Slot`s as belonging to a block (a surgeon/service owner),
not as anonymous time. Backfilling a freed slot realistically requires a *ready* case with its
own team + equipment, and respect for block-release rules — richer than "slot is empty."

### 3a. Typical daily OR schedule pattern

A 5-OR community hospital (Level III trauma center) follows a predictable daily rhythm:

| Time | Activity |
|---|---|
| 06:00–06:30 | OR nursing staff arrive; setup/instrument check for first cases |
| 07:00–07:30 | First cases roll back ("golden patient" — delays cascade all day); anesthesia induction |
| 07:30–08:00 | First incisions |
| 08:00–17:00 | Sequential elective cases with 30–45 min turnover between cases |
| ~15:00–15:30 | Last elective case start (to finish by 17:00) |
| 17:00 | Target end of elective hours (only ~30–40% of days finish on time) |
| 17:00–23:00 | Urgent add-ons, overruns; evening call team takes over |
| 23:00–07:00 | Night call — minimal staffing, emergencies only |

**Weekday pattern for 5 ORs:**
- 3–4 rooms run elective block cases; 1 room (typically the trauma-designated room) is
  semi-reserved for urgent/add-on cases from the ED but runs elective cases when clear.
- Each room runs 2–4 cases per day depending on procedure duration.
- First-case delays occur 39–67% of days; most commonly caused by surgeon late arrival (57%),
  pre-op issues (18%), or room-related delays (13%).

**Weekend/holiday:** 0–1 rooms staffed for emergencies only (on-call team). No elective cases
are scheduled.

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

### 4a. Staffing ratios & coverage model

AORN and CMS regulations define minimum staffing per active OR:

| Resource | Ratio / requirement | Source |
|---|---|---|
| **Circulating nurse (RN)** | **1 per room** — must be an RN (42 CFR 482.51(a)(3)), physically in the suite | AORN, CMS |
| **Scrub person** | **1 per room** — may be RN, surgical tech, or LPN under RN supervision | AORN |
| **RN-to-tech ratio** | **67:33 (2:1)** across the perioperative department, calculated at 2.5 FTEs per room | AORN |
| **Anesthesia — medical direction** | **1 anesthesiologist directing up to 4 CRNAs** (1:4); must be present for key portions | CMS |
| **Anesthesia — supervision** | 1 anesthesiologist supervising >4 CRNAs; reduced hands-on, reduced reimbursement | CMS |
| **Anesthesia — independent** | CRNA-only (QZ model), permitted in 18 opt-out states | CMS |
| **Charge nurse** | **1 per suite** (indirect care); one charge nurse typically oversees 5–6 rooms | Practice standard |
| **On-call team** (after hours) | Minimum: 1 RN circulator, 1 scrub tech, 1 anesthesia provider, 1 surgeon on call | AORN |

**Implication for WardSim:** for a 5-OR community hospital running 4 elective rooms plus a
trauma room, minimum staffing is ~5 circulating nurses, 4–5 scrub techs, 2 anesthesia providers
(medical direction model), 1 charge nurse, plus the surgeons (1 per room, but may rotate or
share rooms depending on block schedule). SPD needs 1–2 techs per shift to keep up with
instrument turnover. Night/weekend call requires a smaller but dedicated team.

---

## 5. Care coordination & the perioperative coordinator

Surgical cases require coordination across multiple phases and departments. In real hospitals,
this coordination is split across several roles — no single person owns the entire lifecycle,
but understanding who coordinates what is critical for building realistic agent interactions.

### Role landscape

| Title | Scope | Responsibilities | License |
|---|---|---|---|
| **Charge Nurse (OR)** | Shift-level, single unit | Real-time room assignments, immediate staffing adjustments (sick calls, breaks), liaison between staff and administration during the shift | RN |
| **Surgical/OR Coordinator** | Case-level, scheduling | Schedules cases, resolves booking conflicts, coordinates instrument/implant supply, manages surgeon block time | Often non-RN (admin) |
| **Nurse Care Coordinator / Navigator** | Patient-level, cross-phase | Pre-op assessment, care milestones, psychosocial needs, discharge planning, insurance coordination, transitions of care | RN |
| **Perioperative Services Director / Nurse Manager** | Unit-level, 24/7 | Hiring, budgets, staffing templates, policy, escalation for unresolvable gaps | RN + management |

**AORN** does not define a standalone "care coordinator" job title for surgical cases. Coordination
of care is a function within the perioperative RN scope (Standard 5A). The charge nurse performs
real-time coordination; the nurse manager holds 24/7 administrative authority.

**ACS** states the surgeon holds ultimate perioperative coordinating responsibility, including
discharge timing. Nursing coordination is delegated to institutional policies.

### Sick-call staffing escalation

When an OR nurse calls in sick, the typical escalation path is:

1. **Charge Nurse** — first contact. Handles immediate shift-level reassignment: pull a float
   nurse, redistribute workload, adjust room assignments.
2. **Staffing Office / House Supervisor** — second contact. Arranges replacement from the float
   pool or activates on-call staff.
3. **Nurse Manager / Perioperative Services Director** — notified for extended absences or if
   the gap cannot be filled. May cancel or reschedule cases.

On-call teams (AORN: 30-minute response requirement) serve as backup for emergencies and
after-hours cases.

### Discharge coordination

Discharge planning begins at admission per CMS and Joint Commission requirements. An
interdisciplinary team handles it: attending physician, nurse care coordinator, social worker,
case manager. Common barriers tracked: transportation, pending subspecialty evaluations,
insurance authorization, equipment procurement.

This is typically **not** the same person as the OR coordinator. The OR coordinator focuses on
scheduling and intraoperative logistics; discharge coordination is handled by floor-based care
coordinators or case managers.

### FHIR modeling

- **SNOMED CT `768820003`** = "Care coordinator (occupation)" — the standard code for this role.
- Model as a **`CareTeam.participant`** with `role` coded to `768820003`, and `member`
  referencing a `PractitionerRole` resource.
- US Core recommends referencing `PractitionerRole` (not bare `Practitioner`) because it carries
  location and organizational context.

### Implication for WardSim

The charge nurse is the closest existing role to a "case coordinator" in the current model. For
richer coordination modeling, WardSim could introduce a `CareTeam` resource per surgical case
with explicit coordinator, surgical, nursing, and anesthesia participants. This would let agents
query "who is the coordinator for this case?" and route disruption notifications accordingly.
The v0.5 `ARCHITECTURE.md` (at the tag `v0.5.0`) proposed an implementation.

---

## 6. The device/implant vendor rep & the instrument supply chain

This was the crux of v0.5's knee-replacement scenario, and the research is unambiguous about
why a rep delay is disruptive:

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
person. This is the realism a model of it should capture.

**Realistic resolution paths (what agents could legitimately try), and their real constraints:**

| Option | Real-world constraint to model |
|---|---|
| Source an **alternate rep** (same vendor, nearby territory) | The alternate must be able to physically deliver the **right system + trays** in time for SPD. |
| Use **on-site consignment / hospital-owned** stock | Only works if the facility has the matching system & sizes already sterile. |
| **Reschedule** the patient | Must respect clearance validity, NPO, patient consent, *and* find a future slot + team. |
| **Backfill** the slot with another ready case | Requires a case whose patient is cleared & prepped, with its **own** team + equipment, and block release (§3). |
| Switch to **single-use / patient-specific instrumentation** | Only if the system supports it and it can be obtained; changes the workflow. |
| Ask **SPD for expedited processing** | Bounded by the ~6.5h floor and IUSS-validation limits. |

A model that lets agents try several of these surfaces *why* some fail — that is what shows
multi-agent reasoning against a realistic constraint set.

---

## 6. Why cases get delayed or cancelled (disruption taxonomy)

Common day-of cancellation/delay causes:

- **No OR time / overrun** of prior cases (the single largest bucket in many studies).
- **Patient factors:** no-show, not NPO, new illness, **incomplete pre-op clearance**.
- **Equipment/instruments:** broken, missing, or **not sterilized in time**.
- **Staff unavailable:** surgeon, anesthesia, or nursing.
- **No downstream bed** (PACU/ward/ICU full).
- **Implant/vendor problems:** wrong/again unavailable components, rep absent.
- **Administrative/system:** scheduling errors, missing consent, wrong patient sent.

A realistic simulation treats a disruption as **propagating**: a late first case overruns,
which threatens later cases; a missing tray cancels one case, which frees a block another case
could use. Capturing a little of this cascade makes the world feel alive.

---

## 7. OR performance metrics

The OR is managed by numbers. Recording a few as **neutral measures** lets a judge outside the
simulator see an outcome change, not just records changing:

- **First-case on-time start %** — did the first case start on schedule?
- **Case/slot cancellation rate** — did the disruption cause a cancellation?
- **OR utilization %** — booked/used time vs available block time.
- **Turnover time** — wheels-out to wheels-in between cases (target ~25–40 min; see breakdown
  below).
- **Add-on / overrun counts.**

### 7a. Turnover time breakdown

OR turnover (wheels-out to wheels-in for the next case) is a major efficiency lever. Cost of OR
time is approximately **$36–37/minute**. Typical components:

| Phase | Typical duration | Notes |
|---|---|---|
| Surgeon departs to patient wheels-out | ~19 min | Range 5–44 min |
| EVS response (wheels-out to clean start) | ~4 min | Staff availability dependent |
| Terminal room cleaning | 8–10 min | 25 min for contaminated/isolation cases |
| Instrument & room setup (next case) | 19–25 min | Largest contributor; ortho/spine needs more |
| Patient transport to OR | ~9 min | Pre-op call to wheels-in |

**Total benchmark:** 25–40 min for standard cases; up to 60–90 min for complex setups
(cardiac, major ortho with implant trays). Dedicated "floater" staff reduces turnover by ~20%
(33 min → 27 min).

**Factors that extend turnover:** ortho cases (specialized trays, implant sets, imaging
equipment), contaminated cases (deep clean), equipment delays (sterilization backlog, missing
supplies), and staff availability gaps between shifts.

### 7b. Agent performance scoring

v0.5 scored agents inside the simulator. The simulator no longer judges (`ARCHITECTURE.md` §1,
§12): measures carry no thresholds, and a judge outside it compares runs with published figures or
with a baseline ([`guides/JUDGE.md`](./guides/JUDGE.md)). The industry benchmarks below are kept as
domain grounding; v0.5's scoring model is at the tag `v0.5.0`.

#### Industry grounding

Real hospitals benchmark OR performance along several axes
([TORG Foundation](https://operatingroomissues.org/key-performance-indicators-kpis-of-the-operating-room/),
[PMC systematic review](https://pmc.ncbi.nlm.nih.gov/articles/PMC9899172/),
[Qventus](https://www.qventus.com/resources/blog/or-dashboard-metrics/),
[LeanTaaS](https://surgical-clinics.leantaas.com/5-of-the-most-important-operating-room-performance-metrics/),
[Plante Moran](https://www.plantemoran.com/explore-our-thinking/insight/2019/02/key-metrics-to-improve-your-operating-room-utilization)):

| KPI | Target / benchmark | What it measures |
|-----|-------|------------------|
| **OR utilization %** | 75–85% (national avg 60–65%) | Booked/used time ÷ available block time |
| **First-case on-time start** | ≥ 80% | Did the first case start within 5 min of schedule? |
| **Turnover time** | 25–40 min ($36–37/min cost) | Wheels-out → wheels-in for the next case |
| **Same-day cancellation rate** | < 2% | Cases cancelled on day of surgery |
| **Block utilization** | 75–85% | (Utilized + turnover) ÷ block minutes |
| **Scheduling accuracy** | ±15 min of estimate | Predicted vs actual case duration |

---

## 8. The knee-replacement scenario, grounded

v0.5's one scenario: a total knee arthroplasty put at risk when the vendor's loaner trays miss the
sterile-processing window the evening before. It went with the v0.5 engine; the text is at the tag
`v0.5.0`. The domain it rested on is §2–§6 above.

---

## 9. Domain → simulation/FHIR cheat-sheet

This table is the mapping v0.5 used, kept as grounding. What the record holds now is in the
guide's profiles ([`fhir-ig/input/fsh/profiles.fsh`](./fhir-ig/input/fsh/profiles.fsh)) and in
[`FHIR_COVERAGE.md`](./FHIR_COVERAGE.md).

| Domain thing | WardSim representation | Notes |
|---|---|---|
| The operation | `ServiceRequest`/`Procedure` + `Appointment` → `Encounter` | v0.5 ARCHITECTURE §5 (at the tag `v0.5.0`) |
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

An assessment of the v0.5 design for its operating-room scenario. The design it assessed was
replaced (`ARCHITECTURE.md`); the text is at the tag `v0.5.0`.

---

## 11. Future scenarios grounded in the domain

The same machinery supports realistic future scenarios (§6 taxonomy):
- **Emergency add-on** bumps an elective case → block contention, reschedule cascade.
- **Anesthesia/staff call-out** → coverage gap across the day's board.
- **Sterile-instrument/SPD delay** → multiple cases competing for trays.
- **No PACU/ICU bed** post-op → cases held or cancelled.
- **Implant recall / wrong component** discovered pre-op.
- **First-case delay cascade** → downstream on-time-start collapse.

Each would be content now — a disruption or a unit definition in a content package
([`content/README.md`](../content/README.md)) — and needs no engine change.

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
- Staffing ratios / AORN: [AORN Position Statement on Perioperative Safe Staffing](https://www.aorn.org/docs/default-source/guidelines-resources/position-statements/personnel-staffing/posstat-staffingoncall-0721.pdf) · [AORN Position Statement on RN Circulator](https://www.aorn.org/docs/default-source/guidelines-resources/position-statements/personnel-staffing/posstat_rn_circulator.pdf)
- Anesthesia coverage: [JAMA Surgery — Anesthesiologist Staffing Ratio and Patient Morbidity](https://pmc.ncbi.nlm.nih.gov/articles/PMC9301588/) · [CCI Anesthesia — CRNA Supervision vs Medical Direction](https://www.ccianesthesia.com/practice-management/crna-supervision-medical-direction/)
- Turnover time: [UCSF — OR Turnover Times: Definitions and Future Research Needs](https://open-proposals.ucsf.edu/sites/default/files/chv/cw-projects-2024/1677821103/or_turnover_times_future_research_needs.pdf) · [PMC — Surgical Pit Crew Initiative](https://pmc.ncbi.nlm.nih.gov/articles/PMC10351225/)
- First-case start times: [PMC — OR First Case Start Times as Systems-Based Practice Metric](https://pmc.ncbi.nlm.nih.gov/articles/PMC6889181/) · [PMC — First Case Delays at Level II Community Hospital](https://pmc.ncbi.nlm.nih.gov/articles/PMC9448658/)
- Block scheduling management: [Hospital Medical Director — Optimizing Block Time](https://hospitalmedicaldirector.com/optimizing-surgical-block-time/) · [OR Today — Building Blocks](https://ortoday.com/building-blocks-how-block-scheduling-promotes-efficiency/)

## 14. The emergency department *(added in part 1 of the hospital plan, phase H18)*

The grounding for `content/hospitals/community-200` and `content/populations/community-adults`.
Numbers are in `docs/research/parameter-register.csv`; this section is the shape.

### How a visit runs

1. **Arrival is unscheduled.** Demand follows the clock, not a list: lowest around 03:00–06:00,
   rising steeply through the morning to a late-morning peak, staying high into the evening.
   Monday is the busiest day (register rows `arrivals_by_hour`, `arrivals_by_weekday`; NHAMCS 2022).
2. **Triage.** A nurse assigns an acuity on a five-level scale — in the United States the Emergency
   Severity Index, where 1 needs life-saving intervention at once and 5 needs no resources. Roughly
   half of visits are level 3 (`triage_level_shares`).
3. **The sickest are seen first.** Order of arrival matters only within a level. A level-4 patient
   can be overtaken indefinitely, which is why low-acuity patients wait longest and leave most.
4. **Rooming, then a first assessment** by a physician or an advanced-practice provider (a nurse
   practitioner or physician assistant). "Door to provider" is the interval most often reported.
5. **Tests run in parallel with treatment**: laboratory work, plain radiographs, CT. The visit
   cannot be decided until the slowest result is back, so another department's turnaround sets the
   emergency department's length of stay.
6. **Disposition**: home, admission to a ward, admission to critical care, or transfer. About one
   visit in seven or eight ends in admission (`ed_admission_rate`), rising steeply with acuity.
7. **Boarding.** An admitted patient stays in an emergency treatment space until an inpatient bed
   is ready and someone moves them. The space is unavailable to the waiting room for that whole
   time. Boarding is the main way a full hospital becomes a full emergency department: the cause
   is upstream of nothing the emergency department itself controls.
8. **Leaving without being seen.** Some patients give up before a clinician sees them. The chance
   rises with the wait and falls with acuity (`lwbs_wait_curve`, `lwbs_rate`).

### Ways of dividing the work

- **Fast track.** A separate area, usually staffed by advanced-practice providers, for level 4–5
  patients who need a chair and one resource rather than a bay. Common, and the reason the content
  has a second hospital package: the same patients, the work divided differently.
- **Split flow, provider in triage, results-pending areas** are further variants. None is modelled
  yet; each would be content, not engine.

### What the simulation carries, and what it does not

| In the content | Not yet |
|---|---|
| Arrival curve, triage, sickest-first, bays held to departure, parallel tests, boarding behind a bed request, leaving after a tolerated wait | Wards that fill (the bed wait is a drawn time until then), re-triage and deterioration while waiting (H21), staff who do not notice work at once (H23), a record that lags (H24), hallway beds, ambulance diversion, paediatrics, behavioural-health holds |

### FHIR modelling

An emergency visit is one `Encounter` with class `EMER` (v3-ActCode), moving through `arrived`,
`triaged`, `in-progress`, `finished`; the acuity in `Encounter.priority`; the bay in
`Encounter.location`; the decision to admit as a `ServiceRequest` coded SNOMED CT `32485007`
(Hospital admission). Both standard codes were verified on tx.fhir.org.

### Sources

NHAMCS 2022 emergency-department public-use file (National Center for Health Statistics) for
arrival patterns, triage, disposition and condition mix; the Emergency Severity Index
implementation handbook (AHRQ, later the Emergency Nurses Association) for the triage scale; the
journey research under `docs/research/findings/G/` for the seven conditions. Full
citations are in the register rows named above.

## 15. The whole hospital *(added in part 2 of the hospital plan, phase H28)*

The grounding for the units part 2 writes, and for the staff and equipment behaviour it adds.
Numbers are in `docs/research/parameter-register.csv`; the evidence behind each is
in `docs/research/findings/I/`. Where no source could be read, the register says
**ASSUMPTION** and so does this section.

### Staff through a shift

- **Who looks after how many.** A nurse is responsible for several patients at once, not busy
  with one. California sets the only legal limits — 2 patients per nurse in critical care, 3 in
  step-down, 4 in the emergency department and telemetry, 5 on medical-surgical units
  (`nurse_patient_ratio_icu`); elsewhere wards run nearer 6 (`nurse_patient_ratio_ward`).
- **Beds closed for staffing.** A bed that is clean and empty cannot take a patient if no nurse
  has room. A ward short of a nurse closes beds; moving a nurse in opens them.
- **Breaks.** A twelve-hour shift has a meal and two rest breaks in principle; in practice a
  nurse gets a break free of patient care on fewer than half of shifts (`nurse_break_pattern`).
- **Handover.** At a change of shift each patient is handed over, about two and a half minutes a
  patient at the bedside on a ward, longer in critical care; physicians sign out in under a
  minute a patient (`handover_duration`, `physician_handover_duration`). It is when things are
  dropped.
- **Staying late.** One nurse in three works past the end of the shift, about 24 minutes on
  average over everyone (`staying_late_minutes`).
- **Absence.** About 2–4% of hours are lost to unplanned absence, most of it the person's own
  illness (`unplanned_absence_rate`, `absence_reasons`).

### Equipment

- **Mobile and fixed.** A pump, a monitor or an ECG cart goes to the patient; a scanner is a place
  the patient goes to, with a queue. Mobile devices drift: one unit runs short while another has
  spares, and finding one costs nurse time (`equipment_search_time`, `borrow_fetch_time`).
- **How many.** Critical care has a monitor at every bed and about two ventilators for every
  three beds (`ventilators_per_icu_bed`, `monitors_per_bed_by_unit`); wards share a few
  monitors and vital-signs carts; ECG carts, portable ultrasound and mobile X-ray are counted in
  ones and twos per unit or hospital (**ASSUMPTION**, `other_mobile_devices_per_hospital`).
- **Between patients** a device is wiped, a few minutes' work (`device_cleaning_time`).
- **Faults and maintenance.** Devices fail about once every one to three years each, by kind, and
  are away a few days for repair (`device_failure_rate_by_kind`, `repair_turnaround_days`);
  maintenance is planned, usually yearly (`maintenance_interval`). Scanners are up about 97% of
  the time (`imaging_equipment_uptime`).

### Wards and critical care

- A medical-surgical unit has about 32 beds; an ICU about 12 (`ward_size_beds`). Wards run about
  three-quarters full (`bed_occupancy_rate`).
- **About half of stays begin in the emergency department**, two-thirds once births are left out
  (`ward_arrivals_not_via_ed`); the rest are elective, direct admissions and transfers. Stays
  begun in the emergency department average about 5 days (`los_by_admission_route`). About one
  emergency admission in six goes to critical care (`icu_admission_share`), where the median stay
  is about a day and a half with a long tail (`icu_los`).
- **Discharge is an afternoon event** — few before noon, most between 14:00 and 17:00
  (`discharge_hour_distribution`) — so beds free up late and emergency patients board through the
  middle of the day.
- **Bed turnover**: the bed is stripped and cleaned, about 40 minutes' work after a wait for the
  cleaner (`bed_cleaning_time`), before it can take the next patient.

### Bed management and transport

- **Patient placement** (bed management) matches an admitted patient to a clean, staffed bed of the
  right kind. The placement work itself is short (**ASSUMPTION**, `bed_assignment_time`); the long
  waits come from there being no such bed.
- **Porters** move patients between units: a request, a wait for a porter, the journey
  (`transport_response_time`, `travel_time_between_units`). A patient in transit is in neither
  unit.
- **A discharge lounge** lets a ward free a bed before the patient's lift arrives
  (`discharge_lounge_dwell`).

### Imaging and the laboratory

- **Imaging** is a unit of fixed machines — in a hospital this size about two CT scanners and
  three X-ray rooms, plus mobile X-ray (**ASSUMPTION**, `ct_scanners_per_hospital`,
  `xray_rooms_per_hospital`) — staffed by technologists. A CT exam holds the room for about a
  quarter of an hour (`ct_exam_room_time`); an emergency CT is done a median of 108 minutes after
  it is ordered (`imaging_turnaround_ct_ed`). A scanner down for a fault or maintenance makes
  every request wait.
- **The laboratory** turns a specimen round in 20–60 minutes by test once received
  (`lab_turnaround_by_test`); getting the specimen there is part of the wait.

### The operating suite

See §§2–4 and 7 for how an operating day runs. For a ~200-bed hospital: about eight rooms
(**ASSUMPTION**, `or_rooms_per_hospital`); elective lists from 07:30 for eight hours, one room
after hours for emergencies (`or_session_hours`); in-room time around 75 minutes for an
outpatient case and twice that for an inpatient one (`case_duration_mix`); most first cases start
on time and the rest late by minutes (`late_start_minutes`); about one booked case in twenty is
cancelled on the day in the United States (`day_of_surgery_cancellation_rate`); recovery takes
about 80 minutes (`pacu_los`). Each patient needs a bed afterwards — a ward bed, or critical care
for about one in twelve (`postop_icu_rate`).

### An outpatient clinic

Half-day sessions of four hours, appointments of 20 minutes, 40 for a new patient
(`clinic_session_shape`). Patients arrive a few minutes early on average, some much earlier,
a few late (`clinic_arrival_punctuality`), and wait a few minutes past their time to be seen
(`clinic_wait_time`); about one in fourteen does not come (`no_show_rate`). The waiting room is a
place with seats.

### Why patients come to the emergency department

The ten commonest reasons — abdominal pain, chest pain, cough, shortness of breath, fever,
headache, unspecified pain, back symptoms, vomiting and psychological symptoms — are about a third
of visits; the rest are spread over hundreds of reasons (`ed_reason_for_visit_shares`). No
published table crosses reason with triage level. Patients are of every adult age, slightly more
often women (`ed_visits_by_age_sex`).

## 16. The conditions failures grow from *(added for part 2.5, M13)*

Most documented coordination failures in hospital care come down to fourteen mechanisms
(`docs/research/findings/K/K2-friction-scenarios-combined.md`): responsibility held by
a team somewhere else; nobody knowing whom to ask, or each assuming the other acted; a trigger tied
to a round or a clock; a prerequisite not lined up; others' work done last; services that do not
run at night or at the weekend; things that exist but cannot be found; a record out of step with
the bedside; a signal nobody acts on; capacity in the background; loops opened and never closed;
two people or clocks that must be in step; routine observations silently not done; and standing
orders nobody is tasked to end. Part 2.5 models the mechanisms, not the stories: the hospital
content sets the conditions and the failures arise, at rates traced to the register's `m2_` rows.
Two findings shaped it more than any other. Ranked by harm and not by time lost, the ward stay —
not discharge — supplies most of the top scenarios, led by a deteriorating patient whose call is
late or never made. And telling someone is not enough: an alert alone did not raise the rate of
action in three studies, an alert to two people was left about twice as often as one to one, and a
phone call from a person worked where a message did not. So in the simulator a message costs its
receiver, may be read and not acted on, and is different from a direct contact.

## 17. A bed for each patient *(added for part 6, stage C, H119)*

The evidence is in `docs/research/findings/N/`; `N0-summary.md` has it on one page, with what is assumed.

- **One office gives out the beds.** A placement coordinator matches requests to beds that are clean, empty, staffed and of the right
  service. No US hospital was found to publish its order; one textbook takes whoever needs intensive care, then patients after an operation,
  then transfers and direct admissions, and the emergency department last (`p6c_bed_queue_order`, low confidence).
- **How full decides how long.** Patients wait about 2.4 hours in the emergency department below 85% occupancy and 6.6 above. US
  hospitals run at 75% on average (`bed_occupancy_rate`), and small units with nothing to share with, such as intensive care, run out long before a big
  pool of ward beds does.
- **The wrong ward comes of having no bed**, not of a clock. In the hospitals studied 20 to 33% of medical patients lay on another
  service's ward. Whether that lengthens the stay is disputed.
- **Intensive care waits both ways**: each hour's delay in getting there raises the odds of death by about 3%, and patients
  ready to leave wait for a ward bed, 15 hours on average in one hospital.
- **An expected day of leaving is often wrong**: a case manager's is right to the day for about a quarter of patients two days ahead, and a third the day
  before (`p6c_expected_date_case_manager_accuracy`).
- **A move costs two nurses' time** (about 18 minutes to send, 25 to receive), a porter, a clean, and a handover at which things are lost.
  About one medical admission in ten was moved within six hours in one hospital because the first bed was wrong.

## 18. Results, doctors at night, and paging *(added for part 6, stage D, H130)*

The evidence is in `docs/research/findings/N/`, `N4` to `N6`. Many of the sources gave only an abstract, and it says which.

- **Most ward patients have blood taken every day** (about four days in five), most of it before the morning round, and most results are
  outside some range: three first haemoglobins in four are under 12 (`p6d_abnormal_share_haemoglobin`). A flag by itself says little.
- **A critical result is telephoned**, usually to a nurse, a median of 5 minutes after it is known (`p6d_critical_notify_time`). How long the nurse
  then takes to reach the doctor nobody was found to have measured. In about one case in eight nothing in the chart shows that anyone knew.
- **Half of critical results are not news**: 52% were not the patient's first in one hospital; clinicians say they expected a little over half.
- **A result that is not critical is telephoned to nobody.** In an Australian women's hospital out-of-range ones were first opened after a median of 3 hours and
  acknowledged after 18. Tests whose results were still to come at a change of doctor are where follow-up is lost.
- **At night one doctor covers 25 to 75 patients** and takes 5 to 10 admissions; some cover over a hundred. They get about 0.8 pages a patient-night, answer in a
  median of 3 minutes, and go to the bedside for one in seven. Four in ten pages are not urgent, by the doctors' own word (`p6d_page_not_urgent_share`).
- **A sign-out leaves things out**: for a third of patients their current condition was neither said nor written, in one study (`p6_signout_condition_missing`).
- **Some trouble shows in the blood before it shows in the vital signs**: of those moved to intensive care for bleeding, two in three had a warning score under 5, and three in
  four of those with kidney or electrolyte trouble (`p5_news_low_share_by_kind`). By how many hours the blood leads was not found.
