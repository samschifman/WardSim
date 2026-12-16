# Datasets (pass 2, step 3)

Written 2026-12-07. Every fact below comes from a page opened in this session (URL given). Items marked **not opened** are candidates only.

**Environment note.** Direct downloads were blocked in this session: the proxy refused cdc.gov, ftp.cdc.gov, api.fda.gov, physionet.org and eutils.ncbi.nlm.nih.gov from both my workspace and Sam's computer (403 at CONNECT). No table was computed from a public-use file. Section C says exactly what to download and compute once access is allowed.

## A. Dataset catalogue

### A1. NHAMCS 2022 Emergency Department public-use file (CDC/NCHS) - United States, national
- **Contents.** 16,025 ED visit records from 319 responding hospitals (466 sampled, 386 in scope); 2022 was the final NHAMCS year; ~155 million weighted visits. Source: documentation https://ftp.cdc.gov/pub/HEALTH_STATISTICS/NCHS/Dataset_Documentation/NHAMCS/doc22-ed-508.pdf; readme https://ftp.cdc.gov/pub/health_statistics/nchs/dataset_documentation/NHAMCS/readme2022.txt (file `ed2022.zip`, 1.6 MB compressed / 37.3 MB); NCHS Data Brief 503 https://www.cdc.gov/nchs/products/databriefs/db503.htm.
- **Variables confirmed in the documentation.** `ARRTIME` (arrival, 24-h hhmm), `VDAYR` (day of week), `VMONTH` (month; documentation advises caution), `IMMEDR` (triage 1-5), `WAITTIME` (minutes to provider), `LOV` (length of visit, minutes), `ADMITHOS`, `TRANOTH`, `TRANPSYC`, `LWBS`, `LBTC`, `LEFTAMA`, `OBSDIS`, `BOARDED` (minutes from admit order to leaving the ED; 0-4206), `REGION`, `MSA`, weights `PATWT` and `EDWT`, design variables `CSTRATM` and `CPSUM`. Bed size and ownership were not seen in the parts read.
- **Parameters it can supply (form).** `arrivals_by_hour` (24-h curve), `arrivals_by_weekday` (7-day curve), `seasonal_variation` (12 months, with caution), `triage_level_shares` (5 levels), `ed_los_discharged` and `ed_los_admitted` (distributions from LOV by disposition), `ed_admission_rate` (single value and by triage level), `boarding_time` (distribution from BOARDED), `lwbs_rate`. Likely A grade for all of them (national, US, 2022) once computed.
- **Access.** Public domain, free download, no application. Time: minutes.
- **Published tables.** Yes: 2022 ED Summary Tables (PDF) https://www.cdc.gov/nchs/data/nhamcs/web_tables/2022-nhamcs-ed-web-tables.pdf, released 2024-10-30 (listed at https://cdc.gov/nchs/ahcd/web_tables.htm). They include tables of visits; whether they include arrival hour and LOV quantiles was not checked because the PDF could not be fetched here.

