# WardSim Full Hospital: Notes for the Development Plan

Started 8 December 2026. A holding place for things that belong in the development plan and not in the architecture document. Not a plan yet.

**Status marks:** **[D]** decided by Sam. **[P]** proposed by Claude. **[A]** working assumption.

---

## 1. What gets modelled (content)

- **[D]** Units: emergency department, inpatient ward, intensive care, operating rooms, post-operative unit, ambulatory clinic.
- **[P]** Services: lab, imaging, pharmacy, transport, cleaning, equipment maintenance.
- **[A]** One reference hospital of about 200 beds.
- **[D]** A pump is a device; channels are not modelled. "Pumps per bed" in the register means whole devices per staffed bed (currently 0.26 to 0.48, low confidence, to be tuned).
- **[A]** Nine researched journeys in detail, plus background patients.
- **[D]** Target setting: adult general acute-care community hospital, 150 to 400 beds, United States data first, 2015 or later.

## 2. Order

- **[D]** Emergency department first, then outward.
- **[D]** The order of problem areas after that does not need deciding yet. The groundwork comes first.
- **[P]** The evidence is strongest for the emergency department and the ward, and weakest for surgery, recovery, and transport.
- **[P]** Until a unit is modelled, a stand-in unit (a stub) represents it, marked "not addressable".
- **[P]** Staff behaviour: simple rules, then human limits (batched rounds, periodic board checks, interruptions, variable response).
- **[P]** Hidden truth, in order: stale record, wrong record, unrecorded facts held by people, undocumented local practice.
- **[D]** A tuning judge (compares a no-agent run with the register) does not have to be built first.

## 3. Early checks to schedule

Each of these settles a risk before much depends on it.

1. **HAPI batch-write speed on our own setup.** A vendor benchmark suggests ample headroom; it needs confirming.
2. **Gateway change capture.** Push the awkward write cases (transactions, patches, conditional writes, deletes) through the gateway for each trigger type. This also answers Sam's worry about whether building around HAPI would have saved work.
3. **The step vocabulary against an operating room.** Write an operating-room unit definition on paper before building, to see whether it can be described without pack code.
4. **JetStream acknowledgements as an in-flight reporter.** A small experiment once the clock exists.

## 4. What happens to today's WardSim

The `v0.5.0` tag preserves the current version. **[D]** The new version may break old packs and tool names.

| Today | Fate |
|---|---|
| `wardsim_fhir` (client, bundle builder, terminology, seeding) | Kept |
| `wardsim_contracts`: run state | Kept |
| `wardsim_contracts`: events | Replaced by the new event types and envelope |
| `wardsim_contracts`: commands | Retired; agents write FHIR |
| `wardsim_contracts`: scenario manifest | Becomes the disruption script format; its ideas carry into content packs |
| `wardsim_contracts`: metrics and scorecard | Measures kept; scores removed |
| Engine: `clock.py` | Reworked into the kernel clock (hold and jump in place of wall-clock pacing) |
| Engine: run lifecycle and state machine | Kept |
| Engine: timeline player and scenario runner | Becomes the disruptions module |
| Engine: effect verbs | Become record-writing helpers |
| Engine: built-in command handlers | Removed from the engine. Their operating-room logic becomes an operating-room unit definition |
| Engine: metrics computer | Becomes general measures. Its operating-room measures move into the unit definition |
| Engine: persistence | Run list stays in Postgres; the log moves to the run bundle |
| API: control, stream, health | Kept and extended |
| API: read-only FHIR proxy | Becomes the gateway |
| API: command endpoints, MCP server | Retired |
| UI | Kept working; views become driven by the hospital definition |
| Five scenario packs | Retired as packs; their content seeds the operating-room unit definition |
| Compose and Helm deployment | Kept |
| `FHIR.md` | Becomes implementation guide source |
| `DOMAIN.md` | Kept and extended unit by unit |
| Scenario authoring CLI and skill | Candidates for authoring unit definitions |

## 5. Other items for the plan

- A STRESS checklist document kept alongside the code.
- NATS JetStream is not enabled today.
- The first write triggers needed for an emergency department: Communication, Task, and the Encounter location entry.
- Identity: start with tokens from configuration; add an identity provider when access rules are wanted.
- Dataset applications that need Sam: PhysioNet credentialing, the MOVER agreement, a contact for the national surgical quality file.

## 6. Wanted later

- **[D]** A paced clock between holds, for smooth demos and recordings.
- **[D]** A model-backed conversation plug-in, swappable for the pattern-matching one.
- **[D]** MCP, if a good reason appears.
- **[D]** Clinical consequences of delay (level B), after a focused research task.
- **[D]** How the agent system decides when to wake agents. An agent-system and judge question, not the simulator's.
