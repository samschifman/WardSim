# H-AdminSim (Lee, Son, Choi; KAIST / Samsung Medical Center)

Source opened 2026-12-07: https://arxiv.org/html/2602.05407 (first ~100k of 122k characters read).

| Question | Finding |
|---|---|
| What is simulated | First-visit outpatient administration only: intake dialogue and department assignment, appointment booking, rescheduling, cancellation, waiting list. Nine internal-medicine departments at three hospital levels. |
| Time | Slot-based calendar with unit τ = 0.25 h (primary/secondary) or 0.05 h (tertiary); a virtual current time; no booking in past slots. The paper does not say whether the clock pauses during inference. |
| People | Patient and staff are LLM agents; patient personas from PatientSim. Physicians are data records (working days, capacity, busy blocks), not agents. Rescheduling 10-15% and cancellation 5-10% by hospital level; 30% chance a patient rejects the first slot. |
| External agent connection | A FHIR R5 server (Practitioner, PractitionerRole, Schedule, Slot, Patient, Appointment) updated in real time, plus scheduling tools; a "NO TOOL" fallback puts the schedule in the prompt. |
| Where numbers come from | Synthetic. Diseases from NHS Inform (194 kept); hospital and physician parameters are author-chosen ranges. |
| Validation | Rubric of 10 criteria / 13 error codes. Intake success about 0.57-0.89 across models; tool-based scheduling near ceiling (about 0.93-1.00); reasoning-only scheduling varies widely. 17-person human preference study. |
| Licence, activity | Code "will be made publicly available via GitHub"; no URL or licence given. |
| What we could reuse | FHIR R5 scheduling resource set as the agent-facing interface for the clinic; rubric-plus-error-code scoring design; the finding that tools make scheduling easy and intake is the hard part. |
| How our plan differs | Administrative outpatient only, no flow, no contention, no clinical pathway; our plan simulates operations across units with shared resources and emergent queues. |
