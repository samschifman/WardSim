# Development plan, part 5 — a patient who changes, and can be read

**The current plan**, on the branch `part-5-clinical-course`, phases **H86–H98**. Written 17
December 2026 from `main` as of release 0.9.1 (`1d34e0f`) as a draft under `working/`, agreed by
Sam the same day, and moved here in H86. Its running record was `docs/PROGRESS.md`,
now `docs/history/PROGRESS_PART5.md`.

It answers WardLab's request of 17 December
(`WardLab/docs/requests/2026-12-17-scenarios-to-demonstrate.md`) as far as its **scenario 1**,
catching the patient who is getting worse, and lays the ground for the other four and for a
later demonstration of a guideline system such as Carewright.

## Questions for Sam — all answered

Answered 17 December 2026. Questions 1, 2, 3 and 6 as proposed; 4, 5 and 7 as Sam put them,
shown below. They are decisions.

1. **The abstract level of part 2.5** (`course.py`: one number, no noise). I would **leave it
   working beside the new model** and retire it in a later part. Rebuilding it on the new
   machinery risks the byte-identical runs for no gain.
2. **What happens to a patient nobody catches.** Today a "came to harm" line is drawn each hour.
   I would make the main consequence **an unplanned move to intensive care**, which is a real,
   countable event that uses a real bed, and keep a harm event beside it, labelled as our
   assumption wherever it is reported.
3. **Decision §9 changes.** It says a patient's course "does not respond to delay". From this
   part, an episode of worsening responds to what is done and when. Stay length is still drawn
   at arrival until the part that builds scenario 2. I would **record this as your decision**.
4. **A clinician's review.** *Sam:* there is no clinician to ask at this stage, and none is a
   gate for anything. We make the best assumptions we can from the best available data, say
   that they are assumptions, and label the model as not clinically reviewed.
5. **Datasets that need a signed agreement** (MIMIC-IV, eICU). *Sam:* none is downloaded for
   now. The model is built from published literature and what the project already holds; the
   research notes where such data would tighten a number.
6. **Words in the record.** I would include **one kind of short note** in the milestone: a
   nurse's concern, assembled from phrases in content. Nurse concern is a real, published
   signal, and it gives a language model something to read. No model writes text in WardSim.
7. **Which patients.** *Sam:* the seven conditions the population already names, and beyond
   what a patient arrives with:
   - **Trouble that begins in hospital**: sepsis and other infections acquired after admission,
     pressure injuries, injuries from incorrect care, and the like.
   - **Reasonable long-term conditions**: diabetes, obesity, chronic kidney disease,
     hypertension and so on, occurring together as they do in real patients.
   - **A course that makes sense with them**: a diabetic in for a knee replacement may have a
     fall in blood glucose and become seriously unwell.

## 0. How this plan is worked

It inherits §0 of part 1's plan: one review, after the last phase; assume, log, continue;
commit locally and never push, merge or tag without Sam's word. Four large commits: H86–H88
(research), H89–H92 (the engine), H93–H95 (the hospital and the agent's reach), H96–H98 (the
judge, the proof, release). The test rules of decisions 396–398 apply to every test written.

**One gate that is not a review:** H88 ends with a check on paper that scenario 1 can pass
WardLab's five tests with the numbers the research found. If it cannot, the plan says so in
`PROGRESS.md`, changes the design, and carries on. The lever audit found after the building
that no write could help; this plan finds out before.

## 1. Read first

`docs/ARCHITECTURE.md` §5.2, §6.4, §7.2, §8 (the part 2.5 paragraph); `DECISIONS.md` §9 and
§26; `engine/wardsim_world/wardsim_world/course.py`, `upkeep.py`, `attention.py`, `knowing.py`;
`docs/history/reviews/LEVER_AUDIT.md`; `docs/research/parameter-register.csv` rows
`m2_ward_deterioration_share`, `m2_criteria_to_call_delayed`, `m2_night_call_dip`; the request.

## 2. Rules for this part and every part after it

These are what keeps today's work from getting in the way of the long-term goal. They bind the
later parts as well.

