# Lim et al. 2013: ED DES with physicians and delegates as pseudo-agents

Source opened 2026-12-07: https://pmc.ncbi.nlm.nih.gov/articles/PMC3664080/ (BMC Medical Informatics and Decision Making, 2013).

| Question | Finding |
|---|---|
| What is simulated | An ED in which one attending physician and one delegate per shift interact: the physician sees high-acuity patients, issues orders and helps assess; the delegate treats low-acuity patients and must consult the physician before treatment. |
| Time | Event-driven DES (Arena 13.9). The authors argue an event-based approach suits interacting agents and call full ABM a costlier alternative. |
| People | "Pseudo-agents": DES entities with embedded decision logic and states (idle, assessing, consulting, treating). Nurses are resources only. |
| External agent connection | None. |
| Where numbers come from | One academic hospital in Hamilton, Ontario (~50,000 visits/yr): administrative data on 15,196 patients, April-July 2010; time-and-motion study of 85 observations over 24 h. |
| Validation | With interaction off, results matched a conventional model; with it on, physician utilisation rose 23% to 41% and delegate 56% to 71%, and low-acuity LOS rose. Consultation time dominated sensitivity. |
| Licence, activity | Commercial software; no code shared. |
| What we could reuse | The pattern itself: simulated people as stateful entities with a few rules (consult, interrupt, delegate) inside a DES, rather than LLM agents. This is a cheap way to give simulated staff realistic delays and dependencies. Also the lesson that ignoring staff-to-staff interaction understates utilisation. |
| How our plan differs | Single ED, 2010 Canadian data; we need the same idea across units. |
