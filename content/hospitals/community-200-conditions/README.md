# community-200-conditions

`community-200` with the conditions of part 2.5 (`docs/full-hospital/DEVELOPMENT_PLAN_PART2_5.md`,
M12) turned on. It extends `community-200` and states only what differs; the shipped
`community-200` and every manifest that names it are unchanged.

| What | Where | Register rows |
|---|---|---|
| Two inpatient teams (medicine, surgery), units with staff and no places, responsible for their service's patients wherever they lie; nobody acts for a patient until the team has taken them up; at night one physician covers each team and does not know the patients | `hospital.yaml` `teams`; `units/inpatient-team.yaml` | `m2_unowned_after_admission_share`, `m2_night_cover_benefit_thin_day` |
| A medical ward with a sign-off rule of its own: whoever declares a patient ready to leave must hold a registration the teams do not, so any team's patient there waits for the ward's own physician (**Assumed**: no measured source; the story part 2.5 grew from) | `units/medical-ward-own-rule.yaml`; `medical-ward-4` | `m2_own_specialist_signoff_rule` |
| On every ward: four-hourly observations of the patient's level, help asked for at a rate, a rapid-response service called at level 4 (worry at 3), readiness to leave as a fact the nurse must know before discharge, a follow-up intended at discharge, the team's round ordered own patients first | `units/medical-ward.yaml`, `surgical-ward.yaml`; `units/rapid-response.yaml` | `m2_obs_missed_high_score_night`, `m2_call_help_timely`, `m2_falls_rate`, `m2_readiness_recorded_timing`, `m2_followup_not_booked` |
| In critical care: a daily pause by the nurses on their round and a breathing trial by the intensivist on theirs, meant to be within two hours of each other | `units/critical-care.yaml` | `m2_paired_task_coordinated` |
| In the emergency department: a laboratory result comes back as a message to the physician believed responsible | `units/emergency-department.yaml` | `m2_result_not_followed_up`, `m2_message_to_off_duty` |
| In the outpatient clinic: a follow-up intended at each visit, a line in the record | `units/outpatient-clinic.yaml` | `m2_followup_not_booked` |

Every number is in `parameters.yaml` with the rows it traces to; most are **Assumed** with the
row as the order of magnitude, because M2 could not open most sources (`research/findings/K/K3-verified.md`).
Nothing was tuned: part 3's calibrator is the place for that. What arose is in
`docs/full-hospital/findings/M12-scenarios.md`.
