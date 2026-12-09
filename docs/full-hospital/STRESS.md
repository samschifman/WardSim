# STRESS reporting checklist

The STRESS guidelines (Monks et al., 2019, *Strengthening the Reporting of Empirical Simulation
Studies*) list what a simulation study should report. This file tracks where each item is
produced for WardSim, so that a study run on the simulator can be reported without reconstruction.
It follows the discrete-event simulation form of the checklist (STRESS-DES).

Status: **produced by** names the artefact that already answers the item; **to do** means nothing
answers it yet. Phase H25 finishes this file.

| # | Item | Status | Where |
|---|---|---|---|
| 1.1 | Purpose of the model | Produced by | `ARCHITECTURE.md` §1; `DECISIONS.md` §1 |
| 1.2 | Model outputs | To do | Measure definitions arrive with H16 and with content in H18 |
| 1.3 | Experimentation aims | Produced by | `ARCHITECTURE.md` §7.4 (the experiment table); a study states its own |
| 2.1 | Base model overview diagram | Produced by | `ARCHITECTURE.md` §3, §4; chains export as diagrams (H9) |
| 2.2 | Base model logic | To do | The chains in each unit definition (H18) |
| 2.3 | Scenario logic | To do | Run manifests and disruption scripts (H8, H12) |
| 2.4 | Algorithms | To do | Staff rules, placement and ordering rules (H9, H12, H23) |
| 2.5 | Components: entities, activities, resources, queues, entry and exit points | To do | The content packages (H18, H19) |
| 3.1 | Data sources | Produced by | `research/parameter-register.csv`; `research/analysis/README.md` |
| 3.2 | Pre-processing | Produced by | `research/analysis/` — every derived table is reproducible from its raw input |
| 3.3 | Input parameters | Produced by, in part | The register and `research/register-roles.csv`; the resolved parameter set written to each run bundle (H6, H18) |
| 3.4 | Assumptions | Produced by | Register rows marked Assumed; `ASSUMPTIONS.md`; `DECISIONS.md` |
| 4.1 | Initialisation: warm-up and starting state | To do | Warm-up run and snapshot (H19) |
| 4.2 | Run length | To do | Recorded in the run manifest (H8) |
| 4.3 | Estimation approach: replications | To do | A study's choice; seeds are recorded per run (H6) |
| 5.1 | Software and programming language | Produced by | `docs/DEPENDENCIES.md`; `pyproject.toml`; `uv.lock` |
| 5.2 | Random sampling | To do | Named draws from keyed streams (H5) |
| 5.3 | Model execution: event processing and time advance | To do | The kernel clock (H2) |
| 5.4 | System specification | To do | The soak in H26 records the machine and run times |
| 6.1 | Computer model sharing statement | Produced by | Apache-2.0, this repository |
