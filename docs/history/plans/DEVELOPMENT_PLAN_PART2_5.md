# Development plan, part 2.5 — the conditions real hospital failures grow from

Phases M1–M13. Written 12 December 2026 and revised the same day after a second round of
research (§7). For a model that will build it without further conversation. It comes **after the
fixes to part 2** (`CHANGES_NEEDED.md` §9, §10) and **before part 3**
(`DEVELOPMENT_PLAN_PART3.md`, the judge and the calibrator), because it changes how the hospital
behaves and a calibration made before it would have to be redone.

**Where it came from.** Sam was told of a patient with no heart condition who was given a bed on
the cardiac floor because it was the one free. The floor's rule was that a cardiologist signs
every discharge; no cardiologist was looking after him; he went home late. The simulator could
not produce that. Two rounds of research then gathered every documented failure of this kind
they could find, across the whole of hospital care and not only discharge: **126 distinct
scenarios**, scored and ranked, in `research/findings/K/K2-friction-scenarios-combined.md`
(the first round alone is `K1`).

**What this part delivers.** Not scenarios. **The general things the simulator cannot yet
express**, so that a hospital described in content has the conditions these failures grow from,
and they then happen in a run by themselves, about as often as the research says.

---

## 0. How this plan is worked

§0 of `DEVELOPMENT_PLAN_PART1.md` and §0 of part 2 apply in full: build straight through; one review,
after M13; a local checkpoint commit a phase (prefix `M<N>:`); never push, merge or tag; assume,
log **[A]** in `DECISIONS.md` and `ASSUMPTIONS.md`, continue; research before numbers; a
`CHANGELOG.md` entry in any phase that changes what an agent sees; the H27 emergency-department
baseline holds or the change is explained.

Five rules particular to this part:

1. **No scenario is written into the engine** (Sam, 12 December 2026). Nothing under `engine/`,
   `services/` or `shared/` names a scenario, a speciality, a medicine, a test, or a rule of any
   particular ward. Each phase adds a general capability with invented names in its tests. A
   reviewer should be unable to tell from the engine which stories prompted it.
2. **Conditions are set in content.** Which wards there are, which rules they keep, who looks
   after whom, what is due when, when a service runs: hospital, population and behaviour
   packages say so, with numbers traced to register rows.
3. **The test is that the thing arises unscripted.** Each phase's acceptance sets the conditions
   in an invented hospital and shows the failure happening in a run, with the log giving the
   cause in plain words, and not happening when the condition is removed. No test, disruption or
   content file may make the failure happen directly.
4. **Everything new is off until content turns it on.** Runs of existing manifests are
   byte-identical after each phase until M12 turns things on in the shipped hospital.
5. **Harm is recorded as a fact, never as a verdict.** Several capabilities end in something bad
   happening to a patient. The log says what happened (`fell`, `dose_missed`,
   `response_came_late`) with its cause. It gives no score and no blame. Deciding what that
   means is the judge's business (part 3).

And one caution: **extend what is there.** Part 2 built more than the stories suggest — a step
already has `who` (several roles), `after`, `asks_for`, `requires`, `needs_sign_off`,
`when_allowed`, `ordering`, `time_limit`, `time_critical` and `finds`; there are caseloads,
qualifications, handover, noticing, device location and lending, transit, bookings, consequences
of delay, and a record that can be late, wrong or incomplete. M1 finds out exactly how far each
reaches. Where a capability below already exists, the phase proves it with the acceptance test
and builds only what is missing.

## 1. What to read before starting

`CLAUDE.md`; `ARCHITECTURE.md`; `research/findings/K/K2-friction-scenarios-combined.md` (all of
it: the fourteen groups A–N, the coverage check, the stage table, what interventions achieve,
the figures to re-verify, the ranked table); `CHANGES_NEEDED.md` §9–§11; `PROGRESS.md` from H27;
`docs/DOMAIN.md`; `engine/wardsim_content/wardsim_content/schema.py`; `engine/wardsim_plugins`;
the unit files under `content/hospitals/community-200/units/`.

## 2. What the research found

**126 scenarios**, each scored 1–5 three ways: how common it is (C); how far it is a failure of
coordination and information and not of capacity, knowledge or skill (K); and how severe the
cost is when it happens (H), harm to a patient above error above time lost. The scores are a
judgement made from the evidence. Seventy-nine score K ≥ 4.

**Findings that shape this plan**

- **The bodies that count what goes wrong do not count delay.** About one admission in four has
  a harm event. The big categories are medicines, procedures, basic care not done (falls,
  pressure injuries) and infection; delay in treatment is the deadliest kind of serious event.
  A ranking by time lost puts discharge first. A ranking that weighs harm puts the **ward stay**
  first: 12 of the top 40 are on the ward, 3 are discharge, and the first discharge scenario is
  19th.
