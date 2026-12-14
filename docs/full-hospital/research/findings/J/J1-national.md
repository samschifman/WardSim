# J1 — The national standard: what was found (phase H65)

14 December 2026 (the machine's clock; the phase brief said 15 December — the `opened` dates in
`sources.csv` give the day the sources were actually read). Result: `standards/us-national/`
(11 who-arrives figures, 3 what-happens figures, no guard figures). Every figure was computed from
a source opened that day; nothing was taken from memory or from the parameter register's text.
The register's sources were reused only where they were opened again.

## Method

1. For each item of H65's "Do", look first for a public national source (CDC/NCHS, CMS Provider
   Data, NHSN, HCUP), then for open peer-reviewed papers (read in full text through Europe PMC's
   REST service; pmc.ncbi.nlm.nih.gov served a browser check and was not used).
2. For each figure, write down its cohort (ages, which visits or stays), its clock, its statistic,
   what it does with patients still in care, its year and its population, and compare with what
   the simulator can produce (J3). Keep only the figures that match field by field.
3. Bands from the source's own spread: standard errors (NHAMCS), the spread over weeks (NHSN), the
   spread over a source's own subgroups (no-shows). Where a source gives none, the band is set by
   hand and the note says how.

## Who arrives

**NHAMCS 2022 ED Summary Tables** (Cairns and Kang, NCHS; public domain; 16,025 records,
155.4 million visits). The simulator's adult population was itself drawn from NHAMCS's published
rows for ages 15 and over (`ed_visits_by_age_sex`), so the same rows are used here, weighted by
their visit counts (thousands): 15-24 20,675; 25-44 39,547; 45-64 35,778; 65-74 15,552; 75+ 17,383
(total 128,935).

- **Triage level (Table 6).** Shares of all visits aged 15+: level 1 1.15%, 2 11.29%, 3 35.38%,
  4 16.84%, 5 1.51%; the remaining 33.8% are "no triage" or "unknown or blank". Divided by the
  66.17% triaged: **1.74 / 17.06 / 53.46 / 25.45 / 2.29%** (the register's PUF computation gave
  1.8 / 17.2 / 53.7 / 25.0 / 2.3 — consistent). The division assumes untriaged visits are like
  triaged ones; NHAMCS says "no triage" includes visits admitted or treated at once, so level 1 and
  2 are probably a little under-counted.
- **Reason for visit (Table 9).** Only reasons that appear in every age-and-sex list for 15-64
  and 65+ can be summed for adults: abdominal pain 11,632 thousand of 128,977 (**9.02%**), chest
  pain 8,112 (**6.29%**), shortness of breath 5,342 (**4.14%**). The simulator's inputs are the
  all-ages row (8.4, 5.4, 3.8%): for adults all three are higher. Headache, fever, cough,
  vomiting, back symptoms, unspecified pain and psychological symptoms are missing from at least
  one adult list and cannot be summed.
