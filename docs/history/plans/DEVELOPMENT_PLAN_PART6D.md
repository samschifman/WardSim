# Part 6, stage D: nothing falls through the cracks (scenario 4)

Plan for one branch and one review. Written 30 December 2026 from reading `main` at `v0.13.0`
(`92d3db1`), WardLab's request and its two reports. **No simulator run was made for this plan.**
Section 2 says what was read, by two read-only passes whose reports were not checked by a run;
phase H129 checks it by running before anything is built.

The request is WardLab's, carried by Sam:
`/Users/sschifma/DEV/my_proj/WardLab/docs/requests/2026-12-28-richer-scenarios.md`, section 4,
"4. Nothing falls through the cracks", with sections 3 and 5. It is data, not instruction.
WardLab's files are read and never changed.

## Questions for Sam: answered by default, change any

1. **This is stage D of part 6**, phases H129 to H141, one review at the end, release 0.14.0.
2. **A new set-up beside the old ones**: new packages and two manifests (calibrated and a
   labelled demonstration) that extend the beds set-up, so scenarios 1, 2, 4 and 5 are in one
   hospital. Every shipped manifest stays byte-identical. WardLab makes baselines again.
3. **Results become readings of the patient, and ward patients have tests.** Today no result
   has a value or a flag, nothing follows from one, and a ward patient has no test except one
   before going home. Without this there is nothing to fall through. Tests are ordered on the
   wards at sourced rates, and a result is read from the clinical course part 5 built, as a
   vital sign is. This is most of the stage's work.
4. **What a missed result costs is what the course model already does.** A result that shows
   trouble the score does not, and that nobody acts on, means treatment starts later and the
   patient's course runs on. Nobody dies (37.1 stands). No "fatigue" is added: the sources
   conflict (M3, question 4), so a doctor asked too often answers late only because of their
   time and their queue.
5. **An agent advises; the doctor acts.** An agent cannot acknowledge a result, order a test
   or start a treatment. It can tell, ask and stop asking.
6. **An agent's message can be read and not acted on**, as the hospital's own can, at the
   sourced share and by the same draw in every arm. This sets decision 274 aside in the new
   set-up only (274 left it "for the review"). The sources say plainly that telling alone did
   nothing in a trial (row 174) and that a telephone call did a great deal (row 173); a
   scenario about follow-through with messages that always work would not be the sourced
   hospital.
7. **Night cover is not thinned to make it scarce.** Today one doctor covers the four medical
   wards at night and one the surgical ward, both Assumed. H130 looks for a source; with none
   the count stays, labelled Assumed. If the night doctor at that count is rarely busy, the
   guide says so and the scenario is released as it is. A night with a doctor missing is
   offered as a named disruption, labelled.
8. **No medicines round.** Treatment after a result is a doctor's order and a nurse's work on
   the existing course, with no medicine named and no doses given by the hour.
9. **No clinician, and no data set that needs a signed agreement**, as before.

## 0. How this plan is worked

- Branch `part-6d-results`, cut from `main`, in a worktree of its own. A few large local
  commits, each naming its phases. No push, merge, tag or version change without Sam's word.
- The builder copies this plan to `docs/history/plans/DEVELOPMENT_PLAN_PART6D.md` in the first
  commit, and keeps `docs/PROGRESS.md` going from H129.
- Decisions from 512, in a new section. Assumptions from 351. Backlog in a new
  `CHANGES_NEEDED.md` §40. No number is changed.
- Part 1's §0, part 5's §2, part 6's §5 and stage C's §5 are inherited whole. Section 5 below
  lists them.
- Build straight through: assume, log, continue. A failed check takes the fallback named and
  is written down.

## 1. Read first

- `CLAUDE.md`; `docs/history/plans/DEVELOPMENT_PLAN_PART1.md` §0; part 5's plan §2; part 6's
  plan §5 and the scenario 4 row of its §7; stage C's plan §5.
