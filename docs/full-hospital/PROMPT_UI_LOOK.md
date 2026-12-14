# Prompt: a round of improving the viewer's look and feel

*For a model taking on this work cold. Written 11 December 2026, after the R2 fixes.*

---

You are improving the **look and feel of WardSim's viewer**, the browser UI for watching and
replaying a simulated hospital. The viewer works, and it was given colour, selection and a clearer
detail panel in the last round. It still looks like an engineering tool, not a designed product.
Your job is to make it **look designed, be easy to read at a glance, and feel good to use**,
without changing what it shows or how it behaves.

## What WardSim is (read this first)

WardSim is a FHIR-backed hospital simulator for testing multi-agent systems. It plays the
hospital: external agents read the record, subscribe to events and act. **WardSim contains no
agents and no AI, and it does not judge.** The viewer is for people watching a run, live or
replayed. Read these before you start:

- `CLAUDE.md`: the project's rules and commands.
- `docs/full-hospital/VIEWER_DESIGN.md`: the viewer's design. Read §3 (principles), §4 (the
  screen: board, table, lens, detail panel, records), §4a–4e (units, staff, equipment, scrolling),
  §5 (time and its controls) and §13 (accessibility).
- `docs/full-hospital/CHANGES_NEEDED.md` §12.2: Sam's notes on the viewer (V1–V6) and what was done.
- `docs/full-hospital/DECISIONS.md` §23 (decisions 217–219): the palette, selection and trail
  choices.

## The mock-up: your strongest reference

`docs/full-hospital/mockups/viewer-mockup.html` is a single-page mock-up made before the viewer
was built, drawn from two simulated days of a real run. **It is the look Sam liked.** It is not
the viewer: it is static and simplified, and its data is baked in. Open it in a browser and study
it. To serve it, use the `viewer-mockup` configuration in `.claude/launch.json`, or run
`python3 -m http.server 8765 --directory docs/full-hospital/mockups`.

What it does that the build still does less well:

- **A clear visual hierarchy.** A dark header (`--ink #14232B`) with the run, a prominent clock
  and segmented controls. Units are panels (`--panel #FAFBFB`) on a cool grey ground
  (`--ground #E4EAEC`) with generous padding, 6px radius and 1.5px borders (`--line #C3CED4`).
- **Typography.** Atkinson Hyperlegible at 15px base, tabular numbers, bold unit headings at 16px,
  muted labels (`--muted #566C78`) with the figures in ink. The build uses `system-ui` at 13px,
  which is dense and small.
- **Tokens as round discs.** A patient is a filled circle in their acuity colour with the numeral
  inside, not a pill with an id. Places are fixed-size square cells (`--cell` 30/26/22px as a unit
  grows dense), and tokens sit in them.
- **States drawn with fills and patterns.** Being cleaned is yellow (`#F6E08A`); dirty is hatched
  tan; out of service is hatched grey. A change is highlighted with a soft accent ring that fades.
- **The record graph** sits on a well background, with a dark code panel (`#14232B`) for the
  resource JSON.
- **One accent**, `--mark #2F3FB8`, for selection and focus. Magenta, `--differs #B3126A`, is kept
  for "the record says otherwise".

The palette tokens are already in the build, at the end of `ui/src/viewer/viewer.css` under "the
look (V1–V3)":

```
--ground #E4EAEC  --panel #FAFBFB  --well #EEF2F3  --ink #14232B  --muted #566C78  --line #C3CED4
--mark #2F3FB8 (selected/pressed/focus only)  --differs #B3126A (record ≠ truth)
acuity --a1 #C4262E --a2 #E06C0A --a3 #F0BE1A --a4 #2D8A57 --a5 #2B78B4 (most → least urgent)
free #2D8A57 · busy #14232B · cleaning #F0BE1A/#F6E08A · faulty #8A4B2A · maintenance #8A99A1
```

Bring the build closer to the mock-up's quality. Do not copy its data or its single-page
structure.

## Where the viewer is now

- React 18, Vite and TypeScript, with react-router. The viewer uses **its own CSS**,
  `ui/src/viewer/viewer.css`, with classes prefixed `viewer-`. Mantine is installed for the
  older operator pages (`/ehr`) but is not used by the viewer. Keep it that way unless you have a
  strong reason.
- `viewer.css` has grown by layering: earlier rules, then an override block at the end. **Feel
  free to reorganise it into one coherent stylesheet**: tokens, base, layout, components, states.
- Main files, under `ui/src/viewer/`:
  - `ViewerPage.tsx`: header, lens and view controls, stage, side panel, timeline.
  - `ViewerHome.tsx`: the run list. `OperatorBar.tsx`: run controls (live only).
  - `board/`: `Unit.tsx` (a unit as tile, panel or expanded), `marks.tsx` (tokens, staff dots,
    device squares), `Legend.tsx` and `legendItems.ts`.
  - `lists/ListView.tsx`: the sortable, paged tables. `lists/Lists.tsx`: Patients, Staff and the
    other lists.
  - `panels/DetailPanel.tsx` and `panels/Panels.tsx`: the side panel for whatever is selected.
  - `records/`: a patient's or staff member's record page (`Records.tsx`, `Graph.tsx`, a
    vis-network graph, and `Shell.tsx`).
  - `timeline/`: the timeline controls and the overview strips. `ComparePage.tsx`: two runs side
    by side.
  - `look.tsx`: a context with the current selection and the acuity order. Marks use
    `useSelected()` and `useAcuityStep()`.

