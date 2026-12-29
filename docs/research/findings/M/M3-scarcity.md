# M3 — Scarcity, follow-through, and what acting costs

Track M3 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under `M0-protocol.md`.
Request rows c, d and e. Proposed numbers are in `M3-register-rows.csv` (Pass `M3`, names `p6_`).

## The answer in a paragraph

**The response team is seldom short, and nothing opened says otherwise.** What a call costs is taken
from its members' other work: in a one-state US survey only 23% of hospitals (17% of community
hospitals) had a nurse dedicated to the team, so elsewhere the nurse comes from intensive care or
the emergency department. The one study that counted what slipped found **0.21 small disruptions per
person attending**, 99.5% of them of the lowest severity, and no harm. **Ward nurses are the scarcer
resource**: about 5.4 to 5.6 patients each in US surveys (hospital means 3.3 to 9.7), and **14% of
general-ward shifts at least eight nurse-hours below target** at one US centre. When one patient on
a ward has a critical event, the odds of another on that ward having one in the next six hours are
1.18 times higher, but the absolute rise is tiny and the cause is not shown. **Requests to doctors
are mostly answered in minutes with a long tail**: in the one study of pages with timings, median
3 min, 17% at 15 min or more, one of 403 never answered, but in intensive care in the 1990s. **No
source gives the share of ward requests for review that go unanswered, or what staff did next as a
share.** Interruptions have a sourced cost for medicines (**12.7% more clinical errors each**).
Whether many alarms or calls slow the answer to later ones is **unresolved**: the studies conflict,
and the one in adults found no effect.

Marks: **[O]** full text opened and read; **[OA]** abstract only.

## Q1. The team when not on a call, and what waits when it goes

### Who they are

| Finding | Value | Source |
|---|---|---|
| Hospitals with a dedicated team nurse | 7 of 31 (23%): six who also round, one who does not | Stolldorf 2015, one US state [O] |
| The same, community / academic hospitals | 17% / 43% | Stolldorf [O] |
| Teams including an intensive care or emergency nurse | 94% | Stolldorf [O] |
| Teams including a respiratory therapist | 90% | Stolldorf [O] |
| Teams of 1–3 people / 4–5 people | 68% / 32% | Stolldorf [O] |
| Hospitals with one team / two or more | 84% / 16% | Stolldorf [O] |
| Members change daily | 70% of hospitals | Mitchell 2019 (five states, 107 surveys) [O] |

Stolldorf's sample is small (31 hospitals, 58% response) but is the best fit to our setting: 71% were
community hospitals and the mean size was 295 beds. It says dedicated nurses must be given other
duties, since calls are sporadic. A nurse who is not dedicated may keep a patient assignment while
on a call; **how often they do was not measured**.

Mitchell's two surveys (this one, and the 103-hospital one behind `p5_rrt_team_roles`) do not ask
whether members are dedicated. In interviews at nine US hospitals, dedicated staff without competing
duties were typical of the hospitals with the best cardiac-arrest results (Dukes 2019 [OA]). One large
US hospital took the nurse from its intensive care units in rotation in 2009–11 and made the post
dedicated from 2012 (Kollef 2014 [O]).

### What slips when they go

- **Counted once.** At a 650-bed Sydney hospital, 332 calls drew 2,663 attendances, about eight people
  a call. Staff reported 378 incidents: **213.7 per 1,000 attendances (95% CI 194.8–233.5)**, 1.1 a
  call; doctors 243.0, nurses 156.8. Of these 376 were of minimum severity and 2 minor; there were no
  adverse events. The commonest were disrupted normal duties, ward rounds and patient reviews. In both
  minor incidents (a patient left the ward; a patient fell, unhurt) the patient's own nurse was
  at the call (Concord 2014 [O]). For a US team of three this would be about 0.6 a call (derived).
- **In intensive care: not shown.** At an Australian hospital with 6,955 calls in 16 months, two
  dedicated nurses cut the share of calls attended by nurses with a dual role from 39.4% to 11.6%. **No
  significant link was found between intensive care's adverse events and calls** (r = −0.483, p = 0.58).
  Calls attended by dual-role nurses had higher odds of death (3.0, 1.8–5.1), but these are unadjusted
  and patients may differ, so they are not used (Fildes 2025 [O]). That hospital took about 14 calls a
  day; ours takes about one.
- A review of nine studies says dual roles add workload and risk, and that little has been published
  on the nurse's absence (Fildes 2022 [OA]). Its abstract gives no figure.

