# EDSim (denoslab, University of Calgary)

Sources opened 2026-12-07: repo https://github.com/denoslab/EDSim (cloned; last commit 2026-03-12), README and CLAUDE.md, `reverie/backend_server/reverie.py`, `wait_time_utils.py`, `data/`; preprint PDF https://assets-eu.researchsquare.com/files/rs-8960989/v1_covered_acbf103c-5ac1-40ae-b5c3-a50cfa032ab7.pdf (DOI 10.21203/rs.3.rs-8960989/v1, under review at npj Digital Medicine).

| Question | Finding |
|---|---|
| What is simulated | One emergency department on a tile map: triage, minor/major injury zones, trauma room. Agents: doctor, bedside nurse, triage nurse, patient. No wards, OR, or downstream beds; boarding only as a configurable duration (preprint limitations). |
| Time | Fixed-step, lockstep loop built on Generative Agents ("reverie"). Each step every persona perceives/plans/moves, then `curr_time += sec_per_step` (reverie.py ~l.1920). LLM calls block the step, so simulated time is frozen while agents think. The preprint gives no default `sec_per_step` and notes CTAS 1 door-to-physician times are inflated by "LLM API overhead and tile-by-tile movement". |
| People | All staff and patients are LLM agents (gpt-4o-mini + text-embedding-3-small per preprint) with memory, reflection, conversation. Walk-out and post-discharge lingering are probabilities in `meta.json`. |
| How an external agent connects | No API for an outside agent. Interaction is through the interactive prompt (`run <steps>`) and editing `meta.json` / `maze_status.json` between runs. |
| Where numbers come from | Arrivals: `data/ed_visits_per_hour.csv`, 24 hourly means, fed to a deterministic accumulator (not Poisson) scaled by `patient_rate_modifier`. Stage durations: truncated or hurdle lognormal per CTAS level in `data/ctas_wait_distributions.json`. Source: aggregate historical data from an unnamed Canadian Level-1 trauma centre; years and n not stated; only synthetic/noise-added data are public. |
| Validation | Table 6 compares historical vs simulated medians per CTAS stage. Close for some cells (e.g. CTAS 3 arrival-to-PIA 203 vs 197.4 min), far for others (CTAS 1 arrival-to-PIA 8 vs 127.5; CTAS 4 PIA-to-dispo 97 vs 326.8). Simulated n per CTAS 10/79/84/11/3. |
| Licence, activity | Apache-2.0. CI, Docker images, tests; active through March 2026. |
| What we could reuse | The per-CTAS, per-stage lognormal/hurdle-lognormal structure (a good template for our ED stage times, re-parameterised from US data); the hourly arrival table format; the analysis pipeline's CTAS-stratified outputs. |
| How our plan differs | Our simulator contains no AI and is the world the agents are tested against; EDSim makes the staff themselves LLM agents. EDSim covers one ED with no beds downstream; our plan couples ED, OR, PACU, ward, clinic and shared resources. Its frozen-clock lockstep would hide agent latency, which our tests need to expose. |
