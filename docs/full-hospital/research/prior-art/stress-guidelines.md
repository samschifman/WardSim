# STRESS reporting guidelines (Monks et al., Journal of Simulation, 2018)

Sources opened 2026-12-07: search results for the Loughborough repository record (three 20-item checklists: STRESS-DES, -ABS, -SD; CC BY 4.0); item list from https://hsma-tools.github.io/stroke_model_des_hsma/stress_des (auto-generated from the STRESS-DES checklist). The publisher page (tandfonline) could not be fetched.

STRESS-DES items a report must cover:

| Section | Items |
|---|---|
| 1 Objectives | 1.1 Purpose of the model; 1.2 Model outputs (measures and how calculated); 1.3 Experimentation aims |
| 2 Logic | 2.1 Base model overview diagram; 2.2 Base model logic; 2.3 Scenario logic; 2.4 Algorithms; 2.5 Components: 2.5.1 entities, 2.5.2 activities, 2.5.3 resources, 2.5.4 queues, 2.5.5 entry/exit points |
| 3 Data | 3.1 Data sources; 3.2 Pre-processing; 3.3 Input parameters (values and distributions); 3.4 Assumptions |
| 4 Experimentation | 4.1 Initialisation (terminating or not, warm-up, initial conditions); 4.2 Run length; 4.3 Estimation approach (replications, batch means) |
| 5 Implementation | 5.1 Software/language and versions; 5.2 Random sampling (RNG and seeding); 5.3 Model execution (event processing, priority rules); 5.4 System specification (run time, hardware) |
| 6 Code access | 6.1 Model sharing statement |

Use for this project: the v2 parameter register already covers 3.1, 3.3 and 3.4. Items 4.1-4.3 and 5.2-5.3 matter most for agent testing (seeded, replayable scenarios). STRESS-ABS is the closer fit if simulated staff become agents; its item list was not opened this session.