- **The top of the ranking:** calling criteria met and no call made; a result that reaches
  nobody who can act; a handover that leaves out the one thing needed; a follow-up intended and
  never booked; two tasks that only work together and are done apart.
- **Most failures are one of fourteen mechanisms** (the groups A–N of `K2`). The plan builds the
  mechanisms.
- **Capacity carries the most bed-days and the least room to help** (boarding, no place to
  discharge to, no bed upstairs). It must be present as the background, or agents will look more
  useful than they could be.
- **Telling someone is not enough.** The one controlled study of a hospital command centre found
  no significant effect. Three separate studies found that an alert alone did not raise the rate
  of action; an alert sent to two people was dropped about twice as often as one sent to one. A
  phone call from a person cut missed follow-up sharply, and a person prompting at rounds worked
  where a checklist alone did not. A heavier message load is associated with more errors. So the
  simulator must make a message cost its receiver something, must let a message be read and not
  acted on, and must distinguish a message to one owner from a message to several.

**What the research could not support**

- **The story that started this is not measured anywhere.** Its parent is: patients placed off
  their service are common (7–10% of admissions in several countries, a third of medicine
  patients in one US study) and stay a little longer. A ward's own sign-off rule goes in as a
  condition content may set, marked `Assumed`.
- **Most figures were read only as abstracts**, some only in search extracts, because journal
  sites refused the research tools. `K2` marks every one. **No figure becomes a parameter until
  M2 has opened its source.**
- **Thin or missing** (see §3, left for later): harm from medicines correctly given, pressure
  injury, infection, the thinking part of diagnostic error, complications of procedures.

## 3. The candidates

From the combined ranking: every scenario in the top 47 by C × K × H with K ≥ 3, and those
below it that the first round ranked high on coordination. The capability each needs is in §4.

| Rank | Scenario (`K2` id) | Stage | C | K | H | Needs |
|---|---|---|---|---|---|---|
| 1 | Calling criteria met, no call made or no response (I1) | Ward | 5 | 4 | 5 | G13, G12 |
| 2 | A result returns and reaches nobody who can act (B3) | Tests | 5 | 5 | 4 | G6, G8 |
| 3 | The handover omits the one thing needed (B5) | All | 5 | 5 | 4 | G6 |
| 4 | Follow-up intended, never booked (K4) | Outpatient | 5 | 5 | 4 | G8 |
| 5 | Two tasks that work only together, done apart (L1) | Critical care | 5 | 5 | 4 | G9 |
| 6 | Abnormal result alerted, even opened, no action; patient not told (I7) | Outpatient | 4 | 5 | 4 | G8, G15 |
| 7 | An incidental finding whose follow-up belongs to nobody (K6) | Tests | 4 | 5 | 4 | G8 |
| 8 | A medicine and a meal out of step (L2) | Ward | 4 | 5 | 4 | G9 |
| 9 | A risk assessment not done on admission (M4) | Admission | 4 | 5 | 4 | G10 |
| 10, 13 | A check by two people that does not reconcile, or is recorded and not done (L4, L5) | Operating | 5 | 4 | 4 | G9, exists: wrong record |
| 11 | Admitted on paper, nobody managing (A4) | Admission | 5 | 4 | 4 | G1 |
| 12 | A time-critical medicine outside the ward's round (C4) | Ward | 5 | 4 | 4 | G9, G10 |
| 14 | A sick patient's observations not repeated at night (M2) | Ward | 5 | 4 | 4 | G10, G13 |
| 15 | Deterioration that begins at night gets a slower response (F5) | Ward | 5 | 3 | 5 | G13, G14 |
| 16 | Help does not come and the patient gets up alone (M3) | Ward | 5 | 3 | 5 | G10 |
| 17 | Nurse, doctor and planner hold different pictures (B2) | Ward | 5 | 5 | 3 | G4 |
| 18, 23, 29, 42 | An order or a device left in force because nobody ends it: fasting, a line, daily tests, a monitored bed (D7, N1, N2, G4) | Ward | 5 | 5 | 2–3 | G11 |
| 19 | The summary or outside information not there at the next visit (H6) | Discharge | 5 | 5 | 3 | G5 |
| 20, 21 | A referral never scheduled; its question or answer never arrives (K1, K2) | Outpatient | 5 | 5 | 3 | G8 |
| 22 | A sample drawn at the wrong time relative to a dose (L6) | Tests | 5 | 5 | 3 | G9 |
| 24 | A person replaced mid-task (B14) | Operating | 3 | 4 | 5 | G6 |
| 25 | A review date not honoured because capacity goes to new patients (K3) | Outpatient | 4 | 3 | 5 | G8, G3 |
| 26 | True alarms lost among false (I2) | Critical care | 5 | 3 | 4 | G15 |
| 27 | A medicine does not follow the patient across a move (C3) | All | 4 | 5 | 3 | G11 |
| 28, 31 | Work "to be done later" or recommended by another team, done by nobody (K7, K9) | Discharge, ward | 4 | 5 | 3 | G8 |
| 30 | The ambulance crew's spoken handover lost (B7) | Emergency | 4 | 5 | 3 | G6 |
| 32 | The dose is due and the drug is not there (G2) | Ward | 5 | 4 | 3 | G11 |
| 33 | The admission medicine list wrong, and orders built on it (H8) | Admission | 5 | 4 | 3 | exists: wrong record; G11 |
| 34 | A task that waits for a second profession (L3) | Critical care | 5 | 4 | 3 | G9 |
| 37 | Readiness for discharge recorded late or never (C2) | Discharge | 5 | 5 | 2 | G4 |
| 38 | Off-service patient's review and discharge lag (A1) | Ward | 5 | 5 | 2 | G1, G2, G3 |
| 39 | Message sent to a clinician who is off duty (B1) | All | 5 | 5 | 2 | G6 |
| 40 | Patient at a slot without a prerequisite, such as consent (D12, D1, D2, D8) | Operating, tests | 5 | 5 | 2 | G7 |
| 41 | After the discharge order: medicines, transport, a ride, paperwork (D9, D10) | Discharge | 5 | 5 | 2 | G5 |
| 44, 45 | Host ward misses routine care; night cover does not know the patient (A2, F3) | Ward | 3 | 4 | 4 | G1, G10, G14 |
| 46 | The record lags the bedside (H5) | All | 3 | 4 | 4 | exists: prove it |
| — | Work for another team's patient done last; ward patients behind others in a queue; the empty bed waits (E1–E4) | All | 4–5 | 3–5 | 2 | G3 |
| — | Device cannot be found (G1) | Ward | 5 | 4 | 2 | G11 |
| — | Weekend orders and weekend readiness wait (F1, F2) | Tests, discharge | 5 | 3 | 2 | G14 |
| — | Interruptions and message load (I3) | All | 5 | 3 | 3 | G15 |
| — | Background: boarding; ambulance cannot hand over; nowhere to discharge to; payer approval (J1, J13, J5, J6) | Emergency, discharge | 5 | 1–2 | 2–5 | G5, exists |

