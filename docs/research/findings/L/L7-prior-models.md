# L7 — How others model it

Track L7 of H87 (`L0-protocol.md`). Desk research, 17 December 2026. Nothing was installed or run;
Synthea and the physiology engines were read about, not run. Marks: **[O]** the source was opened
and read; **[OA]** only its abstract or record was open to read; **[X]** seen only in a search
extract (used for orientation, never as a value).

## The answer

Nobody has built what WardSim needs: a patient whose few hidden state dimensions follow episodes
that can be worked out at any moment. Each existing tool has one part worth taking.

- **Synthea** has the best *vocabulary* for content. Its module language has named states;
  transitions that are direct, distributed (by probability), conditional, complex or read from a
  table; delays drawn from EXACT, UNIFORM, GAUSSIAN or EXPONENTIAL distributions; guards; and
  conditions built from age, attributes, active conditions and prior states.
- **Pulse** splits the patient into *conditions* and *actions*. A condition is a chronic state
  with a 0–1 severity, applied before the run, and the patient settles to a new baseline. An action
  is an acute insult or a treatment, applied during the run. That split is the right one for
  backgrounds (which set the personal resting value) and episodes.
- **Published simulations of rapid-response systems** are few. They model deterioration far more
  simply than WardSim plans to: a two-state risk switch with exponential times (Xie 2014), or
  Markov chains over score levels (Capan 2015). Their numbers are about response times and
  workload, not about the shape of a patient's deterioration.

**Borrow** Synthea's transition-and-distribution vocabulary, its table-keyed probabilities and its
exposure-gated conditions as the *form* of content YAML. Borrow Pulse's condition/action split and
its 0–1 severity. **Do not borrow** Synthea's lifetime, time-stepped state machine (a 7-day step,
evaluated every step), any ODE physiology engine, or the two-state exponential deterioration of the
rapid-response models.

## 1. Synthea: the module format, and how it gives a patient a history

**What it is [O].** Synthea is a synthetic-patient generator from MITRE, under the Apache-2.0
licence (repository README). It simulates each patient "from cradle to grave". By default the time
step is 7 days, and "each module computes state transitions (if any) for every person at every
timestep" (Walonoski et al. 2018, JAMIA). Modules are JSON state machines ("Generic Module
Framework" wiki).

**The parts [O].**

| Part | What Synthea has | Fit for WardSim |
|---|---|---|
| Control states | Initial, Terminal, Simple, Guard (waits until its `allow` logic is true, checked each step), Delay, SetAttribute, Counter, CallSubmodule | Delay and SetAttribute fit. A Guard needs polling, which WardSim does not do. |
| Clinical states | ConditionOnset/End, MedicationOrder/End, CarePlanStart/End, Procedure, Device/DeviceEnd, Encounter, Observation, VitalSign (sets a value without recording it), Symptom (0–100 with an optional probability), Death | VitalSign vs Observation is the same split as WardSim's truth vs record. Device/DeviceEnd is the form for an exposure such as a catheter. |
| Delay | exact; range (uniform); `distribution` of EXACT, GAUSSIAN (mean, sd, min, max), UNIFORM, EXPONENTIAL (mean) | This is the right list for onset and duration draws. WardSim's `params.duration` already plays this role. |
| Transitions | direct; distributed (probabilities, with any remainder going to the last entry); conditional (the first true condition wins); complex (condition + distribution); table (a CSV whose first N columns are attributes and whose last M columns are per-transition probabilities, with a default) | Distributed + table is the form wanted for "which episode, how likely, for whom". |
| Attribute-valued probability | a distributed transition can read its probability from a named patient attribute, with a default | This lets a background raise an episode's risk without code. |
| Logic | Gender, Age, Date, Socioeconomic, Race, Symptom, Observation, Vital Sign, Active Condition/Medication/CarePlan/Allergy, Attribute, PriorState, And/Or/Not, At Least/At Most | Age, Attribute, Active Condition, PriorState and And/Or/At Least are enough to gate an episode on a background plus an exposure. |
| Physiology state | runs an SBML/differential-equation model (solver, step size, duration) and maps its outputs to vital signs. The "Physiology Models" page says it must be switched on with two properties, and that ECG is the only physiology attached to patients. | Not wanted: it needs time steps and integration. |

