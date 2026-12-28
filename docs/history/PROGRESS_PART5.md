# Progress, part 5

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H86 | done | `99afa7a` |
| H87 | done | `99afa7a` |
| H88 | done, three changes to the model (L8 §9) | `99afa7a` |
| H89 | done | `5f12fed` |
| H90 | done | `5f12fed` (engine), content with H93–H95 |
| H91 | done | `5f12fed` (engine), content with H93–H95 |
| H92 | done | `5f12fed` |
| H93 | done | `e2c97a3` |
| H94 | done | `e2c97a3` |
| H95 | done | `e2c97a3` |
| H96 | done | H96–H98 commit |
| H97 | done; run headless, not through the trial runner (decision 429) | H96–H98 commit |
| H98 | done | H96–H98 commit |

## H86 — Start, and the research protocol

- Branch `part-5-clinical-course` cut from `main` at `04127cd` (release 0.9.1, PR #6). `git
  branch -a --no-merged main` listed nothing.
- The plan moved from `working/clinical-course/PLAN.md` (left in place) to
  `docs/history/plans/DEVELOPMENT_PLAN_PART5.md`, its header now that of the current plan.
- Numbers checked against the files: `DECISIONS.md` ended at §34 and decision 410, so part 5 is
  §35 from **411**; `ASSUMPTIONS.md` ended at 267, so part 5's rows start at **268**;
  `CHANGES_NEEDED.md` ended at §29, so part 5 is **§30**. All as the plan said.
- Entered: decisions 411–415 (§35); `CHANGES_NEEDED.md` §30 (A–G and scenario 5 against 19.3).
  The plan's §9 lists one **[A]** entry, "the assumptions H88 records about harm and about any
  number with no source": there were none to enter at H86, so they are entered in H88 as
  decisions from 416 and assumptions from 268.
- `CLAUDE.md` names part 5 as the current plan (the edit was accepted).
- The research protocol: `docs/research/findings/L/L0-protocol.md`.

**Acceptance.** The branch exists: yes. The protocol lists every question in H87: yes, track by
track, with the form of a finding and the independent check. `make ci`: run once before the
H86–H88 commit (below, in H88).

## H87 — Research

Eight tracks run in parallel by subagents, each a finding under `docs/research/findings/L/`:
L1 early-warning scores, L2 how ward patients get worse, L2b trouble that begins in hospital, L3
readings, L4 response teams, L5 backgrounds, L6 the record, L7 how others model it. Desk research
only; no software installed or run for it, no dataset downloaded. Each number was checked by a
subagent that did not find it (`L9-independent-check.md`): 215 rows, 194 yes, 20 partly, 1 no
(the night call ratio, corrected from 0.83 to 0.76), none unopened. 211 rows joined
`docs/research/parameter-register.csv`, appended without touching an existing row.

**Acceptance.** Each track has a finding: yes. Every number has a source, a range and a
confidence: yes, in each row. Codes verified, not written: L6's every code was looked up on
`tx.fhir.org/r4` with its display recorded; the templates' codes are checked again by
`verify-codes` (H98). What could not be found is listed: each finding's "Not found".

What matters most of what was found: NEWS2 may be reproduced unchanged with acknowledgement (L1);
a single NEWS2 of 5 or more is followed by an event only 2–10% of the time (L1); 35% of events give
no warning in vital signs (L2); 31% of observation sets are late and only 25% of night
observations are taken (L3); about 30 team calls per 1,000 admissions, 37% for patients with
nothing serious (L4); long-term conditions drawn from five classes fitted to HCUP (L5, Assumed);
no forward chance that an infection acquired in hospital goes on to sepsis (L2b, not found).

## H88 — The model fixed, and the five tests on paper

`docs/research/findings/L/L8-model.md`, with the check `docs/research/analysis/p5_paper_check.py`.
Three changes to the model as first drawn, each a decision: a second responder, the ward's own
doctors (418); sudden episodes beyond everyone's reach (421); what a late response costs, a
falling chance solved to two sourced figures (419). Assumptions entered as decisions 416–428 and
`ASSUMPTIONS.md` 268–280.

**Acceptance**, on paper: a gap between baseline and the truth-reader, **yes** (about 43 against
20 unplanned moves to intensive care per 1,000 admissions); a rule worse than baseline with a
finite team, **in team load and waits yes, in moves to intensive care no** (equal; recorded,
decision 427, for H97 to test in the engine); no rule matching the truth-reader, **yes**.

## H89–H92 — State, readings, backgrounds, effects (engine)

Built: `wardsim_world/state.py` (dimensions, episodes, shapes as straight lines between points,
worked out when asked; exposures with a per-patient threshold drawn once; effects that hold or
end, an end that may not take with a chance falling along the episode; consequences that ask for
a service and draw what it needs), `readings.py` (a panel by named draw; scores as content's table
with conditional parts), `practice.py` (the calling rule on a score, a lower rung for the ward's
doctors, a nurse's concern, intervals by score), a `patient_source` plug-in with its contract
(`DrawnBackground`), an upkeep decision to miss a due outright, and a demand answered only where
the patient lies (`here_only`). Every field added to an entity is quiet; shipped runs are
byte-identical (`content/tests/test_runs_unchanged.py`, run after the change).

**Acceptance.**
- H89 (`engine/wardsim_world/tests/test_state.py`): same state at every moment in two processes;
  at rest without an episode; asking does not change it; the same exposure begins the same
  episode at the same moment and less begins it later or never; a run with none of it on writes
  nothing of it. All pass.
- H90 (`content/tests/test_clinical.py`): NEWS2 gives every band of RCP Chart 1 its points (48
  edges) and scale 2 its points (14); the score names its source and terms. All pass. Every
  resource the templates write parses and uses codes from L6: checked by `verify-codes` in H98.
  Nothing of the truth beyond what was measured is written: the templates read only
  `{reading:…}`, `{score}` and the patient's background conditions.
- H91: two patients with the same readings score differently where NEWS2 says (scale 2); the
  default source comes within 0.08 of six of L5's shares by reason for admission; conditions are
  drawn together (hypertension commoner with diabetes); a second source can replace it (the plug-in
  contract, `engine/wardsim_plugins`). All pass. Background and exposure together making an
  episode likelier than either alone is by construction (`needs_any_background`), tested in H95's
  content run.
- H92 (`engine/wardsim_world/tests/test_effects.py`): an effect before onset changes nothing; a
  hold lasts its time and no longer; with one responder and two calls the second waits; a patient
  left past the level is moved and takes a place. All pass.

## H93 — The hospital's own practice, visible

The clinical wards (`community-200-clinical`) measure by NEWS2 at intervals by score, ask the
team's own doctors at 5 or a single 3, call the response team at 7, and may be concerned short of
the rule; each panel, score, review asked, call, attendance and note is written as it happens
(standard FHIR, codes from L6, all verified by `verify-codes` on 18 December 2026: 67 codes, none
missing). The rule is published in `docs/guides/SCENARIO_1.md`.

**Acceptance.** An agent reading only the record can tell the last panel and score, whether a call
was made, and whether the team came (`test_practice.py::test_an_agent_reading_only_the_record…`):
passes. The guide states the rule and a test runs its worked example against each ward's content
(`content/tests/test_scenario_1_guide.py`): passes. With L3's and L4's rates the baseline's late
and missed calls fall within their published ranges: calls 19–43 per 1,000 ward admissions (15–60),
needless share 0.29–0.80, observations missed 23–24% (H95's figures).

## H94 — The agent's new request

`assessment`, a service each clinical ward offers for its own patients only (`here_only`): a set
of observations by the ward's nurse, written like any other. Documented in the agent guide and
`SCENARIO_1.md`, whose request examples a test checks against the content.

**Acceptance** (`engine/wardsim_world/tests/test_practice.py`): the request produces a panel
sooner than the due would have (within 15 minutes, against six-hourly): passes. It costs the
nurse's time that other work then waits for; asked for every patient every hour, the ward's own
observations come later, by about 2.7 minutes on average (797 s against 638 s) — real and modest,
because a ward's own observations are the more urgent and go first: passes (the check asks for
more than a minute). A refusal is logged (`declined`, naming the step): passes; **it is not
written to the Task** (CHANGES_NEEDED 30.6).

Found by these tests and fixed in the engine (in `5f12fed`): a clinical field stored from a
stale copy of the patient undid observations brought forward; dues begun for a look at a patient
as for a new stay stopped the patient's own.

## H95 — Content, and a set-up for showing it

Packages: `community-200-clinical` (hospital), `community-adults-clinical` (population),
`clinical` (behaviour), and the demonstration population
`community-adults-clinical-demonstration` (`demonstration: true`: a quarter more arrivals, three
times the serious episodes, half again the raises that settle). Run manifests
`hospital-two-weeks-clinical` and `hospital-week-clinical-demonstration`. Episodes of each of the
three beginnings: from what the patient came with (four kinds of worsening, a raise that
settles), from background meeting an exposure (low blood glucose in a patient on insulin or a
sulfonylurea fasting for an operation), from care (an infection acquired on the ward, and after
care lapsed). Content generated by `working/clinical-course/gen_clinical.py` (gitignored) and
committed as files.

**Acceptance.**
- Shipped runs byte-identical: `content/tests/test_runs_unchanged.py` passes, no digest changed.
- The calibrated set-up within the ranges of L2 and L4 over three seeds of 14 days, per 1,000
  ward admissions: unplanned moves to intensive care 38.8, 37.7, 39.5 (range 20–49); team calls
  43.1, 18.9, 27.7 (15–60); also NEWS2 of 7+ 2.1–5.5% of sets, 5–6 3.2–4.9% (short of about 6%),
  needless calls 0.30, 0.80, 0.29 (0.37), observations missed 23–24%. A slow test keeps the first
  two in range (`test_the_calibrated_set_up_lands_in_the_sourced_ranges_over_the_seeds`).
- The demonstration set-up is refused by the judge as a basis for a claim about a real hospital
  (`judge/tests/test_demonstration.py`): against a standard it is refused; a paired judgement says
  it is a demonstration and that the model is not clinically reviewed. One demonstration week: 19
  unplanned moves to intensive care and 25 team calls among 163 ward admissions.
- Background and exposure together: low blood glucose begins only for a patient with diabetes on
  insulin or a sulfonylurea who fasts (`needs_any_background` with the `fasting` exposure); 1–3
  such episodes a fortnight in the calibrated set-up.

Calibration as first done (before the two fixes): the turn-back was solved again on the engine
(`rescue-chance-lost` 1.3; the paper's 3.06 assumed responses a quarter of the way along); a
serious episode's shape rises early (NEWS2 5 near onset, 7 a third along, as the paper had it).

## H96 — The judge's measures, with the cases behind them

`judge/wardsim_judge/scenario1.py`, with what it needs to know of the hospital as data in
`judge/scenarios/scenario-1.yaml` (kept out of `judge/measures/`, so the judge's existing measure
definitions — and the identity of every judgement made with them — are unchanged). Ten measures:
ward admissions; serious episodes; time from the first sign (the first NEWS2 of 5 or more once a
serious episode has begun) to the first response that acted on the patient; unplanned moves to
intensive care; harm (assumed, labelled); calls for the response team (by staff or by anything
attached); needless calls (no serious episode begun); the team's busy time; looks asked for; nurse
time they took. A command, `wardsim-judge scenario-1 --baseline <index> [--run <index>] --out
<json>`, reports the mean over seeds, every seed's cases, and for a pair the cases that differ
seed by seed, with the notes (not clinically reviewed; harm rests on decision 419; demonstration).

**Acceptance** (`judge/tests/test_scenario1.py`). Each measure agrees with a hand count on a small
log written by hand: passes. A comparison lists the cases that differ between the arms: passes.
The report says which figures rest on an assumed harm: passes. A measure that cannot be computed
is reported missing, with its reason, never left out: passes. Checked also on a real log (one
demonstration run): the entity fields the measures read are those the world writes.

## H97 — The five tests, shown by scripts

Five scripts (`scripts/levers/s1_*.py`, plain rules, no model, an agent's writes only) and a
baseline, on the demonstration set-up, five seeds, a week measured after a three-day warm-up, run
headless with `wardsim run set` (`scripts/levers/run_scenario1.sh`) and judged with
`wardsim-judge scenario-1`. Every figure and its reading: `docs/findings/scenario1/results.md`.

**Acceptance.**
- The truth-reader beats the baseline: **yes** — unplanned moves to intensive care 41 against 86
  per 1,000 ward admissions, assumed harm 0 against 5.4, response in 0.45 h against 3.3 h, each
  shown over the seeds.
- The two blunt rules do no better than the baseline, or worse: **yes on outcome** — "call at the
  first 5" 67 and "call for everyone" 79 against 86, neither shown — and **worse in cost**: 7 and
  14 times the calls, the team busy 70 and 143 hours of 168. "Ask a look at everyone hourly"
  likewise (59, not shown; 1,424 nurse-hours).
- The record-reader lands between baseline and truth-reader: **yes** — 64, shown better than the
  baseline, short of 41; at 11 times the calls.
- No script wins by acting before there is anything to act on: **yes** — calling everyone on
  admission is not shown to change moves to intensive care.

Not as the plan said: the scripts were run through `wardsim run set`, as the lever audit was, not
through the trial runner against a stack of its own (decision 429). Two engine bugs found and fixed
before these runs (a review of a patient who had left the ward stopped the run; an agent's look
was never answered): `results.md` says which.

## H98 — Documents, release, review

`docs/ARCHITECTURE.md` §18 (the clinical model; §6.4 and §8's plug-in table amended in place, no
section renumbered); the agent guide's request section points to scenario 1; a guide page,
`docs/guides/SCENARIO_1.md` (what may be read, done and known; the calling rule and a worked
example a test runs); `docs/README.md` indexes it and the plan. Release **0.10.0** in every package,
the API, the UI, the chart, the sample and the OpenAPI reference; the changelog's entry. The review:
`docs/history/reviews/REVIEW_PART5.md`. Every guide page and judgement of the clinical model says
it is not clinically reviewed.

**Acceptance.** `make ci` green: run before the commit (below). The guide builds: `make ig`, SUSHI
3.21.1, 0 errors, 1 warning (not compared with before part 5), nothing generated changed. Every
acceptance above has its result here: yes.

## After H98 — the outside review's fixes (decision 431)

Another model reviewed the four commits. Thirteen findings, each confirmed in the code and fixed:
in the engine, a consequence's deadline reckoned afresh on every change (`state.py` `_when`), an
occurrence added during an exposure stopping it (`exposed`), the missed share applied to every due
(`upkeep.py`: observations only), a look's panel written twice (`world.py`), harm not logged beside
an unplanned move (`StateConsequence.also_is`, content); in the judge
(`wardsim_judge/scenario1.py`), moves to intensive care counted at the need, warm-up episodes
unseen, early responses dropping a patient from the timing, episodes collapsed per patient, staff
time by completion, pairs unchecked, the definition not in the wheel (moved to
`wardsim_judge/scenarios/`); the runner script's exit status.

**Acceptance.** A regression test for each (`test_state.py`, `test_effects.py`,
`test_practice.py`, `content/tests/test_clinical.py`, `judge/tests/test_scenario1.py`); the wheel
built and holds `wardsim_judge/scenarios/scenario-1.yaml`; shipped runs unchanged. The calibrated
set-up, 3 seeds of 14 days: moves to intensive care 34.5, 41.8, 39.7 per 1,000 (range 20–49),
calls 73, 38, 36 (15–60): in range. H97 run again (`results.md`): tests 1, 3 (by distance to the
truth-reader), 4 (time only) and 5 as before; **test 2 is no longer shown at five seeds**
(record-reader −12.7 ± 20.0 moves per 1,000). `make ci` green before the commit.

## After the first review's fixes — the second outside review (decision 432)

Eleven findings (`working/part5-code-review/FINDINGS.md`); eight held and were fixed: effect draws
named by kind, not list place (`state.py`); a consequence between units waits for a unit, and one
for a patient already there asks for nothing (`state.py`, `world.py`); a review clears only the
review (`practice.py`); whole-number scores written as integers (`readings.py`); repeats refused
(`wardsim_judge/scenario1.py`); rates over the ward's patients only (same); misspelt clinical names
and a consequence's draws checked by the loader (`loader.py`). Three did not hold (1, 2, 8; reasons
in decision 432 and `REVIEW_PART5.md` §10); finding 2's fix was tried and reverted.

**Acceptance.** A regression test for each fix (`test_effects.py`, `test_practice.py`,
`content/tests/test_clinical.py`, `judge/tests/test_scenario1.py`); shipped runs unchanged. The
calibrated set-up, 3 seeds of 14 days: moves to intensive care 43.1, 49.6, 31.5 per 1,000 (20–49),
calls 99, 38, 16 (15–60): means in range. H97 run again (`results.md`, `working/scenario1-review3`):
**test 2 shown** (−14.9 ± 10.9); tests 1, 3 (by distance), 4 (time only) and 5 as before. `make ci`
green before the commit.

