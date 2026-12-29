# Part 6: a hospital with more in it

Plan written 28 December 2026 by the planning session, for other sessions to build.
It answers WardLab's request `docs/requests/2026-12-28-richer-scenarios.md` (in WardLab).
The builder copies this file to `docs/history/plans/DEVELOPMENT_PLAN_PART6.md` in its first
commit and works from that copy.

**The aim, in WardLab's words and ours: a realistic hospital, not one in which agents win.**
Nothing is tuned until a rule fails. If a rule does as well as anything, that is the result.

## Questions for Sam: answered by default, change any

Sam said "write the plan" on three defaults (1 to 3). Reading the code raised four more.

1. **How much is planned.** Stage A (foundations) and stage B (scenario 1 made richer, and
   scenario 2) in full; scenarios 5, 4 and 3 in outline only (§7).
2. **Two set-ups, both labelled.** A calibrated one at sourced rates and a demonstration that
   is declared busier and sicker. Both are measured for scarcity (H99) and WardLab gets the
   figures.
3. **No clinician, and no data set that needs a signed agreement.** As in part 5. Every
   clinical number is from published sources or is labelled an assumption.
4. **New set-ups beside the old.** Every shipped manifest stays byte-identical, the clinical
   ones included, so WardLab's 0.10.2 trials stay comparable. What part 6 adds is in new
   packages and new manifests. *Default: yes.*
5. **Stage A is released alone, as 0.11.0.** It cuts the cost of every later trial and
   changes no run. Stage B is 0.12.0. *Default: yes.*
6. **If the demonstration cannot settle** at 1.25 times the arrivals the hospital was
   calibrated for, the new demonstration keeps "sicker" and drops "busier". *Default: yes.*
7. **Recorded limits on treatment** (a decision not to attempt resuscitation, a ceiling of
   care) are real, are in a real record, and change what a call is for. They are also the most
   sensitive thing here to model with no clinician. *Default: include them in the research
   (H104); build them only if the sources say how often they are present on a ward and what a
   call for such a patient does. Otherwise leave them out and say so.*

## 0. How this plan is worked

It inherits §0 of part 1's plan: build straight through; one review at the end of each stage;
assume, log, continue; commit locally; never push, merge or tag without Sam's word. Part 5's
§2 rules (decision 412) hold for all clinical content and are not repeated here.

- Stage A: branch `part-6a-foundations`, cut from `main` (0.10.2, `1371b9c`), in a worktree of
  its own. Two large commits (H99–H100, H101–H103).
- Stage B: branch `part-6b-wards-and-home`, cut from `main` after stage A is merged. Four
  large commits (H104–H105, H106–H109, H110–H114, H115–H117).
- A new short `docs/PROGRESS.md` for part 6; the old one moves to `docs/history/`.
- **Two gates that are not reviews.** H99 ends by saying whether its four checks changed
  the plan. H105 ends with the paper check of §5. Both log and carry on.

## 1. Read first

`CLAUDE.md`; part 1's plan §0; part 5's plan §2 and §3 and its review; `docs/DOMAIN.md`;
`docs/guides/SCENARIO_1.md`, `TRIALS.md`, `JUDGE.md`, `ATTACHING.md`; `CONTRIBUTING.md`, "The
tests"; `docs/CHANGES_NEEDED.md` §30, §33, §34 and row 19.3; WardLab's request, and its week
report at `/Users/sschifma/DEV/my_proj/temp/trial-runs/WardLab/working/planning/ward-watch/STAGE_6_WEEK_REPORT.md`.
WardLab's files are read, never changed.

## 2. What the code says today

Read at `v0.10.2` by the planning session and three read-only helpers. **Nothing was run.**
Check each before building on it. Paths are from the repository root; `W/` is
`engine/wardsim_world/wardsim_world/`.

### 2.1 A patient's course across the arms of a seed

Draws are named, never sequential (`engine/wardsim_kernel/wardsim_kernel/randomness.py:43-60`),
so one arm's extra work cannot use up another patient's luck.

