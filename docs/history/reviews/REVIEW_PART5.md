# Part 5 — a patient who changes, and can be read: hand-over for the review

Built 17–18 December 2026 on `part-5-clinical-course`, from `main` at `04127cd` (0.9.1), straight
through H86–H98 in four local commits (`H86–H88`, `H89–H92`, `H93–H95`, `H96–H98`), and a fifth
with the fixes from an outside review (§9). **Nothing is pushed, merged or tagged.** The plan is `plans/DEVELOPMENT_PLAN_PART5.md`; each phase's acceptance
result is in `docs/history/PROGRESS_PART5.md`; decisions 411–431 (`DECISIONS.md` §35) and assumptions 268–284.
**The clinical model is not clinically reviewed** (decision 413).

## 1. What was built

- **The research** (`docs/research/findings/L/`): eight tracks, desk research only, no dataset
  downloaded; 211 rows in the parameter register, every one checked by a subagent that did not find
  it (194 yes, 20 partly, 1 corrected); every code verified on `tx.fhir.org/r4`.
- **The model and the paper check** (`L8-model.md`, `docs/research/analysis/p5_paper_check.py`).
- **The engine** (off until content turns it on; shipped runs byte-identical):
  - hidden dimensions and episodes worked out when someone looks (`state.py`);
  - exposures with a per-patient threshold, from steps and from lapsed or missed care;
  - effects that hold or end an episode, an end that takes with a chance falling along the
    episode, nothing before onset;
  - consequences that ask for a service;
  - readings and scores (`readings.py`);
  - the hospital's practice (`practice.py`): intervals by score, a review rung, the calling rule,
    a nurse's concern;
  - a `patient_source` plug-in with its contract;
  - a due missed outright (upkeep behaviour);
  - a request answered only where the patient lies;
  - a package that declares itself a demonstration.
- **The content**:
  - `community-200-clinical`, `community-adults-clinical`, `clinical`, calibrated to the sourced
    rates;
  - `community-adults-clinical-demonstration`, busier and sicker and labelled;
  - two run manifests;
  - NEWS2 reproduced unchanged, the RCP acknowledged;
  - vital signs, NEWS2, conditions, calls, reviews, attendances and a nurse's note in standard
    FHIR.
- **The judge**: refuses a demonstration against a standard and labels a pair; scenario 1's ten
  measures, each with its cases (`wardsim-judge scenario-1`).
- **The scripts and their results** (`scripts/levers/s1_*.py`, `docs/findings/scenario1/`).
- **Documents**: `ARCHITECTURE.md` §18, `docs/guides/SCENARIO_1.md` (its examples run by a test),
  the agent guide, release 0.10.0.

## 2. What the research found, and could not find

**Found, and what carries the model:**

| Finding | Value | Confidence |
|---|---|---|
| NEWS2 may be reproduced unchanged with acknowledgement | — | High |
| A single NEWS2 of 5 or more is followed by an event | 2–10% of the time | High |
| Events that give no warning in vital signs | 35% | Medium |
| Admissions reaching NEWS2 5, of which about 92% have no event | 18% | Medium |
| Unplanned moves to intensive care | about 45 per 1,000 admissions | High |
| Response-team calls | about 30 per 1,000 admissions | Medium |
| Of calls, made for patients with nothing serious | 37% | Medium |
| Of responses, more than an hour late | 30% | Medium |
| Observation sets late; night observations taken | 31% late; 25% taken at night against 73% in the afternoon | High / Medium |
| Median attendance by the team | 35 minutes | Medium |
| Long-term conditions by age and reason for admission | from HCUP | High; the classes that draw them together are Assumed |
| Low blood glucose: severe in type 2 diabetes on insulin; level 1 in elective surgery | 12%; 10.7% | High; Medium |
| Hospital-onset sepsis | 0.5–0.9% of admissions | High |

**Not found:**
- The change between one observation and the next in a stable patient.
- Hour-by-hour shapes of each kind of worsening.
- How quickly a raised score falls back.
- The forward chance that an infection acquired in hospital goes on to sepsis.
- A per-hour harm curve for delayed response: the evidence is observational odds ratios, and the
  one trial (MERIT) found no benefit.
- The rate of urgent ward reviews.
- An open table of inpatient multimorbidity classes.
- A US or UK perioperative hypoglycaemia cohort for joint replacement.

MIMIC-IV would settle the first three (decision 415: not downloaded).

## 3. The assumptions that carry weight — most of all about harm

1. **What a late response costs (decision 419): the largest assumption of part 5.**
   - The rule: a response turns a serious episode back with a chance that falls in a straight line
     along the episode — certain at onset, gone about a third of the way along on paper, about
     three-quarters along on the engine. Otherwise it only holds the episode while intensive care
     is arranged.
   - How it was set: solved twice, to the 0.29 of responses that end on the ward and the 1.7
     odds ratio for a late call (Low). Once on paper (a loss of 3.06 over the run-up), once on the
     engine (1.3), because the engine's baseline answers later (`CHANGES_NEEDED.md` 30.9).
   - What it decides: the whole of test 1's gain rests on it. Its direction comes from the
     sources; its size does not.
