# L0 — The research protocol for part 5

Phase H86 of `docs/history/plans/DEVELOPMENT_PLAN_PART5.md`. What each of the eight research
tracks of H87 must answer, the sources it may use, the form of its finding, and the independent
check each number gets. The finding that uses them all is `L8-model.md` (H88).

## Rules every track follows

1. **Desk research only.** Published literature, public guidance and what the project already
   holds (`docs/research/`, `docs/DOMAIN.md`, the register). No software is installed or run for
   the research, and no dataset is downloaded. Restricted datasets (MIMIC-IV, eICU) are not used
   (decision 415); a finding notes where one would tighten a number. Synthea is read about, not
   run.
2. **Nothing from memory.** Every source cited is opened and read; a figure seen only in a search
   extract is marked so and is not used as a value without an opened source. Every number
   carries its source (a link that opens), a range, and a confidence (High, Medium, Low).
3. **Not found is a result.** What could not be found is listed as not found, with what was
   tried. A number with no source that the model still needs is an **assumption**: it is marked
   *Assumed* in the register, the content and every report (rule 11 of the plan).
4. **Codes are verified, never written.** Every clinical code a finding proposes is looked up on
   a terminology server (the project's `wardsim_engine.codes.lookup_on_server`, default
   `tx.fhir.org/r4`), and the display the server returned is recorded beside it. Once codes are
   in content, `uv run wardsim content verify-codes` checks them all.
5. **Terms of reproduction.** Before a published score, chart or table is put in content, the
   terms on which it may be reproduced are read and recorded. If they do not allow it, the
   finding says so and names the fallback.
6. **No clinician is a gate.** Where the sources leave a gap, the best assumption they support is
   taken and labelled. The model is labelled as not clinically reviewed.
7. **The engine names nothing clinical.** Findings name conditions and readings freely; it is the
   engine code that must not. A finding says what is content, and how general the engine side
   must be.

## The form of a finding

Each track writes `docs/research/findings/L/L<n>-<slug>.md` and, where it proposes numbers,
`L<n>-register-rows.csv` in the register's columns (`docs/research/parameter-register.csv`:
Parameter, Definition, Form needed, Chosen value or distribution, Range, Sources, Agreement, Fit
to our setting, Confidence, Best fit grade, Derived, Pass, Notes), with `Pass` set to `L<n>` and
parameter names prefixed `p5_`.

A finding opens with its answer in a paragraph, then one section per question: the answer, the
figures with their sources, and how sure. It ends with **Not found**, **Assumptions it would
need**, **Where restricted data would help**, and **Sources opened** (each with what was read).

## The independent check

As for the register (`docs/research/independent-check.md`): each number is checked by a subagent
that did not find it. The checker sees the definition, the link, the claimed value and the
population, opens the source, and returns a verdict per row — **yes** (the source says it, for
this population), **partly** (it says something close, or for another population), **no**, or
**could not open**. A **no** is corrected or the row dropped; **could not open** lowers the
confidence by one step. Results are in `L9-independent-check.md`.

## The tracks and their questions

### L1 — Early-warning scores

1. The NEWS2 definition: its parameters, the bands of each, the two oxygen-saturation scales and
   who goes on scale 2, the aggregate thresholds and the "red score" in one parameter.
2. The clinical response it recommends at each threshold: who is called, how soon, and the
   minimum monitoring frequency at each band.
3. The terms on which NEWS2's chart and table may be reproduced (Royal College of Physicians),
   and in software. The fallback if they do not allow it (for example a published, openly
   licensed score, or our own table drawn from published physiology, labelled so).
4. How well NEWS2 and its rivals (NEWS, MEWS, eCART, NEWS2 with and without scale 2) separate
   patients who go on to an event (unplanned intensive care, cardiac arrest, death) within 24 h
   from those who do not: AUROC; sensitivity, and calls or false alarms per patient-day, at each
   threshold (5, 7, a 3 in one parameter).
5. How often a single score at or above 5 is followed by an event, and how often by nothing.

### L2 — How ward patients get worse

1. The kinds of deterioration on general wards (infection and sepsis, respiratory failure,
   bleeding, arrhythmia, over-sedation, fluid overload, others) and their shares, by admitting
   condition and age where published.
2. How long vital signs are abnormal before an event (unplanned intensive care, arrest, death):
   hours from first abnormal score to the event; the shape over that time (drift, step).
3. How often abnormal readings settle unaided: the share of patients with a raised score who
   have no event, and how quickly it falls.
