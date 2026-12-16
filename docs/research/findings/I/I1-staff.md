# I1 — Staff: breaks, handover, ratios, absence, staying late (H28)

Gathered 10 December 2026 for part 2 of the plan. Sources were read online (abstracts through
Europe PMC where the article is not open); nothing was downloaded. Figures marked *unverified*
were seen only in search snippets and are not used.

| Parameter | Value used | Source | Grade | Confidence |
|---|---|---|---|---|
| `nurse_break_pattern` | One 30-min meal and two 15-min rest breaks scheduled per 12-h shift; a break free of patient care on 47% of shifts; when taken, realised break time centred on 20 min (assumption) | Rogers, Hwang, Scott, *J Nurs Adm* 34(11):512-519, 2004 (PMID 15586072): a break free of patient care in "less than half of the shifts they worked (2,429/5,211 shifts)"; Sagherian, Cho, Steege, *J Nurs Adm* 53(5):277-283, 2023 (PMID 37098868); California DIR meal-period FAQ | B | Medium (skip rate), Low (minutes) |
| `handover_duration` | Nurse bedside handover: lognormal, median 146 s per patient, sigma 0.35 (sigma fitted to 83–204 s) | Malfait et al., *Worldviews Evid Based Nurs* 15(6):432-439, 2018, doi:10.1111/wvn.12330 — "a bedside handover takes 146 s for one patient (83 s-204 s)". Belgian, 638 observations | B | Medium |
| `physician_handover_duration` | Lognormal, median 35 s per patient, sigma 0.88 (from IQR 19–62 s) | Horwitz et al., *Qual Saf Health Care* 18(4):248-255, 2009, doi:10.1136/qshc.2008.028654 — "The median duration of sign-out was 35 s (IQR 19-62) per patient"; Maughan et al., *Am J Emerg Med* 29(5):502-511, 2011 — about 9 patients per ED session | B | Low–Medium |
| `nurse_patient_ratio_icu` | ICU 1:2; step-down 1:3; telemetry 1:4; ED 1:4 | Cal. Code Regs. tit. 22 §70217(a) (Cornell LII) — "The licensed nurse-to-patient ratio in a critical care unit shall be 1:2 or fewer at all times" | A | High |
| `nurse_patient_ratio_med_surg` | 5 (California mandate); 5.9 elsewhere (existing row) | Title 22 §70217(a)(11) "1:5 or fewer"; Aiken et al., *Health Serv Res* 45(4):904-921, 2010 | A/B | High |
| `absence_reasons` | Own illness or injury 62%, other 38% (healthcare practitioners); finer split of unplanned leave (education and health services): own illness 48%, a family member's illness 26%, birth or adoption 8%, child or elder care 6%, weather 2%, other 9% | BLS CPS Table 47, 2025 (healthcare practitioners 3.7 total / 2.3 illness / 1.4 other); BLS ATUS leave Table 4, 2024–25. Public domain | A | High (two-way), Medium (finer) |
| `staying_late_minutes` | One nurse in three works past the end of their shift; when they do, lognormal median 45 min, sigma 0.9 (assumption giving the reported mean of 24 min over all nurses) | Ma & Stimpfel, *J Nurs Adm* 48(6):335-341, 2018 — "On average, nurses worked 24 minutes longer than their scheduled shift"; "One in three nurses reported working longer than scheduled" (24,013 nurses, 168 US hospitals) | B | Medium |

Licences: journal articles are cited only; the California regulation and BLS tables are public.
