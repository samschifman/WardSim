# AI Hospital (Fan et al., 2024)

Sources opened 2026-12-07: https://arxiv.org/abs/2402.09742; repo https://github.com/LibertFan/AI_Hospital (cloned; last commit 2024-09-13).

| Question | Finding |
|---|---|
| What is simulated | A multi-turn consultation: the LLM under test plays the doctor; patient, examiner and chief physician are NPCs. |
| Time | Turn-based dialogue; no clock. |
| People | NPC agents from Chinese medical records. |
| External agent connection | The tested model is the doctor player. |
| Where numbers come from | Medical records; no operational numbers. |
| Validation | MVME benchmark (symptom collection, exam recommendation, diagnosis); LLMs show large gaps vs one-step approaches. |
| Licence, activity | MIT (LICENSE in repo); inactive since September 2024. |
| What we could reuse | Little for operations; the player/NPC framing is a clean way to describe "agent under test vs simulated humans". |
| How our plan differs | Diagnostic dialogue only. |