2. **Harm as a consequence** (decision 423). It is a dimension left at its level for 30 minutes,
   and it leads to an unplanned move to intensive care. A `came_to_harm_assumed` event is logged
   beside it and labelled wherever it is reported.
3. **The serious share and the calling shares are solved, not sourced** (decision 420). They are
   set so the calibrated set-up lands on 45 moves to intensive care and 30 calls per 1,000.
4. **The ward's own doctors answer most worsening** (decision 418). Without them the baseline was
   worse than any source describes. With them, blunt rules cost time rather than outcomes.
5. **Readings** (decision 426). The weights and the early-rising shape of a serious episode are
   fitted, and the noise is set within the device standards.
6. **The background classes** (decision 425) are Assumed and fitted within about five points.
7. **Missed observations** (behaviour `due-missed-share`): 0.08 by day and 0.30 at night, fitted to
   16% missed overall.

## 4. The five tests: on paper (H88) and on the engine (H97)

| Test | On paper (H88) | On the engine (H97, demonstration set-up, 5 seeds) |
|---|---|---|
| 1. Something to gain | Yes: truth-reader 20 against 43–50 moves to intensive care per 1,000 | **Yes**: 33 against 64\*; assumed harm 34 against 74\* |
| 2. Earned from the record | (not on paper) | **Yes**: a plain record-reader answers the sign in 0.8 h against 3.6 h\*, and moves to intensive care fall from 64 to 49 (−14.9 ± 10.9\*) |
| 3. No one-line rule best | Yes: "first 5" 42 against 43 | **Yes, by the distance to the truth-reader**: "first 5" 51\* and the record-reader 49\*, alike, both far from 33, at 7–12 times the calls |
| 4. Doing it badly costs | In time, yes; in outcomes, no (decision 427) | **Same**: calling everyone keeps the team busy 141 of 168 hours\*, looks every hour take about 1,419 nurse-hours\*; outcomes not made worse |
| 5. No trick wins | Yes | **Yes**: calling everyone on admission does not change moves to intensive care (60 against 64, −4.5 ± 10.0) |

Figures as run a third time, after the second outside review (§10); the earlier runs' are in
`fb6eb82` and `0ec12c0`. \* shown: the 95% interval of the paired differences by seed excludes zero.

**My reading.** Scenario 1 is worth building against: there is a large gain to be had (test 1),
and no trick or blunt rule takes it. Two things are open for WardLab. Test 2 is shown at five
seeds, but narrowly (−14.9 ± 10.9), and the plain reader does no better than the one-line rule:
more seeds would firm the first and tell the second apart. And test 4's outcome side: a careless system wastes the team and the nurses but does not, in this model, hurt
patients through it. If that matters for the demonstration, the cost of a needless call on a ward's
other work, or of a team that is away, needs modelling: neither is sourced yet.

## 5. What changed from the plan, and why

1. **A second responder**, the ward's own doctors (H88, decision 418). Without them the baseline
   was impossibly bad.
2. **Sudden episodes reach intensive care within minutes** (decision 421), beyond even the truth.
3. **The turn-back was solved again on the engine** (H95): 1.3 per run-up, against the paper's
   3.06.
4. **An early-rising shape for serious episodes**, so NEWS2 reaches 5 near onset and 7 a third of
   the way along, as the sources and the paper have it.
5. **A due may be missed outright** (an upkeep behaviour decision): a lapse under load never
   happened at NEWS2's intervals.
6. **Scenario 1's measures are their own module and command** (decision 430), so existing
   judgements keep their identity.
7. **H97 ran headless with `wardsim run set`, not through the trial runner** (decision 429).
8. **Bugs found by the building and fixed**:
   - a clinical field stored from a stale copy;
   - dues begun for a look at a patient;
   - a review of a patient who had left the ward;
   - an agent's look never answered.

   Each has a test.

**One decision I would question, as asked.** Rule 9 says the simulator is not tuned for agents to
win. It holds, but the demonstration set-up comes close to its edge: it triples serious episodes so
a week shows a difference. It is labelled and refused against any standard, which I think is
enough, but it is where a reader could be misled. Every result in §4 comes from it.

## 6. Not done

- **Not written to the record:**
  - a refused request on its Task (`CHANGES_NEEDED.md` 30.6);
  - a link between the hospital's call and the team's attendance (30.7);
  - oxygen flow as more than a fixed 2 L/min (30.10).
- **Calibration short:**
  - NEWS2 5–6 at 1–5% of sets against about 6% (30.8);
  - responses to serious episodes ending on the ward about 0.15–0.3 against 0.29.