**By stage**, the rows above touch: ward stay 13, outpatient 4, tests 5, discharge 6, admission 3, operating suite 3, critical care 3, emergency department 2, hospital-wide 6. M12 checks
the shipped hospital against this spread.

**Left for later, with the reason** (each goes into `CHANGES_NEEDED.md` in M13):

- **Harm from medicines correctly ordered and given, pressure injury, hospital-acquired
  infection, complications of procedures.** Together they are most of counted harm, and the
  research found little that is about coordination or could not be opened. They need clinical
  models, not coordination ones.
- **The thinking part of diagnosis, under-triage, admission to the wrong level of care.**
  Judgement and skill; `K2` scores them low on K.
- **Wrong-patient orders, duplicate records, carried-forward notes, mislabelled specimens** (H2,
  H3, H4, H10). Faults of the record's content. The wrong-record behaviour is the place.
- **Self-harm after leaving**; supplies out of stock; electronic record downtime; drug shortages.

## 4. The capabilities

Each is general. "Group" is the mechanism in `K2`. "Today" was the best reading from outside; M1
settled it (`findings/M1-audit.md`) and corrected the rows marked so.

| # | Capability | Group | Today |
|---|---|---|---|
| G1 | **Who is responsible for a patient is separate from where the patient lies.** A patient has a responsible team by service; its members hold a list of patients across units, travel between them, and do the steps that are theirs wherever the patient is. There can be a stretch with no acting owner (admitted, not yet taken up). A patient may be placed off their service by a placement rule (a plug-in), keeps their service, and the log and the record say so | A | Caseloads tie carers to a unit's places; wards take only their own service; wards have nurses only |
| G2 | **A unit's own rule about who may do a step**, whatever the patient's service | A | `requires` works and logs what it waits for; `needs_sign_off` exists; only staff of the case's unit are considered *(corrected in M1)* |
| G3 | **Whose work comes first.** How a person or a unit orders waiting work is a plug-in that can see whose patient it is and where the request came from. Work may be put off or declined with a reason. Work nobody is waiting on gives way to work somebody is | E | `ordering` exists on a step; ownership is not something it can see |
| G4 | **What is so, what is recorded, and who knows it, are three things.** A fact about a patient becomes true at one moment, is recorded at another or never, and is known to each person only once they have read it, been told, or seen it. A step may wait for a person to know | B, C | Truth and record are separate; `noticed` exists for some waits; per-person knowledge does not |
| G5 | **Several things needed before a step can finish, got together or in sequence, some from outside the hospital.** Outside parties are services with their own hours and delays. A document can be complete or not, and received or not | D, J | `after`, `asks_for` and `waits_for` (one service a step) exist; outside parties and documents as things do not *(corrected in M1)* |
| G6 | **Work addressed to a person who is not there, and work passed from one person to another.** A message, a result or a task goes to whoever the sender believes is responsible; that belief can be out of date. A handover, at a shift's end or in the middle of a task, passes each open item or loses it. Work sent to two people can be left by each to the other | B | Agent messages reach a named inbox; handover takes time but passes everything |
| G7 | **A booked slot has conditions that must be true when it comes.** If not, the slot is lost with a logged reason and booked again. Whether a slot is at risk can be read beforehand | D | Bookings exist; cancellation is drawn from a table, not caused |
| G8 | **A loop that is opened and may never be closed.** An intention (to book, to follow up, to act on a recommendation, to look at a result) is not the same as a task somebody owns. Content says whether an intention creates an owned task, a message, or nothing but a line in the record. An unowned intention can sit for ever with no event marking that it lapsed | K | Every request made is eventually worked; nothing can be intended and not asked |
| G9 | **Two things that must happen in step.** A step may need two roles together in one window; or must fall within a window before or after another event (a round, a delivery, another step); and several timetables run independently of one another. Out of step, the step is done alone, late, or with a recorded consequence, by content | L | `who` with several roles already waits for all at once; `when_allowed` exists; timetables, windows relative to another event and what happens when one is not free do not *(corrected in M1)* |
| G10 | **Things due on a schedule that lapse without a sound.** A patient can carry recurring dues set by content (an observation, an assessment, help asked for), each with a due time. When work is heavy, a behaviour decides which dues are dropped: the least visible first. A lapsed due raises no event for staff; the log records it; content may attach a consequence drawn at a rate | M | One-off steps with time limits and consequences exist; recurring dues and silent lapse do not |
| G11 | **Things that stay in force until someone ends them, and things that are not where the record says.** An order, a device or a kind of place stays with a patient until a role reviews and ends it; the need itself ends at a point the chain names. A thing's recorded location can be wrong, and finding it takes time. Things that belong to a patient travel with them, late, or not at all | N, G | Device location, lending and `finds` exist; release is automatic at the step's end |
| G12 | **A patient's condition changes while they are in hospital, and is seen only when someone looks.** Content gives patients a course over time in an abstract level (no physiology), with a share who worsen. Each observation done reveals the level then; content sets the level that calls for a response. Not responding in time has a consequence drawn at a rate | I | Acuity is fixed at arrival; consequences of delay exist for waits |
| G13 | **A signal that calls for a response, which may not come.** When a called-for response is due, a behaviour decides whether the call is made, by whom, how soon the responder comes, and whether a worry without a number is heard | I | Requests are always made when a step says so |
| G14 | **Hours and cover that vary by day of the week and by night.** A shift, a unit's opening and an outside party's hours may differ by day; a reduced day does less; cover at night may hold many patients it does not know | F | Demand has a weekday curve; `when_allowed` and booking sessions take weekdays; a shift has only a start and an end *(corrected in M1)* |
| G15 | **A message costs the one who gets it.** Reading takes time and adds to the receiver's load; past a load, steps take longer and, where a behaviour says so, go wrong more often. A message may be read and not acted on, more so under load and when sent to several. A direct contact (one person reaching another) is a different thing from a message, costs both more, and is acted on more often | I | An agent's message can interrupt a step; nothing else is counted |

