# Development plan, part 2.5 — the conditions real hospital hold-ups grow from

Phases M1–M10. Written 12 December 2026 for a model that will build it without further
conversation. It comes **after the fixes to part 2** (`CHANGES_NEEDED.md` §9, §10) and **before
part 3** (`DEVELOPMENT_PLAN_PART3.md`, the judge and the calibrator), because it changes how
wards, doctors and discharges work and a calibration made before it would have to be redone.

**Where it came from.** Sam was told of a patient with no heart condition who was given a bed on
the cardiac floor because it was the one free. The floor's rule was that a cardiologist signs
every discharge; no cardiologist was looking after him; he went home late. The simulator could
not produce that. Research then gathered every documented hold-up of this kind it could find:
64 distinct scenarios, ranked, in `research/findings/K/K1-friction-scenarios.md`.

**What this part delivers.** Not scenarios. **The general things the simulator cannot yet
express**, so that a hospital described in content has the conditions these hold-ups grow from,
and they then happen in a run by themselves, about as often as the research says.

---

## 0. How this plan is worked

§0 of `DEVELOPMENT_PLAN.md` and §0 of part 2 apply in full: build straight through; one review,
after M10; a local checkpoint commit a phase (prefix `M<N>:`); never push, merge or tag; assume,
log **[A]** in `DECISIONS.md` and `ASSUMPTIONS.md`, continue; research before numbers; a
`CHANGELOG.md` entry in any phase that changes what an agent sees; the H27 emergency-department
baseline holds or the change is explained.

Four rules particular to this part:

1. **No scenario is written into the engine** (Sam, 12 December 2026). Nothing under `engine/`,
   `services/` or `shared/` names a scenario, a speciality, or a rule of any particular ward.
   Each phase adds a general capability with invented names in its tests. A reviewer should be
   unable to tell from the engine which stories prompted it.
2. **Conditions are set in content.** Which wards there are, which rules they keep, who looks
   after whom, when a service runs: hospital and behaviour packages say so, with numbers traced
   to register rows.
3. **The test is that the thing arises unscripted.** Each phase's acceptance sets the conditions
   in an invented hospital and shows the hold-up happening in a run, with the log giving the
   cause in plain words, and not happening when the condition is removed. No test, disruption or
   content file may make the hold-up happen directly.
4. **Everything new is off until content turns it on.** Runs of existing manifests are
   byte-identical after each phase until M9 turns things on in the shipped hospital.

And one caution that shapes the acceptance of every phase: **extend what is there.** Part 2
built more than the stories suggest — a step already has `after`, `asks_for`, `requires`,
`needs_sign_off`, `when_allowed`, `ordering` and `finds`; there are caseloads, qualifications,
handover, noticing, device location and lending, transit, bookings, and a record that can be
late, wrong or incomplete. M1 finds out exactly how far each reaches. Where a capability below
already exists, the phase proves it with the acceptance test and builds only what is missing.

## 1. What to read before starting

`CLAUDE.md`; `ARCHITECTURE.md`; `research/findings/K/K1-friction-scenarios.md` (all of it — the
groups A–J, the section on what coordination achieves, the figures to re-verify, the ranked
table); `CHANGES_NEEDED.md` §9–§11; `PROGRESS.md` from H27; `docs/DOMAIN.md`;
`engine/wardsim_content/wardsim_content/schema.py`; `engine/wardsim_plugins`; the unit files
under `content/hospitals/community-200/units/`.

## 2. What the research found

Sixty-four scenarios, each scored 1–5 for how common it is (C) and for how far the hold-up is
one of coordination and information and not of capacity (K). The scores are a judgement made
from the evidence; no source classifies delays that way. Thirty-nine score K ≥ 4.

**Three findings that shape this plan**

- **Most hold-ups are one of a few mechanisms.** The person who can act is somewhere else; does
  not know; has not been told; thinks it belongs to someone else; is doing their own work first;
  or is waiting for a moment that has not come. The plan builds those mechanisms.
- **The capacity scenarios carry the most bed-days and the least room to help** (no place to
  discharge to, no bed upstairs, payer approval). They must be present as the background, or
  agents will look more useful than they could be.
- **Telling someone is not enough.** The one controlled study of a hospital command centre found
  no significant effect; an automated alert for results pending at discharge did not raise the
  rate of action; and a heavier message load is associated with more errors. So the simulator
  must make an agent's message cost the receiver something, and must let a message be received
  and still not acted on. Without that, any agent that sends messages will appear to help.

