# N5 — Doctors at night, the calls they get, and how soon they answer or come

Track N5 of part 6, stage D (H130), under `../M/M0-protocol.md`. Questions e, f and g. Proposed numbers are in
`N5-register-rows.csv` (Pass `N5`, names `p6d_`).

## The answer in a paragraph

A US night hospitalist most often covers **25 to 75 patients** and, if a physician, also takes **5 to 10 admissions**; a
few cover over 100. **Our medical doctor (four wards, 128 beds, about 96 patients at 75% occupancy) is above that range; our
surgical doctor (44 beds, about 33 patients) is inside it.** A US covering clinician gets **about 0.6 to 0.8 pages per patient a
night**, 1 to 3 an hour, most before 01:00 with a second rise at 05:00 to 08:00. Doctors call **roughly 30 to 60%** of them not
urgent. Most are settled by telephone: the doctor **goes to the bedside for 12 to 14%** of night calls in two US studies,
23% of those needing a clinical decision. A ward doctor answers a critical message in a **median of 3 min (IQR 2–17)**.
**Nobody was found to have measured, on US wards, how long the doctor takes to reach the bedside**, nor a number of calls
beyond which answers slow, nor how often a doctor refuses to come.

Marks: **[O]** full text retrieved and the relevant methods, results and tables read, not always every page;
**[OA]** abstract only, including conference abstracts, which have no full paper. Where a PubMed or PMC page was not
served, the same record was read through the Europe PMC or NCBI interface; the links are to the public page.

## (e) How many patients, and how many admissions