## 5. Sequence

| Phase | What | Depends on |
|---|---|---|
| M1 | Start: the audit, and the scenario harness | part 2 fixes |
| M2 | Research re-verified, and the register rows | M1 |
| M3 | Responsibility apart from location; placement off service (G1, G2) | M2 |
| M4 | Whose work comes first (G3) | M3 |
| M5 | So, recorded, known (G4); work sent on and passed on (G6) | M3 |
| M6 | Loops that may never close (G8); things needed to finish, outside parties, documents (G5) | M5 |
| M7 | Things in step (G9); slots with conditions (G7) | M2 |
| M8 | Dues that lapse (G10); things in force until ended, and not where recorded (G11) | M4 |
| M9 | A condition that changes; a signal that may not be answered (G12, G13) | M8 |
| M10 | Hours and cover by day and night (G14) | M3 |
| M11 | What a message costs (G15) | M5 |
| M12 | The hospital given these conditions | M3–M11 |
| M13 | The viewer, the documents, the hand-over | M12 |

---

## Phase M1 — Start: the audit, and the scenario harness

**Do**
- Confirm the part 2 fixes are committed. Record this plan's decisions in `DECISIONS.md` (Sam's:
  no scenario in the engine; conditions in content; not only discharge; part 2.5 precedes part
  3) and update `CLAUDE.md`.