**The story that started this is not measured anywhere.** Its parent is: patients placed off
their service are common (7–10% of admissions in European and Australasian series, a third of
medicine patients in one three-hospital US study) and stay somewhat longer (+0.2 to +1.0 day),
with slower reviews and paperwork. A ward's own sign-off rule is a plausible cause the research
could not find measured. It goes in as a condition content may set, with its confidence marked
`Assumed`.

**How well the figures are known.** Journal sites blocked the researchers' tools, so many
figures were read only in abstracts or search extracts. `K1` marks every one. **No figure
becomes a parameter until M2 has opened its source.**

## 3. The candidates

Chosen from the ranked table: every scenario with K ≥ 4 and C ≥ 3, plus the capacity scenarios
needed as background. The capability each needs is in §4.

| Rank | Scenario (K1 id) | C | K | Needs |
|---|---|---|---|---|
| 1 | Readiness for discharge never or late recorded (C2) | 5 | 5 | G4 |
| 2 | Off-service patient's review and discharge lag (A1) | 5 | 5 | G1, G2, G3 |
| 3 | After the discharge order: medicines, transport, ride, paperwork (D9) | 5 | 5 | G5 |
| 4 | Result returns and reaches nobody who can act (B3) | 5 | 5 | G6 |
| 5 | Nurse, doctor and planner hold different pictures (B2) | 5 | 5 | G4 |
| 6 | Message sent to an off-duty clinician (B1) | 5 | 5 | G6 |
| 7 | Monitored bed held without indication (G4) | 5 | 5 | G8 |
| 8 | Discharge summary incomplete or not received (H6) | 5 | 5 | G5 |
| 9 | Medicine does not follow the patient across a move (C3) | 4 | 5 | G8 |
| 10 | Handover omits the key item (B5) | 4 | 5 | G6 |
| 12 | Vacated bed waits for a cleaner (E4) | 4 | 5 | G3 |
| 13 | Therapy and social-work reviews late and in sequence (D10) | 5 | 4 | G5 |
| 14 | Dose due, drug not there (G2) | 5 | 4 | G8 |
| 15 | Pump or device cannot be found (G1) | 5 | 4 | G8 |
| 16 | Procedure slips for want of preparation (D1, D2, D7, D8) | 4 | 4 | G7 |
| 19 | Admitted patient still in the emergency department, with no acting inpatient owner (A4) | 4 | 4 | G1 |
| 20 | Consult or procedure requested and not done (E2) | 4 | 4 | G3 |
| 21 | A team's patients scattered across units (A3) | 4 | 4 | G1 |
| 23 | A scan that blocks discharge and could be done as an outpatient (D3) | 3 | 5 | G5 |
| 24 | Porter booked or dispatched late (D4) | 3 | 5 | G7 |
| 25 | Ward inpatients behind others in the imaging queue (E3) | 5 | 3 | G3 |
| 26–27 | Weekend orders and weekend readiness wait (F1, F2) | 5 | 3 | G9 |
| 28 | Discharge order waits behind other patients (E1) | 5 | 3 | G3 |
| 29 | Interruptions and message load (I3) | 5 | 3 | G10 |
| 35 | Night or weekend cover does not know the patient (F3) | 3 | 4 | G1, G9 |
| 37 | Two services each treat the patient as the other's (B4) | 3 | 4 | G1 |
| 43–45 | Arrives where nobody was told; action waits for arrival; change of plan known to one person (A5, C1, B6) | 2 | 5 | G4 |
| 46 | Bed status wrong (H1) | 2 | 5 | exists: prove it |
| — | Background: nowhere to discharge to; payer approval (J5, J6) | 5 | 1–2 | G5 |

**Left for later, with the reason** (each goes into `CHANGES_NEEDED.md` in M10):

- **Signs of deterioration not acted on, and alarms** (I1, I2, A2, J3; ranks 11, 30, 32, 58).
  They need a model of a patient's condition changing over time with observations in the
  record. That is a large clinical model with its own research and deserves its own part.
- **Wrong-patient orders, duplicate records, carried-forward notes** (H2, H3, H4). Faults of the
  record's content, not of flow. The wrong-record behaviour is the place for them.
- **Supplies out of stock** (G3) beyond medicines; **specimens rejected and blood not ready**
  (D6, D5); **first case late** (D11) — already drawn from a table since H43.
