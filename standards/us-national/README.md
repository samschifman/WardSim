# us-national — the United States, nationally

Built in H65 (14 December 2026) from sources opened that day. Research notes:
`docs/full-hospital/research/findings/J/J1-national.md`; every figure considered, usable or not:
`J3-comparability.md`; the guards: `J4-guards.md`.

## What it holds

**Who arrives (11 figures).**

| Figure | Value | Band | Source |
|---|---|---|---|
| Triage level 1-5, of triaged adult ED arrivals | 1.7%, 17.1%, 53.5%, 25.5%, 2.3% | about +/- 2 SE each | NHAMCS 2022, Table 6, ages 15+ |
| Principal reason: abdominal pain, chest pain, shortness of breath | 9.0%, 6.3%, 4.1% | +/- 2 SE | NHAMCS 2022, Table 9, ages 15+ |
| Adult ED arrivals admitted to the same hospital | 13.1% | 11.4-14.7% | NHAMCS 2022, Table 24 |
| Of those admitted, to critical care | 17.9% | 10.9-25.4% | NHAMCS 2022, Table 23 (bounded for adults) |
| Booked in-person outpatient visits not attended | 4.6% | 3.3-11.2% | Amagai et al. 2024 (one Illinois network) |

**What happens (3 figures).**

| Figure | Value | Band | Source |
|---|---|---|---|
| Adult non-critical-care beds occupied (level) | 76.0% | 72.8-78.0% | NHSN weekly, Dec 2025-Nov 2026 |
| Adult critical-care beds occupied (level) | 72.9% | 70.8-75.6% | NHSN weekly, Dec 2025-Nov 2026 |
| Critical-care unit stay, median | 1.57 days | 1.2-2.0 | eICU-CRD, 2014-2015 |

No guard has a figure: J4 explains, guard by guard, why only a direction can be justified.

## What it does not hold, and why (in short; J3 in full)

- **Emergency department times, left without being seen, boarding.** Every open national figure
  (NHAMCS Table 3, CMS OP-18 and OP-22, Epic and EDBA benchmarks) is over **all ages**, or is a
  hospital-level statistic, or both. The adult cut exists only in the NHAMCS public-use file,
  which needs a data download (wanted list, J1).
- **Hour of day and weekday of arrival.** NHAMCS publishes neither in its tables; the register's
  curves were computed from the public-use file (wanted).
- **Month of arrival, nationally.** No open national monthly series for adults was found;
  California has one (`us-california`).
- **Arrival by ambulance** (19.5% of visits aged 15+, NHAMCS Table 4): the simulator has no
  arrival mode.
- **Inpatient length of stay.** Published as a mean of whole days over the hospital stay (NHAMCS
  Table 24, HCUP); the simulator measures ward stays in elapsed time and has no point for leaving
  the hospital.
- **Laboratory and imaging turnaround, operating suite, clinic wait, transport and cleaning.**
  No open national figure with a clock the simulator has; single-site studies or paywalled
  benchmarks only (J1 wanted list).
- **ED visits a day for a 200-bed hospital.** Not published openly (AHA Hospital Statistics is
  paywalled); the simulator's 110 a day is a sizing assumption, and a rate depends on it.

## How the numbers were derived

Adults from NHAMCS's published tables: the rows for 15-24, 25-44, 45-64 and 65 and older (or
65-74 and 75 and older) weighted by each row's visits. Bands from the published standard errors,
combined as if the rows were independent (so a little too narrow). Occupancy from NHSN's
Wednesday counts summed over reporting hospitals, the adult non-critical-care figure as adult
inpatient minus adult ICU. The arithmetic is in J1.
