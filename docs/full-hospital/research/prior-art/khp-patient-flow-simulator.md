# KHP patient flow simulator (Bean, Taylor, Dobson 2018) - extra item

Source opened 2026-12-07: https://pmc.ncbi.nlm.nih.gov/articles/PMC6312944/.

| Question | Finding |
|---|---|
| What is simulated | A&E plus seven wards (220 beds by default); patients follow a random walk over a ward-transfer probability graph. |
| Time | Discrete steps, one hour by default. |
| People | None; a human player manages resources through a web UI. |
| External agent connection | Browser UI and a JavaScript API. |
| Where numbers come from | Poisson LOS and resource needs with configurable lambdas; defaults "designed to create a typical range" with no data source. |
| Validation | None against data; rated well by 30 MSc students. |
| Licence, activity | https://github.com/KHP-Informatics/patient-flow-simulator, "open source", licence not named in the article. |
| What we could reuse | The ward-transfer graph as a simple structure for intrahospital transfers; the "human player manages the hospital" framing is close to "agent manages the hospital". |
| How our plan differs | Uncalibrated, hourly steps, no ED/OR detail. |