| Finding | Value | Source |
|---|---|---|
| Patients covered in a night, usual ranges | 25–75 | [Atlas 2021, US survey, 157 night hospitalists, 32 states](https://pubmed.ncbi.nlm.nih.gov/34030568/) [OA] |
| The same survey, the commonest answers | physicians: 25–50 (28%), 51–75 (23%); NP/PAs: 25–50 (38%), 51–75 (29%); some over 100 | [its conference abstract](https://shmabstracts.org/abstract/illuminating-the-darkness-a-national-survey-of-nocturnists-and-hospitalists-who-work-overnight/) [OA] |
| What most thought safe | 25–75 patients, for either | the same [OA] |
| Admissions in a night | physicians 5–10, NP/PAs 0–6 | Atlas 2021 [OA] |
| Agreeing care is safe, up to 5 admissions against more | 88% against 63% | Atlas 2021 [OA] |
| The same survey as a later review reads it | cover commonly 25–50; 1–10 admissions; 95% also cover, 68% also answer rapid response calls | [Haber 2025](https://escholarship.org/uc/item/91q31929) [O] |
| NP/PAs covering hospital medicine, one large academic group | mean 49.9 patients (SD 6.4) | [Bates 2020, 271 shifts](https://pubmed.ncbi.nlm.nih.gov/32160480/) [OA] |
| Pagers for hospital medicine, a 336-bed Seattle hospital | 22 by day, 4 by night | [Ferguson 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5174805/) [O] |
| Hospitalist admissions 19:00–07:00, whole hospital, Florida | 6.7 a night (not rural), 1.35 (rural); range 0.23–10.1; 80% before midnight | [Sanders 2014, state discharge data](https://pmc.ncbi.nlm.nih.gov/articles/PMC4188377/) [OA] |
| Toronto residents at night | 25 patients with a nocturnist, 40 without | [Dunbar-Yaffe 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248558/) [O] |
| US neurology resident at night | median 24 patients, 14 after an NP/PA was added | [Yu 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10091433/) [OA] |

**United Kingdom, for comparison.** At 23:00 on one night in 2009 the mean was **61 medical patients per doctor (range 1–400)**,
over 670 teams ([Goddard 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC4952159/) [OA]). The Royal College of
Physicians advises **one first-tier clinician per 100–120 inpatients** for a 16-hour on-call period, with a more senior registrar and,
in most hospitals, a separate admitting team; it calls the staffing its figure comes from "essentially inadequate"
([RCP 2018](https://rcp.ac.uk/media/r2hmkfdb/safe-medical-staffing_report_web-1.pdf) and [appendix 6](https://rcp.ac.uk/media/mufjx0k4/appendix-6_work-out-of-hours_0.pdf) [O]).

### How our hospital compares

At `bed_occupancy_rate` (75.3%), 128 beds are about 96 patients and 44 beds about 33 (derived).

- **Medical:** about 96 is above the usual US range (25–75) and under the UK advice, which assumes help we do not have. On US figures
  this is **two people's work**: two doctors would have about 48 each, Bates's figure. One is **possible but uncommon**: "some"
  respondents covered over 100. If the doctor also admits, Florida adds about 7 patients a night.
- **Surgical:** 33 is within the US range for hospitalists. **No figure for patients per surgical doctor at night was found.**
- The US survey was self-selected (a society's forum, then passed on) and did not report hospital type.
- **Do not divide beds by doctors.** All these figures count patients.

## (f) Pages and calls

### How many

| Setting | Pages per clinician | Per patient a night (derived) | Source |
|---|---|---|---|
| NP/PAs, hospital medicine, US academic | 40.8 a shift (SD 13.7) | **0.82** | Bates 2020 [OA] |
| Night intern and residents, Stanford | mean 24.6 a night (19.4 at the VA); interns' median 30; from under 10 to over 80 | – | [2019, 502,293 pages](https://pmc.ncbi.nlm.nih.gov/articles/PMC6733865/) [O] |
| Nocturnists, Utah, 18:00–06:00 | 32.2 a night (census not given) | – | [Mahlum 2023](https://shmabstracts.org/abstract/development-of-a-census-driven-equation-to-predict-cross-cover-workload/) [OA] |
| Residents, Edmonton, 15 h, 20–25 patients and consults | 13.8 a shift: 0.9 an hour | 0.55–0.69 | [Liu 2026, 969 pages](https://pmc.ncbi.nlm.nih.gov/articles/PMC13250421/) [O] |
| Interns, three US hospitals, 1988 | 1 an hour; five or more in an hour 24 times in 1,095 h | – | [Katz 1988](https://pubmed.ncbi.nlm.nih.gov/3200267/) [OA] |
| Interns, Halifax, 19:00–07:00, 1991 | 17 (range 6–33) | – | [Harvey 1994](https://pmc.ncbi.nlm.nih.gov/articles/PMC1336921/) [OA] |
| Surgery residents, US academic | 1.07 an hour (1,871 in 1,740 h); median 13 on nights (IQR 6–22), 11 on days | – | [Storino 2021](https://pubmed.ncbi.nlm.nih.gov/33812806/) [OA] |
| Surgery interns, Michigan, on call | 57 a shift (length not in the abstract) | – | [Patel 2010](https://pubmed.ncbi.nlm.nih.gov/20703470/) [OA] |
| Neurology resident, US | median 31.5 a night for 24 patients | 1.3 | Yu 2023 [OA] |
| UK team, **tasks**, not pages, 22:00–09:00 | – | **0.13**; weekend 0.19 | [RCP appendix 4](https://rcp.ac.uk/media/j1chcsjz/appendix-4_the-wayward-project-and-other-studies.pdf) [O] |
| Taiwan, calls by nurses, 23:00–08:00, 36 beds, no admissions | 847 in 730 nights | **0.03** | [Hsu 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4260207/) [O] |

**The sources disagree by a factor of more than 20 per patient, and this choice decides the doctor's night.** They count different
things: US counts take in every page (results, consults, bed messages); the UK counts tasks after a senior nurse has sorted
them and shared them with support workers, and leaves out admission wards; Taiwan's nurses logged calls in one unit where residents
could prescribe from a screen. For 96 patients, 0.82 a night is about 79 pages and at 11 min each over 14 h of work, which
one person cannot do; 0.13 is about 12 tasks and 2 h (derived). **Our model has no triage nurse, so the US rate is the nearer one,
but only for all pages together.** If the model generates only calls that need a decision, take 55% of it (below).

### By hour

- Stanford night float: heavy from about 20:00 to 01:00, a second peak at 06:00 as morning results arrive [O].
- Edmonton: peaks at 21:00–23:00 and 05:00–08:00, up to 1.7 an hour; the authors link them to nurses' shift change [O].
- Halifax: 27% of 19:00–07:00 calls came after midnight [OA]. Houston: 81% of 18:00–07:00 calls came by 02:00
  ([Bernstam 2007](https://pubmed.ncbi.nlm.nih.gov/17566544/) [OA]).
- Ottawa general surgery: mean gap 22 min at 16:00–20:00, 50 to 63 min at 00:00–06:00
  ([Witherspoon 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6929497/) [O]).

### What they are about

| Source | Shares |
|---|---|
| [Hanson 2015, night interns with no admitting duty, two Texas hospitals, 289 calls](https://cdn.mdedge.com/files/s3fs-public/pdfs/journals/jhm2315.pdf) [O] | needs a clinical decision 54.7%; only needs acknowledging 32.9%; pain 12.5%; nurses made 94.8% |
| [Fogerty 2013, Yale hospitalists at night, 124 inquiries](https://pmc.ncbi.nlm.nih.gov/articles/PMC4023161/) [O] | medicines 45%; plan of care 21%; clinical change 21% |
| Harvey 1994 [OA] | medicines 42%; assessing the patient 25%; laboratory results 18% |
| Liu 2026 [O] | patient care 52.6%; new consults 20%; clarifying orders 12.9%; results 8.8% |
| [Swedish, Seattle 2012, 1,542 pages](https://shmabstracts.org/?p=17726) [OA] | change in clinical status 25% |

### Urgent or not, and whether anything is done

| Finding | Value | Source |
|---|---|---|
| Not urgent, by the doctor or a reviewing doctor | 27.7% (62.1% urgent) | [Sun 2018, Stanford nights, 1,820 pages](https://pubmed.ncbi.nlm.nih.gov/29055898/) [OA] |
| | 38.2% (58.1% needed action within 1 h) | Liu 2026 [O] |
| | 53% can wait over 1 h, and 17% inappropriate (30% within 1 h) | [Patel 2006, Auckland, 844 calls](https://pubmed.ncbi.nlm.nih.gov/16582973/) [OA] |
| Tagged urgent **by the nurse**, daytime | 11% (13 of 116 a day, derived) | Ferguson 2016 [O] |
| Led to a new order | 61% | Harvey 1994 [OA] |
| Changed the patient's care | 47.8%; 32.3% useful with no change; 18.1% irrelevant, which includes duplicates and misdirected | Liu 2026 [O] |
| No action at all | 32% | [Beebe 1995, US children's hospital, 597 responses](https://pubmed.ncbi.nlm.nih.gov/7849881/) [OA] |

Studies of all a day's pages and of night calls agree that a third or more could wait. **A nurse's tag and a doctor's judgement of urgency are different
variables**: Beebe found the nurse's rating a poor guide to what the doctor did.

**Repeats.** No share of repeated calls was found. Nearest: 2.2 calls a stay for a patient with any (Bernstam);
1.3 inquiries per patient asked about in a night (Fogerty, derived).

**Time each takes.** Mean **11 min** a cross-cover encounter, 1 to 185 (Mahlum, watched for eight 6-hour shifts [OA]). UK measured means, with walking: clinical review
**10 min**, prescribing 7, reviewing a result 10, overall 10 (1,389 episodes, RCP appendix 4 [O]). The same appendix assumes 30 min for a
clinical review elsewhere: an estimate, not timed.

**Interruptions.** 65% of pages came during patient care (Katz [OA]); 64% (Liu, table 1 [O]; **its abstract says 52.6%,
which in the table is the share of pages *about* patient care**); 19% interrupted direct contact with a patient (Harvey [OA]). An evaluation of a new patient ran
7 to 11 min before being interrupted ([Lurie 1989](https://pubmed.ncbi.nlm.nih.gov/2725617/) [OA]).

### Do doctors answer more slowly when calls pile up?

**No source read gives a rate beyond which response slows.** What was read points both ways and none measures it on wards at night:

- Hospitalists' time to open a message (median 39 s, 13 messages an hour) **did not change with their census**
  ([Brickson 2024](https://pubmed.ncbi.nlm.nih.gov/39033420/) [OA]).
- Emergency residents paged more saw **no fewer** patients ([Mangino 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10689889/) [OA]).
- At Stanford each further page before a consult went with 1.06 min **more** boarding in the emergency department (0.51–1.32) [O]: an association;
  a busy night gives both.

This agrees with track M3. **Let slowness come from the queue; add no fatigue effect.**

## (g) Answering, coming, and in what order

### Telephoning back

| Finding | Value | Source |
|---|---|---|
| Critical message on **medical wards** to the doctor's response | median 3 min (IQR 2–17) | [Wong HJ 2017, Toronto, 93 patients later sent to intensive care](https://pubmed.ncbi.nlm.nih.gov/28241941/) [OA] |
| E-mails from ward nurses asking for an e-mailed reply | 50% got one, median 2.3 min | [Smith 2012, Toronto](https://pmc.ncbi.nlm.nih.gov/articles/PMC3613009/) [OA] |
| Intern opens a nurse's message, ward | median 35 s; longest delays at 08:00, shortest at 04:00; those over 1 h left out | [Tufts 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12021371/) [O] |
| One hospital's rule | urgent 10 min; not urgent 1 h | Ferguson 2016 [O] |

**No comparison of call-back time by night and by day was found**; opening a message (Tufts) is not answering it.

### Coming to the bedside

| Finding | Value | Source |
|---|---|---|
| Calls where the doctor saw the patient | **14.2%** (41 of 289): clinical 23.4%, pain 5.6%, administrative 2.1% | Hanson 2015 [O], total derived |
| | **12%** (14 inquiries) | Fogerty 2013 [O] |
| | 10%; 45% of those the nurse called an emergency, 9% of others | Beebe 1995 [OA] |
| | 20% (half were new consults), residents on call from home | [Thériault 2018, urology](https://pmc.ncbi.nlm.nih.gov/articles/PMC5937404/) [OA] |
| | 43.7% (288 of 659); within 15 min 28.2%, later 15.5% | Hsu 2014 [O], derived from table 3 |
| Handled over the phone | 66.8% (193 of 289, derived); clinical 49.4%, administrative 96.8% | Hanson 2015 [O] |
| Episode of concern to doctor, general wards at night, Scotland (Edinburgh, by the team's companion paper) | median **5 min** (score above 4), **10 min** (lower) | [Beckett 2009](https://pubmed.ncbi.nlm.nih.gov/21607208/) [OA] |
| UK audit, warning score 5 or more | half seen by a doctor at all; a third within 1 h | [Spiers 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4645861/) [O] |
| UK task, from doctor's acceptance to completion | urgent 75 min, routine 74; score above 4, 64 | [Blakey 2013, Nottingham, 17,424 tasks](https://pmc.ncbi.nlm.nih.gov/articles/PMC3767064/) [O] |

**The sources disagree on speed.** Edinburgh recorded episodes as they happened; the audit relied on patient notes, so a visit
not written down counts as none, and many high scores were never passed on. **No US ward figure, and no day against night comparison, was found.**

**How long a bedside review takes.** UK 8 min, 10 with the walk (1,031 reviews) [O]; a new patient's evaluation 17 to 31 min (Lurie [OA]).
A sick patient takes longer; no source separates them at night.

### In what order

**No study was found that watched the order a doctor takes calls in.** UK teams rank tasks red, amber, green by set rules, which is
policy. In practice Nottingham's urgent tasks were completed **no sooner** after acceptance than routine ones, though this hides the wait before
acceptance and the longer work urgent ones may need. Edinburgh's higher scores were seen sooner (5 against 10 min). A US qualitative study of four hospitals says
speed depends on the medium, how clear the message is, trust in the nurse, and the doctor's own view of urgency; a bare number on a pager gives no hint of it
([Manojlovich 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8140397/) [O]). So: urgent first **as the doctor sees it**, then oldest first, is a defensible assumption, not a finding.

### Declining, or answering without coming

- **Answering without coming is normal**: about 86 to 88% of US night calls.
- **Answering without doing anything**: 32% (Beebe). **Only acknowledging a critical message**: nearly a quarter (Wong HJ 2017).
- **Not answering a written request in kind**: 50% (Smith), some of whom may have telephoned or come.
- **Refusing to come when asked: no rate found.** Manojlovich reports nurses calling the rapid response team because a doctor did not respond, without a count.

## The register rows we were asked to check

| Rows | Verdict |
|---|---|
| 481 `p6_page_callback_time_min` (3 min, IQR 1–8, intensive care, 1990s) | **Better fit found**: Wong HJ 2017, on medical wards: the same median, **longer tail (IQR 2–17)**. Abstract only, critical messages only, in patients who deteriorated. Row proposed. |
| 482 `p6_page_late_share_15min` (0.17) | Nothing better. An upper quartile of 17 min puts at least a quarter beyond 15 min on wards, so 0.17 may be low. |
| 483 `p6_page_wrong_doctor_share` (0.14) | **Keep; it is already a ward figure.** The page the independent check could not open was opened here and gives 1,409 of 10,190, 14% (13–15), 22% of them in the evening; 53% of 213 reviewed were not urgent. It duplicates row 180, `m2_message_to_off_duty`. |
| 170–174 (`m2_alert_*`, `m2_notification_alone_effect`) | They concern **outpatient result alerts** (VA) and results pending at discharge, not calls to a covering doctor. **Do not use them for night pages**; use the rows here. Their lesson, that reading is not acting, is borne out by the quarter who only acknowledged. |
| 70 `page_response_time` (Assumed) | Can now be replaced by the ward row. |

## Using them, and the traps

- **Pick one denominator.** Either pages per patient-night × patients, or pages per clinician-hour. The second already contains the census: do not multiply it by more patients.
- **Do not add calls the model already makes.** Where our nurses raise calls from results, scores and pain, use the per-patient rate as a check on their sum, not as a second stream.
- **"Per page" is not "per task".** The 11 min is per encounter; many pages are acknowledged in far less, and no source gives that time.
- **A shorter call-back is not a shorter time to bedside.** Medians of 3 min and 5–10 min come from different hospitals, countries and patients: do not subtract them.
- **The bedside share is an average over all calls.** Apply it by kind: 23% clinical, 6% pain, 2% administrative. For high early-warning scores use more; Beebe's 45% for emergencies is of children, n = 20.
- Most sources are teaching hospitals. The Florida admissions figure is the only one here covering community hospitals broadly.

## No source found

Searched through Europe PMC, web search and the hospital medicine society's abstracts, on nocturnist, cross-cover, night float, on-call, pages, bleeps, Hospital at Night, callback and time to review:
patients per surgical doctor at night; US time from call to bedside on wards; call-back by night against day; the order of work as observed;
share of repeated calls; a rate at which response slows; how often a doctor refuses to come. **Not opened:** the full Atlas and Bates papers; Libby 1983 and Blum 1992 (scans).
