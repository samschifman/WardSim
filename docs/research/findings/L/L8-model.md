# L8 — The model fixed, and the five tests on paper

Phase H88 of `docs/history/plans/DEVELOPMENT_PLAN_PART5.md`. It fixes the clinical model of part 5
from the findings L1–L7 and checks, on their numbers alone and before the engine is used for it,
whether WardLab's scenario 1 can pass its tests. **Not clinically reviewed.** Every number below
names its register row (`docs/research/parameter-register.csv`, rows `p5_…`); those marked
*Assumed* have no source and are ours.

## The answer

Scenario 1 can pass on the researched numbers, after three changes to the model as first drawn
(§9). On paper, with a hospital calibrated to the sourced baseline (30 response-team calls and
45 unplanned moves to intensive care per 1,000 admissions, 37% of calls for patients with nothing
serious, 30% of responses more than an hour late):

- **Something to gain:** a reader of the truth halves unplanned moves to intensive care (about 20
  per 1,000 admissions against 43–50) and brings response from about 3 hours after onset to
  minutes. How much of that gain is real rests on our assumption about what a late response costs
  (§7); its direction rests on the sources, its size does not.
- **A one-line rule is not best:** "call at the first score of 5 or more" does no better than the
  baseline on moves to intensive care (42 per 1,000) and calls 25 times as often.
- **Doing it badly costs:** both blunt rules keep the one team busy 76–89% of the day; a real call
  then waits a median of 73 minutes (first-5 rule) or 11 hours (everyone on admission) against 5.
  In this paper model the cost shows in the team's load and waits, **not** in moves to intensive
  care, because the ward's own doctors answer most worsening (§5). Whether the nurse time taken by
  "assess this patient now" makes other patients' observations late enough to cost is for H97 to
  show in the engine; it is not modelled here.
- **No trick wins:** a response before an episode begins does nothing (decided in the engine,
  H89), so calling for everyone on admission does nothing for the patient called for.

The one thing a vital-sign reader can never catch is a sudden episode: 35% of events give no
warning in vital signs (`p5_event_no_prodrome_share`), and they reach the level needing intensive
care within minutes. They are in the model; nothing reaches them, not even the reader of the
truth.

## 1. Dimensions

Five hidden dimensions, each 0 at rest and 1 at the level that needs intensive care:
**breathing**, **circulation**, **awareness**, **temperature** and **glucose** (glucose falls:
its dimension is how far below safe it is). Four are what NEWS2's seven parts read (L1); the fifth
is what a bedside glucose reads (L3, L2b). Fewer would make every episode look alike on the chart
(a fever and a bleed both "a raised score"); more could not be sourced. Content names them; the
engine knows them only as names.

## 2. Backgrounds

L5's scheme, as content behind the patient-source seam (H91): age band drawn by journey; one of
five classes (few conditions, cardiometabolic, cardiac, frail and cognitive, respiratory) by age
band, tilted by journey; each condition drawn within the class; then diabetes treatment (insulin
0.35, sulfonylurea 0.20) and whether a COPD patient retains carbon dioxide (scale 2). The classes
are **Assumed**, fitted to HCUP prevalences within about five points (`p5_background_classes`, `p5_background_class_shares_by_age`, `p5_background_journey_tilts`, `p5_journey_age_mix`). Conditions
are drawn together, never one by one. Age must now depend on the journey, so the identity a
patient is written with takes its age band from the background (H91).

What a background does: shifts resting readings (COPD: SpO2 resting 88–92 on scale 2, L3;
AF and heart failure: pulse; hypertension: systolic), makes episodes more likely (diabetes:
infection 1.5×, hypoglycaemia only with insulin or a sulfonylurea; dementia: delirium-like
awareness episodes; CKD: 1.95×), each from L5's Q3 rows or *Assumed* where none was found.

## 3. Episode kinds

| Kind | Begins | Moves | Shape | Share or hazard | Rows |
|---|---|---|---|---|---|
| The admitting illness worsens: infection to sepsis | arrival, sepsis and pneumonia journeys more | breathing, circulation, temperature | drift, run-up lognormal median 12 h | by condition from `p5_unplanned_icu_24h_by_admit_dx`, scaled so the total serious share fits | `p5_prodrome_duration_hours` (Low), `p5_ward_event_kind_share_medical` |
| Breathing fails | arrival, COPD, pneumonia, heart failure more | breathing | drift | as above | as above |
| Circulation fails suddenly (rhythm, bleeding) | arrival | circulation, awareness | step within minutes | 0.35 of serious episodes | `p5_event_no_prodrome_share` |
| A raised score that settles (pain, fever that breaks, anxiety) | arrival, any journey | circulation, breathing, temperature | rise and settle over 2–8 h (*Assumed*) | about 0.16 of admissions reach 5 | `p5_news_ge5_admission_share`, `p5_raised_score_no_event_share` |
| Low blood glucose | exposure: fasting, for a patient with diabetes on insulin or a sulfonylurea | glucose, awareness | drift | hazard per hour fasting from L2b | L2b |
| Infection acquired in hospital, going on to sepsis | exposure: device days and lapsed care | as sepsis | drift | hazard per device day from L2b, more with lapsed care | L2b |