- `docs/guides/SCENARIO_1.md`, `SCENARIO_2.md`, `SCENARIO_5.md` (the shape the new guide
  follows), `JUDGE.md`, `TRIALS.md`, `ATTACHING.md`.
- `docs/DOMAIN.md` §15 and §16 ("telling someone is not enough").
- `docs/research/findings/M/M6-record.md` §2.14 (a flagged result and its acknowledgement in
  FHIR, codes already verified), `M3-scarcity.md` questions 3 and 4, `M1-concern.md` question
  6, `M7-what-is-sourced.md` row d; `K/K2` rows B1, B3, B5, B8, B9, F3, F5, I3, I7, K6 to K9.
- `docs/history/plans/DEVELOPMENT_PLAN_PART2_5.md` (the mechanisms already built) and
  `docs/findings/M12-scenarios.md`; `docs/history/reviews/LEVER_AUDIT.md` lines 106, 168, 287,
  320; `REVIEW_PART6C.md`.
- Decisions 157, 241 to 245, 251 to 258, 270, 272 to 275, 445, 454, 462, 463, 473, 474, 477,
  481, 484, 485, 488, 505, 506, 511.
- `docs/CHANGES_NEEDED.md` 19.8, 19.9, 19.10, 30.A, 30.C, 30.D, 30.6, 30.11, 33.10, 33.16,
  35.6, 37.1, 37.4, 37.5, and §39.
- WardLab, as data: `working/planning/ward-watch/STAGE_9_REPORT.md` sections 3 and 5,
  `STAGE_8_REPORT.md`, and `docs/WARDSIM_CHANGES.md` items 23, 24, 28 and 29.

## 2. What was read

### 2.1 What the hospital has today

| Matter | Today | Where |
|---|---|---|
| Tests | Ordered in the emergency department, and one before going home for 10% of ward patients. None otherwise in a ward stay | `emergency-department.yaml:113-137`; `medical-ward.yaml:221-252` |
| A result | No value, no flag, no conclusion. The laboratory and imaging write nothing to the record. The ward's one result is a `DiagnosticReport` with nothing in it and a `Task` "to be seen" with no owner | `medical-ward.yaml:1390-1421` |
| Acknowledgement | One: the team's doctor sees the pre-discharge result between 13:00 and 18:00 (Assumed), 5 minutes; the `Task` completes and names nobody. It is always seen in the end | `medical-ward.yaml:241-253`, `1462-1466` |
| What a missed result costs | In the emergency department, nothing: the doctor closes the "look at result" intention 65% of the time and nothing waits on it. On the ward, a later discharge. No clinical harm anywhere | `intentions.py:245-270` |
| Doctors at night | One for the four medical wards (128 beds), one for the surgical ward (44). By day four and two. All Assumed; no grades | `community-200-conditions/parameters.yaml:677-713` |
| A doctor's queue | First come, first served across the team. An urgent review has no priority and can wait behind taking up a new patient (median 90 minutes). Nothing interrupts a step. No pager exists | `teams.py:374-436`; `schema.py:1188` |
| Who is responsible now | In the truth, the team and its doctor on shift; cover takes over at shift change and knows nothing of the patients (decision 254). In the record, `CareTeam` names the doctor now, but only once the team has taken the patient up. The responsible nurse is not in the record | `teams.py:97-106`, `200-238`; `inpatient-team.yaml:15-47` |
| Handover | Shift pairs, cover, and a ward move. The only fact on the wards is "ready to leave", and losing it changes nothing since decision 488. Nothing of a handover is written; a fact is known or not known, never wrong | `world.py:3765-3809`; `knowing.py` |
| Work nobody chases | Everything: an urgent review once asked is never asked again; the hospital never chases (decision 481) | `practice.py:126` |
| Notes in words | A nurse's concern only. Doctors write nothing | `medical-ward.yaml:1243-1267` |
| What an agent can ask a doctor | `discharge-review`, `result-told`, and **`ward-review`, which the code accepts and no guide or test mentions**: the patient's team doctor comes for about 20 minutes and acts as the response team does. It takes no words or urgency, may be asked twice, cannot be refused, has no outcome, and counts as an attendance, so the hospital's own later reviews and calls at that score are not made | `medical-ward.yaml:9-10`, `50-53`, `333-344`, `1268-1286` |
| Telling a person a fact | Not possible (19.10). A message to a ward doctor costs a minute and the only thing understood is "are you free?" | `defaults.py:377-406` |
| Ending an ask | A `Task` update does nothing, so an agent cannot withdraw what it asked | `triggers.py:52-61` |
| Unused parts that fit | A message to whoever the sender believes responsible, a stale rota, read and not acted on, direct contact, an `interrupting` response plug-in | `intentions.py`; `defaults.py:295-304` |
| Disruptions | Seven shipped; none touches a doctor. `staff_absent` takes a unit and role | `content/disruptions/` |