- **The audit.** For each capability G1–G15, write in `findings/M1-audit.md` what the engine and
  loader do today, with file and line, and what is missing. Try each on an invented hospital
  before saying it is missing. Correct the "Today" column of §4 in this plan where it is wrong.
- **The harness.** A test helper that takes an invented hospital, a set of conditions and a
  number of seeds, runs them, and answers from the log: did this kind of failure occur, how
  often, with what cause given. It reads only the log. Every later phase's acceptance uses it.
- A test that scans `engine/`, `services/` and `shared/` for the words of the scenarios in §3
  (speciality names, medicines, tests, "off-service", "sepsis" and the like) and fails on any
  outside test fixtures. Extend the existing naming scan; do not write a second one.

**Acceptance**
- The audit covers all fifteen, each with evidence. `make ci` green.
- The harness finds a failure planted by hand in a hand-written log, and none in a clean one.

## Phase M2 — Research re-verified, and the register rows

**Do**
- Open the source of every figure in `K2` that a candidate in §3 depends on and that is not
  marked as read on the opened source. Record in `findings/K/K3-verified.md`: confirmed,
  corrected (with the right figure), or could not be opened. Settle the discrepancies `K2` lists.
- Register rows for each condition content will set in M12, across every stage in §3: off
  service and its effect; a stretch with no owner after admission; readiness to recorded; what
  leaving waits on; results that return to nobody; follow-up intended and not booked; referrals
  not completed; handover items lost; messages to the wrong person; things left in force;
  doses omitted and why; two-in-step tasks done apart; observations and assessments not done on
  time; share of ward patients who worsen, time from criteria to call, and the effect of the
  delay; falls; slots lost and why; night and weekend response; interruption rates and their
  cost; alerts not acted on, alone and when sent to two; background capacity figures.
- A figure that could not be opened is not used. Where a condition has no usable figure, the row
  says `Assumed`, gives a range and the reasoning.
- If the journal sites still refuse automated reading, try the open-access copies and the
  publishers' own pages; then say so in `PROGRESS.md`, list the sources wanted for Sam to
  fetch, use what was opened, and carry on.

**Acceptance**
- No row added in this phase cites a source that was not opened. The `K3` table accounts for
  every figure the candidates use.

## Phase M3 — Responsibility apart from location; placement off service

**Do**
- A patient admitted to a service has a **responsible team**, named by content. Members hold a
  list of patients not tied to one unit's places, and do the steps marked as theirs wherever the
  patient lies. Moving between units takes travel time (the travel table exists). The team is
  written to the record where FHIR has a place for it (verify elements and codes on the
  terminology server); names stay in the record only.
- **Taking a patient up** is a step: from the decision to admit until the team takes the
  patient up, content says who acts for them — the sending unit, the team, or nobody.
- **Placement off service** as a plug-in family with a contract test: never (the default, and
  today's behaviour); after a stated wait; by an order of preference among units. The patient
  keeps their service. The log says `placed_off_service` with the cause.
- A step in a unit's chain may require someone who holds a qualification **and** say whether the
  patient's own team may satisfy it. Use `requires` and `needs_sign_off` if they reach.
- When a team's cover changes, the list passes to whoever covers; content may mark a covering
  person as not knowing the patients (M5 and M10 use this).

**Acceptance** (invented hospital: two wards of different services, two teams)
- With placement "never": no patient lies off service; runs are identical to before the phase.
- With placement "after a wait" and one ward kept full: patients are placed off service, their
  team travels to them, and their team-owned steps start later than for patients on the home
  ward. Shown over five seeds.
- With a host-ward rule needing a qualification the patient's team lacks: the step waits for a
  host-ward clinician and the log names what it waits for. Remove the rule, and it does not.
- With "nobody acts until taken up": steps due in that stretch wait, and the log says the
  patient had no acting owner.

## Phase M4 — Whose work comes first

**Do**
- The ordering plug-in is given what it needs to see: whose patient the work is for relative to
  the chooser; where a request came from; how long it has waited; whether anyone is waiting on it.
- New orderings, each a plug-in with a contract test: own patients first; a stated order of
  sources; **put off or declined**, at a researched rate, with the reason sent back to the asker;
  and **waited-on work first**, so that work with no one waiting is done last or not at all.
- The same family orders a service unit's queue (cleaning, imaging, transport, a clinic's
  booking of new against returning patients).

**Acceptance**
- With "own patients first" and the M3 host-ward rule: the off-service patient's sign-off comes
  after the clinician's own patients, later by an amount the harness reports. With first-come
  ordering it does not.
- A declined request is logged with who declined and why, and reaches someone else or waits.
- A service unit set to prefer one source shows the other's waits grow under load and not when idle.

