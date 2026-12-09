# HospitalSim (The Swarm Corporation)

Source opened 2026-12-07: repo https://github.com/The-Swarm-Corporation/HospitalSim (cloned; last commit 2025-09-18), README and `hospital_sim/main.py` (1,697 lines).

| Question | Finding |
|---|---|
| What is simulated | Reception, queue, triage, emergency or general doctor, EHR documentation, discharge, plus an "executive team" holding meetings. |
| Time | Wall-clock. `run_simulation(duration_minutes, patient_arrival_rate)` loops on `time.time()`; patients arrive at random wall-clock intervals and executive meetings run every 15 real minutes. Simulated time equals real time, so agent latency is real but runs cannot be accelerated or replayed. |
| People | Staff and patients are LLM agents (Swarms framework); EHR in ChromaDB. Queue wait estimate is a fixed rule (15 minutes per patient ahead). |
| External agent connection | Python API only. |
| Where numbers come from | Hard-coded rules; no cited data. |
| Validation | None found; a MedQA benchmark script is included. |
| Licence, activity | MIT. Last commit September 2025. |
| What we could reuse | Nothing substantial; an example of the wall-clock option and its drawbacks. |
| How our plan differs | No calibrated parameters, no capacity model, no reproducibility. |
