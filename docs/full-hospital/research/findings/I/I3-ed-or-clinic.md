# I3 — Emergency patients, the operating suite, outpatient clinics (H28)

Gathered 10 December 2026. Sources read online; nothing was saved to disk by hand.

## Emergency patients — NHAMCS 2022 published tables

Cairns C, Kang K. *National Hospital Ambulatory Medical Care Survey: 2022 Emergency Department
Summary Tables.* NCHS/CDC, 2024. https://cdc.gov/nchs/data/nhamcs/web_tables/2022-nhamcs-ed-web-tables.pdf
— US federal government work, public domain. 2022 was NHAMCS's last year. Grade A, confidence High.

| Parameter | Value | Table |
|---|---|---|
| `ed_reason_for_visit_shares` | Abdominal pain (S545) 8.4%; chest pain (S050) 5.4%; cough (S440) 3.8%; shortness of breath (S415) 3.8%; fever (S010) 3.8%; headache (S210) 2.7%; pain, site not specified (S055) 2.2%; back symptoms (S905) 2.1%; vomiting (S530) 1.9%; psychological or mental symptoms (S165) 1.9%; all other reasons 64.1% | Table 9 (only ten rows are published) |
| `ed_visits_by_age_sex` | All ages: under 15 17.0%, 15–24 13.3%, 25–44 25.5%, 45–64 23.0%, 65–74 10.0%, 75+ 11.2%; female 54.6%, male 45.4%. Ages 15 and over (our arithmetic): 15–24 16.0, 25–44 30.7, 45–64 27.7, 65–74 12.0, 75+ 13.5; female 55.8%, male 44.2% | Table 1 |
| `ed_reason_by_immediacy` | **Not published.** No 2022 table crosses reason with triage level (Tables 6, 9, 10, 11 checked) | — |

Also from the same tables: median wait to see a clinician 16.0 min (Table 3).

## Operating suite

| Parameter | Value | Source | Grade | Confidence |
|---|---|---|---|---|
| `or_rooms_per_hospital` | 8 (assumption near the US average of 9 per hospital) | Definitive Healthcare, "Number of hospital operating rooms by U.S. region", 2025: "averaging 9 ORs per hospital" | C | Low |
| `or_session_hours` | First case 07:30 on weekdays; 8-hour elective day to 15:30; after hours one room for emergencies (assumption) | Hoffman et al., *BMC Med Educ* 19:446, 2019 (CC BY): "start time of 0730 h"; Dexter, Osman, Epstein, *Local Reg Anesth* 12:37-46, 2019 | B | Medium; after hours Assumed |
| `case_duration_mix` | Outpatient in-room lognormal median 75 min (IQR 49–113, sigma about 0.62); inpatient median about 140 min, sigma about 0.45 (derived: NSQIP operative mean 126 min plus about 30 min anaesthesia-controlled time) | Gabriel et al., *Anesth Analg* 135:159-169, 2022: "median (quartiles) OR case time was 74.5 (49–113) minutes"; Magno-Padron et al., *Langenbecks Arch Surg* 407:829-833, 2022 (NSQIP, 1.95M cases); Kodali et al., *J Med Syst* 38:11, 2014 | B | Medium (outpatient), Low–Medium (inpatient) |
| `late_start_minutes` | 60% of first cases within 5 min; the rest late by exponential minutes, mean 15, capped at 120 (assumption calibrated to Hoffman: mean +4.9, SD 15.9, median 0). The latest room overruns its day on 59% of days | Hoffman 2019; Dexter 2019: "on 58.9% of days" | B | Low–Medium |
| `day_of_surgery_cancellation_rate` (refresh) | 5% for a US hospital (replacing the multi-country 14%): 7.5% at one academic OR (inpatients 18.1%, outpatients 4.6%), 1.2% after preoperative screening | Xue et al., *J Anesth Clin Res* 4(5), 2013; Olson & Dhakal, *Perioper Med* 4, 2015 | B | Medium |
| `pacu_los` (refresh) | Lognormal median 80 min (IQR 63–112) | Gabriel 2022: "PACU length of stay was 84 (63–112) minutes" | B | Medium |
| `turnover_time` | Unchanged (assumption, median 35 min): no US multi-site source could be opened | — | — | Assumed |

## Outpatient clinic

| Parameter | Value | Source | Grade | Confidence |
|---|---|---|---|---|
| `clinic_session_shape` | Half-day sessions of 4 hours (08:00–12:00, 13:00–17:00); 20-min slots for established and 40-min for new patients (assumption), about 10–12 patients a session | Volk et al., *J Ambul Care Manage* 43:81-88, 2020: "standardized to 4-hour periods"; NAMCS 1999 (NCHS, public domain): face-to-face 19.3 min | B | Medium (length), Low (slots) |
| `clinic_arrival_punctuality` | Check-in minus appointment: median −5.7 min; 67.6% on time; about P5 −40 and P95 +20 min | Oostrom, Einav, Finkelstein, *Health Aff* 36(5), 2017, appendix (21.4M visits) | A | High |
| `clinic_wait_time` | From the later of check-in and appointment time to being seen: median 4.1 min; 22.4% over 15 min, 9.1% over 30, 5.5% over 40 | Oostrom et al. 2017, appendix A2, A4 | A | High |