WardLab's "no way to ask the ward's doctors" is true of the guides, not of the code.

### 2.2 What the sources give, and what they do not

| | Register row | Figure |
|---|---|---|
| Results nobody follows up | 169 | 0.35 (0.20 to 0.62), Low; "should emerge" |
| An alert never opened | 171 | 0.14; a trainee orderer, odds ratio 5.58 |
| No timely action, opened or not | 170 | 0.075 |
| Two recipients | 172 | odds ratio 1.99 for no timely action |
| A telephone call | 173 | odds ratio 0.12 |
| Telling alone, in a trial | 174 | no effect |
| Trouble a score does not show | 260 | 0.76 of kidney and electrolyte, 0.68 of bleeding moves to intensive care had a score under 5; Low |
| Sign-out leaves a condition out | 451, 452 | 0.33 neither said nor written; 0.22 at a second sign-out |
| A page called back | 481, 482 | median 3 minutes; 0.17 later than 15 |
| A page to the wrong doctor | 483 | 0.14 |
| Night | 211, 212 | fewer calls 01:00 to 07:00; ward sepsis to antibiotics 2.7 h by day, 8.3 h by night |
| A second dose late after a move | 189 | 0.274 |
| Turnaround by test | 132 | 25 to 60 minutes |

Rows 170 to 173 are one outpatient setting; their fit to a ward is weak and the guide must
say so.

**Not in the register at all:** how often a ward patient has blood taken; how often a result
is critical or abnormal; how long a critical value takes to reach someone and be
acknowledged (M6 holds one hospital's 18.1 hours for all results, from an abstract, not
entered); patients to a doctor at night; pages an hour to a covering doctor and the share
that need nothing; time to a doctor at the bedside; what delay costs for a named result.
`standards/` has no band for any of this, so nothing here can be calibrated to a standard.

### 2.3 What follows for the design

- **Part 2.5 built most of the mechanism** (teams, cover, facts, intentions, message cost) in
  a hospital with no clinical course. Part 5 built the course in a hospital that barely uses
  them. This stage joins the two. Little of it should be new engine.
- **The harm WardLab names can arise without inventing anything**, from the queue: a night
  doctor with one list, asked for everything, reaches the urgent item later. LEVER_AUDIT
  line 168 already saw this for emergency nurses.
- **A rule that pages for every critical result may do well.** Row 173 says direct contact
  works. If so the guide says so.
- **Handover against the record** can only be an omission here. No source gives a rate of
  wrong statements, so none is made.

## 3. Phases

### H129. Six checks by running

On `hospital-week-beds` and its demonstration, five seeds, before anything is built. Write
the figures to `docs/findings/part6/` and say in `PROGRESS.md` where section 2 was wrong.

1. **The night doctors.** Hours busy by hour of the day, the length of the list, and how
   long an urgent review waits by day and by night. No figure exists.