1. **Clinical data in the record is standard.** Standard FHIR resources, standard codes
   verified on a terminology server, standard units. No WardSim code system or extension for a
   vital sign, a result, a score, a condition, a medicine or an order. A system that has never
   heard of WardSim can read the patient.
2. **Who the patient is, is separate from why they came.** Background (age, long-term
   conditions, medicines, allergies) comes from a *patient source*; the visit comes from the
   journey. The source is a seam: content today, generated histories later.
3. **State has many dimensions and many kinds of episode.** Nothing assumes one number or one
   way of getting worse. An episode may come from what the patient arrived with, from their
   long-term conditions meeting what is done to them, or from the care itself, given or
   missed.
4. **Anything done to a patient may have an effect on their state**, declared in content. A
   response team is one case of this, not the mechanism.
5. **What the hospital does shows in the record when it does it**: a call, an attendance, an
   observation taken early, an acknowledgement.
6. **The engine still names nothing clinical.** It knows state, episodes, readings, scores and
   effects. Content names heart rate, sepsis and oxygen.
7. **Determinism holds.** State is worked out when someone looks, not by ticking. Every draw is
   named by patient and purpose, so the same patient has the same luck in both arms of a trial,
   and differs only through what was done.
8. **Off until content turns it on.** Shipped runs stay byte-identical
   (`content/tests/test_runs_unchanged.py`).
9. **The simulator does not judge, and is not tuned for agents to win.** How often the
   hospital's own staff are late or wrong comes from sourced rates. The engine logs facts; the
   judge measures.
10. **Every number traces to the register; no code or citation is written from memory.**
11. **What is assumption is said to be assumption**, in the register, the content and every
    report. How much harm a delay does will be ours however good the sources.

## 3. The design in one page

**State.** A patient has a few hidden *dimensions* (how many and which is a research result;
think circulation, breathing, awareness, temperature regulation), each at a resting value.

**Background.** A patient has long-term conditions, drawn together as they occur together in
real patients of that age. They set resting values, which episodes are likely, how fast those
run, and how well a treatment works.

**Episodes.** An episode has an onset, a shape over time on one or more dimensions, and an
end. It can begin in three ways:
- *From what the patient came with*: drawn at arrival from condition, age and background.
- *From background meeting what is done*: a step can declare an *exposure* (an operation, a
  fast, a line or catheter, lying still). A patient with the matching background is then at
  risk of an episode of a given kind. The diabetic patient fasting for a knee replacement is
  this case.
- *From the care itself*: an infection acquired in hospital, a pressure injury, an injury from
  care done wrongly or not done. The risk rises with time exposed and with care that lapsed,
  which part 2.5 already records (dues that lapse, help not given).

For the second and third, each patient has a threshold for each kind, drawn once by name.
Exposure accumulates as things happen, and the episode begins when it passes the threshold.
The same patient then has the same luck in both arms of a trial, and what was done or missed
still decides whether and when the episode comes. Shapes include a slow drift that keeps going, a sudden step, and a
disturbance that settles unaided. Benign episodes (pain, anxiety, a fever that breaks) are
episodes too; they are where false alarms come from.

**Readings.** A *reading* is what a measurement shows: a function of state, plus the patient's
own resting value, plus measurement noise, with an occasional artefact. Resting values depend
on background, so a patient with long-term lung disease reads low on oxygen when well. Two
patients can then look alike and differ, which WardLab's third test needs.

**Scores.** A *score* is a table over readings, defined in content and published. The real
early-warning score, with its real bands, is content.

**The hospital's own practice.** Observations are due at an interval that shortens as the last
score rises. Staff call the response team by the published rule, sometimes late and sometimes
not at all, at sourced rates (the existing calling behaviour). Observations can lapse under
load (the existing upkeep behaviour). A nurse may be concerned short of the rule.

**Effects.** A step may declare an effect on a dimension: hold it, improve it, for a time. An
effect acts on an episode in progress and does nothing before one begins. When it wears off
the episode goes on if it has not ended.

**Limits.** The response team has people, and is busy while attending. A needless call costs
its time and delays a real one.

**Consequences.** State left beyond a threshold for long enough leads to an unplanned move to
intensive care (question 2).

