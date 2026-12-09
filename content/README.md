# Content

Everything that says what a particular hospital is. None of it is engine code, and the engine
names nothing found here (design rule 9). See `docs/full-hospital/ARCHITECTURE.md` §7.2 and
`docs/full-hospital/DEVELOPMENT_PLAN.md` §5.

| Directory | Holds |
|---|---|
| `vocabulary/` | The three shared vocabularies — services, patient needs, roles — owned by no package |
| `hospitals/<id>/` | Hospital packages: what the building is and what it has |
| `populations/<id>/` | Population packages: who comes through the door and what they need |
| `behaviours/<id>/` | Behaviour packages: how the staff work and document |
| `disruptions/<id>/` | Disruption scripts: timed changes within one run |
| `runs/` | Run manifests: one of each package, a seed, a length, a start date |

Each package is a directory with its own manifest. The directory is the package; its content hash
is its identity. The formats arrive in phase H8 and the first real content in H18.
