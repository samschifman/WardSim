# L9 — The independent check of part 5's numbers

As for the register (`docs/research/independent-check.md`): every row of the tracks that propose
numbers was checked by a subagent that did not find it and did not read the finding, only each
row's definition, claimed value, population and links. Full tables:
`L9-check-L1-L2.md`, `L9-check-L2b.md`, `L9-check-L3-L5.md`, `L9-check-L4.md`. L6 (codes,
verified on `tx.fhir.org/r4` as found) and L7 (forms to borrow) propose no register rows.

| Track | Rows | Yes | Partly | No | Could not open |
|---|---|---|---|---|---|
| L1 early-warning scores | 21 | 21 | 0 | 0 | 0 |
| L2 how ward patients get worse | 30 | 27 | 3 | 0 | 0 |
| L2b trouble that begins in hospital | 78 | 70 | 8 | 0 | 0 |
| L3 readings | 34 | 32 | 2 | 0 | 0 |
| L4 response teams | 17 | 12 | 4 | 1 | 0 |
| L5 backgrounds | 35 | 32 | 3 | 0 | 0 |
| **All** | **215** | **194** | **20** | **1** | **0** |

(L1 and L2 were checked together: 51 rows, 48 yes and 3 partly; the split above follows the
check's table. The register gained 211 rows: four names appear in two tracks.)

**The one "no", corrected:** `p5_rrt_night_rate_ratio` was 0.83, a night rate against the 24-hour
mean; against the rest of the day it is 0.76 (Lyons) and 0.57 (Churpek). Now 0.76, range
0.57–0.76.

**"Partly", each noted on its row** (column Notes, "Independent check"): definitions narrower or
wider than the source (`p5_news_lead_time_h` counts encounters that never crossed at 0 h; L4's
calls per 1,000 admissions from two sources that count admissions with a call; the definition of
"missed" observations is more than two-thirds of the interval overdue), populations (Chen 2015 is
Australian, Sefton 2017 is paediatric), small transcriptions (Magill 23.6% and 18.8%; a range per
100 admissions, not per 1,000 patient-days; an SD of 7.65%, not 7.5%), and two sources a row joined
(Torvik's two cohorts; Rhee's and Manzoor's hospital-onset sepsis, the latter's link corrected to
PMID 42752912).

No row was dropped. Every derived figure the checkers recomputed matched.