## What Sam has said about the look

From his notes after using it (V1–V5, now addressed):

- It was all grey and unappealing.
- You could not tell what was selected.
- The detail panel was monotone and hard to read.
- Buttons sat below growing lists.
- The trail broke on record pages.

So: **colour that carries meaning, obvious selection, readable panels, sensible placement.**
Judge further improvements by the same standard.

## Ideas worth pursuing (your judgement decides)

- Typography and density: a larger base size, a clear type scale, the mock-up's font served
  locally (see the rules below) or a good system stack.
- The board: fixed-size square cells; round acuity tokens like the mock-up; a stronger unit
  heading with its numbers; better spacing; the tile size readable.
- The header and controls: a clearer clock; grouped, labelled segmented controls; an operator
  bar that looks like part of the page.
- The timeline and overview strips: currently plain and cramped.
- Lists: spacing, column alignment, sticky headers that look finished, empty states.
- The detail panel and record pages: hierarchy, spacing, the JSON view, the graph's surroundings.
- The run list (`/viewer`) and compare page: they have had the least attention.
- Motion: subtle and brief (change highlights, panel transitions), honouring
  `prefers-reduced-motion`.
- Responsiveness: it must still work in a narrow pane (about 800px) and on a wide monitor.

## Rules you must keep

1. **Colour is never the only signal** (VIEWER_DESIGN §13). Every coloured state also has a shape,
   pattern, numeral or word. Keep visible focus everywhere.
2. **No colour or styling that says good or bad, or that implies a target.** WardSim does not
   judge. A long wait is a continuous shade, never a threshold colour. Green for "free" is a
   state, not praise.
3. **`--mark` means selected, pressed or focus, and nothing else.** `--differs` means the record
   disagrees with the truth.
4. **The viewer names no kind of unit, place, role or device** (design principle 3).
   `neutrality.test.ts` fails if a content code appears in viewer source, so **do not style by
   content names** (no `.ward-nurse`, `.icu-bed`). Style by generic state: `status-*`, `state-*`,
   `kind-*` of a selection, `acuity-N`.
5. **The picture is a pure function of the playhead** (principle 1). Do not add view state that
   changes what is shown depending on how you got there.
6. **Behaviour stays as it is.** This is a look-and-feel round. If you find a behavioural defect,
   add it to `docs/full-hospital/CHANGES_NEEDED.md` and fix it only if it is small. V6 is known
   and is not yours: live record pages are empty until a run finishes.
7. **Open source only, and nothing fetched from outside at runtime.** The mock-up loads its font
   from Google Fonts; the viewer must not. If you use Atkinson Hyperlegible (SIL OFL), add it as
   a package (for example `@fontsource/atkinson-hyperlegible`) or fall back to system fonts. Any
   new dependency must be OSI or OFL licensed.
8. **SPDX header** (`SPDX-License-Identifier: Apache-2.0`) on every new `.ts`, `.tsx`, `.js` or
   `.yaml` file: `make check-licenses` enforces it.
9. **Tests.** Keep `make ci` green. Many UI tests find elements by role, label and text, so keep
   accessible names, roles, `aria-pressed`, `aria-current` and `aria-selected`. Run the UI tests
   with `cd ui && pnpm exec vitest run`, and the full check once at the end with `make ci`.
10. **Git.** Work on `full-hospital-expansion`. Commit locally with the prefix `UI:`, ending each
    message with the `Co-Authored-By` line from `CLAUDE.md`. **Never push, merge or tag.** Another
    session may be committing to the same checkout: stage files by path, never `git add -A`, and
    leave `.claude/launch.json` uncommitted.

## How to see it

`.claude/launch.json` has a local stack. NATS runs in podman with no logins:
`podman run -d --rm --name wardsim-r1-nats -p 14222:4222 docker.io/library/nats:2.10-alpine --jetstream`.
Then start the `engine-r1`, `api-r1` and `ui-r1` configurations. The viewer is at
`http://localhost:5173/viewer`. Create a run of `hospital-two-weeks-plain` at "an hour a second",
watch it live, and open finished runs from the list to replay them. Look at it in a real browser
at about 800px and at about 1600px, before and after, and keep screenshots. Do not touch the
`compose_wardsim-*` containers; they are Sam's own stack.

## What done looks like

- The board, header, timeline, lists, detail panel, record pages, run list and compare page all
  look of a piece and closer to the mock-up's quality.
- Every rule above still holds, `make ci` is green, and the work is in local `UI:` commits.
- A short section in `docs/full-hospital/STRESS.md` (or a new `docs/full-hospital/UI_LOOK.md`)
  says what changed, with before-and-after notes from the browser, and anything you chose not to
  do.
- Work straight through: no stopping for small reviews. Sam reviews the result once at the end.