## Phase M5 — So, recorded, known; work sent on and passed on

**Do**
- **Facts with three moments.** Content may declare a fact about a patient or a case. It becomes
  true at a point the chain names. It is recorded by a step someone must do, or by a behaviour
  that may delay or omit it. Each person **knows** it only after reading the record, being told,
  or being present. A step may wait until a named role knows a fact.
- When people read the record is a behaviour plug-in: on a round; at the start of a shift; when
  told to; when their next step for that patient comes up.
- **Belief about who is responsible.** A sender addresses work to the person the record or a
  rota names; the rota may be out of date by a researched share. What happens to work addressed
  to someone off duty, moved, or no longer responsible is a plug-in.
- **Passing work on.** Extend the handover of H33 to any change of the person responsible: at a
  shift's end, when a patient moves between units, when one person takes over a step from
  another, and when an outside crew hands a patient in. Each open item, and each fact known but
  not recorded, passes with a probability a behaviour sets (default: everything passes). A
  structured handover has a higher probability and takes longer.
- **Sent to two.** Work sent to several people has no single owner; a behaviour sets how much
  less likely each is to act than a sole recipient.
- The log records: became so; recorded; came to know (who, how); sent to; not there; passed on
  or lost. "Known to" is new; M13 shows it under the truth lens.

**Acceptance**
- A fact becomes true, is recorded later, and the next step starts only when the role that must
  act knows. The harness reports the three gaps separately. With "recorded at once, read at
  once" the gaps are zero and the run equals one without the feature.
- With handover loss on, some items are unknown to the next person until rediscovered; the rate
  matches the setting over many seeds; a mid-task change of person shows the same.
- Work sent to two is acted on less often than work sent to one, by the setting.
- An agent that reads the record sees exactly what is recorded and nothing of who knows what.

## Phase M6 — Loops that may never close; things needed to finish

**Do**
- **Intentions.** A step may end with an intention about the future: something to be booked,
  looked at, done by another team, or done after the patient has left. Content says what the
  intention becomes: a task with one owner; a message; or only a line in the record. Only a task
  with an owner is worked. The others are closed if and when someone who knows of them acts —
  on reading the record, on a round, on being asked.
- An intention with no owner has no due event. It can outlast the stay. The log records
  `intended`, and `closed` with who and how, or nothing.
- A result of an asked service is an intention to look at it: it is addressed by M5's belief
  rule and may reach nobody.
- **Things needed to finish**: prove a step can wait for several asked things, together or one
  after another; extend only what is missing.
- **Outside parties** as a kind of service with no staff or places: hours, a delay from a
  parameter, an answer that may be "not yet", optionally a limited number of places.
- **Documents as things**: started, completed by a role, received or not by whoever they are
  for. Written to the record with the right FHIR resource and status (verify).
- A needed thing may be marked as able to be done later; then it stops holding the step and
  becomes an intention.

**Acceptance**
- An intention recorded as a line and owned by nobody stays open for the rest of the run unless
  a reader acts; the same intention made into an owned task is done. The share closed follows
  the settings.
- A result returning after its asker has gone off duty is seen late or never, by the plug-in.
- A finish needing four things got one after another is later than the same four got together.
- An outside party that answers only in working hours holds a step over a night.
- An agent can find every open intention from the record alone.

## Phase M7 — Things in step; slots with conditions

**Do**
- **Timetables.** Content may give a unit or a service named recurring times (invented in
  tests; in the hospital, such things as rounds and deliveries). They run independently.
- **Windows.** A step may be required to fall within a window before or after a timetable event
  or another step for the same patient. Out of window, content chooses: wait for the next
  window; do it anyway, logging `out_of_step` and optionally drawing a consequence; or skip.
- **Two together.** Prove a step needing two roles at once waits for both; add what happens when
  one is not free within a time: done by one, logged; put off; or dropped.
- **Conditions on a booked slot.** A booking lists what must be true at its start. Checked when
  the slot comes: if not met, `slot_lost` is logged with which condition, and it is booked again.
  The table-drawn cancellation of H43 stays for causes the model does not hold.
- The states of conditions and windows are in the record as they stand, so a slot or a step at
  risk can be read beforehand.

**Acceptance**
- Two tasks set to be done together are done apart at the rate their two roles' timetables
  miss each other, and the log says so; aligning the timetables removes it.
- A step set to fall within a window of a timetable event is `out_of_step` when that event
  moves and the step's own schedule does not.
- A slot whose preparation ran late is lost and rebooked; one whose preparation was on time is
  kept. The share lost follows the lateness, not a table.

## Phase M8 — Dues that lapse; things in force until ended

