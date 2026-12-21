# The UI's navigation, the Record restyled, a patient's story (ui-0.10.1, 21 December 2026)

What was built from `working/ui-navigation/PLAN.md` (Sam's answers of 21 December 2026, mock-ups
approved the same day) on branch `ui-0.10.1`, parts A to E and D2, straight through, for one review
at the end. Decisions 433–442 (`DECISIONS.md` §36); assumptions 288–293; what was found and left is
`CHANGES_NEEDED.md` §32. Pictures before (the 0.10.0 UI the development stack serves) and after
(this branch, on the same kept runs) are in `viewer/ui-0.10.1/before/` and `viewer/ui-0.10.1/after/`;
the number in a name is the page's width in pixels.

**Not done here, by instruction:** the version number and the 0.10.1 release entry in
`CHANGELOG.md` (part E's last item). Another branch, `wardlab-0.10.1`, builds WardLab's other
requests; the two are merged first, when Sam says, and the release is written once, after.

## What was built

| Part | What | Where |
|---|---|---|
| A. The frame | One bar on every page (`layout/TopBar.tsx`): WardSim and Runs to the run list, Record to `/ehr`, a trail, the clock. Not drawn in embed mode. A not-found page for any other address; a run that is not there says so and leads to the runs. Each page sets the browser tab's title. The Mantine shell, `SimStatusBar`, `FhirPage` and what only they used are gone | `ui/src/layout/`, `App.tsx`, `ViewerPage.tsx`, `ComparePage.tsx` |
| B. The Record | Every page under `/ehr` rewritten in the viewer's look (`ui/src/record/`): who is in it (pills with counts, search by name or record number, sorted and paged, only those in the hospital now); a patient's chart (banner, pills with counts, summary, observations as a ward chart with the score at the foot shaded by the hospital's rule, problems, visits, tasks, notes, results, procedures, appointments, and any other section the record holds some of; times as the viewer writes them; "None in the record"); appointment, staff, place and organization pages. Mantine and PostCSS removed from the UI's dependencies. The viewer's patient panel links to the chart when the record server holds the run being watched | `ui/src/record/`, `viewer/panels/Panels.tsx` |
| B4. The rule | The engine writes each unit's calling rule and each score's codes into the run's `layout.json` (`wardsim_content.calling_rules_of`); the UI reads them | `engine/wardsim_content/…/loader.py`, `services/sim-engine/…/host.py`, `viewer/model/scores.ts` |
| C. The run list | Two groups: start a run; the run now going (only when there is one), its speed read from the clock. "Tick two runs to compare them." Made, Length, Ended, newest first, from `GET /api/observer/playback` (which now gives `made`, `lengthSeconds`, `ended`). A button for a clip file; the card as wide as the page. 30.13: the manifest list kept until the content changes | `ViewerHome.tsx`, `OperatorBar.tsx`, `routers/playback.py`, `wardsim_engine/control.py` |
| D. The viewer | Compare: A and B in the bar and over each board, each a link; its clock fixed (it read the warm-up's first day: the playhead was not kept within the runs' span). Lists fit at 1024 wide; units by name in lists and panels; step names and measures in words, durations formatted. View, Lens and Size on one row at 1024. Below 800 pixels high the timeline opens as one strip. The legend says why a disc is grey. A score mark on the disc at or past the ward's review total; the patient's panel shows their readings, score, episodes, calls, reviews and concerns. 30.15 found and fixed | `viewer/` |
| D2. A patient's story | The first section of the viewer's patient record view: score as a stepped line over the hospital's bands, notes, Tasks with who wrote them (from the log), attendances, episodes (Truth lens), and the same in words; a mark moves the playhead | `viewer/records/Story.tsx`, `storyModel.ts` |
| E. Deploy | `index.html` served `no-cache`; README says how to replace one service | `ui/nginx.conf.template`, `README.md` |

## Self-checks

- **Two clicks from any page to any other:** every page has Runs and Record in its bar; a run, a
  comparison, a chart and a dead address each lead to the run list (tests in
  `App.acceptance.test.tsx`, `Viewer.test.tsx`).
- **Embed mode draws no bar:** `Viewer.test.tsx`, "is not drawn when the viewer is embedded".
- **The compare clock:** `compare.test.tsx` fails on the code before the fix and passes after.
- **30.15:** `Records.test.tsx`, "says it is reading, not that the patient is not registered",
  fails before the fix.
- **New chart sections and the story:** from invented fixtures, `record/chart.test.tsx`,
  `viewer/records/story.test.tsx`, `viewer/model/scores.test.ts`.
- **Looked at in the browser** at 1024, 1211 (the pane's own width), 1280 and 768 wide on the kept
  runs; pictures kept. The kept runs were made before 0.10.1, so their layouts carry no calling
  rule: nothing is shaded on them and the story has no score line (§32.7). Shading and the score
  line are covered by the tests above.
- **Not done:** a pass with the keyboard alone and with a screen reader (§32.1); a live run on the
  development stack (it was not given a new run, so its held record was left as it was).

## Does a seed give the same run as 0.10.0?

**Yes, by entry-for-entry comparison; not by digest, which does not match even between two runs of
0.10.0.** Seed 1 of `hospital-week-clinical-demonstration` was run headless
(`wardsim run start --seed 1`) twice on a copy of `v0.10.0` and on this branch, in the scratchpad,
without touching the development stack. Each log has 391,287 entries. Leaving out wall times and
the run id:

| Compared | Entries that differ | In what |
|---|---|---|
| v0.10.0 against v0.10.0 | 2 | a step's `finish_event` only (CHANGES_NEEDED 32.9) |
| this branch against each v0.10.0 run | 2 and 4 | `finish_event` only |

What this branch changed, file by file:

- **The ward unit files: not changed.** A first attempt put `code.text` on the vital-sign
  templates; the log carries the bodies written to the record, so 2,150 entries differed. It was
  reverted, and the labels put in the layout instead (decision 439).
- **`community-200-clinical/layout.yaml`** gains `codes`. The layout is read by the viewer only:
  the truth, the record and the log are unchanged. The hospital package's content hash changes,
  as it does for any edit to a package's files.
- **The content loader** (`calling_rules_of`, the layout's `codes`, a check): read when a run is
  made, to write `layout.json`; nothing the world runs on.
- **`host.py`**: `layout.json` gains `scores` and `calls`. Only what the viewer is served changes.
- **`control.py`** (the manifest list kept), **`playback.py`** (Made, Length, Ended): what the
  API answers, not what a run does.