| The same in every arm | Not the same once an arm acts |
|---|---|
| Who arrives, when, and their id (`W/world.py:2761`) | Episodes begun by exposure: infection acquired on a ward, low glucose, infection after missed care. The threshold is fixed; when it is crossed moves with delay and workload (`W/state.py:562-604`) |
| Journey, acuity, needs, drawn lengths, long-term conditions, resting readings | Reading noise, notes of concern and missed observations: keyed on the simulated second, so they re-roll when an observation's time moves (`W/readings.py:105-111`, `W/practice.py:161`) |
| Episodes begun at arrival: whether, the absolute time, size and pace (`W/state.py:382-387`) | Which nurse does what, interruptions, breaks, queues |
| The draw that decides whether a rescue takes (`W/state.py:698`) | Draws keyed on a case or step id, for a patient who was given extra work: case numbers run per patient (`W/world.py:577`) |
| Whether a call is made at a given score on a given unit (`defaults.py:1140`) | An episode whose patient has left by its onset is never seen (`W/state.py:473`) |

- Patients not acted on are affected too: shared staff move their observation times, which
  re-rolls their time-keyed draws. That is noise between arms, not effect.
- Match arms on **patient id**. Case, request and step ids are not stable.
- The nearest test (`services/sim-engine/tests/test_same_patients_whatever_an_agent_does.py`)
  is a small fixture, a day long, with the agent's work on a room. Nothing compares episodes
  across arms on the clinical content.

### 2.2 The demonstration, the team and the nurses

- **The demonstration** multiplies the four arrival-episode chances by 3, the settling episode
  by 1.5, and arrivals by 1.25 (`content/populations/community-adults-clinical-demonstration/parameters.yaml`).
  Staffing and the team are unchanged.
- **Warm-up is 3 days; the median drawn stay is about 3.7 days.** So the wards open the
  measured week at 38 to 51 patients of 172 beds and end it at 75 to 103
  (`docs/guides/SCENARIO_1.md:172-179`). The lever audit used a 14-day warm-up. A trial can
  already set `run.warmUp`.
- **The response team** is two nurses by day and two by night, with no other duty, no travel,
  and a fixed 30-minute attendance (`content/hospitals/community-200-clinical/units/rapid-response.yaml`;
  `community-200-conditions/parameters.yaml:26-35, 725-746`; all Assumed). The register has a
  sourced duration that content does not use (`p5_rrt_call_duration_min`: median 35, quartiles
  20 and 50) and says a usual team is three people of three professions.
- **The team is less busy at sourced rates, not more.** Sourced: 30 calls per 1,000
  admissions, and 6.3% of calls begin within 30 minutes of another. The demonstration's
  baseline is 76 calls per 1,000 and the team is busy 10 hours of 168. No wait for the team is
  measured.
- **Ward nurses**: one to five patients, by rule (`community-200/parameters.yaml:218-222`). In
  the demonstration the wards are half empty, so no nurse is near the limit.
- **`attention: costly` prices messages and direct contacts, not looks.** A look asked by an
  agent is five minutes of a nurse, taken after the ward's own observations and help calls.
  Hourly looks delayed the ward's observations by about 2.7 minutes (part 5, H94). No measure
  says what a look displaced.

### 2.3 Notes and context

- **A note of concern is drawn at every look below the calling score**: chance 0.15 when a
  hidden dimension is past 0.5, else 0.002 (`community-200-clinical/parameters.yaml:62-82`,
  Assumed; the 75-to-1 ratio has no source). The draw is keyed on the second.
  **So asking for more looks is asking the truth again**: ten looks at a worsening patient
  give a note with chance about 0.8. That is a trick of the kind the five tests rule out.
- **The text is one of five fixed phrases**, drawn at random, unrelated to the patient
  (`units/medical-ward.yaml:988-993`).
- **Nine long-term conditions are in the record** as `Condition`s. What is computed and not
  recorded: that the oxygen scale for carbon-dioxide retainers was used for a score; a
  patient's usual readings; diabetes treatment. Dementia changes no reading.
- **Not modelled at all**: any limit on treatment. The research notes have sources on it
  (`docs/research/findings/L/L4-response-teams.md:108`, `L9-check-L1-L2.md:66`).

### 2.4 Discharge, results, beds

- **Discharge**: stay length is drawn at arrival. After the ward round, "going home" is one
  lump delay (median 4 hours, Assumed) that nobody does and nobody can be asked to speed.
  The register already has sourced rows that content does not use: causes and frequency of
  delay (rows 19 to 21), 65% waiting for a service (167), pharmacy times (52, 53), lounge
  dwell (134).
