# Progress, part 5

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H86 | done | H86–H88 commit |
| H87 | done | H86–H88 commit |
| H88 | done, three changes to the model (L8 §9) | H86–H88 commit |
| H89 | built, acceptance tests pass | not yet committed |
| H90 | built; worked-example tests to write | |
| H91 | built; acceptance tests to write | |
| H92 | built; acceptance tests to write | |
| H93 | built; acceptance tests to write | |
| H94 | not started | |
| H95 | not started | |
| H96 | not started | |
| H97 | not started | |
| H98 | not started | |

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

## H95 — calibration (begun ahead of H93–H94)

The calibrated set-up, `hospital-two-weeks-clinical` (`community-200-clinical`,
`community-adults-clinical`, `clinical`), three seeds of 14 days, two days of warm-up left out, per
1,000 ward admissions: unplanned moves to intensive care 36, 46, 43 (target 45, range 20–49);
team calls 43, 11, 12 (target 30, range 15–60); needless share of calls 0.60, 0.67, 0.33 (0.37);
NEWS2 of 7 or more in 2.0–5.0% of measurements (about 3%); observations missed 25% (16% missed
plus 14% very late). **Short:** sets at 5–6 are about 1.3% against about 6%: a serious episode
passes through 5–6 quickly; and responses to serious episodes end on the ward about 0.15 of the
time against 0.29. The turn-back was solved again on the engine (`rescue-chance-lost` 1.3, the
paper's 3.06 assumed responses a quarter of the way along; the engine's baseline answers about
half-way). Content is generated by `working/clinical-course/gen_clinical.py` (gitignored) and
committed as files.
