# H119: what the sources give, and what is assumed

One table for the plan's rows a to k. The evidence, source by source, is in `N1`, `N2` and `N3`; the figures, in
`docs/research/parameter-register.csv` (rows `p6c_…`). **Assumed** marks what no source was found for, wherever it appears. Every
source was opened and read, but for two whose tables stand behind a check for people (Xue 2013, Olson 2015): nothing rests on them.

| Row | The question | What was found | Used here |
|---|---|---|---|
| a | In what order are patients given beds? | No published US policy. One US textbook's order: needs intensive care, after an operation, after a catheter, transfers and direct admissions, the emergency department; the longest wait first within each. Others rank otherwise or not at all. **Low** | That order by where a patient is, `p6c_bed_queue_order`; where those leaving intensive care come is **Assumed** |
| b | Which free beds can a patient not use? | 18 to 23% of requests need isolation; its cost in waiting is not measured | Not modelled (decision 510) |
| c | When does another service's ward do, how often, and what follows? | It comes of no bed being free; no source has a fixed time. 20 to 33% of medical patients in the hospitals studied; no rate against occupancy. Its effect on the stay is disputed | At once when none is free. Four hours' wait for one being cleaned is **Assumed**. No effect on the stay |
| d | What does waiting for a bed in the emergency department cost? | Waits of 2.4 h below 85% occupancy and 6.6 h above. Harm: studies disagree | Measured, and given no harm |
| e | Intensive care: how full, and what does waiting cost, in and out? | About 65% full in a hospital of this kind (60 to 76). Each hour's delay from a ward, 3% higher odds of death. Waiting to leave: a mean of 15.1 h in one hospital | The band; the waits are measured, and nobody dies. **Assumed**: the ward bed is given up on going up |
| f | How often is an operation called off for want of a bed? | No US figure for that reason alone; all reasons, up to 22%. Delays in recovery are counted instead | None called off (decision 504) |
| g | How right is an expected day of leaving? | Right to the day 23.6% on admission, 24.7% at 48 h, 33.6% at 24 h; within a day 46.3, 63.6, 79.5%. In the record for 54% the day before. Of those a morning meeting named, 65% went | All of it. The hour it is written, 10:00, is **Assumed** |
| h | Nurses' work for an arrival and a leaving | Receiving a patient moved, 24.6 minutes; sending one, 17.7 | Both, for a move |
| i | What does a move cost? | 9 to 10% of medical admissions in one hospital are moved within 6 hours because the first bed was wrong. Facts lost at a move: no figure | The same chance of losing one as at a change of shift: **Assumed** |
| j | How long is a bed kept for someone who has not come? | None found | 12 h, **Assumed** |
| k | The codes | HL7 v2 table 0116 `O` `U` `C` `H`; LOINC 94664-0, anticipated discharge date | Verified on tx.fhir.org, 30 December 2026 |

**Assumed besides**, because an agent's asks are this simulator's own: the coordinator's look at one (a median of 5 minutes), how long
a ward or bed named is kept to (4 h), how long a bed not free yet may be held (12 h), and how long a move is looked for (24 h).
