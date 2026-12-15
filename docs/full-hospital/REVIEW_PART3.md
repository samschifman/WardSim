# Review of part 3 — judges, a calibrator, and trials (H61–H73)

For Sam. Part 3 (`DEVELOPMENT_PLAN_PART3.md`) is built on the branch `part-3-judges-calibrator`
in large local commits (decision A6): `H61–H70:` and `H71–H73:`. **Nothing has been pushed,
merged or tagged**; that is yours to say (§5). `make ci` was green before each commit. Version
0.8.0 is in every package.

Everything below is in more detail in `PROGRESS.md` ("Part 3"), `DECISIONS.md` §29 (296–315
yours, 316 onward **[A]**) and `ASSUMPTIONS.md` (rows 204 onward).

---

## 1. What contradicts a decision or the plan — read this first

| Where | What | Why |
|---|---|---|
| A6 | Four commits asked; two made (`H61–H70`, `H71–H73`) | The work of the first groups overlapped (the judge's measures were built while the standards were researched; the population stage needed the judge's population command), so they landed together |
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

(Filled in at H71–H72.)

## 4. Findings for the model (`CHANGES_NEEDED.md` §18)

- **18.2 — no steady state.** The conditions hospital fills from empty for at least eight weeks.
- **18.8 — chest pain counted twice** in who arrives.
- **18.1 — a restored run** renumbers scheduler events and annotates `involves` differently.
- **18.3–18.7** — the research's proposals: a contract field for a mix share; a whole-hospital
  stay point; a vocabulary of population cuts; per-patient-day guard rates; ED and recovery
  per-nurse limits.

## 5. What waits for you

- **Push, merge, tag.** Nothing has left this machine.
- **The NHAMCS 2022 public-use file.** Free, but a download: not done without your approval. It
  would give the national standard adult ED times, boarding, LWBS and waits by triage level.
- **The assumptions** g, i, j, m, n, o, r, s, y, z of the plan, and the build's (decisions 316–340),
  in particular: the 28-day warm-up (327); "adults" covering 15+/18+/19+ cuts (328); the mix-share
  numerator convention (329); the pattern search (332); the critical-care stay judged, not
  required (339); the budgets (340).
- **The national standard is staffed to California's ratios** (Title 22 is the base hospital's,
  and there is no national ratio): J2 asks whether that should stay.
