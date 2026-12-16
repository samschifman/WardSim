# Hospital Efficiency Project orthopaedic DES (Harper and Monks) - extra item

Sources opened 2026-12-07: search results for https://github.com/AliHarp/HEP, the WSC 2023 paper https://www.informs-sim.org/wsc23papers/090.pdf, and the BMJ Open paper https://eprints.whiterose.ac.uk/207113/1/e076221.full.pdf.

| Question | Finding |
|---|---|
| What is simulated | Elective orthopaedic theatres and ward beds: theatre schedule, bed numbers, LOS for five procedure types, share of delayed discharges and length of delay. |
| Time | Discrete-event simulation in Python (repo lists Python 3.8.12); clock mechanism not read this session. |
| People | None. |
| External agent connection | Web app for scenario inputs. |
| Where numbers come from | Anonymised patient data from North Bristol NHS Trust (co-designed). |
| Validation | Co-designed with the trust; national LOS benchmarks used as scenarios. |
| Licence, activity | MIT. |
| What we could reuse | Its OR-to-ward coupling with delayed discharge as an explicit parameter mirrors our `discharge_delay_frequency` / `delay_duration`; good reference code for the OR part. |
| How our plan differs | One service, UK data, no ED, no agents. |