- **Electronic record downtime, drug shortages, beds closed for want of staff** (H7, J11, J7):
  the last exists (H31); the first two are disruptions someone can write when wanted.

## 4. The capabilities

Each is general. "Unlocks" lists K1 ids. "Today" is the best reading from outside; M1 settles it.

| # | Capability | Unlocks | Today |
|---|---|---|---|
| G1 | **Who is responsible for a patient is separate from where the patient lies.** A patient has a responsible team by service; its members hold a list of patients across units, travel between them, and do the steps that are theirs wherever the patient is. A patient may be placed off their service by a placement rule (a plug-in: never; after a wait; by an order of preference), keeps their service, and the log and the record say so | A1, A3, A4, B4, F3 | Caseloads tie carers to a unit's places; wards take only their own service; wards have nurses only |
| G2 | **A unit's own rule about who may do a step**, whatever the patient's service | A1 | `needs_sign_off` and `requires` exist; needs staff who are not the patient's team |
| G3 | **Whose work comes first.** How a person or a unit orders waiting work is a plug-in that can see whose patient it is and where the request came from: own patients first; one source before another; a request that may be put off or declined, with a reason | A1, E1–E4 | `ordering` exists on a step; ownership is not something it can see |
| G4 | **What is so, what is recorded, and who knows it, are three things.** A fact about a patient (ready to go; plan changed; arriving) becomes true at one moment, is recorded at another or never, and is known to each person only once they have read it, been told, or seen it. A step may wait for a person to know, not for the fact | C2, B2, A5, C1, B6 | Truth and record are separate; `noticed` exists for some waits; per-person knowledge does not |
| G5 | **Several things needed before a patient can leave a step, got in parallel or in sequence, some from outside the hospital.** Parties outside (a family's car, a place to go to, an approval) are services with their own hours and delays and no staff to model. A document can be complete or not, and received or not | D9, D10, H6, D3, J5, J6 | `after` and `asks_for` exist; outside parties and documents as things do not |
| G6 | **Work addressed to a person who is not there.** A message, a result or a task is sent to whoever the sender believes is responsible; that belief can be out of date (off duty, moved on, patient discharged). What happens next is a plug-in: nothing; forwarded; picked up at handover, where an item may be lost | B1, B3, B5 | Agent messages reach a named person's inbox; handover takes time but passes everything |
| G7 | **A booked slot has conditions that must be true when it comes.** Preparation done, transport arranged, a result back. If not, the slot is lost, the reason is logged, and it is booked again. Whether a slot will be lost is knowable in advance from the record | D1, D2, D4, D7, D8 | Bookings exist; cancellation is drawn from a table, not caused |
| G8 | **Things held past need, and things that are not where the record says.** A device or a kind of place stays with a patient until someone reviews and releases it. A thing's recorded location can be wrong, and finding it takes time. A patient's medicines are things that travel, or fail to travel, with the patient | G4, G1, G2, C3 | Device location, lending and `finds` exist; release is automatic at the step's end |
| G9 | **A service's hours vary by day of the week**, and a reduced service does less | F1, F2, F3 | Demand has a weekday curve; a shift has only a start and an end |
| G10 | **A message costs the one who gets it.** Each message read takes time and adds to the receiver's load; past a load, steps take longer and, where a behaviour says so, go wrong more often. A message may be read and not acted on | I3, and every agent | An agent's message can interrupt a step; nothing else is counted |

## 5. Sequence

| Phase | What | Depends on |
|---|---|---|
| M1 | Start: the audit, and the scenario harness | part 2 fixes |
| M2 | Research re-verified, and the register rows | M1 |
| M3 | Responsibility apart from location; placement off service (G1, G2) | M2 |
| M4 | Whose work comes first (G3) | M3 |
| M5 | So, recorded, known (G4); work sent to someone not there (G6) | M3 |
| M6 | Things needed to leave, outside parties, documents (G5) | M5 |
| M7 | Slots with conditions (G7); held past need and not where recorded (G8) | M2 |
| M8 | Hours by weekday (G9); what a message costs (G10) | M5 |
| M9 | The hospital given these conditions | M3–M8 |
| M10 | The viewer, the documents, the hand-over | M9 |

---

## Phase M1 — Start: the audit, and the scenario harness

**Do**
- Confirm the part 2 fixes are committed. Record this plan's decisions in `DECISIONS.md` (Sam's:
  no scenario in the engine; conditions in content; part 2.5 precedes part 3) and update
  `CLAUDE.md`.