### On the ward where it happens

At 13 US medical-surgical wards of about 20 beds (83,723 admissions), one critical event (arrest,
transfer to intensive care, or death) in the last six hours went with adjusted odds of **1.18
(1.07–1.31)** of an arrest or transfer among the *other* patients in the next six, and more than one
event with 1.53 (1.03–2.18). The absolute rise was **0.6 per 1,000 six-hour patient-blocks** after one
event: on a 20-bed ward, about one extra event for every 80 (derived). Other patients were also slightly
less likely to be discharged (0.94, 0.92–0.96). The authors offer diverted attention as an explanation;
the study cannot show it (Volchenboum 2016 [O]). The exposure is a critical event, **not a team call**.
The letter's text appears to swap its two unadjusted rates (the wider interval sits with "one event"),
so only the adjusted figures are used.

### Is the team short?

**No.** At the sourced 30 calls per 1,000 admissions and 35 min a call, one team is busy a few per cent
of the time; H99 measured about 5 of 168 hours and no call that found both responders busy. The
register already holds the overlap (`p5_rrt_concurrent_call_share`, 6.3%). Stolldorf gives one more
check: **0.85 calls per bed a year in community hospitals**, 1.18 in hospitals of 151–500 beds (17
hospitals reporting). For 200 beds that is 170 to 236 a year, or **3.3 to 4.5 a week** (derived), against
8.8 a week in the calibrated settled hospital. The unit is beds, not admissions, and the survey is
small with much missing, so it is a second opinion, not a correction.

**Confidence:** High that the team is seldom busy; Medium on who is dedicated; Low on what slips
in a US community hospital.

## Q2. Ward nursing hours, patients per nurse, and short shifts

| Unit | RN hours a patient-day | Other nursing hours | Source |
|---|---|---|---|
| Medical-surgical | 5.8 | 2.8 | Staggs 2014: 2,567 units, 2011 [O] |
| Medical | 5.8 | 2.8 | the same, 2,010 units [O] |
| Surgical | 6.0 | 2.8 | the same, 1,395 units [O] |
| Medical-surgical | 5.04 (SD 1.68) | 3.04 (LPN 0.65, aide 2.39) | Lake 2010: 2004 data [O] |

These hospitals volunteer their data and staff more richly than most: 7.86 against 6.06 RN hours a
patient-day for general hospitals, hospital-wide (Lake 2010 [O]). For our setting, 5.8 is towards
the upper end.

**Patients per nurse.** Nurses reported 5.9 (New York) and 5.2 (Illinois) on medical-surgical units,
over 254 hospitals, ranging from 3.3 to 9.7 by hospital; 5.4 outside New York City (Lasater 2021 [O]). The
register's `nurse_patient_ratio_ward` (5.9, range 3–9, one state) agrees and **needs no new row**; this
source could raise its confidence. Dividing 24 by 5.8 hours gives 4.1 patients a nurse (derived). The two
differ because the hours count every RN giving direct care and come from better-staffed hospitals.

**By shift: only the direction.** General units at one large US centre had higher targets by day than
by night (Needleman 2011 [O]; its table of values is an image and could not be read). No US figure for
patients per nurse by day and night was found.

**How often short.**

| Setting | Share of shifts at least 8 RN-hours below what was expected | Source |
|---|---|---|
| US tertiary centre, general units | **14.0%**; days and evenings more often | Needleman 2011 [O] |
| The same, step-down / intensive care / all | 18.7% / 19.4% / 15.9% | Needleman 2011 [O] |
| Canadian university hospital, medical-surgical | 20.9%: day 28.2%, evening 22.2%, night 12.3% | Rochefort 2020 [O] |

Needleman measured against a target for the patients present; Rochefort against the unit's own average
for that shift. Both use eight-hour shifts, so "short" means **at least one nurse missing**. How
much more than that is not reported. Both are teaching hospitals, and the US one was well staffed
overall, so 14% may be low for a community hospital. Each such shift a patient was exposed to went
with a 2% higher hazard of death (1.01–1.03) (Needleman). The register already has effects of this kind
(`p5_low_staffing_day_mortality_hazard`, `p5_missed_obs_staffing_irr`).

**What nurses say slips** (their own reports, not counts): on medical-surgical units, 42.8% reported
missed surveillance, 40.6% medicines not given on time, and 65.3% work often interrupted or
delayed for want of staff (Lasater 2021 [O]).