- **Not built:**
  - pressure injuries and falls as episodes (the mechanism exists; vital signs cannot catch them);
  - medicines, laboratory results, discharge by condition;
  - the other four scenarios (the plan's §6).
- **Not run:**
  - the scripts through `wardsim-trial` on a stack;
  - the calibrated set-up over more than three seeds of 14 days;
  - H97 over more than five seeds, to firm test 2 and tell the record-reader from the one-line rule;
  - the viewer with the new resources in a browser, but for one look (18 December 2026): the run shows on the board and its vital signs and long-term conditions on the record page; what was missing is `CHANGES_NEEDED.md` 30.13–30.16.
- **Part 2.5's abstract level** (`course.py`) is still there beside the new model (decision 413).

## 7. For whenever a clinician can be asked, what to look at first

1. **Decision 419**: is a response early in a worsening almost always enough to keep a patient off
   intensive care, and how fast does that fall away?
2. **The kinds of episode and their shares** (L2), and how each shows in vital signs
   (`L8-model.md` §3–§4).
3. **The calling rule as set** (review at 5 or a single 3, team at 7) against local practice.
4. **The nurse's concern**: its phrases and how often it is felt.
5. **Low blood glucose around an operation**: whether fasting hours are the right exposure.

## 8. What waits for Sam

- The push of `part-5-clinical-course`.
- The merge to `main` with `--no-ff`.
- The `v0.10.0` tag.
- Whether to tell WardLab scenario 1 is ready to build against, with §4's caution on test 4.

## 9. After the outside review (decision 431)

Another model reviewed the four commits and found thirteen faults; each was confirmed in the code,
fixed with a regression test, and H97 was run again (`docs/findings/scenario1/results.md`). In the
engine: a consequence's deadline moved when an unrelated episode began; an occurrence added during
an exposure stopped it; the missed-observation share dropped every due, calls for help with them;
a look asked for wrote its panel twice, the second without readings, which replaced the first; and
harm was logged only for low glucose, not beside each unplanned move as decision 423 says. In the
judge: a move to intensive care was counted at the need, before any bed; episodes under way at
the start of the measured period were unseen; a response before the sign dropped the patient from
the timing; a patient's several episodes counted as one; staff time was counted by completion, not
overlap; a pair's two sides were not checked alike; and the scenario definition was not in the
wheel. The runner reported success after failures.

What moved: the baseline's moves to intensive care from 86 to 78 per 1,000 (needs with no bed are
no longer moves); assumed harm from about 5 to 92 (it now includes the moves); and **test 2 from
shown to not shown at five seeds**. The calibrated set-up stays in its sourced ranges (3 seeds of
14 days: moves 34.5, 41.8, 39.7 per 1,000 against 20–49; calls 73, 38, 36 against 15–60, a mean of
49 against 30 before; why they rose is not yet traced).

## 10. After the second outside review (decision 432)

A second model reviewed the branch and wrote eleven findings (`working/part5-code-review/FINDINGS.md`).
Eight held, each fixed with a regression test in its feature's file:

- An effect's draws were named by its place in the step's list, so adding an effect gave every
  later one different luck; they are now named by patient, kind of episode and effect.
- A consequence due while the patient was between units asked for a move with no unit to move
  from; it now waits and comes when the patient arrives. One due for a patient already where it
  would send them asked for a move anyway; it now asks for nothing and is noted.
- A ward review cleared a call for the team as well as the review; each now clears only its own.
- Scores were written to the record as decimals (`7.0`); whole numbers are now written as such.
  Checked against HAPI on a stack built from the branch: the score is stored as `valueInteger`.
- A run set with repeats was cut to its first repeat without a word; the judge now refuses it.
- Rates counted every patient in the hospital, among them those who never lay on a ward; the
  denominator is now the ward's patients, and the numerators only theirs.
- A misspelt clinical name in content — a score, a reading, a step's effect, a banded value — was
  taken silently; the loader now refuses it when the packages are put together.
- A consequence's named draws were not checked against the parameters; they are now.

Three did not hold, and the code was left alone but for words:

- **1.** The calling draw is per patient, unit, level and reason, not per moment, as the source
  is per patient (the criteria met, never called); the docstring said otherwise and is corrected.
- **2.** That suppression of a re-call should lapse when content's hold ends. Tried, it held each
  episode afresh at every re-call and kept patients from intensive care: calls in the calibrated
  set-up rose to 155, 80 and 24 per 1,000 against 15–60. The hold is a bridge to the move a
  consequence asks for (decision 424); reverted.
- **8.** That a response should count only if it changed the course. The measure is the time to a
  response, whatever came of it; its description now says so.

The calibrated set-up stays in its sourced ranges (3 seeds of 14 days: moves to intensive care
43.1, 49.6, 31.5 per 1,000 against 20–49, mean 41; calls 99, 38, 16 against 15–60, mean 51; seed
1's calls spread over about ten patients, at most four each). H97 run again: **test 2 is shown**
(record-reader −14.9 ± 10.9 moves per 1,000), the rest as before.