**What an agent may do** (scenario 1): call the response team (exists); ask a ward nurse to
assess a patient now, which takes the nurse's attention and may be refused under load (new).
Asking for a repeat observation is the same request.

## 4. Sequence

```
research ──► model fixed, five tests checked on paper
                 │
                 ▼
state, episodes ─► readings, scores, record ─► background ─► effects, limits, consequences
                                                                   │
                 ┌─────────────────────────────────────────────────┘
                 ▼
the hospital's practice ─► the agent's new request ─► content and a demonstration set-up
                 │
                 ▼
judge's measures and cases ─► the five tests shown by scripts ─► documents, release, review
```

## 5. Phases

### H86 — Start, and the research protocol

Branch; this plan moved into `docs/history/plans/`; a new short `docs/PROGRESS.md`; the
decisions and assumptions below entered. The protocol: what each research track must answer,
the sources allowed, the form of a finding (`docs/research/findings/L/`), and the independent
check each number gets, as for the register.

**Acceptance:** the branch exists; `make ci` green; the protocol lists every question in H87.

### H87 — Research

Eight tracks, run in parallel by subagents, each ending in a finding with sources and register
rows. Desk research only.

| Track | Must answer |
|---|---|
| L1 Early-warning scores | The NEWS2 definition, bands, calling thresholds and monitoring intervals, and the terms on which it may be reproduced. How well it and its rivals separate patients who go on to an event from those who do not: sensitivity, false alarms per patient-day, at each threshold |
| L2 How ward patients get worse | The kinds (infection, breathing, bleeding, rhythm, sedation), their shares by condition and age, how long readings are abnormal before an event, how often abnormal readings settle unaided |
| L2b Trouble that begins in hospital | Infections acquired after admission and sepsis from them, pressure injuries, falls, low blood glucose in patients with diabetes, harm from care given wrongly or missed: how often, in whom, after what exposure, how soon, how each first shows, and what care prevents it |
| L3 Readings | Resting values by age and long-term condition; measurement noise and artefact; how often observations are late or missed, by hour; how often a score is added up wrong |
| L4 Response teams | Calls per 1,000 admissions, staffing and time per call, share of calls ending in transfer to intensive care, share that were not needed, how long a response holds a patient, how often they worsen again. Builds on the three `m2_` rows |
| L5 Backgrounds | Long-term conditions among adult inpatients (diabetes, obesity, chronic kidney disease, hypertension, lung and heart disease and others) by age and reason for admission, and how they occur together. For each, what it does to resting readings, to the risk and speed of each kind of episode, and to how a treatment works. From published tables and what the project already holds; no new dataset is downloaded |
| L6 The record | Which standard FHIR profiles carry vital signs, a score, a nurse's note, a call for help and its answer; every code verified. What a patient summary a guideline system reads would need beyond this (for rule 1, not built here) |
| L7 How others model it | A reading of Synthea's module format and of how it gives a patient a history; the open physiology engines; the prior art already in `docs/research/prior-art/`. One question each: is there a form worth borrowing for episodes, and for backgrounds? No software is run |

**Acceptance:** each track has a finding; every number has a source, a range and a confidence;
codes are verified, not written; what could not be found is listed.

### H88 — The model fixed, and the five tests on paper

A design note (`docs/research/findings/L/L8-model.md`): the dimensions; the long-term conditions and how they occur together; the episode kinds with
shares and shapes, including which begin in hospital, after what exposure;
which kinds are in this part's content and which wait (those that vital signs can catch come
first); the readings with their functions and noise; the score; the hospital's
practice with its rates; the team's size; the consequence. Then the check: using these numbers
alone, a table of how baseline practice, "call at the first abnormal reading", "call for
everyone" and a reader of the truth would each fare on time to response, needless calls and
team load.

**Acceptance:** the note exists; the table shows a gap between baseline and the truth-reader
(something to gain), a rule that is worse than baseline when the team is finite (doing it badly
costs), and no rule that matches the truth-reader (a one-line rule is not best). If any of the
three fails, the note says what was changed and why.

### H89 — State and episodes (engine)

