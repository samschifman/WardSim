// SPDX-License-Identifier: Apache-2.0
// Code systems that belong to a content package, not to the engine. These are used by the
// record templates of the hospital package `community-200` (content/hospitals/community-200).

CodeSystem: TriageLevel
Id: triage-level
Title: "Triage level (content: community-200)"
Description: "Triage acuity on a five-level scale; 1 is the most urgent. The values of the need `triage-level` in the needs vocabulary."
* ^url = "http://wardsim.dev/fhir/CodeSystem/triage-level"
* ^caseSensitive = true
* ^content = #complete
* #1 "Level 1" "The most urgent."
* #2 "Level 2"
* #3 "Level 3"
* #4 "Level 4"
* #5 "Level 5" "The least urgent."

CodeSystem: Disposition
Id: disposition
Title: "Disposition (content: community-200)"
Description: "Where a patient goes when emergency care ends. The values of the need `disposition`, and one more for a patient who left before being seen."
* ^url = "http://wardsim.dev/fhir/CodeSystem/disposition"
* ^caseSensitive = true
* ^content = #complete
* #home "Home"
* #admit "Admitted to an inpatient bed"
* #critical-care "Admitted to a critical-care bed"
* #transfer "Transferred to another hospital"
* #left-unseen "Left before being seen"

CodeSystem: ReasonForVisit
Id: reason-for-visit
Title: "Reason for visit (content: community-adults, community-200)"
Description: "Why a patient came to the emergency department, as they would say it on arrival: the ten commonest principal reasons NHAMCS reports, one more for a hip injury, and one for every other reason. The values of the need `presenting-complaint`; written on the Encounter at registration, as a chief complaint is."
* ^url = "http://wardsim.dev/fhir/CodeSystem/reason-for-visit"
* ^caseSensitive = true
* ^content = #complete
* #abdominal-pain "Stomach and abdominal pain, cramps and spasms"
* #chest-pain "Chest pain and related symptoms"
* #cough "Cough"
* #shortness-of-breath "Shortness of breath"
* #fever "Fever"
* #headache "Headache, pain in head"
* #pain-site-unspecified "Pain, site not referable to a specific body system"
* #back-symptoms "Back symptoms"
* #vomiting "Vomiting"
* #psychological-symptoms "Symptoms or problems relating to psychological and mental disorders"
* #hip-injury "Injury or pain of the hip"
* #other-reason "Any other reason"

// Part 2.5 (M12): used by the package community-200-conditions.

CodeSystem: ConditionLevel
Id: condition-level
Title: "Condition level (content: community-200-conditions)"
Description: "What a ward writes when it observes a patient, in a simulator that models a patient's condition as one abstract level and not as physiology (DEVELOPMENT_PLAN_PART2_5.md, M9), and when it records that a patient is ready to leave."
* ^url = "http://wardsim.dev/fhir/CodeSystem/condition-level"
* ^caseSensitive = true
* ^content = #complete
* #level "Condition level (abstract)" "A number with no units; a ward calls for a response at a level its content names."
* #ready-to-leave "Ready to leave" "The patient has been declared ready to leave the ward."

CodeSystem: Intention
Id: intention
Title: "Intention (content: community-200-conditions)"
Description: "Something meant to happen later, written as a Task when it is intended and completed when someone acts on it (DEVELOPMENT_PLAN_PART2_5.md, M6)."
* ^url = "http://wardsim.dev/fhir/CodeSystem/intention"
* ^caseSensitive = true
* ^content = #complete
* #follow-up "Follow-up" "A follow-up intended after a visit or a stay."

// Part 6, stage C (0.13.1): used by the package community-200-beds.

CodeSystem: InpatientService
Id: inpatient-service
Title: "Inpatient service (content: community-200-beds)"
Description: "Which patients a ward is for. The values of the need `inpatient-service` in the needs vocabulary; the same words are in a bed request's `input`. A ward that is for surgical patients is not said to be one of general surgery, so no standard specialty is claimed."
* ^url = "http://wardsim.dev/fhir/CodeSystem/inpatient-service"
* ^caseSensitive = true
* ^content = #complete
* #medical "Medical"
* #surgical "Surgical"