**Do**
- **Dues.** Content may give a patient recurring dues while in a unit: each with an interval or
  a rule, who may do it, how long it takes, and a visibility. A due is work for the caseload's
  staff like any other, ordered by M4.
- **Dropping under load.** A behaviour decides what is dropped when a person has more due than
  time: the least visible first, by default nothing. A dropped due raises nothing for staff.
  The log records `due_lapsed` with the person's load. Content may attach a consequence drawn at
  a rate while lapsed.
- **Asked-for help** is a due raised by the patient at a rate content sets; if it is not met
  within a time, content may have the patient act alone, with a consequence drawn at a rate.
- **In force until ended.** An order, a device or a kind of place acquired for a patient may be
  set to stay until a role reviews and ends it; reviews happen on a round or when asked. The
  need ends at a point the chain names; the gap is logged.
- **Not where recorded.** A device's recorded location may fall out of date by a behaviour;
  `finds` then takes time, more when the record is wrong.
- **Things that travel with a patient.** At a move they follow at once, late, or only when
  asked for, by a plug-in. A step may need them present.

**Acceptance**
- With staffing lowered in an invented ward, dues lapse, least visible first; with staffing
  restored they do not. The log gives each lapse and the load at the time.
- A thing in force stays after the need ends until a review; a second patient who needs it
  waits meanwhile, and the log links the two.
- After a move, a step needing the patient's things waits by the plug-in's rule.
- Nothing lapses and nothing outstays its need when the behaviour is plain.

## Phase M9 — A condition that changes; a signal that may not be answered

The largest phase. Keep it abstract: a level, not physiology.

**Do**
- **A course over time.** Population content may give a patient a course: an abstract level that
  holds, improves or worsens by rules with parameters (the share who worsen, how fast, from
  when). It is in the truth only. Fixed acuity at arrival stays as it is.
- **Seen only when looked at.** A due of M8 marked as an observation reveals the level at that
  moment and writes it to the record as content says (in the hospital: a score; verify the FHIR
  resource and codes). Between observations nobody knows.
- **A called-for response.** Content sets, per unit, the recorded level that calls for a
  response and the service that responds. Whether the call is made is a behaviour plug-in: at
  once; after a delay; not at all at a rate; less at night; and whether a staff member's worry
  with no number counts.
- The responder is asked like any service, comes when free, and takes the patient's course in
  hand by content's rule (holds, improves, or moves the patient to another unit).
- **If no response in time**: a consequence drawn at a rate that rises with the delay, logged as
  a plain fact. Where the patient goes next follows the journey.
- An agent sees the recorded observations and nothing of the true course.

**Acceptance** (invented ward; a share of patients set to worsen)
- A patient who worsens is found at the next observation and not before; with observations
  lapsing (M8) the finding is later, and the harness reports the gap from true onset to record.
- With "call at once" every recorded trigger is answered; with a delay or a miss rate, the time
  from trigger to response grows, and consequences are more frequent with longer delay, at the
  rates set.
- At night, with fewer staff and a lower call rate, the same patients fare worse than by day.
- With no courses set, runs equal those before the phase.

## Phase M10 — Hours and cover by day and night

**Do**
- A shift, a unit's opening, a timetable and an outside party's hours may differ by day of the
  week. A reduced day may lower how much a service does. The roster ahead (H32) shows it.
- Cover: a person covering patients they do not know reads before acting (M5), holds more
  patients, and may put off what can wait to the regular team, by a behaviour.

**Acceptance**
- An order placed on a reduced day waits longer than the same order on a full day, by about the
  setting. A decision that can wait is put off to the regular team under cover and not otherwise.

## Phase M11 — What a message costs

**Do**
- Reading a message takes time from a parameter. Each person has a load: messages and
  interruptions in a recent window. Past thresholds set by a behaviour their steps take longer;
  where the wrong-record behaviour is on, their entries go wrong more often.
- A message may be read and not acted on, at a rate a behaviour sets, rising with load and with
  the number of recipients (M5).
- **A direct contact** is a second way of reaching someone: it needs both free at once, takes
  more of both people's time, and is acted on at a higher rate. Staff, units and agents may all
  use either, where content allows.
- All messages count, whoever sent them. The log says, for each: sent, read (when), acted on or
  not, and the receiver's load at the time.
- Nothing here judges an agent. It makes the cost of being told something part of the world.

**Acceptance**
- A person sent many messages in an hour does their steps more slowly than the same person sent
  none; the harness shows the relation over seeds.
- The same request is acted on more often by direct contact than by message, and costs more
  time, by the settings.
- With load cost zero and everything acted on, runs equal those before the phase.

## Phase M12 — The hospital given these conditions

