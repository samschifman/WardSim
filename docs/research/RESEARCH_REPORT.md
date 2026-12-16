# Pass 2 report (final)

Completed 2026-12-07. Steps 1-8 of plan section 11.6 done. Target setting kept as written in 11.3 (Sam confirmed).

## What changed from the first pass
- **Grading.** Every first-pass entry in B-H was graded against a one-sentence definition (`review/`). None reached A; 13 were B, 47 C, 13 X (excluded: they measure something else, e.g. the 53.2% "arrivals by hour", the 5.7-minute transport *reduction*, the 86.8% *faster* search).
- **National data instead of narrow studies.** The ED group is now computed from the NHAMCS 2022 public-use file (24-hour and 7-day arrival curves, triage shares, LOS distributions by disposition, admission, boarding, LWBS, and ED branches for seven journey conditions). Other national sources used: CMS Care Compare (readmissions, ED medians, LWBS), HCUP NIS 2022 (LOS distribution, disposition), BLS (absence), openFDA (pump recalls), Medicare follow-up and NAMCS studies, Epic Signal multi-organisation audit logs (EHR time).
- **Shapes.** Lognormal parameters for ED LOS (discharged, admitted), boarding, inpatient LOS; 24-h and 7-day curves; category tables. Scripts are in `analysis/`, tables in `tables/`.
- **Journeys.** All nine now have 6-7 steps with guideline or audit timings; every first-pass guideline link was opened (four failed and were replaced). G9 still has no branch data.
- **Prior art read in depth** (`deep/`, 12 notes + synthesis): nothing found already does what this project plans; EDSim is the nearest working code; the Clinical Environment Simulator (Nature Medicine 2026) states a similar idea.
- **Register v2** (`register/parameter-register.v2.csv`): the first-pass register showed 62 "checked" rows and 0 "assumed". The v2 register is honest about the gaps.

## Counts by confidence (82 parameters)
| Confidence | Rows |
|---|---|
| High | 15 |
| Medium | 12 |
| Low | 23 |
| Assumed | 32 |

High rows: ED arrivals by hour and weekday, triage shares, ED LOS (discharged, admitted), ED admission rate, LWBS, bed occupancy, 30-day readmissions, EHR time and after-hours EHR time, and the chest pain, HF, COPD and pneumonia journey branches.

## Step 7 checks
- Independent agent check of the 49 new A/B entries: 25 yes, 23 partly, 1 could not open, 0 no. It independently recomputed four NHAMCS figures and the openFDA counts, which matched exactly. One entry downgraded (G2 NSQIP home-discharge share, page unopenable). Details: `checks/independent-check.md`.
- The verbatim quote checker could not run: all publisher hosts (PMC, PubMed, journals) are outside the session's network allowlist.

## Still missing, and why
- **No source found above grade C (Assumed, 32):** mostly operational process times inside hospitals that are rarely published from multi-site data: bed turnaround, transport demand and response, pharmacy delivery, pump utilisation and failures, equipment search, imaging turnaround, PACU times and holds, OR turnover, case mix, add-ons, cases per room, post-op ICU, discharge delays, intrahospital transfers, clinic throughput and direct admissions, 7-day follow-up, page response, verification dynamics, nurse task split (only a pre-EHR study), rule review time, G9 branches, seasonality. Each has a proposed value, a wide range and the reasoning in the register.
- **Blocked by access:** LOS by service line (HCUP trend tables; hcup-us.ahrq.gov not on allowlist); national operative times by procedure (ACS NSQIP PUF, needs a participating-hospital contact); OR timestamps, turnover, PACU (MOVER, needs a DUA); intrahospital transfers and discharge hour at patient level (MIMIC-IV, needs PhysioNet credentialing).

## What the prior-art read means for the design
- Use a DES core; give simulated staff stateful rules (Lim 2013 "pseudo-agents") rather than LLMs; borrow SPAR-H-style error multipliers and an asymmetric trust update for human behaviour.
- Choose a clock-coupling rule that charges agent latency (token or measured-time charge on an event scheduler) rather than a frozen lockstep like EDSim's. The options and trade-offs are in `deep/prior-art-synthesis.md`; the choice is Sam's.
- Expose a FHIR interface (as H-AdminSim and MedAgentBench do); score on simulated outcomes with seeded, partly hidden scenario sets and pass^k over repeated runs; inject the MAST failure modes.
- Read the full CES paper before claiming novelty.

## Needs a person
1. Add `hcup-us.ahrq.gov` (and, for re-running verify.py, `pmc.ncbi.nlm.nih.gov`, `pubmed.ncbi.nlm.nih.gov`) to the allowlist.
2. Apply for PhysioNet credentialing (MIMIC-IV / MIMIC-IV-ED) and the MOVER data use agreement; ask a contact at an ACS NSQIP hospital about the PUF.
3. Review the 32 Assumed rows, especially OR, PACU and transport, where a person with operational experience could replace assumptions quickly.
4. Decide the clock-coupling approach and whether "pump" means device or channel (pumps_per_bed sources differ ten-fold).

## File map
`parameter-dictionary.csv`, `review/` (step 1), `deep/` (step 2), `datasets/datasets.md` (step 3), `results/B-H/` and `tables/` (steps 4-6), `checks/` (step 7), `register/parameter-register.v2.csv` (step 8), `analysis/` (all scripts).