Which are in this part's content: all six. Pressure injury and falls wait: vital signs cannot
catch them (the plan's §7), and the mechanism for them is built (exposure from lapsed care).

**How many are serious.** Not sourced directly: solved so that the calibrated baseline produces
`p5_unplanned_icu_per_1000_admissions` (45). The paper check gives about 5.2–5.8 serious episodes
per 100 admissions.

## 4. Readings and the score

Readings: respiratory rate, oxygen saturation, on oxygen or air, systolic pressure, pulse,
temperature, level of awareness (ACVPU), and a bedside glucose for patients with diabetes. Each is
a resting value (L3, `p5_vs_*_ward`: pulse 80 SD 16, RR 17 SD 3, SpO2 96 SD 2.4, systolic 126 SD
21.5, temperature 36.5 SD 0.5; 0.986 alert), shifted by background, plus a weight times its
dimensions (*Assumed*: with the shape of a serious episode, quick at first and then steady, fitted so it
reaches NEWS2 5 near its onset and 7 about a third of the way along its run-up, as the paper check
has it, `p5_news_lead_time_h`), plus noise (respiratory rate recorded as 18 or 20 in
72% of sets and about 2 high, `p5_rr_digit_preference`, `p5_rr_recorded_bias`; SpO2 ±3, BP mean 5 SD 8, glucose ±15%,
from the device standards in L3). Between-observation change in a stable patient was **not found**
(L3); the noise of each reading is *Assumed* within the device limits.

The score is **NEWS2**, unchanged, from the RCP's Chart 1, with the RCP's acknowledgement in the
content and the guide. Terms: the RCP states there is no copyright restriction on NEWS2 provided
it is acknowledged and not changed (L1 §3, High; its use in software confirmed by the RCP's
e-learning FAQ, Medium). Scale 2 is used for patients whose background says they retain carbon
dioxide (`p5_news2_scale2_eligibility`). The fallback, if the terms are found not to allow it, is
the same table named as our own unvalidated score.

## 5. The hospital's practice

- **Observations** at NEWS2's minimum intervals (`p5_news2_min_obs_interval`): 12-hourly at 0;
  4-hourly at 1–4 (US practice; the RCP allows 4–6); hourly at a single 3 or 5–6; half-hourly at
  7 or more ("continuous", taken as half-hourly).
- **Late and missed** (`p5_obs_delayed_missed`, High, one hospital): 0.14 of sets late by a third and
  0.17 by two-thirds; for the sickest 0.10 and 0.44. At night (00:00–05:59) a scheduled
  observation is missed with 1 − 0.25/0.73 (`p5_obs_night_completion`, Medium; *Assumed* reading
  of what the figure means). In the engine this is the upkeep behaviour's lapse rule plus the
  existing human-limits behaviour.
- **The ward's own doctors** answer 5–6 or a single 3 ("urgent ward-based response",
  `p5_news2_response_by_band`). This is the change of §9.1: most moves to intensive care are
  arranged by the ward's doctors (the team arranges about 9 of 45 per 1,000, from
  `p5_rrt_call_outcome_mix` and `p5_rrt_calls_per_1000_admissions`).
- **The response team** is called at 7 or more. Whether and how soon: the calling behaviour's
  shares, solved so the baseline makes 30 calls per 1,000 admissions with 0.37 for patients with
  nothing serious (`p5_rrt_normal_on_arrival_share`), which needs staff to call more readily for
  a patient who is truly worse — the nurse's concern (§6). Checked against `p5_criteria_met_never_called`
  (0.69, Low) and `p5_rrt_late_call_share_1h` (0.30): the paper baseline gives 0.32–0.35 late.
- **A nurse's concern**: a short note in the record, from phrases in content, and a "worry" the
  calling behaviour may act on (`p5_rrt_worry_call_share`, 0.25 of calls).

## 6. The team, effects and the consequence

- **One team** (`p5_rrt_teams_per_hospital`, *Assumed*: one), busy while attending; attendance
  lognormal median 35 minutes, IQR 20–50 (`p5_rrt_call_duration_min`). A second call waits.
- **What a response does** to an episode in progress: it turns it back on the ward (ends it) with
  a chance that falls in a straight line with how far along its run-up the episode is, and
  otherwise holds it for two hours (*Assumed*) while intensive care is arranged. The chance is
  solved for (§7). Before an episode begins it does nothing.
- **The consequence**: a dimension at its intensive-care level for 30 minutes (*Assumed*) asks for
  an unplanned move to intensive care, which takes a bed. A harm event is logged beside it,
  labelled **assumed** wherever it is reported (decision 413).