### A2. National Hospital Care Survey (NHCS) and NAMCS (CDC/NCHS)
- NHCS now collects ED-use data previously gathered by NHAMCS (https://cdc.gov/nchs/nhamcs). Access terms for its record-level files were not opened this session.
- NAMCS (ambulatory): a 2022 Health Center Component public-use file was released in July 2024 (https://cdc.gov/nchs/ahcd/new_ahcd.htm). Could supply `visit_length` and visits per clinician if it carries time-with-clinician; variables **not opened**.

### A3. HCUP NEDS, NIS, NRD (AHRQ) - United States, national
- NEDS covers ED visits whether or not they end in admission, 2006 onward; NIS (from 1988), NRD (from 2010), NASS (from 2016) also exist (https://hcup-us.ahrq.gov/overview.jsp, NEDS brochure https://hcup-us.ahrq.gov/news/exhibit_booth/neds_brochure.jsp).
- **Parameters.** `ed_admission_rate`, `discharge_disposition_shares`, `los_by_service` and `los_distribution_shape` (NIS), `readmission_30d_by_condition` (NRD). NEDS/NIS have no clock times, so no hourly curves.
- **Access.** Purchase through the HCUP Central Distributor with an online Data Use Agreement and training. Price not checked. **Free route:** HCUPnet (https://datatools.ahrq.gov/hcupnet) gives national tables instantly; also HCUP Statistical Briefs and NEDS summary statistics (https://hcup-us.ahrq.gov/db/nation/neds/nedssummstats.jsp). HCUPnet should be tried first in step 4.

### A4. CMS Provider Data Catalog: Timely and Effective Care - United States, hospital-level
- Hospital, state and national files; ED measures include OP-18 (median time from arrival to departure) and ED-2 strata (median admit decision time to ED departure). Example records show reporting period 07/01/2024-06/30/2025 (https://data.cms.gov/provider-data/api/1/datastore/query/d2k3-k3ac/0; catalog https://catalog.data.gov/dataset/timely-and-effective-care-national; ED-2 listed in https://qualityreportingcenter.com/globalassets/2025/11/iqr/2025-28-pi_oct-2025_go-live_datrel__ovrvw.final_508.pdf).
- **Parameters.** Medians of `ed_los_discharged` (OP-18b) and `boarding_time` (ED-2) by hospital, which can be filtered to community hospitals of 150-400 beds if joined to a bed-count source; readmission measures for `readmission_30d_by_condition`.
- **Access.** Public, free, CSV and API. Medians only, no distributions.

### A5. MIMIC-IV, MIMIC-IV-ED and their open demos (PhysioNet; Beth Israel Deaconess, Boston) - United States, single academic centre
- MIMIC-IV-ED v2.2: ~425,000 ED stays, 2011-2019; `edstays` (intime/outtime), `triage` with ESI acuity (no separate triage time; use `intime`) (https://physionet.org/content/mimic-iv-ed/, https://mimic.mit.edu/docs/iv/modules/ed/triage). MIMIC-IV v3.1 links ED, admissions, transfers (first-pass J4).
- **Access.** Credentialed: PhysioNet registration, identity check, human-subjects training, data use agreement (https://physionet.org/content/mimic-iv-ed-demo/). Usually days to a few weeks (not stated on the page).
- **Open demos.** MIMIC-IV demo v2.2 (100 patients, ODbL, `hosp` and `icu` modules; https://physionet.org/content/mimic-iv-demo/) and MIMIC-IV-ED demo (same 100 patients). Dates are shifted, removing year, season and day of week. 100 patients is too few to set values; useful for building and testing the pipeline only.
- **Parameters (full data).** `intrahospital_transfer_rate` (transfers table), `discharge_hour_distribution`, `ed_los_*`, `boarding_time`, `triage_level_shares`, `los_distribution_shape`. Single tertiary centre, so grade B at best; time of day survives date shifting but weekday and season do not.

### A6. eICU-CRD (PhysioNet) - United States, multi-centre ICU
- 200,000+ ICU admissions from hospitals discharged 2014-2015; restricted (credentialed) access (first-pass J4, https://physionet.org/content/eicu-crd/). ICU only; limited use for our ward/ED parameters.

### A7. Surgical datasets with case timestamps
- **MOVER** (UC Irvine Medical Center, US): 83,468 surgeries, 58,799 patients, adult patients 2015-2022; EHR records plus waveforms; free to researchers who sign a data use agreement (https://mover.ics.uci.edu/, https://archive.ics.uci.edu/dataset/877, DOI 10.24432/C5VS5G). Could supply `case_duration_by_procedure`, `duration_distribution`, `turnover_time`, `first_case_on_time_rate`, possibly `pacu_los`, `add_on_case_rate` (if scheduled vs actual times exist). Single US academic centre: grade B. Variable list not checked.
- **INSPIRE** (Seoul National University Hospital, Korea): ~130,000 operations over a ten-year period starting 2011, credentialed PhysioNet access; includes OR, ward and ICU vitals and LOS (https://www.physionet.org/content/inspire/, PMC11192876). Non-target country: grade C for times, but useful for distribution shape.
- **VitalDB** (Seoul): 6,388 non-cardiac surgeries, 2016-2017, open (synapse.koreamed.org review). Too small and non-target.
- **ACS NSQIP Participant Use Data File** (US multi-site): 2020 PUF had 902,968 cases from 706 sites and 275 variables; requested online and confirmed with a participating site's programme contact (https://facs.org/media/4wub1i5o/nsqip_puf_userguide_2020.pdf; 2024 guide https://www.facs.org/media/sx1h1xcx/nsqip-puf-userguide-2024.pdf). Requires affiliation with a participating hospital. Whether operative time variables are included was not checked in the guide text read. Would give national operative duration by CPT: grade A candidate.

### A8. Device recall and adverse-event databases (FDA) - United States, national
- **FDA Medical Device Recalls database**: per-recall records with class, product code (infusion pumps = `FRN`), dates initiated/posted, status, quantity in commerce (e.g. https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRes/res.cfm?id=203160).
- **openFDA device recall API**: JSON, 2002 onward, updated weekly (https://open.fda.gov/apis/device/recall).
- **Parameters.** `recall_frequency` (count of class I-II recalls for product code FRN per year, derived). Grade A for "recalls per year in the US market"; mapping to "per hospital" needs an assumption on fleet makeup.
- **Access.** Public, free, no key needed for low volume. MAUDE adverse-event reports (`equipment_failure_rate` context) **not opened**; reports are not rates.

### A9. Labour statistics for absence - United States, national
- **BLS CPS Table 47**, Absences from work of employed full-time wage and salary workers by occupation and industry, annual (e.g. 2024 https://www.bls.gov/cps/data/aa2024/cpsaat47.htm). Gives absence rate and lost worktime rate (hours absent as % of hours usually worked), split into illness/injury and other reasons; excludes vacation and personal days.
- **Parameter.** `unplanned_absence_rate` (lost worktime rate for healthcare practitioner occupations or the hospital industry row). The specific healthcare rows were not read this session. Grade A candidate (national, US, definition close: unplanned absence as % of hours).
- **Access.** Public; HTML, PDF, XLSX.

### A10. England: NHS A&E statistics - United Kingdom (England), national
- **Hospital Accident & Emergency Activity 2024-25** (NHS England Digital, ECDS): 27.4 million attendances; analysis by time of arrival and day of week, time in A&E, waits for admission (https://digital.nhs.uk/data-and-information/publications/statistical/hospital-accident--emergency-activity/2024-25).
- **Monthly A&E Attendances and Emergency Admissions** (NHS England): monthly XLS/CSV, decision-to-admit delays over 4 and 12 hours (https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/).
- **Parameters.** Fallback for `arrivals_by_hour` and `arrivals_by_weekday` (grade B: country off) if NHAMCS cannot be computed; boarding context.
- **Access.** Public XLS/CSV; no application.

### A11. Not opened this session (check in step 4)
- NHS England Hospital Admitted Patient Care Activity (LOS, discharge destination).
- CIHI (Canada) NACRS/DAD indicator tables; AIHW (Australia) hospital statistics.
- NHSN or vendor audit-log datasets for EHR time (group H).

## B. What the datasets mean for steps 4-6

| Group | Best dataset route | Can it supply the whole group? |
|---|---|---|
| B (ED) | NHAMCS 2022 public-use file: arrivals by hour/weekday, triage shares, LOS by disposition, admission, boarding, LWBS | Nearly. It covers 7 of the 8 B parameters still needing work (all but `boarding_vs_occupancy`), and could also upgrade `ed_admission_rate` and `boarding_time`; staffing is not in it. Step 4 should compute from it rather than search literature, once downloads are allowed. |
| C (ward) | HCUPnet (LOS, disposition), CMS (readmissions), MIMIC-IV (discharge hour, transfers; application) | No single source. |
| D (surgery) | NSQIP PUF (duration by procedure) or MOVER (durations, turnover, on-time starts) | Partly; both need an application. |
| F (resources) | openFDA (recalls), BLS (absence) | Only F6 recalls and F7 absence. |
| Others | Literature search in steps 4-6 | - |

## C. Downloads and computations waiting for network access

Run these when cdc.gov, ftp.cdc.gov, api.fda.gov and physionet.org are reachable (or download by hand and drop files into `research/pass2/tables/_inputs/`). Each result becomes a derived entry (`"derived": true`) with the script saved under `pass2/analysis/`.

1. **NHAMCS 2022 ED** - download `ed2022.zip` from the NCHS FTP dataset folder (https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/NHAMCS/) plus the SAS/Stata input statements from the same site. Restrict to adults (age ≥ 18) and all visits otherwise. Using `PATWT` and design variables `CSTRATM`/`CPSUM` (Taylor linearisation, e.g. Python `samplics` or R `survey`), compute:
   - weighted share of visits by arrival hour (floor of `ARRTIME`/100) → `tables/B1/arrivals_by_hour.csv` (24 rows, share and SE);
   - weighted share by `VDAYR` → `tables/B1/arrivals_by_weekday.csv`; by `VMONTH` → `seasonal_variation.csv` (flag the documented caution);
   - weighted share by `IMMEDR` 1-5 (report unknown/no-triage separately) → `tables/B2/triage_level_shares.csv`;
   - weighted quantiles (10, 25, 50, 75, 90) of `LOV` for visits with `ADMITHOS`=1 and for visits with none of admit/transfer/LWBS/LBTC/AMA → `tables/B3/ed_los_by_disposition.csv`, plus a lognormal fit from the quantiles;
   - weighted `ADMITHOS` share, overall and by `IMMEDR` → `tables/B4/ed_admission_rate.csv`;
   - weighted quantiles of `BOARDED` (valid ≥ 0) → `tables/B5/boarding_time.csv`;
   - weighted share with `LWBS`=1 (and `LBTC`) → `tables/B6/lwbs_rate.csv`.
   Note in every entry: 2022 data, single year, national, general and specialty hospitals combined.
2. **NHAMCS 2022 ED Summary Tables PDF** - open https://www.cdc.gov/nchs/data/nhamcs/web_tables/2022-nhamcs-ed-web-tables.pdf and copy any table already giving the items above (lets the computed values be cross-checked).
3. **openFDA recalls** - query `https://api.fda.gov/device/recall.json?search=product_code:FRN&limit=1000` (paginate with `skip`), count distinct recall events by year of `event_date_initiated` and by class (class from the recall database if not in the API record) for 2015-2025 → `tables/F6/infusion_pump_recalls_by_year.csv`; report mean and range per year.
4. **BLS CPS Table 47** - open the 2023, 2024 and 2025 annual tables; copy rows for "Healthcare practitioners and technical occupations", "Healthcare support occupations" and the "Hospitals" industry row (lost worktime rate, illness/injury and total) → `tables/F7/bls_absence.csv`. This one is a page fetch, so it can be done in step 4 even without downloads.
5. **MIMIC-IV demo** (pipeline test only; 100 patients) - download https://physionet.org/content/mimic-iv-demo/2.2/ and write the transfer-count and discharge-hour scripts so they can be rerun on full MIMIC-IV after credentialing.
6. **CMS Timely and Effective Care, hospital file** - download the CSV, keep OP-18b and ED-2 strata; join to bed counts (CMS Provider of Services file, **not opened**) to filter 150-400 beds; report the median and IQR across hospitals → `tables/B3/cms_op18b.csv`, `tables/B5/cms_ed2.csv`.

## D. Applications and actions that need a person

| Item | Who | What it unlocks | Effort |
|---|---|---|---|
| Allow cdc.gov, ftp.cdc.gov, api.fda.gov, data.cms.gov, physionet.org in the session network settings | Sam | Computations C1-C3, C5, C6 | Settings change |
| PhysioNet credentialing (identity check, human-participant training, DUA) for MIMIC-IV / MIMIC-IV-ED | Sam | Transfers, discharge hour, ED timestamps (C5 on full data) | Days to weeks |
| MOVER data use agreement | Sam | OR durations, turnover, on-time starts | Short form |
| ACS NSQIP PUF request | Needs a participating hospital contact | National operative durations by procedure | Depends on affiliation |
| HCUP purchase (NIS/NEDS/NRD) | Optional; try HCUPnet first | LOS distributions, readmissions by condition | Paid; DUA and training |