- **The audit.** For each capability G1–G10, write in `findings/M1-audit.md` what the engine and
  loader do today, with file and line, and what is missing. Try each on an invented hospital
  before saying it is missing. Correct the "Today" column of §4 in this plan where it is wrong.
- **The harness.** A test helper that takes an invented hospital, a set of conditions and a
  number of seeds, runs them, and answers from the log: did this kind of hold-up occur, how
  often, with what cause given. It reads only the log. Every later phase's acceptance uses it.
- A test that scans `engine/`, `services/` and `shared/` for the words of the scenarios in §3
  (speciality names, "off-service", "sign-off rule" and the like) and fails on any outside test
  fixtures. Extend the existing naming scan; do not write a second one.

**Acceptance**
- The audit covers all ten, each with evidence. `make ci` green.
- The harness finds a hold-up planted by hand in a hand-written log, and finds none in a clean one.

## Phase M2 — Research re-verified, and the register rows

**Do**
- Open the source of every figure in `K1` that a candidate in §3 depends on and that is marked
  abstract-only, second-hand or search-extract. Record in `findings/K/K2-verified.md`: confirmed,
  corrected (with the right figure), or could not be opened. Settle the discrepancies `K1` lists.
- Register rows for each condition content will set in M9: share placed off service and its
  effect on stay; time from medically ready to recorded; order to departure and what it waits
  on; share of results returning after discharge and with no one acting; messages to the wrong
  person; monitored days not indicated; delayed procedures and their causes; weekend effect on
  tests and discharge; interruption rates and their cost; time lost looking for devices; delays
  to medicines after a move; background: days waiting for a place to go to, and for approval.
- A figure that could not be opened is not used. Where a condition has no usable figure, the row
  says `Assumed`, gives a range and the reasoning.
- If the journal sites still refuse automated reading, say so in `PROGRESS.md`, list the sources
  wanted, use what was opened, and carry on.

**Acceptance**
- No row added in this phase cites a source that was not opened. The `K2` table accounts for
  every figure the candidates use.

## Phase M3 — Responsibility apart from location; placement off service

**Do**
- A patient admitted to a service has a **responsible team**, named by content. Members hold a
  list of patients that is not tied to one unit's places, and do the steps marked as theirs
  wherever the patient lies. Moving between units takes travel time (the travel table exists).
  The team is written to the record where FHIR has a place for it (verify the elements and codes
  on the terminology server; do not hand-write them), and the names stay in the record only.
