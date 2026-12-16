# CP-Env (Zhu et al., SPIRAL-MED)

Sources opened 2026-12-07: https://arxiv.org/html/2512.10206; repo https://github.com/SPIRAL-MED/CP_ENV (cloned; last commit 2025-12-15).

| Question | Finding |
|---|---|
| What is simulated | A clinical pathway for one patient at a time: registration and triage, specialist consultation, diagnostic testing, MDT meeting and final report, across 24 departments. |
| Time | Turn-based. No simulated clock is described; encounters and dialogue turns are counted. Test results appear when ordered. |
| People | Patients played by GPT-OSS-120B from published case records; physician roles by prompts. |
| External agent connection | The model under test is the physician agent and must support function calling: tools for test results, MDT consultation, PubMed and Wikipedia. |
| Where numbers come from | Case records from journals; per-scenario limits are prompt placeholders. No operational parameters. |
| Validation | Three-tier score (clinical efficacy, process competency, professional ethics), mostly LLM-judge rubrics; no human validation of judges reported. Only Gemini-2.5-Pro and GPT-5 complete the workflow well (WC ~94.9, 93.3). |
| Licence, activity | MIT (LICENSE in repo). Small repo, one release period. |
| What we could reuse | Its three-tier scoring idea, and its reported failure mode (hallucination over long workflows) as something to measure. |
| How our plan differs | Clinical reasoning for single patients, no capacity, queues, or time pressure; ours is operations with many concurrent patients. |