**How it builds a history [O].** Census data seed the population. Every module runs over the
whole life, step by step, and conditions build up as modules progress. The paper's own limits:
there is "unlimited care"; patients "always take their medicine"; clinicians follow the modelled
standard perfectly; there are no longitudinal vital signs; and validation so far covers only the
type 2 diabetes modules, where amputations came out too frequent and complications too rare
(Walonoski 2018). The wiki says attribute names must be unique across all modules (Basics page), a
collision risk any shared-attribute design inherits.

**For episodes.** Take the *vocabulary*, not the *machine*.

- Write an episode kind in content as a small Synthea-like graph: a gate (a logic expression over
  backgrounds and exposures), a distributed or table-keyed choice of whether it happens and which
  shape, and delays drawn from named distributions (onset, duration to plateau or peak, end).
- At the moment the gate opens (admission, the start of an exposure, a missed dose), **compile the
  graph into one closed-form plan**, with every draw named: onset time, shape, rate or step size,
  end time or settling time. WardSim then evaluates state at any `t` with no ticking. This is what
  `course.draw` already does for one level, generalised.
- Do not use polled Guards. A gate that waits on a *continuously changing* state ("when X passes
  Y") becomes a crossing time solved from the closed form, as `_schedule_cross` already does. A
  gate on a discrete fact (a catheter is in, a fast began) is an event.
- Synthea's lack of non-adherence and imperfect care is the opposite of what WardSim needs. Missed
  care must be able to *start* an episode.

**For backgrounds.** Take the **table transition**: a CSV keyed by age band, sex and admitting
condition, giving the probability of each long-term condition. It fits content and the register
directly. Do **not** take the lifetime simulation. WardSim needs a background at admission, drawn
from published prevalence and co-occurrence (L5), not 70 years of 7-day steps. Synthea's own
validation shows those steps can drift from real prevalence. Each background condition then sets
attributes (a shift to a resting value, a multiplier on an episode's risk) that episode gates and
attribute-valued probabilities read.

## 2. The open physiology engines

| Engine | What it models | Licence | Time | Source |
|---|---|---|---|---|
| **Pulse** (Kitware) | A whole-body engine: cardiovascular, respiratory, renal, endocrine, drugs, tissue, nervous, blood chemistry, plus equipment (anaesthesia machine, ventilator, ECMO, inhaler). Written in C++, with Python, Java, C# and C bindings; version 4.4.0 current. | Apache-2.0 | "a time step of 20 ms" | [O] pulse.kitware.com home and "About Pulse" |
| Pulse conditions | ARDS, chronic anaemia, COPD, chronic pericardial effusion, chronic renal stenosis, chronic ventricular systolic dysfunction, dehydration, impaired alveolar exchange, pneumonia, pulmonary fibrosis, pulmonary shunt, sepsis, consume meal | — | "the engine stabilizes the patient to a new homeostatic baseline before initiating the simulation" | [O] condition list; respiratory methodology (first 100k of 196k characters) |
| Pulse severity | "a severity index, ranging from 0 (no disease) to 1 (maximum severity)". Severity is mapped to model parameters at set points (0.0, 0.3, 0.6, 0.9, 1.0). COPD has two severities (bronchitis, emphysema). Airway obstruction maps severity "with an exponential growth function". | — | — | [O] respiratory methodology; COPD data page |
| **BioGears** (ARA) | A similar whole-body engine (cardiovascular, respiratory, renal, hepatic, drugs, and more). Its showcase scenarios include sepsis with antibiotics, fluids and norepinephrine, haemorrhage with tension pneumothorax, and asthma with a beta-agonist. The README says it is in beta and "does not include all of the functionality or physiologic systems" planned. Release 8.2.0, January 2025. | Apache-2.0 | not stated | [O] biogearsengine.com; GitHub README |
| **HumMod** (Hester et al. 2011) | About 5,000 variables across cardiovascular, respiratory, renal, neural, endocrine, muscle and metabolic physiology, held in XML. It runs for seconds to months of simulated time, at about 10 simulated minutes per 2 real seconds. | Not stated: "freely downloadable", Windows-only executable | solver of mixed implicit, Euler and stiff methods | [O] Frontiers in Physiology 2011 |

**Is anything worth borrowing for the shape of an episode?** Not the engines. All three integrate
equations step by step, from 20 ms to minutes. That is the opposite of closed-form-at-a-moment.
They name organs and diseases in the engine, and their outputs are far richer than ward readings
need. HumMod has no stated OSI licence, so it fails the project's open-source rule. Pulse and
BioGears are Apache-2.0 and would be allowed, but they would have to run in lock-step with the
clock.

**Three ideas are worth taking:**

1. **Condition vs action.** A background (Pulse's "condition") is applied *before* the run and
   sets a new resting baseline. An episode or a treatment (an "action") acts during the run. In
   WardSim, a background shifts the personal resting value of each reading and scales episode
   risks. It does not itself run over time.
2. **One 0–1 severity per process**, mapped through content-declared curves to effects on each
   hidden dimension. This keeps the engine general: it knows "a process with a severity", and
   content says what severity does to which dimension.
3. **Severity → effect through a named curve** (Pulse's exponential growth for obstruction). In
   WardSim the curve kinds (linear, exponential, logistic, step) are engine shapes. Their parameters
   and their binding to readings are content.

Could an engine *calibrate* content offline, for example by running Pulse's sepsis to read off a
plausible rise in pulse per hour? That would mean running software, which this track does not do.
It is noted as an option for L8, with the caveat that BioGears' and Pulse's own documents say
sepsis is less mature than their core models ([X]: a 2020 Pulse release note listed sepsis as in
development; not opened).

## 3. The prior art already in `docs/research/prior-art/`

None of the eleven items models a patient getting worse in a way WardSim could reuse. What each
does for deterioration and for backgrounds:

| Item | Deterioration | Backgrounds |
|---|---|---|
| Agent Hospital | Each patient passes eight events from disease onset to convalescence; LLM-generated, no dynamics or numbers | LLM-made patients from 339 diseases |
| AI Hospital | None (a turn-based consultation) | Chinese medical records |
| CES (Nature Medicine 2026) | *Proposes* a "patient engine simulating disease progression and treatment response" beside a hospital engine; only the library record was readable | Not known |
| CP-Env | None; test results appear when ordered | Published case records |
| EDSim | None; stage times by acuity (CTAS) | CTAS level only |
| H-AdminSim | None | Persona from PatientSim |
| HEP orthopaedic DES | None; length of stay by procedure | Procedure type |
| HospitalSim | None | None |
| KHP flow simulator | None; Poisson length of stay | None |
| Lim 2013 | None; acuity drives routing | Acuity |
| MedAgentBench | None (static records) | Real de-identified records (100 patients) |

What the folder offers here is a *pattern*, not a model. Lim 2013's "pseudo-agents" (stateful
entities with a few rules inside a DES) are the right level for simulated staff around an episode.
CES is the only one that states the WardSim idea of a patient engine, and its full text still has
not been read (`prior-art-synthesis.md` §1).

## 4. Published simulations of rapid-response systems and early-warning scores

Searches of Europe PMC, the open web and the Winter Simulation Conference found **no
discrete-event or agent-based model of a ward in which patients deteriorate along a continuous
trajectory, are observed by a score and are answered by a team**. What exists, closest first:

### 4a. Xie 2014: the patient rescue process as a continuous-time Markov chain [O]

PhD dissertation, University of Wisconsin–Madison (advisor Jingshan Li). Case study at the
University of Kentucky Chandler Hospital (473 beds). Related conference paper: "Analysis of hospital
rapid response protocols using simulation", IEEE CASE 2012 (DOI 10.1109/COASE.2012.6386403; record
not readable, 403).

- **Deterioration model (ch. 4, pp. 80–83).** Each of *n* patients is "non-risk" or "risk". The
  time spent non-risk is exponential with a "declining rate". A risky patient is detected by the
  nurse at an exponential "detection rate", then is with the RN, then the MD, then the RRT, then the
  ICU. Each provider's "rescue rate" (exponential) returns the patient to normal, and each step
  calls the next level up at another exponential rate. There is one RN, one MD and one RRT, and the
  ICU is uncapacitated. The text says "self-healing is not considered" (Remark 4.3) and hospital
  mortality is not modelled. Multiple patients sharing staff are handled by an iterative
  approximation. Its parameters were "selected randomly" for the accuracy tests (p. 98): there
  were no clinical values.
- **Numbers from the case study (ch. 5, pp. 109–112).** More than 160 rapid-response events were
  recorded over two months. Routing from the nurse: RRT with an intern 0.30, RRT with a resident
  0.50, RRT with an attending 0.15. Mean time to a decision per route: 23.94, 44.11, 47.80 and
  29.44 min. The CVs were 0.92, 0.68, 0.91 and 0.78. Mean decision time (call to final decision)
  was **41.15 min, CV 0.744** (model 0.786). These could feed L4 (time per call) and L8's paper
  check. Confidence: Medium for the hospital, Low for general use, because the sample is small and
  from one site.
- **Lesson.** A CV below 1 means response times are less variable than exponential, so a lognormal
  or gamma fits better. The model's lack of self-settling is exactly what L2 Q3 says is wrong for
  wards.

### 4b. Li, Zhang, Hoover, Arnold, Capan 2019: microsimulation with the CEWS score [OA]

IEEE J Biomed Health Inform 23(5):2189–95, doi 10.1109/JBHI.2018.2874185. Not open access. This
study combined a microsimulation with regression, fitted on electronic records from **6,000
patients** (December 2015 to December 2016) at Christiana Care. Its outcome was the share of time
patients spent above a critical score. RRT policies keyed on the *average* score were more
sensitive to the threshold than policies on the current value plus change. A threshold of **10**
minimised time in the critical range for most subgroups (age, sex, comorbidity). The trajectory
model itself (states, step, transitions) is not in the abstract, so its form cannot be borrowed
without the full text. *Not found*: model structure.

### 4c. Capan, Ivy, Rohleder, Hickman, Huddleston 2015: Markov models over NEWS [OA]

Resuscitation 93:107–12, doi 10.1016/j.resuscitation.2014.12.032. Not open access. The study used
**38,356** adult general-floor patients from 2011, with Markov chains over NEWS states by
subpopulation. It found **12 significant subpopulations** by admission type (medical or surgical),
frailty (Braden score) and prior deterioration. Successive states were dependent (P < .001). The
optimal RRT activation thresholds differed by admission type and frailty, but not by prior
deterioration. **Bearing:** published support for backgrounds changing how a patient's score
moves, and for a discrete-score Markov chain as the *empirical* shape that L8 can compare WardSim's
output against.

### 4d. Jarvis et al. 2015: a what-if on recorded observations [OA]

Resuscitation 87:75–80, doi 10.1016/j.resuscitation.2014.11.014. This is not a simulation. The
authors applied escalation rules retrospectively to real observation sets.

- Aggregate NEWS of 3–4: **15.1%** of all sets (n = 142,282).
- A single parameter scoring 3: **3.8%** of sets (n = 36,207).
- Calling for a single 3, as well as for an aggregate of 5 or more, adds **40%** to doctors'
  workload and raises detected adverse outcomes only from **2.99 to 3.08 per day**.

These belong to L1 and L4. The workload-to-detection ratio is a check WardSim's judge can run.

### 4e. Peelen et al. 2023: continuous vs periodic scoring on a monitored cohort [OA]

J Med Syst 47:60, doi 10.1007/s10916-023-01954-z, PMC10167173, CC BY. A "data model" over
**1,529** admissions to monitored medical and surgical wards (NCT04189653). This is a replay, not a
generator.

| Measure | Periodic EWS | Continuous VSI |
|---|---|---|
| Escalations warned of (sensitivity) | 51% | 55% |
| Warnings per patient per day | **0.13** | 0.99 |
| Alerts per detected escalation | **21** | 152 |
| Median time from first alert to escalation | **5.2 h** (IQR 2.7–12.3) | 8.3 h (IQR 2.6–24.8) |

Escalation was an RRT call, unplanned ICU, emergency surgery or death. Useful for L1, L2 Q2 and L8
as targets the generated population should reproduce. Confidence: Medium (Dutch, monitored wards).

### 4f. Others seen

- **Zahradka et al. 2022 [OA]** (Bioengineering 10:37, CC BY). Data from 76 hospital-at-home
  patients on a wearable, resampled at four observation frequencies under three alarm rulesets;
  alarms ranged from 65 to 3,113. More frequent observation brought earlier detection. The hour
  figures (alarms 2.75–3.75 h earlier at 15 min than at 4 h) are **[X]** only. It is not a ward.
- **Shah et al. 2021 [X]** (Crit Care Med): a "simulated prospective" replay of early-warning
  scores over EHR data from four hospitals; not opened.
- **Saville, Monks, Griffiths, Ball 2020 [X]** (BMJ Qual Saf): a Monte Carlo of nurse staffing over
  81 English wards. It models staffing, not deterioration. The quoted figure of 2–3% more hazard of
  death per day of low RN staffing is cited background there, and was not opened.

**What the published models used for deterioration, in short.** Exponential time to a "risk"
state, no self-recovery, and recovery only by intervention (Xie). Empirical Markov chains over
discrete score levels (Capan; Li by inference). Or replay of real recorded data (Jarvis, Peelen,
Zahradka, Shah). None uses a continuous hidden state with a shape, personal resting values and
noise. That is new ground for WardSim, so L8's paper check should compare *outputs* (score
distributions, alert rates, lead times) rather than borrow a mechanism.

## What to take, concretely

| For | Borrow | Do not borrow |
|---|---|---|
| Episode kinds (content) | Synthea's distributed, conditional and table transitions; its Delay distributions (EXACT, UNIFORM, GAUSSIAN with min/max, EXPONENTIAL); logic gates (Age, Attribute, Active Condition, PriorState, And/Or/At Least); attribute-valued probabilities | Synthea's time-stepped evaluation and polled Guards; its assumption of perfect care |
| Episode shape (engine) | Pulse's 0–1 severity per process, mapped by named curves (Pulse uses exponential growth) to effects on hidden dimensions | Any ODE engine (Pulse 20 ms, BioGears, HumMod) |
| Backgrounds | Pulse's condition idea (applied before the run; sets a new baseline); Synthea's CSV table transition keyed by age, sex and admitting condition | Synthea's lifetime simulation; HumMod (no stated licence) |
| Exposures | Synthea's Device/DeviceEnd and MedicationOrder/End pairs as the form of "exposure begins/ends" facts that open gates | — |
| Treatment effects | Pulse's action concept (an intervention applied in the run with its own parameters); Xie's per-provider "rescue rate" as the idea that who answers changes the effect | Xie's "only intervention ends risk" (no self-settling) |
| Response times | Xie's per-route means and CVs (CV 0.68–0.92) as a sign that response times need a lognormal or gamma, not an exponential | — |
| Checks on output (L8) | Peelen (0.13 warnings per patient-day, 21 alerts per detected escalation, 5.2 h median lead); Jarvis (15.1% of sets at 3–4; +40% workload for single-3 calls); Capan (thresholds vary by frailty and admission type) | — |

## Not found

- The model structure of Li et al. 2019 and of Capan et al. 2015: both are paywalled, and the
  abstracts were read through Europe PMC.
- The content of Xie's IEEE CASE 2012 paper (the record returned 403); the dissertation was read
  instead.
- Any DES or ABM with a continuous deterioration trajectory, a score, and a team. Searched: Europe
  PMC queries combining (discrete event | agent-based | microsimulation) with (rapid response |
  medical emergency team | early warning | deterioration), and with (simulation | queueing |
  Markov) × (RRT | MET) × (capacity | staffing | workload | calls); web searches including the
  Winter Simulation Conference and queueing models of RRT capacity.
- A queueing or capacity model of an RRT/MET handling simultaneous calls: none found.
- Pulse's documentation of the time course of an *action's* severity during a run: the
  respiratory methodology page was read only to 100k of 196k characters.
- HumMod's licence.

## Assumptions it would need

None proposed here. This track gives forms, not values. The values listed above are candidates for
L1, L4 and L8, each with its population noted. They are not register rows, so no
`L7-register-rows.csv` is written.

## Where restricted data would help

Fitting a hidden-state model, or checking WardSim's generated trajectories against real ones
(score transition matrices like Capan's, lead times like Peelen's), would be far tighter with
MIMIC-IV or eICU ward-adjacent vital-sign series. Both are excluded (decision 415).

## Sources opened

- Synthea, Generic Module Framework (wiki): https://github.com/synthetichealth/synthea/wiki/Generic-Module-Framework [O]: purpose, page map.
- …: States: https://github.com/synthetichealth/synthea/wiki/Generic-Module-Framework:-States [O]: every state type; Delay distributions; VitalSign, Observation, SetAttribute, Symptom, ConditionOnset/End, MedicationOrder, CarePlan fields; Physiology state. The last 13k characters were only navigation.
- …: Transitions: https://github.com/synthetichealth/synthea/wiki/Generic-Module-Framework:-Transitions [O]: direct, distributed, conditional, complex, table, attribute-valued probabilities.
- …: Logic: https://github.com/synthetichealth/synthea/wiki/Generic-Module-Framework:-Logic [O]: condition types.
- …: Basics: https://github.com/synthetichealth/synthea/wiki/Generic-Module-Framework:-Basics [O]: time units; shared attributes must be unique across modules.
- Age: Guard vs. Delay: https://github.com/synthetichealth/synthea/wiki/Age:-Guard-vs.-Delay [O].
- Physiology Models: https://github.com/synthetichealth/synthea/wiki/Physiology-Models [O]: the shipped models, off unless enabled.
- Synthea repository README: https://github.com/synthetichealth/synthea [O]: Apache-2.0, MITRE.
- Walonoski J et al. Synthea. JAMIA 2018;25(3):230–8: https://academic.oup.com/jamia/article/25/3/230/4098271 [O]: 7-day time step, every module every step, cradle to grave, limitations.
- Pulse home: https://pulse.kitware.com/ [O]: scope, Apache-2.0, bindings, 4.4.0.
- Pulse, About: https://pulse.kitware.com/_about_pulse.html [O]: 20 ms step, conditions vs actions.
- Pulse condition list: https://pulse.kitware.com/group___any_patient_condition_data.html [O].
- Pulse COPD condition data: https://pulse.kitware.com/group___chronic_obstructive_pulmonary_disease_data.html [O]: severity 0–1.
- Pulse respiratory methodology: https://pulse.kitware.com/_respiratory_methodology.html [O, first 100k chars]: stabilising to a new baseline, severity index, exponential mapping for obstruction.
- BioGears: https://www.biogearsengine.com/ [O]; https://github.com/BioGearsEngine/core [O]: Apache-2.0, 8.2.0, beta caveat.
- Hester RL et al. HumMod. Front Physiol 2011;2:12: https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2011.00012/full [O].
- Xie X. Hospital rapid response system: modeling, analysis and improvement. PhD, UW–Madison, 2014: https://asset.library.wisc.edu/1711.dl/2D36LISBJYTAY8R/R/file-3f83c.pdf [O]: abstract, contents, §4.2.1 (pp. 80–83), §4.2.4 start (p. 98), ch. 5 (pp. 109–114).
- Li B et al. 2019, Europe PMC record PMID 30295635: https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=TITLE:%22Microsimulation%20Model%20Using%20Christiana%20Care%20Early%20Warning%20System%22&resultType=core&format=json [OA]; Christiana Care listing https://research.christianacare.org/publications/2018/10/04/microsimulation-model-using-christiana-care-early-warning-system-cews-to-evaluate-physiological-deterioration/ [OA].
- Capan M et al. 2015, Europe PMC record PMID 25597507 [OA].
- Jarvis S et al. 2015, Europe PMC record PMID 25433295 [OA]. The Portsmouth postprint was not fetched; core.ac.uk returned 403.
- Peelen RV et al. 2023, Europe PMC record for PMC10167173 [OA]. The Springer page redirected to sign-in.
- Zahradka N et al. 2022, Europe PMC record PMID 36671610 [OA].
- Smith GB et al. 2015, "Early warning scores: unravelling detection and escalation", Europe PMC record PMID 26440489 [OA]: commentary, no numbers.
- Europe PMC searches (listed under Not found) [O].
- Project files: `docs/research/findings/L/L0-protocol.md`, `docs/research/prior-art/*.md`, `engine/wardsim_world/wardsim_world/course.py` [O].
