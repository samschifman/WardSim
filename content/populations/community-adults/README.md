# Population package: `community-adults`

Adults who come unscheduled to the emergency department of a general acute-care community
hospital in the United States, with the shape of 2022.

A population says **who comes through the door and what they need**. It names services, never
units, so it runs unchanged against any hospital that offers those services. **Volume belongs
here**: this population is written for a catchment of about 40,000 adult emergency visits a year
(110 a day), and says so in `population.yaml`.

## Who arrives, and when

| | Value | Register row | Confidence |
|---|---|---|---|
| Arrivals a day | 110 | `ed_arrivals_per_day` | **Assumed** — the register holds shares, not a level |
| By hour of day | peak 10–11h (6.7% of the day), trough 03–04h (1.7%) | `arrivals_by_hour` | High — NHAMCS 2022, computed |
| By weekday | Monday 16.8% … Saturday 12.1% | `arrivals_by_weekday` | High — NHAMCS 2022, computed |
| By month | flat | `seasonal_variation` | Assumed — not loaded; the register's own value is "flat" |

## The journeys

Seven researched conditions, and everyone else by triage level. Shares of adult visits, each
condition's triage mix, and admission by triage level for the rest are **computed from the public
NHAMCS 2022 file** (`research/analysis/nhamcs2022_condition_mix.py`, register row
`ed_condition_shares`). Admission and critical-care shares for the conditions are from the journey
research (`research/findings/G/`, register rows `journey_g1_branches` … `journey_g8_branches`).

| Journey | Share of visits | Admitted | Notes |
|---|---|---|---|
| `possible-acs` — chest pain, possible acute coronary syndrome (G3) | 4.93% | 18% | |
| `pneumonia` (G7) | 0.88% | 40% | |
| `copd` — COPD exacerbation (G6) | 0.68% | 32% | |
| `heart-failure` (G5) | 0.57% | 72% | |
| `sepsis` (G4) | 0.34% | 91% | triage mix from 29 records: an indication only |
| `appendicitis` (G8) | 0.24% | 95% | from 24 records: an indication only |
| `hip-fracture` (G1) | 0.24% | 81% | triage mix from 15 records: an indication only |
| `other-level-1` … `other-level-5` — every other visit, by triage level | 92.1% in all | 45 / 28 / 12 / 2.3 / 2.0% | |

Splitting "everyone else" by triage level keeps what the national data shows: the sicker the
patient at triage, the likelier the admission.

**Only the branch shares of the journey rows are loaded.** Their step timings and, for hip
fracture, the UK audit's targets are not (`research/journey-row-parts.csv`): a run produces
timings, and a target is never an input.

## What is drawn for each patient, once, at arrival

A patient's whole clinical course is drawn at arrival from their own random stream, stored on the
patient, and never redrawn or changed by delay.

| Need | What it decides in a hospital | Register row | Confidence |
|---|---|---|---|
| `triage-level` | who is seen first | `ed_condition_shares`, `triage_level_shares` | High for the rest; Low for small conditions |
| `disposition` — home, admit, critical-care, transfer | whether a bed is asked for | journey rows; `ed_admission_rate`; `ed_disposition_assumptions` | Medium; the critical-care and transfer shares for "everyone else" are **assumed** |
| `needs-lab`, `needs-imaging` | which test steps a visit includes | `ed_test_ordering_shares` | **Assumed** |
| `assessment-time`, `treatment-time` | how long the clinical work takes: the medically necessary time | `ed_step_durations` | **Assumed** |
| `leaving-hazard` | the chance, hour by hour, that the patient gives up waiting to be seen | `lwbs_wait_curve` | **Assumed** |

`leaving-hazard` is the patient's own behaviour, so it belongs here and not with the hospital or
with staff behaviour. It is the register's curve: nothing in the first half hour, then 2% an hour
after one hour's wait, 4.7% after two, 7.3% after three and 10% an hour from four hours on — none
of it at triage levels 1 and 2, half of it at level 3, all of it at levels 4 and 5. A hospital's
chain names the need on the step a patient waits for; the consequences plug-in looks once for
each hour waited. The register's *rate* of leaving without being seen (`lwbs_rate`) is what a run
produces, and is loaded nowhere.

## After the emergency department

A patient whose disposition is admission then needs `inpatient-stay` (or `critical-care-stay`). In
`community-200` those are stand-ins.
