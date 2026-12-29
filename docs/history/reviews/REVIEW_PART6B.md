# Part 6, stage B — the wards made richer, and getting home: hand-over for the review

Built 29 December 2026 on `part-6b-wards-and-home`, from `main` at 0.11.1 (`25e95d8`), in local commits.
Nothing is pushed, merged or tagged, and the version number is unchanged (0.12.0 when Sam says). The plan is
`plans/DEVELOPMENT_PLAN_PART6.md` §4; each phase's acceptance is in `docs/PROGRESS.md`; decisions 472–491
(`DECISIONS.md` §41); assumptions 321–338; findings in `docs/findings/part6/` and
`docs/research/findings/M/`.

## 1. What was built

- **Two new set-ups** (`hospital-week-wards` and its demonstration) on three new packages that extend the
  clinical ones. **No run of a manifest shipped before moves** (`content/tests/test_runs_unchanged.py`),
  but for the four clinical ones, corrected afterwards on Sam's word (decision 491).
- **Scenario 1 made richer** (H106–H109): concern that cannot be polled; limits on treatment and oxygen
  targets in the record; the response team drawn from intensive care's nurses; waiting on the ward for
  intensive care; requests that end in the record.
- **Scenario 2, getting home** (H110–H114): a stay that ends when the patient is fit, nine named things that
  may be in the way, doctors who err, patients who come back, three things an agent may ask, and
  the judge's `scenario-2`.
- **Both in one hospital** (H115): what the scenarios share is given once.
- **Two guides**: `SCENARIO_2.md`, and a section of `SCENARIO_1.md`.

## 2. What to look at first

1. **The hospital does not chase what a patient is waiting for** (decision 481), because no source says how
   often one does. An attached system that chases is compared with a hospital that does nothing. That is
   the assumption most in an agent's favour, and the guide says so.
2. **Nobody dies in this model** (decision 474; `CHANGES_NEEDED.md` 37.1), though in the sources death is most
   of what follows leaving unstable. Harm from sending people home too soon is milder here than in life.
3. **How a doctor errs is set to one sourced figure** (18.7% leave with a sign out of its limits), and the
   rest of it is assumed, including that being asked doubles the chance of calling care done early
   (decision 479).
4. **A fault found by running it**: teams of doctors walked between wards all night to rounds that could not
   begin, and patients waited three days for a round (decision 486). Fixed in the new set-up only.
5. **35.3 is explained** (decision 487): patients waited hours for a ward bed beside empty beds because the
   coordinator's time to place a patient was the sources' time from asking to being given a bed. Corrected in the new
   set-up only, so **waits downstairs there are much shorter than in every set-up before**.
6. **A fault in every clinical set-up shipped so far, now fixed there too** (decisions 488 and 491; `CHANGES_NEEDED.md` 37.9):
   some patients who are ready are never sent home by anyone, and they added up as a run went on. Part 2.5's
   `community-200-conditions` still has it: California's calibration names that package by its hash.

## 3. What was not done or not checked

- **Nothing clinical was reviewed by a clinician.**
- **The calibrator was not run**, though the plan asked for it (decision 490; `CHANGES_NEEDED.md` 37.10): up to 280 runs, about seven hours.
  Over five settled weeks 69% of ward beds are held (the national band is 73 to 78%) and 63% of critical care's (71 to 76%).
- **The second acceptance script does not show returns** in a week, as the plan wanted. Why, and the test that
  shows the mechanism without it: `docs/findings/part6/scenario-2-levers.md` §3.
- **The wards still fill a little after fourteen days**: a mean of 115 patients over days 15 to 21 from empty, 120 over days 22 to 28
  (five seeds, no record). The older clinical set-up went from 103 to 120 over the same days (three seeds); since decision 491 it goes from 91 to 103,
  so what it forgot was part of why it filled, not all.
- **What 37.9 did to earlier results was measured only for a hospital with nothing attached** (decision 491): its settled wards
  held 66% of their beds and now hold 58%, **further from the national band**. No earlier trial or script was run again.
- **Nothing was run against the containers' FHIR server** with the new set-ups: every run here is the bundle kind, in process.
  One run's 88,875 written resources were checked without it: every id is one FHIR allows, and every reference is to something written.
- **No image was built and no trial was run** through the trial runner's containers with them.

**What was run**, on the code as committed: licences, links, lint, types, 1,309 fast Python tests, 152 UI tests and the slow
tier's 15, all green; the codes were verified on the terminology server.

## 4. What needs Sam's word

1. ~~Whether to fix 37.9 in part 2.5's `community-200-conditions` as well.~~ Left for now (Sam, 29 December 2026): it would undo
   California's calibration.
2. Whether the calibrator is worth its seven hours for the new wards, or for the older clinical set-up, which is further out.
3. The release: 0.12.0 is written up in the changelog as unreleased.
