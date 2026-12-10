# I2 — Equipment: counts, cleaning, use, faults, repair, imaging uptime (H28)

Gathered 10 December 2026. Sources read online; nothing downloaded. Many device-planning sources
(PMC pages, OECD, CADTH, IMV) could not be opened, so several counts are **assumptions**, marked
so here and in the register. Figures seen only in search snippets are *unverified* and not used.

| Parameter | Value used | Source | Grade | Confidence |
|---|---|---|---|---|
| `ventilators_per_icu_bed` | 0.65 full-featured per staffed ICU bed (about 0.84 excluding neonatal beds); plus one transport unit per 6 ICU beds (assumption) | Rubinson et al., *Disaster Med Public Health Prep* 4(3):199-206, 2010: "acute care hospitals own 62,188 full-featured mechanical ventilators"; Halpern & Tan, SCCM 2020: "96,596 ICU beds" (ratio is our division) | A | Medium |
| `monitors_per_bed_by_unit` | ICU 1 per bed plus 1 transport monitor per 4 ICU beds; ED 1 per treatment space (assumption); ward 0.2 per bed plus 1 vital-signs cart per 7 beds (assumption); 5–10% spares | Qazi, "Patient monitor buying guide" (consultancy blog, 2026): "Approximately 1 transport monitor per 4 ICU beds" | C | Low (ICU Medium) |
| `infusion_pumps_per_bed` | Wards 0.26–0.48 per bed (existing row); ICU 2 per bed and ED 0.5 per space (assumption) | Existing register row; no US survey could be read | C | Assumed |
| `other_mobile_devices_per_hospital` | ECG cart: 1 per ward, 2 in the ED, 1 in ICU; defibrillator/crash cart 1 per care area; portable ultrasound 1 in ED, 1 in ICU, 1 shared; mobile X-ray 2 hospital-wide | Assumption: one crash cart per care area is usual code-response practice | C | Assumed |
| `device_cleaning_time_low_level` | Triangular(1, 2, 4) min hands-on wipe for a pump, monitor or ECG cart | Matterson et al., *J Hosp Infect* 152:138-141, 2024: cleaning effectively "ranged from 50 s … to 3 min 53 s" | B | Medium |
| `ultrasound_probe_hld_time` | 14 min (hydrogen peroxide; 32 with glutaraldehyde) for an endocavity probe | Johnson et al., *J Ultrasound Med* 32(10):1799-1804, 2013 | B | Medium |
| `ecg_recording_duration` | Triangular(5, 10, 15) min with set-up (assumption) | MedlinePlus (NLM): "An EKG test only takes a few minutes" | C | Low |
| `portable_xray_exam_duration` | Triangular(8, 13, 25) min | Lebherz-Eichinger et al., *ICU Management & Practice* 15(2), 2015 (25 min by cost accounting; overestimated) | C | Low |
| `ventilation_duration_days` | Lognormal, median 4 days, p90 about 14 days | Burns et al., *JAMA* 325(12):1173-1184, 2021: "2.9 vs 13.2 vs 4.1 days" by weaning route | A | Medium |
| `infusion_pump_use_per_patient_day` | Ward 0.35, ICU 2.5, ED 0.3 channels in use per occupied bed (assumption from density and 30–35% utilisation) | — | C | Assumed |
| `device_failure_rate_by_kind` | Corrective events per device-year: ventilator 1.07, defibrillator 0.96, central monitor 0.87, ECG 0.53, bedside monitor 0.29, pump 0.3 (existing assumption) | Iadanza et al., *Med Biol Eng Comput* 57:2215-2230, 2019 (open access, CC BY 4.0): ventilator "1.07 ± 0.12", ECG "0.53 ± 0.16"; 16,209 devices, 5 years | B | Medium |
| `repair_turnaround_days` | Lognormal, median 3 days (ventilator 3.1, monitor 2.7, ECG 2.9, defibrillator 1.7); pump median 4 | Iadanza 2019; Neogi et al., *Pediatr Qual Saf* 7(4):e585, 2022: "We sustained our median TAT of 4 days" | B | Medium |
| `imaging_equipment_uptime` | 97% over 24/7; about 4 unplanned outages a year, lognormal median 8 h (assumption); planned maintenance 4 h a month (assumption) | Regan & Loncoske, DOTmed 2015: "95-98 percent uptime guarantee" | C | Low |
| `ct_scanners_per_hospital` | 2 (one beside the ED) — the count is an assumption; US density is 42.6 per million (2020) | Martella et al., *Healthcare* 11(14):2078, 2023 (CC BY 4.0), Table 1 | A data / Assumed count | Low |
| `xray_rooms_per_hospital` | 3 fixed rooms (one for the ED) plus 2 mobile units | Assumption | C | Assumed |
| `borrow_fetch_time` | Triangular(5, 10, 30) min from a request to a device arriving from another unit or the store | Assumption; overlaps the existing `equipment_search_time` (about 20 min per nurse shift) | C | Assumed |
