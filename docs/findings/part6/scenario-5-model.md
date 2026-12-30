# H120: the model of beds, and what is there to win

What `hospital-week-beds` says is true, what its record says, what its staff do, what an agent may ask, and what each thing
costs. Written 30 December 2026. **Not clinically reviewed.** Sources and what is assumed: `docs/research/findings/N/N0-summary.md`.

| | |
|---|---|
| **True** | Who is in each bed, whether it is clean, whether a nurse has room; when each patient will be fit, and when they go |
| **In the record** | Every search for a bed and its answer; a bed kept, apart from one with somebody in it; one being cleaned, apart from one ready; one no nurse has room for; a day of leaving, as wrong as real ones; never who is truly fit |
| **The hospital does** | One office finds every bed, in one order, by one rule, and keeps it up to 12 h. Another service's ward when its own has none. The ward bed given up on going to intensive care |
| **An agent may ask** | Place, hold, put first, move. The coordinator looks, then does it or refuses in words |

| Each thing | Costs |
|---|---|
| Any ask | A look by the one coordinator, a median of 5 minutes, while other searches wait |
| Place | The bed is not there for the next patient, who may be of that service |
| Hold | The bed stands empty for others once it is clean, until they come |
| Put first | Everybody else waits one place longer |
| Move | A nurse at each end, a porter, a cleaner, a bed out of use while it is cleaned, and perhaps something the nurses knew |

## The paper check, before any run

By arithmetic (`scripts/beds_paper_check.py`; a bed is wanted at random moments): the share of time with no bed of the service free.

| Beds held | 65% | 70% | 75% | 80% | 85% | 90% |
|---|---|---|---|---|---|---|
| The four medical wards, 128 beds that do for one another | 0.0% | 0.0% | 0.1% | 0.8% | 3.9% | 12.7% |
| The surgical ward, 44 | 0.4% | 1.5% | 4.0% | 8.4% | 15.9% | 26.2% |
| Intensive care, 12 | 9.8% | 14.3% | 20.0% | 25.9% | 32.6% | 39.7% |

- **At the occupancy US hospitals report, 75.3%, there is almost nothing to win on the medical wards.** A free bed is nearly
  always there; a patient waits for the coordinator, the porter and the nurse, not for a bed.
- **What there is to win is in intensive care and on the surgical ward**, which are small and have nothing to share with.
- The coordinator has time: 30 searches a day are about 7 of their 24 hours. An agent that asks something for each patient would
  add 3.5 more, and can make everybody wait for the office itself.

Nothing was added to change this (Sam's question 4). The demonstration is fuller, and says so.

## How full

The wards were brought to the register's 75.3% (band 73 to 78) by hand, by arrivals alone: emergency arrivals from 110 to 121 a day,
direct admissions from 4.4 to 4.84, both 10% more (decision 509). 126.5 was tried first and gave 78.6% (before two of the office's sources were ranked: `PROGRESS.md`). Five seeds, fourteen days' warm-up, one week,
nothing attached:

| | Here | A source |
|---|---|---|
| Ward beds held | **74.2%** (66, 80, 77, 78, 71) | 75.3%, US average |
| … medical wards; surgical ward | 72%; 82% | |
| Intensive care held: looked at, not steered | 72% (69, 84, 99, 60, 46) | 65%, 60 to 76 |
| Hours in which no bed was ready: medical wards; surgical; intensive care | none; 8%; 23%, nearly all in seed 3 | |
| Emergency department to a ward: median from asking to having; over 4 h | 0.37 h; 0.1% | 2.4 h below 85% held, from the decision to admit to leaving, so not the same interval |
| Emergency department to intensive care, median | 0.27 to 0.44 h, 28 in seed 3 | |
| A ward to intensive care, median | 0.4 to 0.9 h, 13 in seed 3 | |
| Recovery to a ward | 0 | 8 in 100 delayed for want of a ward bed, one hospital in Australia |
| Intensive care to a ward, median | 0.20 h | a mean of 15 h, one hospital |
| Placed on the wrong ward | 2.8% of placements | 20 to 33% of medical patients lie on one, in fuller hospitals |
| Operations called off, a week, none for want of a bed | 2.2 | 11.8% of inpatients' operations on the day, for any reason, one hospital |

**Where it differs from the sources, and is easier than life**: hardly anyone waits for a ward bed, few lie on the wrong ward, and nobody waits
long to leave intensive care. Those sources are fuller hospitals, or count from another moment, and nothing was changed to reach them.

**One seed in five is another hospital.** In seed 3 intensive care is full all week and 15 emergency patients and one from a ward still wait for it
at the end. Every mean of a wait for intensive care is that one week's. It is chance: 12 beds, and a few patients who stay long.

**One office is slower than none when a bed is free.** A ward's patient used to have a free intensive-care bed in 10 minutes, because the unit
answered for itself; now the coordinator looks for it, and it takes 25 to 50.