- **Results**: the laboratory and imaging exist with staff, machines and turnaround, ordered
  from the emergency department only. No result has a value, a flag or an acknowledgement.
- **Beds**: a bed manager places to the emptiest ward of the right service; after 4 hours a
  patient is placed outside their service. The wrong ward costs the patient nothing. An
  attached system can ask for a search early and cannot name a ward or a time. Reservations
  never lapse (19.3).

### 2.5 The judge and the trial runner

- **A scenario's measures are Python written for scenario 1** (`judge/wardsim_judge/scenario1.py`);
  `scenario_judging.py` calls it by name in five places. A second scenario needs a dispatch.
- **A case is `subject`, `at`, `detail`, `repeat`** (`shared/.../scenario_judgement.py:32-39`).
- **The log can say who asked; the judge does not use it.** A gateway write is logged with
  the writer as `actor`, and every entry it causes carries that write's `seq` as `cause`
  (`services/sim-engine/wardsim_engine/gateway.py:234-300`). Read, not seen on a bundle.
- **One stack holds one run** (`host.py:133`, `control.py:312-315`). Seeds side by side means
  one stack a lane; part 4's plan (§4.6, lines 451-456) has the design. Two managed stacks on
  defaults collide on project name and port 18000.
- **A trial's headless baselines always run one at a time**: `Trial.run_set` never sets
  `parallel`.
- WardLab's item 25: the runner's day-by-day progress lines reach a file only when the trial
  ends.

## 3. Stage A: foundations (release 0.11.0)

About a third the size of part 5. No run of any shipped manifest changes.

### H99. Start, and four checks

Copy the plan in; start `docs/PROGRESS.md`. Then, with findings written to
`docs/findings/part6/`:

1. **Course across arms.** From WardLab's kept bundles of the 0.10.2 week trials (baseline
   and rule, five seeds; under `/Users/sschifma/DEV/my_proj/temp/trial-runs/WardLab/working/runs/`),
   compare `episode_began` by patient and kind: how many are the same to the second, how many
   moved, how many are in one arm only, split by how the episode begins. Do the same for
   notes of concern. This is reading, not running.
2. **Does it settle?** Run seeds 1 to 3 of the clinical demonstration and of the calibrated
   clinical set-up with warm-ups of 3, 7 and 14 days. For each: ward census by day, patients
   waiting for a bed by day, nurse caseload by day. Say which warm-up gives a level week, and
   whether the demonstration's arrivals can be carried at all (question 6).
3. **How scarce.** On the settled runs of both set-ups: team calls a week, hours busy, calls
   that waited for a team nurse and for how long, the share of calls that began within 30
   minutes of another (against the sourced 6.3%); for ward nurses, patients per nurse by hour,
   and work that waited. A table, set-up by set-up.
4. **Who asked.** On one of WardLab's rule-arm bundles, follow a Task the rule wrote to its
   request, its step and the nurse's time, by `cause` and `origin`, and confirm the writer's
   identity is recovered. Say what is recovered for work done later by staff.

**Acceptance:** four findings files with numbers; a line in `PROGRESS.md` for each saying
whether the plan changes. If check 1 finds arrival-begun episodes that differ between arms,
that is a fault: find it before going on.

### H100. A judgement that names its cases

- **A scenario is a module the judge finds by name**, with one interface (what it measures,
  how, and its cases). `scenario_judging.py` names no scenario. Scenario 1's figures do not
  change: a test compares its judgement of kept bundles before and after.
- **A case, additive on `wardsim.scenario-judgement/1`** (a 0.10.2 judgement must still
  load): the patient; when the trouble began in the truth; when the record first held
  something that pointed to it, and what; each act with its time, what it was and **who
  asked** (the hospital itself, or the identity that wrote the request); how it ended and
  when. Choose the field names; describe each in the contract.
- **Needless acts are cases too**, named the same way.
- **For a request that waited**: the steps its taker worked on between the request being
  ready and being started, each with who asked for it. Not a claim of cause.
- `docs/guides/JUDGE.md` gains "What a scenario's cases say", with its example run by a test.
  It says plainly that cases read the truth: they are the experimenter's, not an agent's.

**Acceptance:** scenario 1's judgement of WardLab's kept pairs carries the new detail; every
measure equals 0.10.2's; `make schema`.

