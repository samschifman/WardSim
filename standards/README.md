# Standards

A **standard** is a set of published figures that a simulated hospital is compared with: figures
about **who arrives** (what a population alone decides: the mix of acuity and reasons, the share
admitted, the share who miss a booking, the pattern over the year) and **what happens** (what needs
a hospital: occupancy, lengths of stay, waits). It holds outcome goals over many patients only —
never a care path, a sequence, a schedule or anything about one patient. Nothing in the simulator,
a judge or the calibrator names a standard; a calibration or a trial names the folder it uses
(part 3 plan, §4.3, rules 16-18).

Each standard is a folder:

| File | What it holds |
|---|---|
| `standard.yaml` | The figures, in two parts (`who_arrives`, `what_happens`), each with the measure it speaks to as a specification (`wardsim_contracts.standard.MeasureSpec`), the figure, a band, its role (`outcome` or `guard`), the fewest cases a comparison needs, and the source row. A standard may `extend` another and say in `fills` whether the parent's figure stands in (`parent`) or there is none (`none`). A figure with the same id as the parent's replaces it. |
| `sources.csv` | One row per source opened: `id,citation,url,opened,what,population,year,note`. Every figure names a row; every row has the date it was opened. Rows for sources opened and not used say so. |
| `README.md` | What the standard covers, what it leaves out, and how its numbers were derived. |
| `inputs.yaml` | Optional, for a region: sourced hospital settings that differ there (an address of a tunable setting, a value, a source). |

**The checks.** `wardsim_contracts.standard.load_standard(folder)` refuses a file that does not
keep the contract (unknown fields, a figure outside its band, a duration with no clock), a figure
naming a source that `sources.csv` lacks, and a source row with no `opened` date. A test refuses
code of any kind under `standards/`. A judge compares a figure with one of its measures only when
every field of the two specifications is equal; otherwise it reports the figure "not comparable"
and names the fields.

**Where the figures came from and what was left out:**
`docs/full-hospital/research/findings/J/` (J1 national, J2 California, J3 the comparability table,
J4 the guards).

## A convention the contract does not yet name (H65)

The mix of who arrives is a matter of the needs a patient is given and when they arrive, not of a
point passed, and `MeasureSpec` has no field for either. Until it has one, a share of a mix writes
its category in `numerator`:

- `need:<need>=<value>` or `need:<need>=<value>|<value>` — the patient was given that need (from
  `content/vocabulary/needs.yaml`), e.g. `need:triage-level=3`,
  `need:disposition=admit|critical-care`;
- `arrived@month=<1-12>` — the patient arrived in that calendar month.

The share's denominator is the cohort, as for any share. A judge that reads these strings can
compare them; one that does not reports the figure not comparable, which is the safe failure.

**Population.** `cohort.population: adults` is used for sources whose adult cut is ages 15 and
over (NHAMCS's published rows), 18 and over, or 19 and over (HCAI), because the simulator's own
adult population was drawn from NHAMCS's rows for 15 and over (`ed_visits_by_age_sex`). Each
figure's note gives its source's cut. Figures over all ages are never labelled adults; they are
left out of the standards (J3).

## How to add a standard (H72)

Adding a standard, a region or a country is adding files; no tool's code changes (rule 18;
`judge/tests/test_adding.py` shows each case with invented data).

1. **Make the folder**, named for what it describes: `standards/<name>/`.
2. **Open every source** and give each a row of `sources.csv` with the date it was opened. A
   figure whose source was not opened is left out and listed as wanted in the README.
3. **Write `standard.yaml`** in two parts. For each figure: its measure as a specification —
   cohort (sources, points passed or not, needs, population), where the clock starts and stops
   (named points from `content/vocabulary/points.yaml`, or `booked-start`, `later:a|b`,
   `event:<name>`), the statistic, what is done with patients still in care and with what was
   under way at the start, and the unit — then the figure, a band from the source's own spread,
   its role, the fewest cases, and its source row. Put a figure in **who arrives** only if a
   population alone decides it; anything needing a hospital is **what happens**.
4. **A region** says `extends: <parent>`, states only the figures it has (a figure with the
   parent's id replaces it), and for each of the parent's it lacks says in `fills` whether the
   parent's stands in (`use: parent`, and why) or there is none (`use: none`). Sourced hospital
   settings that differ there go in `inputs.yaml`, by address.
5. **Check it**: `load_standard` refuses what does not keep the contract; `uv run wardsim-judge
   standard --standard standards/<name> --out j.json <bundles…>` shows each figure compared, or
   not comparable with the fields that differ.
6. **If the judge has no measure for a figure** — a form it knows, between other points or over
   another cohort — add a definition under `judge/measures/` (a specification and a binding); if
   the figure needs a form no judge has, write a judge that has it (`docs/full-hospital/JUDGE.md`)
   and name it in the calibration's specification.