- **Placement off service** as a plug-in family with a contract test: never (the default, and
  today's behaviour); after a stated wait; by an order of preference among units. The patient
  keeps their service. The log says `placed_off_service` with the service, the unit and the
  cause; the record carries it where FHIR allows.
- A step in a unit's chain may require someone who holds a qualification **and** say whether the
  patient's own team may satisfy it. Use `requires` and `needs_sign_off` if the audit shows they
  reach; extend them if not.
- When a team's cover changes (night, weekend, handover), the list passes to whoever covers; a
  covering person may be marked by content as not knowing the patients, which M5 uses.

**Acceptance** (invented hospital: two wards of different services, two teams)
- With placement "never": no patient lies off service; runs are identical to before the phase.
- With placement "after a wait" and one ward kept full: patients are placed off service, their
  team travels to them, and their team-owned steps start later than for patients on the home
  ward, by about the travel and the order of rounds. Shown over five seeds.
- With a host-ward rule that a step needs a qualification the patient's team lacks: the step
  waits for a host-ward clinician, and the log names what it waits for. Remove the rule, and it
  does not.
- Nothing in the engine names a service, a ward or a speciality.

## Phase M4 — Whose work comes first

**Do**
- The ordering plug-in is given what it needs to see: whose patient the work is for relative to
  the person or unit choosing; where a request came from; how long it has waited. Defaults keep
  today's order.
- New orderings, each a plug-in with a contract test: own patients first; a stated order of
  sources; and **put off or declined** — work for another team's patient may be deferred to the
  end of the person's own, or refused with a reason, at a researched rate. A refused request
  goes back to the asker with the reason and can be asked again or of someone else.
- The same family orders a service unit's queue (cleaning, imaging, transport), so "ward
  patients behind emergency patients" and "the empty bed waits for the cleaner" are settings.

**Acceptance**
- With "own patients first" and the M3 host-ward rule: the off-service patient's sign-off comes
  after the clinician's own patients; discharge is later by an amount the harness reports, with
  the cause in the log. With first-come ordering it is not.
- A declined request is logged with who declined and why, and reaches someone else or waits.
- A service unit set to prefer one source shows the other source's waits grow under load and not
  when idle.

## Phase M5 — So, recorded, known; and work sent to someone not there

**Do**
- **Facts with three moments.** Content may declare a fact about a patient or a case (invented in
  tests; in the hospital, such things as "ready to go"). It becomes true at a point the chain
  names. It is recorded by a step someone must do, or by a behaviour that may delay or omit it.
  Each person **knows** it only after reading the record, being told at handover or on a round,
  or being present. A step may wait until a named role knows a fact.
- When people read the record is a behaviour plug-in: on a round; at the start of a shift; when
  a message says to; when the next step of theirs comes up.
- **Belief about who is responsible.** A sender addresses work to the person the record or a
  rota names. The rota in the record may be out of date by a researched share. What happens to
  work addressed to someone off duty, moved, or no longer responsible is a plug-in: stays unread
  until they return; forwarded after a delay; picked up by whoever covers.
- **Handover may lose an item.** Extend the handover of H33: each open item passes with a
  probability set by a behaviour (default: everything passes). A structured-handover behaviour
  has a higher probability.
- **Results that come back later**: a result of an asked service that returns after the asker
  has gone off, or after the patient has left, is addressed by the same belief rule.
- The log records each of: became so; recorded; came to know (who, how); sent to; not there;
  passed on or lost. The viewer's lenses already separate truth from record; "known to" is new
  and M10 shows it.

**Acceptance**
- A patient becomes ready at one time; the record says so later; the next step starts only when
  the role that must act knows. The harness reports the three gaps separately. With "recorded at
  once, read at once" the gaps are zero and the run equals one without the feature.
- A message sent to an off-duty person waits, is forwarded or is picked up according to the
  plug-in, and the log says which.
- With handover loss on, some open items are not known to the next shift until rediscovered; the
  rate matches the setting over many seeds.
- An agent that reads the record sees exactly what is recorded and nothing of who knows what.

## Phase M6 — Things needed to leave; outside parties; documents

**Do**
- Prove with the audit's help that a step can wait for several asked things, started together or
  one after another, and extend only what is missing. Content must be able to say which.
- **Outside parties** as a kind of service with no staff or places: hours, a delay drawn from a
  parameter, an answer that may be "not yet", and optionally a limited number of places. In the
  hospital they will stand for a family's car, a place in a nursing facility, a payer's
  approval, home equipment. The engine knows only "an outside service".
- **Documents as things**: a document required by a step is started, completed by a role, and
  received or not by whoever it is for. An incomplete one may hold a step or not, by content.
  Written to the record with the right FHIR resource and status (verify).
- A thing needed may be marked as able to be done after leaving; then it does not hold the step.
  Whether it is so marked is a decision some role makes, which can be late.

**Acceptance**
- A departure needing four things got one after another is later than the same four got
  together, by the sum against the longest, within the spread.
- An outside party that answers only in working hours holds a patient over a night or a weekend
  (after M8) and the log says what was waited for.
- A needed thing marked "can be done after leaving" stops holding the step once marked.

## Phase M7 — Slots with conditions; things held past need and not where recorded

**Do**
- **Conditions on a booked slot.** A booking lists what must be true at its start (a
  preparation step done within a window; an escort arranged; a result back). Checked when the
  slot comes: if not met, the slot is lost, `slot_lost` is logged with which condition, and the
  booking is made again by the chain's rule. The table-drawn cancellation of H43 stays for
  causes the model does not hold; content chooses.
- The conditions' states are in the record as they stand, so whether a slot is at risk can be
  read beforehand.
- **Held past need.** A device or a kind of place acquired for a patient may be set to stay held
  until a role reviews and releases it, with a review done on a round or when asked. The need
  itself ends at a point the chain names.
- **Not where recorded.** A device's recorded location may fall out of date by a behaviour;
  `finds` then takes time drawn from a parameter, more when the record is wrong.
- **Things that travel with a patient.** Content may say a patient has such things (in the
  hospital: their medicines). At a move they follow at once, after a delay, or not until someone
  asks, by a plug-in. A step may need them present.

**Acceptance**
- A slot whose preparation step ran late is lost, logged with the cause, and booked again; one
  whose preparation ran on time is kept. The share lost follows the lateness of preparation, not
  a table.
- A monitored place stays held after the need ends until a review releases it; a second patient
  who needs one waits meanwhile, and the log links the two.
- After a move, a step needing the patient's things waits by the plug-in's rule.

## Phase M8 — Hours by weekday; what a message costs

**Do**
- A shift, a unit's opening and an outside party's hours may differ by day of the week. A
  reduced day may also lower how much a service does. The roster ahead (H32) and the record show it.
- **Message load.** Reading a message takes a time from a parameter. Each person has a load:
  messages and interruptions in a recent window. Past thresholds set by a behaviour, their steps
  take longer; where the wrong-record behaviour is on, their entries go wrong more often. A
  message may be read and not acted on, at a rate a behaviour sets, rising with load.
- All messages count, whoever sent them: staff, units and agents alike. The log says, for each
  message: sent, read (when), acted on or not, and the receiver's load at the time.
- Nothing here judges an agent. It makes the cost of being told something part of the world.

**Acceptance**
- A test ordered on a reduced day waits longer than the same order on a full day, by about the
  setting.
- A person sent many messages in an hour does their steps more slowly than the same person sent
  none; the harness shows the relation over seeds.
- With "read and not acted on" off and load cost zero, runs equal those before the phase.

## Phase M9 — The hospital given these conditions

**Do**
- In `community-200`, from the M2 rows and `docs/DOMAIN.md`: responsible teams by service with
  doctors on the wards; at least one ward by speciality with a rule of its own (confidence
  `Assumed`, stated plainly); placement off service after a wait; own-patients-first as the
  default ordering for doctors; readiness, discharge order and the things needed to leave, with
  outside parties; results that return later; preparation conditions on procedures; monitored
  places held until reviewed; medicines that travel; weekday hours; message cost.
- Behaviour packages gain the new settings where they belong (human limits, shift frictions,
  the record behaviours). The plain behaviour stays plain: everything recorded and known at once,
  nothing lost.
- New manifests for the whole hospital with these conditions on, beside the old ones.
- Run two weeks over five seeds. For each candidate in §3, the harness's count beside the
  register row. **Do not tune.** Differences are reported; part 3's calibrator is the place for
  tuning.

**Acceptance**
- Every candidate in §3 occurs unscripted in the shipped hospital, or the report says why not.
- The old manifests run as before (byte-identical), since their packages turn nothing on.
- `findings/M9-scenarios.md`: each candidate, how often it arose, the register figure, and one
  example a reader can open in the viewer (run, time, patient).

## Phase M10 — The viewer, the documents, the hand-over

**Do**
- The viewer shows, without naming any of it in code: a patient's service and team beside where
  they lie, and a mark when the two differ; what a waiting step waits for, including a person
  who does not yet know; who knows a fact (in the detail panel, under the truth lens only); a
  slot at risk; a thing held past need; a person's message load. All from the index and the
  layout.
- The agent guide and the FHIR guide in `docs/fhir-ig`: what an agent can now read (team,
  placement, documents, slot conditions, rota) and what it cannot (who knows what; anyone's
  load).
- `CHANGES_NEEDED.md`: §11 closed against these phases; the items left for later in §3 added.
  `ARCHITECTURE.md`, `DOMAIN.md`, `CHANGELOG.md` brought up to date.
- `DEVELOPMENT_PLAN_PART3.md`: add the new measures the judge should hold as guards (message
  load, off-service days, slots lost) and the new settings a calibration may move.
- `REVIEW_PART2_5.md`, in the form of part 2's review. Version 0.7.5 in every package. Nothing
  pushed, merged or tagged.

**Acceptance**
- The example from M9 for Sam's story — a patient off service, a host-ward rule, a clinician
  doing their own first — opens in the viewer and can be followed from placement to late
  discharge by reading the screen (checked once in a browser; recorded in `STRESS.md`).
- `make ci` green.

---

## 6. Open points for the review

- Whether signs of deterioration (left for later in §3) should be the next part: it ranks 11th
  and the published case stories lean on it more than on anything else.
- The ward rule in Sam's story is `Assumed`: no measured source was found.
- Forum accounts could not be read by the research tools. If Sam wants them, they need to be
  gathered another way.
- Whether "who knows what" should ever be visible to an agent. This plan says no: an agent sees
  the record.