- **Admitted (Table 24).** Admissions aged 15+ 16,833 thousand of 128,935 thousand visits:
  **13.06%** (band from the admissions' standard errors: 11.44-14.67%). "Admit to this hospital"
  excludes observation (2.5% of visits), transfers (2.4%) and deaths in the ED (Table 23).
- **To critical care (Table 23).** 3,105 of 17,803 thousand admissions (17.4%, all ages); no age
  split. If no admitted child went to critical care the adult share is 3,105/16,833 = 18.4%.
  Figure **17.9%**, the middle; band 10.9-25.4% (the range widened by 2 relative standard errors
  of the critical-care count, 584/3,105).
- **By ambulance (Table 4):** 19.5% of visits aged 15+. Not used: the simulator has no mode of
  arrival.
- **Hour and weekday of arrival.** Not in the published tables (only "after business hours":
  56.3%, all ages). The register's curves were computed from the public-use file in an earlier
  session; recomputing them needs the file downloaded (wanted).
- **Month of arrival.** No open national monthly series for adult ED visits was reached. HCUP's
  NEDS has one, through HCUPnet's interactive query, which was not reached (wanted).
- **Outpatient non-attendance.** No national figure exists in the open. Amagai et al., npj
  Digital Medicine 2024 (CC BY, full text read): 444,752 adults, 1,973,098 outpatient encounters,
  nine specialties, one Illinois network, January 2021-July 2022; 4.27% overall. Table 1's
  in-person encounters (the simulator's clinic is in person): (21,009 + 47,094 + 12,464) /
  (186,927 + 1,405,374 + 177,864) = **4.55%**; band from its own subgroups' in-person rates,
  3.3% to 11.2%. The register's 7% rests on other single systems not reopened here.
- **Visits a day for a 200-bed hospital, direct admissions, planned admissions.** No open figure.
  Visits a day per bed is in AHA Hospital Statistics (paywalled). Planned admissions are filled
  by the hospital's own rooms and sessions and belong to stage two (§4.3).

## What happens

- **Occupancy (NHSN Hospital Respiratory Data, weekly, by jurisdiction; data.cdc.gov ua7e-t2fy).**
  Reporting is mandated from 1 November 2024. Fields 2b/3b (adult inpatient beds, occupied: these
  include observation, overflow, surge, psychiatric, rehabilitation and ICU beds) and 4b/5b (adult
  ICU beds, occupied), each Wednesday (Table of Instructions 57.101, opened). Over the 52 weeks
  ending 6 December 2025 to 28 November 2026, jurisdiction USA (81.5-91.7% of hospitals
  reporting):
  - adult non-critical-care, (3b - 5b)/(2b - 4b): mean **76.0%**, weekly range 70.1-79.0%,
    10th-90th percentile **72.8-78.0%**;
  - adult critical care, 5b/4b: mean **72.9%**, range 69.7-78.0%, 10th-90th **70.8-75.6%**.
  These replace the register's 75.3% (Leuchter 2025, not reopened), which was over all staffed
  beds. The ratios are bed-weighted across all hospital sizes; a 200-bed community hospital may
  run lower than the national ratio.
- **Critical-care stay (eICU Collaborative Research Database; Pollard et al., Scientific Data
  2018, CC BY, full text read).** Table 1: 200,859 unit stays, 335 units, 208 US hospitals,
  2014-2015: unit stay median **1.57 days** (IQR 0.82-2.97); hospital stay median 5.49
  (2.90-10.04). Adult unit types; the paper does not say "adults" in words (age median 65, IQR
  53-76). Band 1.2-2.0 days set by hand: the source gives the spread of stays, not of hospitals'
  medians. The register cites O'Halloran et al. 2020 for the same 1.57; that paper is closed and
  was not opened, so this standard cites the data paper. **Circularity:** the simulator draws the
  stay a patient needs from this figure (`critical-care-length`, assumption s), so a comparison
  tests how much the hospital's delays lengthen the stay, not whether the need is right.
- **Emergency department times.** Every open figure found is over all ages or is a statistic of
  hospitals, or both (J3 rows B1-B9): NHAMCS Table 3 (median wait to see a clinician 16.0 min,
  mean 38.1, all ages; time in ED in bands only), CMS OP-18 (2025: 18a 168, 18b 162, 18c 257,
  18d 287 minutes; by ED volume 18b low 123, medium 165, high 203, very high 200) and OP-22 (2%,
  2024) — OP-18's population is "any ED patient" with no age limit (specification manual v10.0,
  opened), Janke et al. 2022 (hospital-month medians of boarding from Epic's benchmarking: 2.00 h
  in January 2020, 3.42 h in December 2021; 6.58 h when occupancy was above 85%), and Canellas et
  al. 2023 (EDBA, ED-level medians, 2018: admitted 289, discharged 147 minutes; the printed IQRs
  do not contain the medians). None is in the standard.
- **Inpatient stay.** NHAMCS Table 24 gives the mean stay of patients admitted from the ED in
  whole days (all ages 5.9; weighted over ages 15+: 6.04 days). Not used: a mean of the whole
  hospital stay counted in days, where the simulator measures ward stays in elapsed time and has
  no point for leaving the hospital (J3 B15).
- **Laboratory, imaging, operating suite, clinic, transport, cleaning.** No open national figure
  with a clock the simulator has. Gabriel et al. 2022 (PACU median 84 minutes, IQR 63-112) was
  opened: one freestanding ambulatory surgery centre, all ages — not used. Dhanik et al. 2024 (CT
  order to completion, median 108 minutes, one Boston ED) was seen only through a search summary,
  not opened, and its clock starts at an order the simulator does not mark.

## Wanted (paywalled or not reached) and what each would add

| Wanted | Why not opened | What it would add |
|---|---|---|
| **NHAMCS 2022 public-use file** (CDC FTP, free) | A data download; not done without Sam's say-so | Adult (18+) ED length of stay for discharged and admitted, boarding, left without being seen, wait to first clinician by triage level (the waits-by-acuity guard), hour and weekday curves, tests ordered, every reason for visit — the whole ED part of `what_happens`, adult and national. The scripts that computed the register's pass-2 figures are in `docs/full-hospital/research/analysis/nhamcs2022_ed.py`; rerunning them on the downloaded file would give these figures with an opened source. |
| AHA Hospital Statistics / AHA Annual Survey | Paywalled | ED visits a year per bed for 150-250-bed community hospitals (the `ed-arrivals-per-day` rate); admissions per bed. |
| CAP Q-Probes (laboratory turnaround) | Paywalled | Receipt-to-result turnaround percentiles across US laboratories, the clock the simulator has (`specimen-received` to `result-ready`). |
| A radiology report-turnaround benchmark (examination complete to final report, ED) | None open found | `imaging-done` to `imaging-reported`. |
| O'Halloran et al., Crit Care Med 2020 | Closed | Hospital characteristics behind eICU's ICU stays, to narrow the band for a 200-bed hospital. |
| Oostrom, Einav, Finkelstein, Health Affairs 2017 (clinic wait) | Not reopened (publisher) | Clinic wait; its clock must be checked against the judge's "later of check-in and booked start". |
| HCUPnet (NEDS, NIS) queries | Interactive application, not reached by the fetch tool | Monthly pattern of adult ED visits nationally; share of adult stays admitted through the ED; adult length of stay. |
| EDBA Data Guide | Members only | ED-level medians by volume band, adult EDs apart. |
| MGMA no-show benchmarks | Paywalled | A national outpatient non-attendance figure in place of one network's. |
| A national first-case on-time share (within 5 minutes of booked start) | None open found | `first-case-on-time-share` (now expressible: `booked-start`, `at_most`). The register's 76% (VA) was not reopened. |
| Current Hospital OQR specifications manual (QualityNet) | Not opened (only v10.0, 2017, on a third-party host) | Confirms OP-18's population today. |
| Bouldin et al. 2013 (falls), Kohn et al. 2020 (off-service) | Europe PMC served the full text of neither (author manuscripts; render refused) | Guard figures (J4); both were confirmed in K3 on 11 December. |

## Notes for the review

- The contract has no field for a **share of a mix** (a need's value, a month of arrival). The
  standards use a convention in `numerator` (`need:<need>=<value>`, `arrived@month=<n>`),
  documented in `standards/README.md`. Proposed for `CHANGES_NEEDED.md`: a cohort-like
  `numerator_needs` and an arrival-time bucket in `MeasureSpec`, so a judge need not parse strings.
- **Population labels are free text.** "adults" here means the source's adult cut (15+, 18+ or
  19+), stated in each note. A vocabulary of populations would let two parties see the cut.
- The national standard's `what_happens` is thin (3 figures) because of the all-ages problem;
  the public-use file is the single largest gain available.
