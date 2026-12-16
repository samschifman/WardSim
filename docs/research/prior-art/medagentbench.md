# MedAgentBench (Jiang et al., Stanford) - extra item

Sources opened 2026-12-07: search results for https://arxiv.org/abs/2501.14654 (v1, v2) and the Medmarks summary https://arxiv.org/pdf/2605.01417.

| Question | Finding |
|---|---|
| What is simulated | A virtual EHR: a FHIR-compliant server holding 100 de-identified patient profiles (STARR, >700,000 data elements) and 100 physician-written tasks in 10 categories; v2 adds 300 multi-step tasks. |
| Time | None; tasks are static, with an 8-round interaction limit (Medmarks summary). |
| People | None simulated. |
| External agent connection | Standard FHIR REST calls (GET and POST: orders, vitals, referrals), so tasks can migrate to real EHR APIs. |
| Where numbers come from | Real patient records. |
| Validation | Best model GPT-4o 72% success (v1). |
| Licence, activity | https://github.com/stanfordmlgroup/MedAgentBench (licence not checked this session). |
| What we could reuse | FHIR as the agent-facing interface, matching our FHIR work; success defined by state checks on the server after the run. |
| How our plan differs | No dynamics or operations; it is a snapshot EHR. |
