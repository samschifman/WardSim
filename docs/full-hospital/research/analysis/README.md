# Research analysis scripts

The scripts that derive the research tables from raw data. They were written in Sam's
separate research project and brought in here in phase H0, cleaned to this repository's lint and
type rules, without changing what they compute.

**No raw data and no derived table is committed** (`DECISIONS.md` §14.5). Each script takes the
path of its raw input on the command line and writes **only** beneath `working/`, which is
gitignored; it refuses any other output path. The tables therefore exist only where someone has
run the scripts, under `working/research/tables/`. The parameter register quotes the values the
model uses, with their source.

Run from the repository root. The scripts need the `research` dependency group:

```bash
uv run --group research python docs/full-hospital/research/analysis/nhamcs2022_ed.py <ed2022-stata.dta>
```

Output goes to `working/research/tables/<table>/`.

## Scripts

| Script | Raw input | Reproduces |
|---|---|---|
| `nhamcs2022_ed.py` | `ed2022-stata.dta` | `tables/B1`–`B6`: arrivals by hour, weekday and month; triage shares; length of stay by disposition; admission rate; boarding time; leaving before being seen |
| `nhamcs2022_condition_branches.py` | `ed2022-stata.dta` | `tables/G/nhamcs2022_ed_branches_by_condition.csv` |
| `openfda_pump_recalls.py` | `frn.jsonl` | `tables/F6`: infusion-pump recalls by year, and root causes 2015–2024 |
| `fit_nis_los.py` | `working/research/tables/C1/nis2022_los_distribution.csv` (transcribed by hand; not committed) | The lognormal fit quoted in the register row `los_distribution_shape`; written to `working/` as text |

All four were re-run on 9 December 2026 and reproduced the research project's tables byte for
byte.

Table names below (`B1`, `G`, …) are folders under `working/research/tables/`. Four tables are
**hand transcriptions of published documents**, not script output — `C1`, `C5`, `F2`, `F7` — and
so cannot be regenerated here: they are kept in the separate research project.

## Where each derived table comes from

| Table | Source | Terms | How to get the raw input |
|---|---|---|---|
| `B1`–`B6`, `G` | NHAMCS 2022 Emergency Department public-use file, CDC/NCHS | Public-use file; free, no application. Use is subject to NCHS's data use conditions for public-use files (statistical reporting only; no attempt to identify anyone) | Download `ed2022-stata.zip` from `https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/NHAMCS/stata/` and unzip to `ed2022-stata.dta`. Variables are described in `doc22-ed-508.pdf` in the same documentation tree |
| `F6` | openFDA device recall API, product code `FRN` | Public; see openFDA's terms of service | Page through `https://api.fda.gov/device/recall.json?search=product_code:FRN` and write one record per line to `frn.jsonl` |
| `C1`, `C5` | HCUP National Inpatient Sample 2022, **published** weighted summary statistics (`MaskedStats_NIS_2022_Core_Weighted.PDF`), AHRQ | Transcribed by hand from a published document of national totals. No NIS record-level data was obtained or used, so the NIS data use agreement does not apply to these tables | The summary-statistics page for the NIS on `hcup-us.ahrq.gov` |
| `F2` | A published study of imaging turnaround at one Australian hospital (Canberra, February 2020) | Transcribed from the publication; see the register row `imaging_turnaround_ed` and `../findings/F/` for the citation | — |
| `F7` | US Bureau of Labor Statistics, Current Population Survey Table 47, 2025 | Public | `https://www.bls.gov/cps/` annual averages, table 47 |

Estimates in table `G` from fewer than 30 records are flagged `unreliable (n<30)` in the table
itself, following NCHS's guidance on small samples.

## What was not brought in

The research project also holds scripts that assemble the register, the dictionary and the journey
files from its own working folders (`build_register_v2.py`, `make_dictionary.py`,
`write_journeys.py`, `grade_review.py`) and two that re-check quoted passages against the web
(`verify_pass2_quotes.py`, `recheck_quotes_loose.py`). They are editorial assembly, depend on that
project's folder layout and a harness that is not part of this repository, and derive no table from
raw data. They stay there (`ASSUMPTIONS.md`, H0).

## Files beside the register

| File | What it is |
|---|---|
| `../parameter-register.csv` | The register: measured quantities, with value, range, sources and confidence |
| `../parameter-dictionary.csv` | A definition and needed form for each row |
| `../register-roles.csv` | For each register row, the role it plays in the simulator — input, stand-in input, comparison figure, or not modelled — and the kind of package that may carry it (`DEVELOPMENT_PLAN.md` §5.3). Research-side only; the engine never reads it |
| `../journey-row-parts.csv` | The nine journey rows split into the parts that are loaded and the parts that are not |