4. The rate of events per 1,000 admissions and per patient-day (builds on
   `m2_ward_deterioration_share`).
5. Which vital signs change first, and by how much, for each kind.

### L2b — Trouble that begins in hospital

For each of: infection acquired after admission (pneumonia, urinary, surgical site,
bloodstream; and sepsis from them); pressure injury; falls with injury; low blood glucose in
patients with diabetes (around an operation, a fast, a change in feeding or insulin); harm from
care given wrongly or missed (missed observations, missed medicines):
1. How often, per admission or per 1,000 patient-days, and in whom (age, background).
2. After what exposure (an operation, a urinary catheter, a central line, immobility, fasting,
   insulin), and how the risk grows with the time exposed.
3. How soon after admission or exposure.
4. How each first shows in what a ward measures (vital signs, a bedside glucose, a note).
5. What care prevents or catches it, and by how much (for example how risk rises when
   observations or turns are missed).

### L3 — Readings

1. Resting values of each NEWS2 parameter (respiratory rate, oxygen saturation, systolic blood
   pressure, pulse, temperature, consciousness, and supplemental oxygen) in adult inpatients, by
   age and by long-term condition (COPD on saturation, heart failure, hypertension, diabetes,
   chronic kidney disease, obesity).
2. Measurement noise and artefact: the variability of each manual and automated reading, the
   share of artefactual readings, rounding and preferred digits (respiratory rate especially).
3. How often observations are late or missed, by hour of day and ward load; how far they run
   behind the interval the score asks for.
4. How often an aggregate score is added up wrong on paper charts and electronic records.
5. Bedside capillary glucose: resting values in patients with and without diabetes, noise, and
   how often it is checked.

### L4 — Response teams

1. Calls per 1,000 admissions (rapid response, medical emergency team).
2. Team composition and size; time per call (attendance duration); how many calls can be
   attended at once.
3. The share of calls ending in transfer to intensive care; the share that were not needed (no
   intervention, or "worry" calls with no event).
4. How long a response holds a patient: the share who worsen again and are called again within
   24 h or 48 h; time to the repeat call.
5. Late and missed calls: the share of events with calling criteria present and no call, and
   delays (builds on `m2_criteria_to_call_delayed` and `m2_night_call_dip`).
6. What delay to response does to outcome: unplanned intensive-care transfer, mortality, by hours
   of delay. This is where harm assumptions will rest; say exactly how far the sources go.

### L5 — Backgrounds

1. The prevalence of long-term conditions among adult inpatients (diabetes, obesity, chronic
   kidney disease, hypertension, COPD, heart failure, ischaemic heart disease, atrial
   fibrillation, dementia, and others), by age and by reason for admission (the seven conditions
   of the population: hip fracture, possible acute coronary syndrome, sepsis, heart failure,
   COPD, pneumonia, appendicitis; and elective surgery).
2. How they occur together: published co-occurrence or multimorbidity tables (pairs, counts per
   patient), suitable for drawing them together rather than one by one.
3. For each, what it does to resting readings (link to L3), to the risk and speed of each kind of
   episode (link to L2 and L2b), and to how a treatment works.
4. What the project already holds that bears on this (`docs/research/`, the population's age and
   sex shares).

### L6 — The record

1. Which standard FHIR R4 profiles carry vital signs (the vital-signs profile and its LOINC
   panel), an early-warning score and its parts, a nurse's note, a call for help and its answer
   (Task, ServiceRequest, Communication, Encounter), an attendance.
2. Every code proposed, verified on the terminology server with its display: LOINC for each
   reading, the panel, the score (if one exists for NEWS2), units in UCUM, SNOMED CT for
   long-term conditions and for the deteriorating-patient concepts.
3. How long-term conditions are written (Condition with category problem-list-item, and
   clinical status), as US Core and the International Patient Summary do.
4. What a patient summary a guideline system reads (the International Patient Summary, US Core,
   a CDS Hooks patient view) would need beyond this; for rule 1, not built here.

### L7 — How others model it

1. Synthea's module format (states, transitions, guards, delays, attributes) and how it gives a
   patient a history: is there a form worth borrowing for episodes, and for backgrounds?
2. The open physiology engines (Pulse, BioGears, HumMod and others): what they model, under
   which licence, and whether anything is worth borrowing for the shape of an episode.
3. The prior art in `docs/research/prior-art/`: what each does for deterioration and backgrounds.
4. Published simulations of rapid-response systems or early-warning scores (discrete event or
   agent based): what model of deterioration and response they used, with what numbers.