**Confidence:** High on hours and ratio; Medium on short shifts; Low by time of day.

## Q3. Requests for a review: answered, late, or not

**How soon a page is answered.**

| Finding | Value | Source |
|---|---|---|
| Median, all pages | 3 min (IQR 1–8), n = 402 | Moss 1999, two US hospitals [O] |
| Residents, fellows and assistants / attendings | 2 (1–5) / 5 (2–15) min | Moss [O] |
| Reached through an office or answering service | 9 min (3–29) | Moss [O] |
| Answered at 15 min or later | 70 of 402, **17%** (derived); junior staff 6%, attendings 31% | Moss [O] |
| By day / by night | 24% / 10% | Moss [O] |
| Never answered | 1 of 403 | Moss [O] |
| Secure messages with a reply, all roles | median 2.4 min (IQR 0.65–15) | Baratta 2023, 14 US hospitals with clinics [O] |

Moss is of **intensive care nurses** in 1996–97, who paged again until answered, so its time runs from
the first page to the last answer. It measures a call back, not a doctor at the bedside. Baratta counts
only conversations that got a reply; the share with none is not given. The register's
`page_response_time` is Assumed at a median of 5 min (1–15): Moss supports the median and range and adds
the tail.

**The wrong person.** At two Toronto teaching hospitals, 14% of pages (1,409 of 10,190; 13–15%) went
to a resident who was off duty and out of the hospital, and 47% of a reviewed sample were emergency or
urgent (Wong 2009 [O]). This is a plain way for a request to go unanswered, but it is Canadian,
teaching, and from 2008.

**Response to a raised score.** On a London acute medical ward 74.1% of 370 patients had an appropriate
response to their score, so 25.9% did not; it was worse at higher scores and at weekends (Kolic 2015
[OA]). "Appropriate" covers the whole response, so this is **not** the share of requests unanswered. At a
UK respiratory unit out of hours, 6.5% of 8,971 observation sets scoring 5 or more led to an urgent
medical review (Gonem 2024 [O]): most are never asked about, often rightly. Whether a request was made
belongs to `p5_criteria_met_never_called`, not here.

**What staff do next.**
- *Repeat*: Moss's nurses did, as the study asked. The number of repeats is not given.
- *Go up the line*: a US hospital group's policy tells the nurse to go at once to the next person
  and tell the charge nurse, and to call the response team if the patient needs help immediately (Inova
  2014 [O]). It gives no waiting time. That is the rule, not what happens.