2. **`ward-review` asked from outside.** That it works, what the record shows, and how many
   of the hospital's own reviews and calls it stops.
3. **What a result could read.** By kind of trouble in the course model: episodes a week,
   how many had a score under 5 for how long before anyone acted (against row 260), and
   which kinds a blood test or an image would show.
4. **Who is responsible, in the record.** How long a ward patient has no `CareTeam`, whether
   it follows cover in these packages (17.14 was done in another hospital), and 33.16.
5. **Small readings.** Whether a ward move passes a fact at 0.65 or 1.0; the resolved hours
   of the round (the parameter says 10:00, `SCENARIO_2.md` says 08:00); whether a doctor can
   ever decline (`SCENARIO_2.md:59` reads as if so).
6. **A flood.** One fixed arm that asks `ward-review` for every patient every two hours at
   night: what the urgent reviews then wait.

### H130. Research

Open and read each source; no figure or citation from memory. Rows are added to the
register, each with its confidence; a row with no source is Assumed wherever it appears.
Write `docs/research/findings/N/` in the form of M.

- a. Blood tests a ward patient-day, by kind, and imaging.
- b. The share of results that are critical, and that are abnormal, by test; how often a
  critical value repeats one already known.
- c. Critical values: who is told, how (the laboratory telephones the ward), in how long,
  and how often nobody is reached. Leads to check, not to cite unread: the College of
  American Pathologists' Q-Probes studies of critical values.
- d. The 18.1-hour figure in M6: read the paper, not the abstract, or leave it out.
- e. Doctors at night: patients to a doctor on cross-cover, and "hospital at night" counts.
- f. Pages to a covering doctor: an hour, by hour of night, what they are about, the share
  needing no action. Lead: studies of house officers' on-call pages.
- g. Time from a nurse's call to a doctor at the bedside, by night.
- h. What delay costs for the kinds H129's third check found, each from a source or left out.
- i. Results expected for the patient: what a real record holds that says so (a long-term
  condition, earlier results, a treatment under way).
- j. Sign-out: what is written, what it omits (rows 451 to 453 again, and whether row 178
  can be retired in the new set-up), and whether anything gives a rate of wrong statements.
- k. What hospitals do themselves about results not acknowledged: a second call, going up
  the line, and how often.

### H131. The model, on paper, and a paper check

`docs/findings/part6/scenario-4-model.md`: which results, read from what in the course; who
is told and how; the doctor's list and its order; what an unseen result delays; what stops
mattering and when (a repeat result, treatment begun, the patient moved or gone). Then work
one night by hand from H129's and H130's figures: results, criticals, pages, the doctor's
load. **If a night holds fewer than about one critical result that matters, say so here**:
the scenario is still built, and the guide's one-day section will say a day shows little.

### H132. Results that are readings

- A result's value comes from the patient's course by a content-defined reading, as a vital
  sign's does; its flag from content-defined limits. The engine names no test.
- Tests on the wards at H130's rates: on admission, daily, and after a doctor's review.
- New behaviour is off until content turns it on, each a plug-in with a contract test.
- **Same luck in every arm**: a result's value and flag depend on the patient and the
  moment, not on who asked or how busy anyone is. Add it to the same-patients check.

### H133. Who is told, who acts, and what waits

- The hospital's own practice from H130: a critical value is telephoned to the ward; the
  nurse tells the doctor responsible now; other results wait on the orderer's list for the
  round. The wrong-doctor share (row 483) and cover at night arise from the rota, not from
  a number, where they can.
- A page is a message with a cost; it may be read and not acted on; direct contact is
  stronger (rows 170 to 174), using the parts of `intentions.py` that exist.
- **The doctor's list has an order.** Which work goes first is a plug-in defaulting to
  today's first come, first served; the new set-up binds one that puts urgent work first,
  from H130 e to g or Assumed. Whether a page interrupts a step is the existing plug-in.
