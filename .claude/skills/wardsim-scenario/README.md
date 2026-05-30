<!-- SPDX-License-Identifier: Apache-2.0 -->
# wardsim-scenario Skill

A Claude Code Skill that authors WardSim scenario packs from clinical narratives.
It produces researched, documented, validated packs — not just YAML, but realistic
scenarios grounded in domain practice with cited sources.

## Invoking

Type `/wardsim-scenario` in Claude Code, then describe the clinical scenario you
want to model. The Skill walks through a 7-step workflow:

1. **Gather** the narrative and clarify the clinical context
2. **Research** the domain (DOMAIN.md first, then web research with cited sources)
3. **Write** the scenario README (narrative, blocker, timeline, resolution space)
4. **Verify** every FHIR code via `tx.fhir.org/r4` (never hallucinate)
5. **Generate** scenario.yaml, seed bundle, and command handlers
6. **Validate** with `wardsim scenario validate` and `dry-run`, iterating on failures
7. **Offer** to extend DOMAIN.md with broadly-useful domain knowledge

## Output

A complete scenario pack at `scenarios/<id>/`:

```
scenarios/<id>/
├── scenario.yaml         # Timeline, parameters, branches, effects
├── README.md             # Domain research, sources, resolution space
├── seed/
│   ├── __init__.py
│   └── baseline.py       # FHIR seed bundle with labeled resources
└── handlers/
    └── __init__.py       # Command handlers (complex logic only)
```

## Quality bar

The existing `knee_replacement` pack is the reference. Generated packs must:
- Pass `validate` and `dry-run` without manual fixes
- Include a researched, source-cited README
- Use verified FHIR codes (looked up, not hallucinated)
- Model realistic lead times, constraints, and resolution paths

## Dependencies

The Skill is an authoring convenience. The WardSim engine has **no dependency**
on this Skill — scenario packs are pure data that the engine loads at runtime.

## Reference material

- `docs/DOMAIN.md` — Hospital/OR domain grounding
- `docs/FHIR.md` — FHIR coding rules and terminology lookup
- `docs/ARCHITECTURE.md` §6/§8 — Effect verb and command catalogs
- `scenarios/knee_replacement/` — Worked example
- `reference/` directory — Templates for each file type