`wardsim_world/state.py` and its schema: dimensions, episodes, shapes, held in the truth as
quiet fields, worked out on demand at a moment. Episodes drawn at arrival by name; exposures
declared by steps and by lapsed care; a threshold for each patient and kind, drawn once, and
an episode begun when accumulated exposure passes it. Snapshots carry all of it. Nothing
ticks.

**Acceptance:** on an invented hospital, the same seed gives the same state at every moment in
two processes; a patient with no episode is at rest for the whole stay; state at a moment does
not depend on how often it was asked for; the same patient with the same exposure begins the
same episode at the same moment in two runs, and with less exposure begins it later or never; a run that turns none of this on logs as before.

### H90 — Readings, scores, and the record

A due marked as measuring writes a *panel* of readings; noise and artefacts are named draws by
patient, reading and time. Scores are tables evaluated over a panel. Record templates write
standard vital-sign Observations and the score.

**Acceptance:** every resource written parses and uses only codes verified in L6; the same
moment read twice gives the same reading; a score equals the published table on a set of
worked examples taken from its source; nothing of the truth beyond what was measured reaches
the record.

### H91 — Backgrounds, and the patient source

A *patient source* plug-in (contract test) supplies background: long-term conditions, drawn
together and not one by one, and what follows from them. The default draws from content. Resting values and episode shares read the
background. The background is written to the record as standard resources when the patient is
registered.

**Acceptance:** two patients with the same reading and different backgrounds get different
scores where the published score says they should; the default source reproduces the shares of
L5, and how often the commonest pairs occur together, within tolerance over many patients; a
patient with the background and the exposure is more likely to have the matching episode than
one with either alone; a second, test-only source can replace it with no
engine change.

### H92 — Effects, limits and consequences

A step's `effects`; a responder unit with a finite team that is busy while attending; the
consequence of state left beyond a threshold. The intensive-care move is an ordinary journey
step asked for by the consequence.

**Acceptance:** an effect before onset changes nothing; an effect during an episode holds it
for the declared time and no longer; with one team and two calls, the second waits and the log
says why; a patient left past the threshold moves to intensive care and takes a bed.

### H93 — The hospital's own practice, visible

Observation interval by last score; the calling rule on the score; a nurse's concern, with its
short note; the call, the attendance and an early observation each written to the record as
they happen. The calling rule and the monitoring intervals published in the FHIR guide.

**Acceptance:** an agent reading only the record can tell, for any patient, the last panel and
score, whether a call has been made, and whether the team has come; the guide page states the
rule and a test runs its worked example; with the rates of L3 and L4 the baseline's late and
missed calls fall within their published ranges.

### H94 — The agent's new request

"Assess this patient now", to a ward nurse: accepted, deferred or refused by the existing
attention and human-limits behaviours; done, it is an observation like any other and shows in
the record. Request catalogue, agent guide and attaching guide updated, with examples that the
guide tests run.

**Acceptance:** the request produces a panel sooner than the due would have; it costs the
nurse time that another patient's work then waits for; asked for every patient every hour, the
ward does measurably worse than baseline; a refusal is recorded and visible.

### H95 — Content, and a set-up for showing it

New packages that extend the conditions hospital, population and behaviour with the clinical
model, every number traced. They include at least one episode kind of each of the three
beginnings: one the patient came with, one from background meeting an exposure (low blood
glucose in a patient with diabetes around an operation, if L2b supports it), and one from
care (an infection acquired in hospital going on to sepsis). A declared *demonstration* configuration, busier and sicker than
the calibrated one, labelled as such in its name and in every judgement made from it, so that
a few simulated days show a difference.

**Acceptance:** shipped runs are byte-identical; the calibrated set-up's rates of worsening,
calls and intensive-care transfers fall within the ranges of L2 and L4 over the seeds; the
demonstration set-up is refused by the judge as a basis for any claim about a real hospital.

### H96 — The judge's measures, with the cases behind them

Measures for scenario 1: time from first sign to response; unplanned moves to intensive care
and harm; needless calls; the team's load; nurse time taken by requests. Each count can list
its cases (patient, time), so a result can be told as a story. A measure that cannot be
computed is reported as missing, never left out.

**Acceptance:** each measure agrees with a hand count on a small fixture run; a paired
judgement lists the cases that differ between the arms; the report states which figures rest
on an assumed harm.

