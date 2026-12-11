# What people in `community-200-fast-track` understand

Generated from the hospital package. Do not edit by hand.

A message to a person is a FHIR `Communication` addressed to their `Practitioner`. It may
declare a purpose from this list, as a `category` coding in the code system
`http://wardsim.dev/fhir/CodeSystem/request-purpose`; or it may simply say one of the
fixed phrasings below. Anything else gets a reply that says it was not understood and
lists what that person can answer.

Purposes: `ask_availability`, `ask_fact`, `ask_check`, `ask_sign_off`.

## Anyone

| Purpose | Phrasings |
|---|---|
| `ask_availability` | “are you free”; “are you available”; “do you have a moment”; “can you help” |

## Unit definition `critical-care`

Nothing beyond what anyone understands.

## Unit definition `emergency-department`

| Ask | Of | Phrasings |
|---|---|---|
| `ask_availability` | emergency-nurse, emergency-physician | — |
| `ask_fact about treatment-bay status` | emergency-nurse | “is {subject} free”; “is {subject} in use”; “who is in {subject}” |
| `ask_check about treatment-bay owner` | emergency-nurse | “please check {subject}” |

## Unit definition `environmental-services`

Nothing beyond what anyone understands.

## Unit definition `fast-track`

| Ask | Of | Phrasings |
|---|---|---|
| `ask_availability` | emergency-nurse, advanced-practice-provider | — |
| `ask_fact about fast-track-chair status` | emergency-nurse | “is {subject} free”; “is {subject} in use” |

## Unit definition `imaging`

Nothing beyond what anyone understands.

## Unit definition `laboratory`

Nothing beyond what anyone understands.

## Unit definition `medical-ward`

Nothing beyond what anyone understands.

## Unit definition `operating-suite`

Nothing beyond what anyone understands.

## Unit definition `outpatient-clinic`

Nothing beyond what anyone understands.

## Unit definition `patient-placement`

Nothing beyond what anyone understands.

## Unit definition `surgical-ward`

Nothing beyond what anyone understands.

## Unit definition `transport`

Nothing beyond what anyone understands.
