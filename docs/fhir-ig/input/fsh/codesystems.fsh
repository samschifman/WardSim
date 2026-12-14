// SPDX-License-Identifier: Apache-2.0
// Code systems. Four are filled from the content a run loads, so their codes are not listed here:
// the engine names no kind of unit, role, place or service. One is fixed by the engine.

CodeSystem: RequestPurpose
Id: request-purpose
Title: "Purpose of a message to a person"
Description: "What a message to a simulated person asks for. A fixed list. What each person can be asked under each purpose is content: see the request catalogue generated from the hospital package."
* ^url = "http://wardsim.dev/fhir/CodeSystem/request-purpose"
* ^caseSensitive = true
* ^content = #complete
* #ask_availability "Ask availability" "Is this person free?"
* #ask_fact "Ask a fact" "What is the state of something this person can see first-hand?"
* #ask_check "Ask for a check" "Go and look at something, and say what you find."
* #ask_sign_off "Ask for a sign-off" "Sign for something this person is allowed to sign for."

CodeSystem: Role
Id: role
Title: "Staff role"
Description: "The role a member of staff works in. The codes are the entries of the roles vocabulary of the loaded content."
* ^url = "http://wardsim.dev/fhir/CodeSystem/role"
* ^caseSensitive = true
* ^content = #not-present

CodeSystem: Service
Id: service
Title: "Service"
Description: "Something one part of the hospital does for another, or for a patient. The codes are the entries of the services vocabulary of the loaded content."
* ^url = "http://wardsim.dev/fhir/CodeSystem/service"
* ^caseSensitive = true
* ^content = #not-present

CodeSystem: PlaceKind
Id: place-kind
Title: "Kind of place"
Description: "The kind of a place within a unit. The codes are the kinds of place the loaded hospital package's unit definitions name."
* ^url = "http://wardsim.dev/fhir/CodeSystem/place-kind"
* ^caseSensitive = true
* ^content = #not-present

CodeSystem: EquipmentKind
Id: equipment-kind
Title: "Kind of equipment"
Description: "The kind of a piece of equipment. The codes are the kinds of equipment the loaded hospital package's unit definitions name."
* ^url = "http://wardsim.dev/fhir/CodeSystem/equipment-kind"
* ^caseSensitive = true
* ^content = #not-present

CodeSystem: Qualification
Id: qualification
Title: "Qualification"
Description: "A speciality, skill or registration a member of staff holds beyond their role. The codes are those of the loaded content's qualifications vocabulary; a speciality is also the role's specialty."
* ^url = "http://wardsim.dev/fhir/CodeSystem/qualification"
* ^caseSensitive = true
* ^content = #not-present