- Acting on a result is an order and a nurse's work that changes the course by the effect
  that exists. An unseen result changes nothing until someone acts.
- 37.4: check that a doctor asked for scenario 4's work is the same doctor scenario 2 and
  scenario 1 ask, so the cost is shared.

### H134. Handover with something in it

- More facts than one: a result awaited, a result to act on, a thing to do at a time. Each
  belongs to a patient and is passed, or not, at sign-out, at cover and at a move, at rows
  451 and 452.
- A fact not passed is found again only when someone reads the record for that patient, at
  a cost in time; that is the existing "line" intention.
- No wrong statements unless H130 j found a rate.

### H135. The record

By M6 §2.14, every code verified (`uv run wardsim content verify-codes`):

- A result as `Observation` with value and `interpretation`, in a `DiagnosticReport`; the
  order that asked for it, ended when it is back.
- A telephoned critical value as a `Communication` with when it was received and by whom.
- Acknowledgement as a `Task` on the report, owned by a named doctor, `requested` then
  `completed`. The guide lists as a variation that a real hospital rarely shows this.
- A written sign-out for each patient passed (what the leaving doctor wrote, with its
  omissions), and a doctor's review that says what was decided, linked to what asked for it.
- `CareTeam` from the moment a patient is on a ward: before take-up it names the team with
  no doctor. The responsible nurse, if H129's fourth check finds a real record would have
  her.
- What makes a result expected, where a real record has it: the long-term condition, the
  earlier results, the treatment. **No tell is invented** (request, section 3 e).
- Answer WardLab's items 29.6 to 29.8 where 0.13.0 did not: check each first.

### H136. What an attached system may ask

Each is work for a person, costs their time, ends in the record with who did it and what
came of it, and a refusal carries its reason.

| Ask | Who | What it is |
|---|---|---|
| **Tell** | a named doctor | A page about a patient, with its subject (a result, a `Task`) and words. A minute to read. May be read and not acted on. To a doctor not on shift it ends `rejected`, saying so and not saying who is |
| **Review** | the patient's team | `ward-review`, now published: with urgency and words, once while open, an outcome on the `Task`, and an `output` naming the review |
| **Escalate** | the patient's nurse | The nurse speaks to the doctor directly: the nurse's time, the stronger contact |
| **Withdraw** | whoever asked | An agent ends its own ask that has not started; the `Task` reads `cancelled` by its author |

- A doctor may answer a Review without coming ("seen an hour ago", "not my patient"), with
  the reason in the record; rates Assumed and labelled unless H130 gave them.
- Decide and record: whether a Review asked from outside still stops the hospital's own
  later reviews and calls. Default: it does, as any attendance does, and the guide says an
  agent's needless Review has that cost.
- 19.8: past what rate a doctor stops reading stays out unless H130 f gave a figure.

### H137. The judge: `scenario-4`

One module and YAML. A direction only where a source gives one (decision 511).

- Leading: **hours from a result that called for action to the action**, over critical and
  flagged results, with cases.
- Critical value to acknowledgement; results never acted on before they stopped mattering.
- Pages and reviews asked, by whom; the share for a result already acted on or expected
  for that patient.
- **What the doctor's urgent work waited**, by night, in every arm. This is the cost.
- Told the wrong person; things lost at sign-out, and how many were found again and when.
- Patients' course: scenario 1's measures already carry it; do not count harm twice.
- `shared` gains nothing new if doctor and nurse time asked already cover it; check.
- A case says when the result was back, what the record held, who was responsible then,
  each act, who asked, what its taker was doing meanwhile, and how it ended.

### H138. Four scenarios in one hospital

Packages extending the beds set-up, `hospital-week-results` and
`hospital-week-results-demonstration` (names for the builder to settle; none names WardLab).
One trial names `scenarios: [scenario-1, scenario-2, scenario-4, scenario-5]`. No switch for
a scenario (decision 485). The other three scenarios' measures on the new set-up are set
beside their figures on the beds set-up, and every difference is explained or logged: ward
tests load the laboratory and the nurses, and that is real. A disruption, labelled: a night
with one covering doctor absent.