- *Hold back*: a review of 18 interview studies finds staff put off calling by a team that seems busy and
  by fear of how they will be received (O'Neill 2021 [O]). Of 83 Australian staff asked about missed calls,
  about 40% felt they should manage the patient themselves (Shearer 2012 [O]).
- *How long to wait* is itself uncertain to nurses: on four US hospitals' general units, one asked
  "how much time do I give them?" (Manojlovich 2021 [O]).

**Confidence:** Medium for the call-back time; Low for the late share on a ward; none for the unanswered
share.

## Q4. Interruptions, alarms, and too many calls

**How often.** On two Australian teaching wards nurses were interrupted **about twice an hour** (374 in
191.3 h), 27% of them during medicines work (Westbrook 2011 [O]). The register's
`interruptions_per_hour_nurse` (5 an hour, 3–12) comes from intensive care and is marked a poor fit; a
ward row is proposed. Definitions differ widely, so the range is wide.

**What each costs.**
- *Errors*: over 4,271 medicines given on six wards, each interruption went with **12.7% more clinical
  errors** and 12.1% more procedural failures. Clinical errors rose from 25.3% of administrations with
  none to 38.9% with three; the estimated risk of a major error from 2.3% to 4.7% with four (Westbrook 2010
  [OA]). An association, though independent of nurse and hospital. This is the study
  `m2_interruption_error_cost` (Assumed 1.10) says could not be opened: it **supports about 1.13, for
  medicines only**.
- *Time*: nurses stopped medicines work for a mean of **2.5 min** (56 medication events, 101
  interruptions; Johnson 2017 [OA]). The register's `interruption_cost` is Assumed at 1 min (0.5–3).
- *Delay to other patients' work*: not found as a figure.

**Do more alarms slow the answer?** The sources disagree.

| Study | Setting | Finding |
|---|---|---|
| Voepel-Lewis 2013 [OA] | **Adults**, US postoperative ward, 710 notifications | Mean response 52 s (46–58); **not related to false alarms or staffing**; slower at night (64 s) |
| Bonafide 2015 [O] | Children, US ward | Modelled response 7.7, 11.5 and 15.6 min after 0–29, 30–79 and 80+ non-actionable alarms in 2 h |
| Bonafide 2017 [O] | The same ward, five times the alarms | **No dose effect**; the authors say the first result may have been chance |

In a survey of 213 New York and Illinois hospitals, 80% of medical-surgical nurses said they at least
occasionally delay answering an alarm because they cannot leave another patient or task, and 62% had
seen no one answer when a patient needed attention urgently (Ruppel 2023 [O]). These are shares of
**nurses**, not of alarms.

**Do more calls slow the team?** Not found. A US trial sent alerts for 286 patients to a dedicated team
nurse: intensive care transfers (17.8% against 18.2%) and deaths (7.3% against 7.7%) did not differ, and
calls by ward staff did not differ significantly (19.9% against 16.5%) (Kollef 2014 [O]). It reports no
measure of workload or slowing. The interview review's "busy team" barrier is the only hint that calling
often makes people call less, and it has no size.

**Confidence:** Medium that interruptions raise medicines errors; Low on time; none for a fatigue effect
in adults.

## Verdicts on the request's rows

- **c. Scarcity: part-sourced.** Sourced: who the team is, that it is seldom busy, patients per nurse,
  nursing hours, how often a ward shift is short by a nurse. Not sourced: how short beyond one nurse,
  a day and night ratio, what waits in intensive care. A scarce team is **not supported**; an
  occasionally short ward is.
- **d. Follow-through: part-sourced, thinly.** Sourced: time to a call back with its tail (from
  intensive care), and pages to the wrong person (Canada). **Left out for want of sources:** the share of
  ward reviews never made, the time to a doctor at the bedside, and how often staff repeat, go up the line or
  give up.
- **e. Cost of acting needlessly: part-sourced.** Sourced: errors per interruption in medicines work,
  minutes per interruption, small disruptions per person attending a call. **Left out for want of
  sources:** alarm or call fatigue. The evidence conflicts and the adult study is null, so it should not
  be built as an effect.

## Not found

- Share of US teams whose nurse carries a patient assignment during a call (only "dedicated or not"):
  searched for surveys of team staffing; Mitchell's two surveys and Edelson 2014 do not ask.
- What an intensive care nurse's own patients miss during a call, as a rate: two searches; Fildes 2022
  says little is published.
- What a respiratory therapist leaves undone during a call: nothing surfaced in the team searches; no
  search was made for it alone.
- The table of incident types in Concord 2014: it is an image.
- US patients per nurse by day and night; the NDNQI measure worksheet (National Quality Forum) refused
  access.
- The size of a shortfall beyond the eight-hour cut.
- The share of ward requests for review never answered, or answered beyond a stated time: five searches.
  A UK audit that seemed to report this (a British palliative-care journal's page) and a journal editorial
  quoting acknowledgement rates both refused access; their search extracts are not used.
- Shares for repeat, escalate or give up; minutes nurses wait before doing so.
- A rise in response time, or a fall in calling, as team calls increase.

## Assumptions it would need

Only if the model builds the thing; each would be labelled *Assumed*.

1. The team's nurse in a 200-bed community hospital comes from intensive care and leaves patients with a
   colleague (supported: 83% of community hospitals have no dedicated nurse; the hand-over is not).
2. A short ward shift is short by exactly one nurse, independently of other shifts.
3. Moss's call-back times hold on a ward. A ward doctor may well be slower.
4. An unanswered request is repeated, then goes to the next person, as policy says; the wait before it is
   a free choice.
5. A disruption from a call is a delay to the responder's own work and no more.

## Where restricted data would help

Hospital paging or secure-message logs (sent, read, answered, sent again) would settle question 3. NDNQI's
shift-level staffing would settle question 2 by time of day. MIMIC-IV and eICU hold neither.

## Sources opened

PubMed Central articles were read as the full text served by Europe PMC or NCBI for the same article.

- Stolldorf DP, Jones CB. Deployment of rapid response teams by 31 hospitals in a statewide collaborative. Jt Comm J Qual Patient Saf
  2015. https://pmc.ncbi.nlm.nih.gov/articles/PMC4445360/ [O] — results, tables 1 and 4, discussion.
- Mitchell OJL et al. RRT and cardiac arrest teams in five American states. BMJ Open 2019.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6429839/ [O]; and 103 American hospitals, 2019.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7063949/ [O] — results (already in L4).
- Dukes K et al. RRTs at top-performing hospitals. JAMA Intern Med 2019.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6664378/ [OA].
- Concord MET Incidents Study. Med J Aust 2014. https://www.mja.com.au/journal/2014/201/9/incidents-resulting-staff-leaving-normal-duties-attend-medical-emergency-team
  [O] — abstract and results; boxes are images.
- Fildes C et al. Dual-role and dedicated RRT nurses. Aust J Adv Nurs 2025.
  https://doi.org/10.37464/2025.423.2204 [O] — methods, results, tables 1–5.
- Fildes C et al. Dual ICU and RRT nursing roles, review. Crit Care Nurse 2022.
  https://pubmed.ncbi.nlm.nih.gov/36180060/ [OA].
- Volchenboum SL et al. Critical illness events and patients on the same ward. JAMA 2016.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5697719/ [O].
- Staggs VS, Dunton N. Unassisted falls and nurse staffing. Int J Qual Health Care 2014.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3914564/ [O] — methods, table 1.
- Lake ET et al. Patient falls, Magnet status and unit staffing. Res Nurs Health 2010.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2974438/ [O] — methods, table 2, results.
- Lasater KB et al. Chronic hospital nurse understaffing. BMJ Qual Saf 2021.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7443196/ [O] — methods, tables.
- Needleman J et al. Nurse staffing and inpatient hospital mortality. N Engl J Med 2011, a copy posted by a
  state legislature. https://www.nmlegis.gov/handouts/LHHS%20081312%20Item%200%20NEJM%20Nurse%20Staffing.pdf
  [O] — methods, results; tables are images.
- Rochefort CM et al. Four nurse staffing practices and mortality. Med Care 2020.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7641184/ [O] — methods, table 3.
- Moss J et al. ICU physicians' response to pages. Chest 1999.
  https://interruptions.net/literature/Moss-Chest99-1019.pdf [O] — methods, results, tables 1–4.
- Baratta LR et al. Secure messaging patterns. J Med Internet Res 2023.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC10589827/ [O] — results on response time.
- Wong BM et al. Pages sent to the wrong physician. Arch Intern Med 2009.
  https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/10.1001/archinternmed.2009.117 [O].
- Kolic I et al. Factors affecting response to NEWS. Resuscitation 2015.
  https://pubmed.ncbi.nlm.nih.gov/25703784/ [OA].
- Gonem S et al. NEWS2 in an acute respiratory unit. BMJ Open Respir Res 2024.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC10831462/ [O] — results.
- O'Neill SM et al. Why professionals fail to escalate. BMC Emerg Med 2021.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7842002/ [O] — themes on resources and response.
- Shearer B et al. What stops staff from following protocols? BMJ Qual Saf 2012.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3382445/ [O] — results on missed calls.
- Manojlovich M et al. Physician responsiveness to nurses. BMJ Qual Saf 2021.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8140397/ [O] — methods, results in part.
- Inova. Escalation for patient care concerns, policy, 2014.
  https://www.inova.org/sites/default/files/escalation-and-notification.pdf [O].
- Westbrook JI et al. Interruptions and medication errors. Arch Intern Med 2010.
  https://pubmed.ncbi.nlm.nih.gov/20421552/ [OA].
- Westbrook JI et al. How much time do nurses have for patients? BMC Health Serv Res 2011.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3238335/ [O] — methods, interruptions.
- Johnson M et al. Interruptions and medication errors. J Nurs Manag 2017.
  https://pubmed.ncbi.nlm.nih.gov/28544351/ [OA].
- Voepel-Lewis T et al. Desaturation alarms on an adult unit. Int J Nurs Stud 2013.
  https://pubmed.ncbi.nlm.nih.gov/23474081/ [OA].
- Bonafide CP et al. Non-actionable alarms and response time. J Hosp Med 2015.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4456276/ [O]; video analysis, JAMA Pediatr 2017.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5459660/ [O] — results, tables.
- Ruppel H et al. Alarm burden, 213 hospitals. BMJ Open Qual 2023.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC10603400/ [O] — results, table 2.
- Kollef MH et al. Alerts sent to a rapid response team. J Hosp Med 2014.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4354800/ [O] — methods, results, limitations.

Opened and not used for a value: Edelson 2014 (PMC4144704), He 2016 (PMC5064797).
