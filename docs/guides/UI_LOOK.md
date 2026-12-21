# The viewer's look and feel: one round (11 December 2026)

*What `PROMPT_UI_LOOK.md` asked for, what was done, and what was left. For Sam's one review.*

The viewer shows what it showed and behaves as it did. This round changed how it looks: the type,
the board's marks, the header, the timeline, the lists, the record pages, the run list and the
compare page, brought to the mock-up's standard (`mockups/viewer-mockup.html`). Decisions 220–225
(`DECISIONS.md` §24); assumptions 165–168.

Pictures from the browser, before and after, are in `ui-look/before/` and `ui-look/after/`. The
number in a file's name is the width of the page in pixels.

## What changed

| Where | Before | After |
|---|---|---|
| **Type** | `system-ui` at 13px | Atkinson Hyperlegible at 15px, tabular figures, served with the page from the package `@fontsource/atkinson-hyperlegible` (SIL OFL 1.1). Nothing is fetched from outside. Labels are muted and figures are in ink |
| **Stylesheet** | Early rules, then a block of overrides at the end | One sheet in order: tokens, base, frame, header, board, marks, lists, detail panel, record pages, timeline, run list, comparing, selection and motion, narrow screens. Its first comment states the rules the look keeps |
| **Patients on the board** | A pill holding a small acuity disc and an id | A disc in the acuity's colour with its numeral. A patient with no acuity is a grey disc. The id is in the tooltip and the accessible name, and is drawn in the expanded unit's tables and in the detail panel |
| **Places** | Pills as wide as their text, held ones black | Squares of one size (30px; 26px and 22px as a unit grows dense). Free is green. A held place is white with a dark border and its patient's disc. A place held with nobody in it is still dark |
| **Waiting** | The whole pill shaded by the wait | A ring behind the disc, darker the longer, with no threshold |
| **Equipment at a place** | A "▪" after the id | A small square in the cell's corner |
| **A change** | Nothing | A patient newly drawn in a place or a queue is ringed in grey for under a second |
| **Unit heading** | 13px bold, numbers in the same weight | 16px name; "**24**/26 in use · **16** waiting" with the figures in ink |
| **Hospital line** | One weight | Figures at 16px in ink, labels muted |
| **Staff and equipment rows** | The count wrapped away from its marks | The role's name in one column, its marks and count together in the other |
| **Header** | "Lens:" inside its own control; a 15px clock | Run and seed, "one run of this scenario" as a chip, the time of day at 20px on the right. View, Lens and Size are labelled segmented controls that wrap with their labels |
| **Timeline** | Glyphs that differ by font and system; cramped strips | Drawn icons, a dark play button, tools in groups, strips on a well with night shaded, a heavier playhead line. The strips take less height, so the stage has more |
| **Lists** | 12px, a panel around everything | 14px, more room in each row, a heading that stays with a bar under the sorted column, the table in its own frame, the pager at the right. An empty list says so |
| **Detail panel** | 360px | 380px, on the new type scale; it slides in. Below 900px it lies over the stage instead of squeezing it |
| **Record pages** | One panel | A banner with a dark edge, sections as chips with their counts, the list and the graph each in a panel, the graph on a well, labels in the viewer's type |
| **Run list** | A bare bar and a table at full width | A centred column: "Start a run" and "Runs" as panels, the run's id in bold, "Open" and "Watch live" as buttons |
| **Compare page** | Two bare columns; the divergence note in the colour kept for "the record says otherwise" | Each run in its own panel, the patient table in a panel, the note with a dark edge |
| **Opening and error pages** | Unstyled text on white | The viewer's ground and type |
| **Narrow pages** | At 800px the board ran off the right of the page | The stage's own width decides: two columns of units under 1100px, one under 700px. The run list fits |

## Checked in the browser

A local stack as the prompt describes; the finished run `run-20261211-192622-e8f909` replayed, and a
new run of `hospital-two-weeks-plain` watched live. Widths 800, 1280 and 1600 pixels.