### H97 — The five tests, shown by scripts

Scripts in the manner of the lever audit, with no model and no agent: baseline; call at the
first abnormal score; call for everyone on admission; ask for an assessment of everyone every
hour; a reader of the truth; and a simple reader of the record that uses trend and background.
Run as trials through the trial runner.

**Acceptance:** the truth-reader beats baseline; the two blunt rules do no better than
baseline or worse; the record-reader lands between baseline and the truth-reader; no script
wins by acting before there is anything to act on. Anything that fails is recorded with what
was changed. **This is the milestone WardLab builds against.**

### H98 — Documents, release, review

Architecture (a section for the clinical model, at the end, no renumbering), the FHIR guide,
`docs/guides/` page for scenario 1 saying what may be read, done and known. Release 0.10.0.
`REVIEW_PART5.md`: what was built, what was assumed, and, for whenever a clinician can be
asked, what they should look at first. Every guide page and judgement says the model is not
clinically reviewed.

**Acceptance:** `make ci` green; the guide builds; every acceptance above has its result in
`PROGRESS.md`.

## 6. After the milestone (outline only; planned when WardLab has tried scenario 1)

| Part | Builds | For | Rests on |
|---|---|---|---|
| 6 | Results with values; an acknowledgement in the record; a write that tells a person a fact; consequences of a result unseen | Scenario 4 | readings, effects, the knowing and intentions of part 2.5 |
| 7 | A stay that ends when the patient has settled and named things are done; holds on discharge that are visible | Scenario 2 | state; reverses the rest of decision §9; every calibration made again |
| 8 | Emergency journeys where tests follow from the complaint; proposing something for a person to approve, and withdrawing it | Scenario 3 | backgrounds, readings; one propose-and-approve mechanism |
| any time | Reservations that lapse, requests that name a time, a cost to the wrong ward, nursing load readable | Scenario 5 | nothing clinical; `CHANGES_NEEDED` 19.3 |
| later | A fuller background (medicines, allergies, past results) from a generated history; care plans accepted for sign-off and carried out as effects; a patient summary in the standard form | A guideline system such as Carewright | rules 1, 2 and 4 above; part 8's approval mechanism |

The one question a trial of Synthea would answer belongs to the last row: whether a generated
history can be reproduced from a seed and cut down to the adult a hospital admits. It is not
needed before then.

## 7. Not done in this part

Medicines given and their effects, beyond an exposure a step declares; results from the
laboratory with values (a bedside reading such as blood glucose is a reading, and is in);
episode kinds that readings cannot catch, such as a pressure injury, unless H88 finds them
cheap (the mechanism for them is built in H89 either way); discharge by
condition; the other four scenarios; free text beyond one templated note; any agent, any
model; a claim that the simulated harm predicts real harm.

## 8. Open points

- How many dimensions are enough. Too few and every episode looks alike; too many and nothing
  can be sourced. H88 decides.
- Whether the published score's owner allows its table to be reproduced in content (L1).
- Whether intensive-care capacity in the reference hospital can absorb the unplanned moves
  without distorting its other figures.
- How the trial clock's cost grows with the number of observations written. Part 4 measured
  1,707 observable instants a simulated day; vital-sign panels will add to that.

## 9. Entries ready to move

**DECISIONS.md, a new §35 "Part 5: a patient who changes" —**
- [D] Sam, 17 December 2026: the milestone is scenario 1; WardLab builds against it; the other
  scenarios and a guideline-system demonstration follow.
- [D] The eleven rules of §2, as standing rules for clinical modelling.
- [D] Sam, 17 December 2026: questions 1–7 as answered at the top of this plan.
- [D] §9 amended: an episode responds to what is done.
- [D] No clinician's review is a gate; no restricted dataset is downloaded.
- [A] The assumptions H88 records about harm and about any number with no source.

**ASSUMPTIONS.md —** the same [A] entries, numbered from 268.

**CHANGES_NEEDED.md, a new §30 "Asked for by WardLab, 17 December 2026" —** one row for each of
the request's A to G, marked with the part that answers it; scenario 5's items against 19.3.

**PROGRESS.md (new) —** part 5 planned, not started.