### H101. A set-up that has settled

- From H99's second check: new manifests beside the old, with the warm-up that gives a level
  week, for the calibrated set-up and for the demonstration. If the demonstration cannot
  carry its arrivals, the new one keeps the episode chances and takes the calibrated
  arrivals, and its package says so (question 6).
- `SCENARIO_1.md`: which manifest to use for what, the census by day of each, and that the
  0.10.x manifests are unchanged. The H99 scarcity table goes in, labelled by set-up.
- A slow test: the settled manifests' census at the start and end of the week differ by less
  than a stated share. The share is data beside the manifests, with H99 as its source.

### H102. Seeds side by side

Part 4's design: one managed stack a lane.
- **A lane count in the trial**, under `stack.managed` (not in the run set, the declaration
  or the pin, so a record resumes with a different count). Default 1.
- Each lane: its own compose project (suffixed), its own free port, its own `Driver`. The
  images are built once before any lane starts. One shared stop; a locked ledger; each entry
  records its lane so `reconcile` finds the right stack.
- **Refused with more than one lane**: carried state `within-trial`; a given stack; a
  declaration whose ready, alive, keys or service address is one fixed path or URL. The
  refusal names the field. A system started per run by `prepare` with `stays: true` and a
  `ready: line` is the supported form (it is what WardLab's `ward-watch` uses). Check
  `apiFromSystem` and the `up` hook, which have no lane today.
- The gate runs on the first lane's stack only; say why in the decision.
- Warm-ups: a test run finds the warm-up its headless baseline kept. Two lanes making the
  same warm-up at once would share a `.part` file named by process id
  (`services/sim-engine/wardsim_engine/warmup.py:141-145`); name it uniquely.
- The headless baselines take the lane count as their `parallel`.
- Item 25: progress lines are flushed as written.
- `TRIALS.md`: lanes, about 1 GB of memory a stack, that runs slowing each other can reach
  the hold limit, and that a model's rate limit is the system's to respect.

**Acceptance:** a trial of four seeds on two lanes with the repository's stub system gives
the same judgement, to the digit, as on one lane; a crash test reconciles both lanes.

### H103. Documents, release, review

- A new section in `SCENARIO_1.md` (or a short `docs/guides/SCENARIOS.md` it points to):
  **"What is the same for a patient in every arm, and what is not"**, from §2.1 and H99's
  first check, with the figures.
- A regression test on the clinical content: one seed, two days, with and without a stub
  that asks for looks on ward patients; arrival-begun episodes are identical by patient,
  kind and time.
- Decisions, assumptions, `CHANGES_NEEDED.md` (a new §35; close 33.7), changelog, version
  0.11.0 when Sam says. One review.

## 4. Stage B: the wards made richer, and getting home (release 0.12.0)

About one and a half times part 5. It is built in **new packages**: a hospital, a population
and a behaviour package that extend the clinical ones. Nothing below changes a 0.10.x or
0.11.0 run.

### H104. Research

Part 5's protocol (its H86 and H87): each question to published sources, each number to a
register row with its source, agreement and confidence, an independent check, and "Assumed"
where nothing is found. No code or citation from memory.

| Row of the request | Have | To find |
|---|---|---|
| **a** Notes and context | One row: a quarter of calls are for worry | How often a nurse records concern, how long before the score it comes, what it is about, and how often it is wrong. Whether doctors' notes or handover carry more |
| **b** Context that changes a reading | Long-term conditions and their effect on resting readings; the oxygen scale (share Assumed) | How a real record states a usual state (a prescribed oxygen target, long-standing confusion, a fast pulse that is known); how often; limits on treatment (question 7) |
| **c** Scarcity | Calls per 1,000; overlap of calls; team of three; call duration | What the team's members do when not on a call, and what waits when they go. Ward nursing hours a patient-day, and how often a ward is short |
| **d** Follow-through | Reviews asked and made; closing shares | How often a request for review is not answered in time, and what staff do then |
| **e** Cost of acting needlessly | Looks delay observations (measured here) | Alarm and call burden: what is known to slip when nurses are interrupted or a team is called often |
| Getting home | Rows 19 to 21, 52, 53, 134, 142, 167 | Delay by cause with times; how often a patient is fit before it is recorded; return after discharge and what is known to raise it; discharge before noon |

**Acceptance:** findings under `docs/research/findings/M/`; register rows; a table of the
request's rows a to f saying **sourced, part-sourced, or left out for want of sources**.
That table is one of the three things WardLab asked for.

### H105. The model fixed, and the paper check

- Fix the design of H106 to H114 from what H104 found. Anything with no source is either
  left out or built and labelled an assumption; the choice is a decision each time.
- **The paper check.** From the found rates and H99's scarcity table, work out for each
  scenario, per week of a settled set-up: how many cases there are, what the hospital's own
  practice does with them, and what a week on five seeds can show. This is arithmetic about
  the hospital. **It does not ask whether a rule or an agent would win**, and nothing is
  changed to make either do so.
- If a scenario has too few cases a week to show anything at sourced rates, say so, and say
  what the labelled demonstration turns up to make a week show something.

**Acceptance:** `docs/findings/part6/paper-check.md`; a note for WardLab with the figures.

### H106–H109. The wards (scenario 1 made richer)

- **H106 Concern that cannot be polled.** A nurse's concern about a patient is drawn once
  for a patient, nurse and shift (or as H104 finds it arises), not at every look. When and
  how often come from H104. The words come from a larger authored set tied to what is wrong
  and to the patient's background, written from the sources' own categories. Notes by other
  staff only if H104 supports them.
- **H107 Context in the record.** What a real chart states and ours computes in silence:
  the prescribed oxygen target; a recorded usual state where H104 finds one is recorded;
  limits on treatment if question 7's test is met. Standard FHIR resources and verified
  codes (part 5 rule 1). **No tell is invented**: where a real record does not separate a
  needless call from a needed one, nothing is added.
- **H108 A team as stretched as a real one.** Call duration from the register's sourced
  distribution; members and their other work as H104 finds; the wait for the team logged.
  If the sources say a real team is seldom short, it stays seldom short, and the cost of a
  call is the work its members left.
- **H109 What acting costs, and follow-through.** Work that waited behind asked work is
  measured (H100's detail, now with content to show it). A look that every nurse has
  declined ends and says so (33.11); the hospital's own call Task ends (30.7). Scenario 1's
  judge module reads the new set-up; its measures on the old one do not change.

**Acceptance:** the new set-up runs a week on five seeds; a table of scenario 1's baseline
measures on old and new set-ups; ten looks at one patient give no more notes than one.

### H110–H114. Getting home (scenario 2)

- **H110 A stay that ends when the patient is ready.** Fit for discharge follows from state
  and from what has been done, in the new set-up only. This reverses the rest of decision §9
  there. The calibrator is run for the new set-up; say what it cost.
- **H111 Named things in the way.** The lump delay becomes named, visible holds at sourced
  rates: a review, a result, medicines to take home, transport, something outside the
  hospital. Each is work someone does, in a unit with a queue, and is in the record when a
  real record would have it.
- **H112 The hospital's own practice.** How late "ready" is recorded, who chases what and
  how often nobody does, from H104.
- **H113 What an agent may ask.** Ask a named service for the one outstanding thing; ask the
  responsible nurse or doctor to check a patient; tell the responsible person that a result
  is back. Each costs attention, may be refused, and ends in the record (33.3's pattern).
  The agent guide and the implementation guide are kept true.
- **H114 Consequences and the judge.** A patient sent home before they were ready may come
  back, at a sourced rate or a labelled assumption. Judge module `scenario-2`: fit to gone,
  discharges before noon, waiting for a bed downstairs, returns, staff time asked for; cases
  to H100's detail.

**Acceptance:** scenario 2's baseline measures on five seeds; an acceptance script in
`scripts/levers/` that asks for one outstanding thing for one patient and shows the hold
end sooner, and a second that sends everyone home and shows returns. They prove the
mechanism. They are not WardLab's instruments.

### H115. Both in one hospital

- One set-up holds both. **A hospital has no switch for a scenario**: the wards and discharge
  are always there. What a trial chooses is which scenarios it is judged on (`scenarios:`)
  and what its system does. Say this to WardLab plainly; "switched on one at a time" is met
  by a system that acts on one.
- Shared costs counted once and attributed by who asked: nurse time, team time, beds. In the
  trial's report they appear once, above the scenarios' sections.
- The crossings are checked to exist, not tuned: a worsening patient is not fit to go; a
  nurse asked for three things does them later.

### H116–H117. Proof, documents, release, review

`docs/guides/SCENARIO_2.md`; `SCENARIO_1.md` for the new set-up; decisions, assumptions,
backlog, changelog; version 0.12.0 when Sam says. One review.

## 5. Rules for this part

1. Shipped manifests stay byte-identical (`content/tests/test_runs_unchanged.py`); the
   clinical demonstration's pinned digests do not move.
2. No scenario, score, unit, service or medicine is named in `engine/`, `services/` or
   `shared/`. Scenario modules live in the judge.
3. The simulator does not judge and is not tuned for anyone to win. H105 is arithmetic about
   the hospital, not a forecast of who wins.
4. Every number has a register row. What is assumed is called assumed in the register, the
   content and every report. The model is not clinically reviewed, and says so.
5. Standard FHIR and verified codes for anything clinical (`uv run wardsim content verify-codes`).
6. Tests by `CONTRIBUTING.md`: a state, never a time; end what is started; the slow tier.
7. podman. The development stack and its volumes are Sam's. Stop only what you started.

## 6. What WardLab asked now, answered as far as reading can

**Which rows have sources** (final answer: H104).

| Row | Today |
|---|---|
| a Notes and context | Thin: one sourced row. Research needed before anything is built |
| b Context | Part: conditions and readings sourced; the oxygen scale share and usual states are not |
| c Scarcity | Team: sourced, and it says the team is seldom short. Nurses: the ratio is a rule, not a roster |
| d Follow-through | Part: closing shares exist |
| e Cost of acting | Measured here for looks; no source yet for what slips |
| f A hospital that changes | Built: seven disruptions a trial can name. Their sizes are not register values. None names the team |

**How scarce, at sourced rates against the demonstration** (figures: H99).
- The team is *less* busy at sourced rates: about 30 calls per 1,000 admissions against the
  demonstration's 76, with the same two nurses. A real team is rarely queued; the sourced
  overlap of calls is 6.3%. If that holds, rationing the team is not a real problem, and the
  real cost of a call is elsewhere.
- Ward nurses are under their limit in the demonstration because the wards are half empty
  after a 3-day warm-up. A settled set-up is expected to put them near one to five.
  WardLab can try `run.warmUp: 14d` on 0.10.2 today.

**What WardLab should not build against until it is settled.**
- The words of a note. They are authored phrases, a finite set, and will change in stage B.
  A rule can match them. They carry context, not language only a model can read.
- Asking for many looks to draw out a note of concern. It works today and will stop (H106).
- Case, request and step ids across arms. Match on the patient's id.
- The new case fields and the lane setting, until 0.11.0 names them.
- The hospital's own call Task never completing (30.7), and a declined look waiting for
  ever (33.11): both change in stage B's set-up.
- Hindsight on exposure-begun episodes: their onset moves between arms (§2.1).

## 7. After stage B (outline only; planned after its review)

| Scenario | Rests on | Size against part 5 |
|---|---|---|
| 5 Beds | Reservations that lapse (19.3), a request that names a time and a ward, a cost to the wrong ward (sourced share 0.20 of medical admissions), nursing load readable. Nothing clinical | About half |
| 4 Nothing falls through | Results with values and flags, an acknowledgement in the record, a write that tells a person a fact, cover at night, consequences of a result unseen. Sourced rows exist (169 to 171) | About the same |
| 3 The front door | What a test tells you for a given complaint; proposing for sign-off; tests that are used or wasted. The largest, and the most exposed by having no clinician | More |

## 8. Not done in this part

Any agent, model, rule or instrument for a scenario (WardLab's); text written by a model;
judging part of a run (34.7); an engine that hosts several runs; changing how draws are
keyed on a case id (listed in `CHANGES_NEEDED.md`, since it would change every run); a
claim that simulated harm predicts real harm.

## 9. Open points

- Whether sourced rates leave enough cases a week for five seeds to show anything. H105
  says; the labelled demonstration is the fallback.
- Whether the demonstration can carry its arrivals once settled (question 6).
- How many lanes Sam's machine carries before runs slow each other into the hold limit.
- Whether the calibrator must be run again for the whole new set-up or only for stay length
  (H110), and how many days of machine time that is.