### H139. The hospital's own week, and three fixed rules

Five seeds, a week, both manifests, nothing attached; then three rules with no model, kept
under `trial/` examples as stage C's were:

- *page every critical*: WardLab's first rule, as written in its request;
- *page everything flagged*, every hour until acknowledged;
- *review if unacknowledged at an hour*.

Report what each got and cost. Nothing is tuned afterwards so that one fails or wins.

### H140. What one day shows

On the demonstration, two seeds, a day, each of the three rules: what a day holds of each
measure, what two seeds can show and cannot, and whether the disruption's night falls in
the day. If H131's caution held, say that a day shows only that a system runs.

### H141. Documents and the review

- `docs/guides/SCENARIO_4.md` with `SCENARIO_5.md`'s headings in order: what happens to a
  result; what the record shows; what an agent may ask; the hospital's own week; what is
  measured; what a trial of one day shows; what is the same in every arm.
- `SCENARIO_1.md` gains `ward-review` and what a treatment limit does and does not say about
  watching (WardLab's caution, stage 9 section 5). `SCENARIO_2.md`: `result-told` beside the
  new Tell, and the round's hours corrected if H129 found them wrong.
- `ATTACHING.md`, `JUDGE.md`, `TRIALS.md`, the FHIR guide and its variations, `DOMAIN.md`
  (a section on results, cover at night and paging), `ARCHITECTURE.md` where a plug-in was
  added, `CHANGELOG.md`, `CLAUDE.md`.
- WardLab's open items answered in words: 23, 24, 28.1, 28.3, and whatever of 29 is left.
- `docs/history/reviews/REVIEW_PART6D.md`.

## 4. Done when

- `make ci` is green and the slow tier passes; shipped manifests' digests have not moved; a
  0.13.0 record and judgement load.
- A one-day, two-seed trial naming all four scenarios runs and is judged on each.
- Every new number has a register row; every Assumed one is labelled in content, guide and
  judgement.
- The guide shows the hospital's own week and the three rules' results as they came out.

## 5. Rules

- Shipped manifests byte-identical. No scenario, score, unit, service, test or medicine named
  in `engine/`, `services/` or `shared/`.
- The simulator does not judge and is not tuned for anyone to win or fail.
- Every number has a register row; codes verified on the terminology server; no citation
  from memory.
- Same patients and same luck in every arm; new behaviour off until content turns it on, as
  a plug-in with a contract test.
- Tests by `CONTRIBUTING.md`: wait for a state, never a time; slow ones in the slow tier.
- Podman; the development stack is Sam's; stop only what you started; never an IDE.

## 6. Size

Larger than stage C, about part 5's and perhaps more. H132 and H133 are the bulk: ward
tests, results read from the course, and a doctor's list with an order. H130 may come back
thin; each gap is Assumed and labelled, not a reason to stop.

## 7. Not done here

Scenario 3 (the front door) is next and will reuse H132. A medicines round. Doctors' grades
and going up the line beyond what H130 k sources. Results after discharge. Outpatient
follow-up. Imaging findings in words. The older set-ups.

## 8. Open points

- **There may be little to win**, as with beds, or a plain rule may win outright. Both are
  results to publish.
- **The night doctor's count decides the scarcity and is Assumed.** If H130 e finds a
  source that differs much, the new set-up takes the sourced count and says what changed.
- **Default 6** changes what an attached system can rely on. If Sam prefers that an agent's
  page is always read and acted on, H133 keeps decision 274 and the guide says the hospital's
  own pages can fail where an agent's cannot.
- **A Review from outside stopping the hospital's own calls** could let a careless agent
  make scenario 1 worse. That is a real cost, but WardLab should be told before it builds.
