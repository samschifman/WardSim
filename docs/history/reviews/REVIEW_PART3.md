# Review of part 3 — judges, a calibrator, and trials (H61–H73)

> **Part 3 is frozen part-done (Sam, 15 December 2026).** It goes to `main` now so that a
> **trial runner** can be built next on a branch of its own from `main`, without branching from
> two branches. H61–H70 are done. H71–H72 are part done, and H73 was not started. What is left is
> in §6 and is carried over to a later branch. The lever audit (`LEVER_AUDIT.md`), made outside
> the plan, is merged in.
>
> Commits on `part-3-judges-calibrator`:
> - `H61–H70:` (`fb5a844`)
> - `H71–H72 in progress:` (`4dbd35f`)
> - the lever audit (`3af86e2`) and its merge (`18ea20f`)
> - the wrap-up that writes this note
>
> The branch was pushed at `4dbd35f`. Nothing is merged or tagged without Sam's word.

For Sam. Part 3 (`DEVELOPMENT_PLAN_PART3.md`) is built on the branch `part-3-judges-calibrator`
in large local commits (decision A6). `make ci` was green before each commit. Version 0.8.0 is in
every package.

Everything below is in more detail in `PROGRESS.md` ("Part 3"), `DECISIONS.md` §29 (296–315
yours, 316 onward **[A]**) and `ASSUMPTIONS.md` (rows 204 onward).

---

## 1. What contradicts a decision or the plan — read this first

| Where | What | Why |
|---|---|---|
| A6 | Four commits asked; `H61–H70` and `H71–H72 in progress` made, then the freeze | The work of the first groups overlapped (the judge's measures were built while the standards were researched; the population stage needed the judge's population command), so they landed together |
| H62 | "Ward occupancy shows no upward drift over the first measured week" | **Fails for the uncalibrated conditions hospital**: from empty it fills for eight weeks and more (31% → 89%). A 28-day warm-up is used (decision 327); see H71 for the calibrated configuration |
| H64, H68, H71 | Checks "once in a browser" of the viewer's configuration choice and the markers | **Not run**: the viewer reaches the engine through NATS, and no NATS server is installed here (the compose stack was not started). Covered by UI and engine tests; `STRESS.md` |
| H65 | The national what-happens part | **Thin**: no national ED time, LWBS or boarding figure is for adults (all are all-ages or hospital-level medians), so the ED has no target. Occupancy (wards, critical care) and the critical-care stay remain |
| H65 | Guards with sourced limits | **None found**: published rates are per patient-day, per call or per handover. Boarding's 4-hour threshold is used as the one disqualifier |
| H66 | "Where a guard needs something the log does not say, add it" | Nothing needed adding: every guard counts an event the engine already notes |
| H69 | The national population calibrated | **Unchanged**: every setting behind the who-arrives figures is Medium or High, so nothing may move (A1). Nine of eleven figures inside their bands; chest pain over-generated (counted twice) and abdominal pain under — a model gap (`CHANGES_NEEDED.md` §18.8) |
| H71 | The critical-care stay required | **Judged, not required**: two weeks give too few critical-care stays (21 on one seed; 30 needed), and a required measure that is too few puts every candidate out (decision 339) |

## 2. What was built

See `PROGRESS.md`, H61–H73, and `ARCHITECTURE.md` §12.1. In short: the run bundle, run set,
standard, population and judgement contracts; `identity.json` and `opening.ndjson` in every
bundle; `wardsim run start | set | convert`; addresses, ranges and constraints for every tunable
number and configurations chosen at run time; operating lists booked by expected length;
`wardsim population sample`; the judge (`describe`, `standard`, `population`, `baseline`, markers);
two standards; the calibrator (both stages, four endings, resume, `check`); JUDGE.md,
CALIBRATOR.md, TRIALS.md.

## 3. The calibrations

- **Regional (`conditions-us-california`): partly fitted**, on the build before the livelock fix
  (`e7909f69`).
  - Ward occupancy is inside its band, at the band's edge.
  - Critical-care occupancy is out of reach: the only value that moves it moves it away from its
    band.
  - `PROGRESS.md`, "H71, H72".
