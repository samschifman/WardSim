# H99 check 1: is a patient's course the same in every arm?

Read, not run, on 28 December 2026: WardLab's kept bundles of its 0.10.2 week trials
(`hospital-week-clinical-demonstration`, warm-up 3 days, 7 days measured, seeds 1 to 5), the
baseline against each of two systems. Script: `scripts/across_arms.py <baseline index> <test
index>`. An episode is matched by patient and kind, a note by patient and moment.

**Result: whether an episode carried from arrival happens, when, how large and how fast is the same
in every arm. No fault found; the plan does not change.**

| | Rule against baseline | Agents against baseline |
|---|---|---|
| Patients in one arm only | 0 of 7,368 | 0 of 7,368 |
| **Episodes begun at arrival**: same to the second | **269** | **270** |
| moved | **0** | **0** |
| in one arm only | 4, each because the patient had left hospital by the onset | 5, each the same |
| **Episodes begun by exposure**: same to the second | 10 | 10 |
| moved | 4 (by 0.01, 0.35, 2.31 and 8.0 h) | 4 (by 0.01, 0.32, 2.5 and 8.0 h) |
| in one arm only | 1 (the patient had left) | 0 |
| Of the episodes in both arms, same size and pace | 283 of 283 | 284 of 284 |
| **Notes of concern**: baseline / test | 68 / 73 | 68 / 66 |
| the same patient at the same moment | 26 | 19 |
| patients with a note in both / baseline only / test only | 31 / 20 / 20 | 25 / 26 / 25 |

- Begun at arrival: infection worsening, breathing failing, circulation failing, sudden collapse,
  and the raise that settles. Begun by exposure: infection acquired, infection after missed care,
  low glucose. All seven low-glucose episodes were the same in every arm; what moved was infection.
- **A note of concern is not a fact about the patient.** Which patients get one changes with the
  second at which a nurse looks: of the 51 patients with a note in the baseline, 20 and 26 have none
  in the other arm. Two arms' notes must not be paired patient by patient.
- Both arms look more often than the baseline (seed by seed 2,641 to 2,967 looks in the baseline,
  2,694 to 3,013 with the rule), although the rule asked for no look: its calls move staff.
- Size and pace were compared to one part in 10⁹. The last floating-point digit differs in 110
  episodes between the headless baseline and the runs on a stack. The cause was not traced; the
  gate's digests agree, so it is not a different run of the baseline.
- `SCENARIO_1.md` said "Nothing an agent does changes who has an episode, or when it begins". That
  is wrong for exposure-begun episodes; H103 corrects it.
