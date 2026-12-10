// SPDX-License-Identifier: Apache-2.0
// Every extension WardSim uses, each with the reason it exists. The variations page lists them.

Extension: State
Id: state
Title: "State of a place or a piece of equipment"
Description: "The state a place or a piece of equipment is in, from the list its unit definition names — for example whether a room has been cleaned. FHIR has a bed status on Location but nothing general for a state defined by content, and nothing for a Device."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/state"
* ^context[0].type = #element
* ^context[0].expression = "Location"
* ^context[1].type = #element
* ^context[1].expression = "Device"
* value[x] only string

Extension: NotAddressable
Id: not-addressable
Title: "A service nobody can be asked about"
Description: "Marks a service that is answered by a stand-in: a drawn delay with nobody behind it. An agent can ask for the service and will get an answer, but there is no person, place or queue to act on. FHIR has no way to say that a service exists but cannot be influenced."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/not-addressable"
* ^context[0].type = #element
* ^context[0].expression = "HealthcareService"
* value[x] only boolean

Extension: AboutFact
Id: about-fact
Title: "Which fact a question asks about"
Description: "On a question to a person: the fact wanted about the thing named in Communication.about, such as its state. Communication.about names a resource but not a field of it."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/about-fact"
* ^context[0].type = #element
* ^context[0].expression = "Communication"
* value[x] only string

Extension: SignOffFor
Id: sign-off-for
Title: "What a sign-off is asked for"
Description: "On a request for a sign-off: what is to be signed for. The names come from the loaded content."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/sign-off-for"
* ^context[0].type = #element
* ^context[0].expression = "Communication"
* value[x] only string

Extension: ReplyUnderstood
Id: reply-understood
Title: "Whether the person understood the question"
Description: "On a reply from a simulated person: false if they did not understand what was asked. The text then says so and reply-can-answer lists what they can answer. A machine-readable flag saves an agent from parsing the sentence."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/reply-understood"
* ^context[0].type = #element
* ^context[0].expression = "Communication"
* value[x] only boolean

Extension: ReplyFact
Id: reply-fact
Title: "A fact given in a reply"
Description: "On a reply from a simulated person: one fact they gave, as a name and a value, so an agent need not parse the sentence. It is what the person knows first-hand, which is not necessarily what the record says."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/reply-fact"
* ^context[0].type = #element
* ^context[0].expression = "Communication"
* extension contains
    name 1..1 and
    value 1..1
* extension[name].value[x] only string
* extension[value].value[x] only string

Extension: ReplyCanAnswer
Id: reply-can-answer
Title: "Something the person can answer"
Description: "On a reply that did not understand the question: one thing this person can be asked. Repeats."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/reply-can-answer"
* ^context[0].type = #element
* ^context[0].expression = "Communication"
* value[x] only string

Extension: HomeUnit
Id: home-unit
Title: "Home unit"
Description: "The unit a member of staff belongs to, on a PractitionerRole whose location is another unit they have been moved to work in for now."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/home-unit"
* ^context[0].type = #element
* ^context[0].expression = "PractitionerRole"
* value[x] only Reference(Location)

Extension: MayWorkIn
Id: may-work-in
Title: "May work in"
Description: "Another unit a member of staff may be moved to work in, as the hospital's content says. Repeats, one for each unit."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/may-work-in"
* ^context[0].type = #element
* ^context[0].expression = "PractitionerRole"
* value[x] only Reference(Location)

Extension: OwningUnit
Id: owning-unit
Title: "Owning unit"
Description: "The unit a device belongs to, wherever it is: Device.location is where it is now — another unit that has borrowed it, a patient's bed — and FHIR's Device.owner is an Organization, which a unit is not."
* ^url = "http://wardsim.dev/fhir/StructureDefinition/owning-unit"
* ^context[0].type = #element
* ^context[0].expression = "Device"
* value[x] only Reference(Location)