- **National: not finished.**
  - It was paused at 21 of about 49 screening evaluations.
  - It is resumed overnight from its own copy of the repository, on the build of `4dbd35f`.
  - The lever audit's engine changes give a new build, so its result will be stale. Its final
    check must be run again on the current build.
  - It is not committed here.

## 4. Findings for the model (`CHANGES_NEEDED.md` §18)

- **18.2 — no steady state.** The conditions hospital fills from empty for at least eight weeks.
- **18.8 — chest pain counted twice** in who arrives.
- **18.1 — a restored run** renumbers scheduler events and annotates `involves` differently.
- **18.3–18.7** — the research's proposals: a contract field for a mix share; a whole-hospital
  stay point; a vocabulary of population cuts; per-patient-day guard rates; ED and recovery
  per-nurse limits.

## 5. What waits for you

- **Merge and tag.** The branch was pushed at `4dbd35f`, with your approval. Nothing is merged or tagged.
- **The NHAMCS 2022 public-use file.** Free, but a download: not done without your approval. It
  would give the national standard adult ED times, boarding, LWBS and waits by triage level.
- **The assumptions** g, i, j, m, n, o, r, s, y, z of the plan, and the build's (decisions 316–340),
  in particular: the 28-day warm-up (327); "adults" covering 15+/18+/19+ cuts (328); the mix-share
  numerator convention (329); the pattern search (332); the critical-care stay judged, not
  required (339); the budgets (340).
- **The national standard is staffed to California's ratios** (Title 22 is the base hospital's,
  and there is no national ratio): J2 asks whether that should stay.

## 6. Not done — carried over to a later branch

Part 3 was frozen here (see the note at the top). This is what is left:

- **H71.**
  - The national calibration: its result, and its final check run again on the current build.
  - The four-week confirmation.
  - Each figure in `unreached.md` sorted into a model gap, a figure that does not fit a 200-bed
    community hospital, or a range too narrow.
  - The calibrated set of three committed under `content/configurations/`.
  - The trial shown end to end on the calibrated configuration. Once the trial runner exists, this
    should use it.
- **H72.**
  - The regional final check run again on the current build.
  - The four-way comparison: national; regional population alone; regional population and inputs;
    regional calibration.
  - `standards/README.md`: how to add a standard.
  - The "adding more is adding files" tests: a second region, another country's standard, a
    different judge.
  - The check that no tool names a country, a region or a standard.
- **H73.**
  - `JUDGE.md`, `CALIBRATOR.md` and `TRIALS.md` brought to the plan's acceptance. `TRIALS.md`
    should describe the trial runner.
  - `ARCHITECTURE.md`, `README.md` and the FHIR guide updated.
  - This review completed.
- **The lever audit's proposals** (`CHANGES_NEEDED.md` §19) wait for Sam's decision. They include:
  - two guards that can never count;
  - the judge's lack of a throughput measure;
  - the capabilities that would let more measures be moved.
- **The blockers-only review at the freeze** found no blockers. Three notes from it to do when
  part 3 resumes:
  - **A stopped calibrator leaves its runs going.** Ctrl-C or a SIGTERM does not stop them
    (`calibrator/wardsim_calibrator/outside.py`, `_run`): the run sets keep going in their own
    session, for up to 6 hours each. Fix: end the process group on any exception, then re-raise.
    Do this before the next long calibration.
  - **Runs ended by the limit or killed mid-way leave untrimmed bundles.** They are never
    reused, but they are never removed either (`wardsim_engine/runner.py`).
  - **Some manifest fields are not in a run's identity**, for example
    `memory.answered_messages_kept`. Editing only such a field in a manifest file serves an old
    cached run (`effective_run_spec`, `predicted_spec`).
- **A second review of PR #2** found three more issues (`CHANGES_NEEDED.md` §20):
  - **A stopped run reused as finished: fixed** before the merge (§20.1).
  - **Fix before part 3's calibrations resume:**
    - a changed target can get an old calibration verdict (§20.2);
    - writing results can overwrite a hand-written configuration (§20.3).