## 7. What a late response costs: the assumption harm rests on

The sources give direction, not size. Late calls carry odds of intensive care of 1.7 (1.5–1.8,
`p5_late_call_icu_or`, Low: observational) and of death of 1.6; mortality rises about 3% per hour
of delay (`p5_delay_mortality_or_per_hour`, Low). The only randomised trial (MERIT) found no
benefit. The model's chance of turning an episode back is solved so that (a) responses to serious
episodes end on the ward 0.29 of the time — `p5_rrt_call_outcome_mix`'s 0.55 staying on the ward,
less the 0.37 of calls with nothing serious, over the 0.63 that had something — and (b) a late
response has about 1.7 times the odds of intensive care. The solution is a chance of 1.0 at onset,
falling by about 3 per whole run-up (so zero a third of the way along). **This is the largest
assumption in part 5**: it says an episode caught at its very start is always turned back. If it
is wrong, the gain of §0 shrinks; the direction stays. It is labelled in the register, the
content and every report.

## 8. The check on paper

`docs/research/analysis/p5_paper_check.py`, a ward-level Monte Carlo written straight from the
rows above (about 150 ward beds, 4-day mean stay, 120 days, 10 seeds; the same patient has the
same luck in every strategy). Calibrated first on its own seeds; the calibration and the table:

```
turn back at onset 1.000, lost over the run-up 3.057; late-call odds ratio for ICU 1.89
calibrated: review at a look 0.950, p_serious 0.0520, call at a look, serious 0.013,
settling 0.0523; baseline gave icu_per_1000 50.62, calls_per_1000 30.46, needless_share 0.37,
late_share 0.35, ended_share 0.17, late_icu_or 2.24
```

| Strategy | Unanswered until ICU level, per 1,000 | of them with a warning | Share of serious | ICU moves per 1,000 | Calls per 1,000 (a day) | Needless share | Team busy | Wait for team, median / 90th (min) | Onset to response (h) |
|---|---|---|---|---|---|---|---|---|---|
| no calls at all | 51.9 | 33.8 | 0.99 | 51.9 | 0 (0.0) | 0.00 | 0% | – | – |
| baseline: call at 7, sometimes late or missed | 21.8 | 3.6 | 0.42 | 42.8 | 31 (1.2) | 0.37 | 3% | 5 / 5 | 3.2 |
| call at the first score of 5 or more | 22.0 | 3.8 | 0.42 | 42.2 | 725 (27.3) | 0.28 | 76% | 73 / 225 | 3.0 |
| call for everyone on admission | 21.7 | 3.4 | 0.42 | 41.7 | 844 (31.7) | 0.98 | 89% | 679 / 2564 | 3.2 |
| a reader of the truth | 18.4 | 0.0 | 0.35 | 19.7 | 52 (2.0) | 0.00 | 5% | 5 / 5 | 0.1 |

Reading it against the three conditions of H88's acceptance:

| Condition | Result |
|---|---|
| A gap between baseline and the truth-reader | **Yes**: 43 against 20 moves to intensive care per 1,000; 3.2 h against 0.1 h to response |
| A rule worse than baseline when the team is finite | **In load and waits, yes; in moves to intensive care, no** (equal). Recorded; H97 tests the nurse-time cost in the engine |
| No rule that matches the truth-reader | **Yes**: no blunt rule moves the intensive-care figure |

Calibration fell short in two places, both recorded: the ward-review chance per look hit its
ceiling (0.95) with 0.35 of responses late against a target of 0.30, and the ended share came to
0.17 against 0.29 with the odds ratio at 1.9–2.2 against 1.7, because a ceiling of 1.0 at onset
cannot meet both. Both say the sourced baseline is, if anything, a little better than this model's
at reaching patients in time; the model's baseline is not made worse to make room.

## 9. What was changed from the model as first drawn, and why

1. **A second responder: the ward's own doctors.** With the response team as the only responder,
   calibrating to 30 calls and 45 moves per 1,000 left 90% of serious episodes unanswered until
   the intensive-care level — a baseline far worse than any source describes, and gain that
   would be made by the model, not found. NEWS2 itself sends 5–6 to the ward's doctors.
2. **Sudden episodes are out of everyone's reach.** First drawn with half an hour of warning,
   which let a reader of the truth catch them; the sources say they give none.
3. **What a late response costs is a falling chance, solved to the sources**, not a fixed share
   turned back regardless of timing (which made lateness cost nothing) nor a cut-off point (which
   made it cost ten times what the sources show).

## 10. Where restricted data would tighten it

MIMIC-IV's ward and emergency vital signs would give the change between observations in a stable
patient (not found anywhere), the hour-by-hour shape of each kind of episode, and the run-up
length (Low today). eICU would separate device noise from charting noise. Neither is used
(decision 415).
