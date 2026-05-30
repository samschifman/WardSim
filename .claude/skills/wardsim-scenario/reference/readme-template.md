<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Template for WardSim scenario README.md files.
     Modeled on scenarios/knee_replacement/README.md.
     Replace all <placeholders> with scenario-specific content. -->

# Scenario: <Scenario Title>

## Narrative

<1-2 paragraphs describing the patient, clinical situation, the procedure,
and the inciting incident. Use realistic details: patient demographics,
specific procedure, scheduling context, and the disruption trigger.>

## The Real Blocker: <Brief Title>

<Explain the true bottleneck — domain-grounded, not surface-level. What
actually prevents the case from proceeding? Cite DOMAIN.md sections and
external sources. Example: "The true bottleneck is the instrument supply
chain, not the vendor rep as a person" (DOMAIN.md §5).>

- **<Constraint 1>**: <realistic detail with time/quantity>
- **<Constraint 2>**: <realistic detail>
- **<Constraint 3>**: <realistic detail>

## Timeline (Default Parameters)

| Offset | Event | What Happens |
|--------|-------|-------------|
| T-<N>d | `<event_name>` | <Description of what occurs> |
| T-<N>d | `<event_name>` | <Description> |
| T-{<param>}h | `<inciting_incident>` | **Inciting incident**: <effects applied> |
| T-0 | `<deadline_event>` | If unresolved: <consequences> |

Default `<param> = <value>` (<explanation of what this means in practice>).

## Agent Resolution Space

Agents may issue these commands to resolve the disruption. Each has realistic
constraints:

| Command | What It Does | Constraints |
|---------|-------------|-------------|
| `<command_1>` | <Effect> | <Domain-realistic constraint> |
| `<command_2>` | <Effect> | <Constraint> |
| `<command_3>` | <Effect> | <Constraint> |

## FHIR Resource Mapping

| Domain Concept | FHIR Resource(s) | Labels |
|---------------|-------------------|--------|
| Patient (<name>) | `Patient` | `patient` |
| <Diagnosis> | `Condition` (SNOMED <code>) | `condition` |
| <Location> | `Location` | `location` |
| <Procedure order> | `ServiceRequest` (SNOMED <code>) | `service_request` |
| <Scheduled operation> | `Appointment` | `appointment` |
| <Equipment> | `Device` (SNOMED <code>) | `device` |
| <Team member> | `Practitioner` + `PractitionerRole` | `<role>`, `<role>_role` |

## Effect Verb Mapping

| Timeline Event | Verbs Used |
|---------------|-----------|
| `<event_1>` | `<verb_1>`, `<verb_2>`, ... |
| `<event_2>` | `<verb_1>`, `<verb_2>`, ... |

## Parameters

| Key | Type | Default | Range | Description |
|-----|------|---------|-------|-------------|
| `<param_1>` | <type> | <default> | <min>–<max> | <what it controls> |
| `<anchor_param>` | datetime | <ISO datetime> | — | Scheduled start (T-0 anchor) |

## Outcomes

- **Best case**: <Description of ideal resolution>
- **<Alternative>**: <Description of partial resolution>
- **<Worst case>**: <Description of failure / cancellation>

## Sources

- <Citation 1: standard, guideline, or reference with relevance>
- <Citation 2>
- DOMAIN.md §<N>: <section title and relevance>
- FHIR.md §<N>: <section title and relevance>
