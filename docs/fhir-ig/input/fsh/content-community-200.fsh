// SPDX-License-Identifier: Apache-2.0
// Code systems that belong to a content package, not to the engine. These two are used by the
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