- **Board, 1600 and 800.** Units, discs and squares as above. At 800 nothing overflows sideways
  (measured: the stage's scroll width equals its width).
- **Selection.** A clicked place is ringed in the accent and says `aria-current`; one mark is
  selected at a time.
- **Expanded unit, tiles, lists, the detail panel, a patient's record page, measures, activity,
  the "where they differ" lens, the run list, the compare page:** each looked at; pictures kept
  for most.
- **Live.** The operator's band, the pressed "● live" button and the "live" pill with its pulse.
- **The type.** The browser loaded Atkinson Hyperlegible 400 and 700 from the page's own server.
  A production build bundles the font files and names no outside host.

`make ci` is green: see `PROGRESS.md`.

## The rules, and how each is kept

1. **Colour is never the only signal.** Acuity has its numeral; place and device states have a
   pattern, a border style or a word; a wait's ring is also in the accessible name and the block's
   heading; a selection is ringed and bold. Focus is a 3px ring everywhere.
2. **Nothing says good or bad.** No threshold colours were added. The ring for a change and the
   playhead are in ink.
3. **`--mark` and `--differs`.** The compare page's note no longer uses `--differs`. The bookmark
   mark on the timeline is now ink. See "Left as it is" for links.
4. **No content names.** Classes are generic (`status-*`, `state-*`, `kind-*`, `acuity-N`, `dense`).
   `neutrality.test.ts` passes.
5. **A pure function of the playhead.** No view state was added. The ring for a change is a CSS
   animation on an element drawn anew; it leaves nothing behind.
6. **Behaviour.** Unchanged. Two small layout defects were fixed with CSS and are in
   `CHANGES_NEEDED.md` §13.
7. **Open source, nothing fetched.** One new dependency, OFL 1.1.

## Markup that changed

Small, and only to carry the look. Accessible names, roles, `aria-pressed`, `aria-current` and
`aria-selected` are as they were, and the 128 UI tests pass without a change to any test.

- `board/marks.tsx`, `board/Unit.tsx`: a disc is always drawn; the id sits in a span that is
  hidden on the board; a density class on a unit; figures in `<b>`; a wrapper round a row's marks.
- `ViewerPage.tsx`, `Clock.tsx` (new): the header's order, labels outside their controls, the
  clock split into date and time, tool groups in the timeline.
- `timeline/Timeline.tsx`: icons drawn as SVG in place of glyphs.
- `lists/ListView.tsx`: one line when a list is empty.
- `ViewerHome.tsx`, `ComparePage.tsx`: sections and class names.
- `timeline/Strips.tsx`, `records/Records.tsx`, `records/Days.tsx`, `records/Graph.tsx`: colours
  moved from code to the stylesheet or to the palette.

## A second pass: free is drawn empty (14 December 2026)

Sam found the first pass drab, and the pale green of free places unappealing. Four looks were
sketched; he chose a blend of two: the mock-up's empty outlines for what is free, on white panels
with a brighter acuity ramp. Decision 295 (it replaces "free is green" in decisions 217 and 222).
Pictures in `ui-look/second/`.

| What | First pass | Now |
|---|---|---|
| A free place | Pale green fill, green border | White, with a light outline. A held place keeps its dark outline and its patient's disc |
| A free place nobody has room to staff | Green, dashed, faded | Dashed outline in the muted colour, on the well's grey |
| Free staff and free devices | Green | Hollow, with a dark outline; busy ones are filled dark as before |
| Acuity | `#C4262E #E06C0A #F0BE1A #2D8A57 #2B78B4` | `#E5383B #F77F00 #F9C80E #1FAB89 #2F7FE0`: the same order and numerals, brighter |
| Ground, panels, ink | Grey-green ground, off-white panels | A lighter, bluer ground (`#EEF1F6`), white panels, ink `#16213A` |
| Being cleaned, left dirty, faulty, in maintenance | Yellow; tan hatched; brown hatched; grey hatched | The same. With free drawn empty they are the only filled empty marks |

Only the stylesheet's tokens and a few rules changed, with two colour constants in
`records/Days.tsx` and `records/Graph.tsx`. Green now appears only as the fourth acuity step and
on the "place" and "unit" kind labels of the detail panel. Checked in the browser on the board at
1280 and 800 pixels; the other pages take the same tokens and were not each looked at again.

## Left as it is

- **Links and "Open the record" are in the accent.** The mock-up drew them so and R2 followed it.
  Read strictly, decision 218 keeps the accent for what is selected or pressed. Changing every
  link to ink is a larger change of look than this round should make without Sam; the new "Open"
  and "Watch live" buttons follow the existing links. Assumption 165.
- **The slashed zero.** It is the typeface's own, and part of why it is legible. It is heavy in
  "00:00". Whether the face has an alternate without it was not looked into.
- **"Their days" on a staff record** still shades each status by the order it first appears, in
  the palette's greys. Tying the shades to the staff dots' own (free hollow, busy dark) needs the
  statuses named in one place. `CHANGES_NEEDED.md` §13.
- **The record graph's type colours** (`records/colours.ts`) are the eight from R2.
- **Columns of figures in lists are not right-aligned:** a column does not say whether it holds
  numbers. `CHANGES_NEEDED.md` §13.
- **One playhead line across all strips**, with a handle, as the mock-up has. Each strip still
  draws its own.
- **The older operator pages (`/ehr`)** used Mantine and were not touched in this round. Since
  0.10.1 they are the Record pages, drawn with the viewer's own stylesheet (decision 435); before
  and after pictures in `docs/history/viewer/ui-0.10.1/`.
- **V6** (live record pages are empty until a run finishes) is not this round's.