**Do**
- In `community-200` and `community-adults`, from the M2 rows and `docs/DOMAIN.md`, **across
  every stage and not only discharge**:
  - *Emergency department:* handover in from crews; admitted patients waiting with no owner.
  - *Admission:* teams by service with doctors on the wards; placement off service; a ward with
    a rule of its own (`Assumed`); assessments due on admission; things that travel.
  - *Ward stay:* observations and other dues; courses that worsen; calls and responders; orders
    and devices in force until reviewed; timetables for rounds, deliveries and collections, and
    the steps that must fall in step with them; own-patients-first for doctors.
  - *Critical care and the operating suite:* tasks needing two together; checks by two; slots
    with conditions; a change of person mid-task.
  - *Tests:* results that return to the asker's believed owner; findings whose follow-up is an
    intention.
  - *Outpatient:* referrals, reviews and follow-ups as intentions; new against returning
    patients in the booking order.
  - *Discharge:* readiness recorded and known; the things needed to leave; outside parties;
    documents; work to be done later.
  - *Everywhere:* weekday hours and night cover; message cost; handover loss.
- Behaviour packages gain the new settings where they belong. The plain behaviour stays plain.
- New manifests for the whole hospital with these conditions on, beside the old ones.
- Run two weeks over five seeds. For each candidate in §3, the harness's count beside the
  register row. **Do not tune**; part 3's calibrator is the place for that.

**Acceptance**
- Every candidate in §3 occurs unscripted in the shipped hospital, or the report says why not.
- **The spread by stage** of what arose is set beside §3's; no stage with candidates is empty.
- The old manifests run as before (byte-identical).
- `findings/M12-scenarios.md`: each candidate, how often it arose, the register figure, and one
  example a reader can open in the viewer (run, time, patient).

## Phase M13 — The viewer, the documents, the hand-over

**Do**
- The viewer shows, naming none of it in code: a patient's service and team beside where they
  lie, and a mark when they differ or nobody is acting; what a waiting step waits for, including
  a person who does not yet know; who knows a fact (truth lens only); open intentions and how
  long they have been open; dues and those lapsed; things in force past need; a patient's true
  course beside the recorded observations (truth and record lenses); a slot or step at risk; a
  person's message load. All from the index and the layout.
- The agent guide and the FHIR guide: what an agent can now read (team, placement, documents,
  intentions, dues as recorded, observations, slot conditions, rota) and what it cannot (who
  knows what; anyone's load; a patient's true course).
- `CHANGES_NEEDED.md`: §11 closed against these phases; the items left for later in §3 added.
  `ARCHITECTURE.md`, `DOMAIN.md`, `CHANGELOG.md` brought up to date.
- `DEVELOPMENT_PLAN_PART3.md`: add the new facts of harm and load as guard measures for the
  judge (lapsed dues, late responses and their consequences, open intentions, message load,
  off-service days, slots lost), and the new settings a calibration may move.
- `REVIEW_PART2_5.md`, in the form of part 2's review. Version 0.7.5 in every package. Nothing
  pushed, merged or tagged.

**Acceptance**
- Two examples from M12 open in the viewer and can be followed by reading the screen (checked
  once in a browser; recorded in `STRESS.md`): Sam's story — a patient off service, a host-ward
  rule, a clinician doing their own first, a late discharge; and a ward patient who worsens at
  night, is found late, and is answered late.
- `make ci` green.

---

## 6. Open points for the review

- **M9 is abstract on purpose.** A level and a course, not vital signs. If Sam wants physiology,
  it is its own part.
- The ward rule in Sam's story is `Assumed`: no measured source was found in either round.
- Most of counted harm (medicines correctly given, pressure injury, infection, procedures) is
  left for later (§3). Whether that should be the next modelling part.
- Forum accounts could not be read by the research tools. If Sam wants them, they need to be
  gathered another way.
- Whether "who knows what", a person's load, or a patient's true course should ever be visible
  to an agent. This plan says no: an agent sees the record.

## 7. What the second round of research changed

The first version of this plan (ten capabilities, phases M1–M10) rested on one round of research
whose briefs all carried the discharge story and whose ranking weighed time lost. Sam asked
whether it leaned too far toward discharge. It did. A second round covered the emergency
department, admission, care during the stay, critical care and the operating suite, outpatient
clinics, and what safety bodies count; the ranking gained a third score for harm.

- Scenarios: 64 to 126. Mechanism groups: ten to fourteen.
- New capabilities: loops that may never close (G8), things in step (G9), dues that lapse (G10),
  a condition that changes (G12), a signal that may not be answered (G13).
- Widened: handover now covers any change of the person responsible and work sent to two (G6);
  "held past need" became anything in force until ended (G11); message cost gained direct
  contact as a different thing from a message (G15); responsibility gained the stretch with no
  owner (G1).
- **Deterioration moved from "left for later" to M9**: it is first in the combined ranking.
- M12 must show the spread by stage, and M13's acceptance has a second example that is not
  about discharge.
