# M0 — The research protocol for part 6, stage B

Phase H104 of `docs/history/plans/DEVELOPMENT_PLAN_PART6.md`. **The rules, the form of a finding
and the independent check are part 5's** (`../L/L0-protocol.md`): desk research only; every source
cited is opened and read; nothing from memory; not found is a result; codes are looked up, never
written; no clinician is a gate. What differs is here.

- Files: `M<n>-<slug>.md` and `M<n>-register-rows.csv` in this folder, `Pass` set to `M<n>`,
  parameter names prefixed `p6_`. A row is proposed only if the register has none that answers it;
  where one does, the finding names it.
- **[O]** marks a source opened in full text, **[OA]** one whose abstract alone was opened.
- **Setting:** a 200-bed United States community hospital, adults. A figure from elsewhere may be
  used, and says where it is from.
- **Rates come with their denominator** (per admission, patient-day, shift, request), since the
  model draws on it.
- Each track ends with a verdict on its rows of WardLab's request: **sourced**, **part-sourced**
  (what is, what is not), or **left out for want of sources**.
- **No finding asks who would win.** Nothing is sought because it would help or defeat a rule or an
  agent. Where a real record does not separate two patients, the finding says so.

## The tracks

### M1 — A nurse's concern, and other words (request row a)
1. How often a nurse records concern about a ward patient, per patient-day, shift or admission, and
   in how many of the patients who go on to an event and of those who do not.
2. How long before the event, and before the early-warning score rises, it comes.
3. What it is about: the published categories, with their shares.
4. How often it is wrong: its positive predictive value, sensitivity, specificity.
5. Whether concern belongs to the nurse and the shift (it persists, is repeated at each shift, differs
   between nurses) or to each look.
6. Whether doctors' notes or handover carry more, how often what handover said is missing or wrong.

### M2 — Context that changes what a reading means (row b)
1. How a real record states a patient's usual state: a prescribed oxygen saturation target, a
   documented baseline (long-standing confusion, a usual blood pressure, a known fast pulse), altered
   calling criteria. How often each is present, in whom, and how often it is missing or wrong.
2. How many raised scores are the patient's usual.
3. Limits on treatment (a decision not to attempt resuscitation, a ceiling of care): how often present
   among ward patients and among those a team is called to, when recorded, by age; what a call for such
   a patient does (transfers, interventions, new limits set).

### M3 — Scarcity, follow-through, and what acting costs (rows c, d, e)
1. What a response team's members do when not on a call (dedicated, or taken from intensive care or
   respiratory therapy), and what is known to wait or slip when they go.
2. Ward nursing hours a patient-day and patients per nurse, by shift, in US community hospitals; how
   often a shift is short, and by how much.
3. Requests for a review or a call to a doctor: how often not answered in time, how long, what staff do
   then (repeat, go to someone else, give up).
4. Interruptions and alarms: how often a ward nurse is interrupted, what it delays or makes go wrong
   and by how much; what a rise in calls or alarms does to the response to later ones.

### M4 — What stands between ready and gone (getting home)
1. The share of discharges delayed after the patient is medically ready, and by how long.
2. The named causes with their shares and times: a review or sign-off, a result, medicines to take home,
   transport, family, a therapist's assessment, equipment, a place in a facility, paperwork. Which are
   inside the hospital's own hands. Times in hours for those within the day.
3. Who does each piece of work and how long the work itself takes.
4. Steps from the order to discharge to the patient leaving, with times; time of day; share before noon.

### M5 — Ready, recorded, and what comes of going too soon (getting home)
1. What makes a ward patient fit to go: published criteria for clinical stability, by condition where
   there are; how often patients leave with unstable vital signs.
2. How late readiness is recognised or recorded, and who chases what: what share of holds nobody
   chases, how often daily rounds find it, expected discharge dates and how often they are right.
3. Returns: emergency visits and readmissions within 7 and 30 days, by condition; how much of it follows
   discharge while unstable or too soon (odds, with the study's design); the time to return.
4. Discharge before noon: how often, and what it does to stay and to boarding.
5. Staff interruptions or time spent on coordinating discharge.

### M6 — The record (standard resources and codes)
1. Which FHIR R4 / US Core resources carry, in a real United States record: a nurse's note of concern; a
   prescribed oxygen target; a recorded baseline; a code status or limit on treatment; a planned
   discharge date, readiness for discharge, a barrier to discharge; the order to discharge; a request
   for a review, for discharge medicines, for transport; a result with an interpretation flag and its
   being seen by someone.
2. Every code verified on the terminology server with the display it returned
   (`wardsim_engine.codes.lookup_on_server`, default `tx.fhir.org/r4`), and a note of what has no
   standard code.
3. What a real chart usually does not hold in a coded form, and holds in words or not at all.
