// SPDX-License-Identifier: Apache-2.0
// Profiles of what the simulator itself writes. They constrain little: they say which elements
// are always there and which extensions may be. Content templates write further resources
// (an Encounter, a ServiceRequest, …) as plain FHIR R4, with codes verified on a terminology
// server.

Profile: WardSimPlace
Parent: Location
Id: wardsim-place
Title: "A place"
Description: "A room, a bay, a desk: one place within a unit. Its kind is from the place-kind code system; whether it is in use is the bed status; its state, if its unit defines states, is the state extension."
* status 1..1
* name 1..1
* mode = #instance
* type 1..*
* partOf 1..1
* operationalStatus 1..1
* extension contains State named state 0..1

Profile: WardSimUnit
Parent: Location
Id: wardsim-unit
Title: "A unit, or the site"
Description: "A unit of the hospital (physical type `area`, part of the site) or the site itself (physical type `si`)."
* status 1..1
* name 1..1
* mode = #instance
* physicalType 1..1

Profile: WardSimEquipment
Parent: Device
Id: wardsim-equipment
Title: "A piece of equipment"
Description: "One piece of equipment, where it is kept, and its state if its unit defines states."
* status 1..1
* type 1..1
* location 1..1
* extension contains State named state 0..1

Profile: WardSimStaffMember
Parent: Practitioner
Id: wardsim-staff-member
Title: "A member of staff"
Description: "One simulated member of staff. Their name, where the hospital's content gives names, is a given and a family name drawn and put together at random: nobody real. The record is the one place it is held. Their role and hours are on their PractitionerRole."
* active 1..1
* name 0..1

Profile: WardSimPatient
Parent: Patient
Id: wardsim-patient
Title: "A patient"
Description: "One simulated patient. The record is the one place who they are is held: the simulator's own model of the world carries no name, birth date or record number. The resource is written when the patient arrives (`active`); their name, birth date, administrative sex and medical record number are added when their registration is written, as the hospital's content says, and stay when they leave (`active` false). Every name is a given and a family name drawn and put together at random: nobody real."
* active 1..1
* identifier 0..1
* identifier.type 1..1
* identifier.value 1..1
* name 0..1
* gender 0..1
* birthDate 0..1

Profile: WardSimStaffRole
Parent: PractitionerRole
Id: wardsim-staff-role
Title: "A member of staff's role, unit and hours"
Description: "The role a member of staff works in, the unit they work on, and the hours of their shift. `active` is false while they are absent — a sick call — which is the one thing about a person's availability the record shows."
* active 1..1
* practitioner 1..1
* location 1..*
* code 1..*

Profile: WardSimService
Parent: HealthcareService
Id: wardsim-service
Title: "A service the hospital offers"
Description: "One service, and the unit that offers it. A service answered by a stand-in has no location and carries the not-addressable extension. In a hospital whose content says so, `specialty` says which patients a unit gives the service to, where not to all."
* active 1..1
* type 1..*
* specialty 0..*
* extension contains NotAddressable named notAddressable 0..1

Profile: WardSimQuestion
Parent: Communication
Id: wardsim-question
Title: "A message to a person"
Description: "What an agent writes to reach a simulated person. The recipient is their Practitioner. The purpose, if declared, is a category from the request-purpose code system; otherwise the text is matched against fixed phrasings."
* status 1..1
* recipient 1..*
* extension contains
    AboutFact named aboutFact 0..1 and
    SignOffFor named signOffFor 0..1

Profile: WardSimReply
Parent: Communication
Id: wardsim-reply
Title: "A person's reply"
Description: "What a simulated person says back, linked to the question by inResponseTo."
* status = #completed
* sender 1..1
* sent 1..1
* payload 1..*
* extension contains
    ReplyUnderstood named understood 1..1 and
    ReplyFact named fact 0..* and
    ReplyCanAnswer named canAnswer 0..*

Profile: WardSimWorkRequest
Parent: Task
Id: wardsim-work-request
Title: "A request for work"
Description: "What an agent writes to ask a service for something. The service is a coding from the service code system in Task.code; the patient is Task.for, or the place Task.focus. WardSim moves the status to in-progress when the request is taken up and to completed when it has been answered."
* status 1..1
* intent 1..1
* code 1..1
