# H61 — the bundles the regression checks need, pinned before anything changed

Run on 14 December 2026 at the code of `b9aa648` (the plan edits of 15 December change no code),
before any part 3 change to the engine. The bundles are kept under `working/pinned/` (not
committed: about 2 GB); what H66 must reproduce from them is committed beside this file, in
`pinned/`.

| Bundle | Manifest | Seed | Length | Measured window | Simulation digest (after conversion) | Entries |
|---|---|---|---|---|---|---|
| `working/pinned/h44/runs/run-20261214-191653-0b3f24` | `hospital-four-weeks-disrupted`, scripted client attached (`scripts/soak.py`) | 44 | 28 d | day 7 to day 28 (`soak_report.py --from-day 7`) | `2bd4835b9a5c78a9…` | 891,478 |
| `working/pinned/conditions/run-20261214-191653-ee318b` | `hospital-two-weeks-conditions` | 1 | 14 d | the whole run | `911f718e0453a6fc…` | 605,727 |
| `working/pinned/conditions/run-20261214-191653-3d4c45` | `hospital-two-weeks-conditions` | 2 | 14 d | the whole run | `30b3e13d65f12cf2…` | 634,842 |
| `working/pinned/conditions/run-20261214-191653-524ad0` | `hospital-two-weeks-conditions` | 3 | 14 d | the whole run | `2fc9a2ebedd647d6…` | 645,450 |
| `working/pinned/conditions/run-20261214-191653-5dfd52` | `hospital-two-weeks-conditions` | 4 | 14 d | the whole run | `e4c23c04f83a566f…` | 645,885 |
| `working/pinned/conditions/run-20261214-191653-65754c` | `hospital-two-weeks-conditions` | 5 | 14 d | the whole run | `c729a7827559283d…` | 638,947 |

**How they were made.** The H44 bundle by `scripts/soak.py --manifest hospital-four-weeks-disrupted
--seed 44` as in `findings/H44-soak.md` (wall-clock 286 s). The five conditions bundles through
the engine host with the record in memory and the clock holding for nobody
(`working/pinned/run_one.py`), all six at once on a 14-core machine: 157–180 s each.

**What they reproduce.**

- `pinned/h44-soak_report.md`: `scripts/soak_report.py` on the H44 bundle. It differs from the
  table in `H44-soak.md` by a few minutes here and there (ED stay sent home 136 min, admitted 263
  against 265, ward occupancy 55.2%): that document was written before R1–R5 and part 2.5, and the
  scripted client's timing makes a run with it attached differ a little each time. These outputs,
  not the older document, are what H66 must reproduce.
- `pinned/m12-seed-<n>.json`: M12's counts (`findings/scripts/m12_scenarios.py`'s `count`) taken
  from each bundle's log by `findings/scripts/m12_from_bundle.py`. **They are identical, count for
  count, to `M12-scenarios.json`**, which was made by driving the kernel directly: the host path
  and the kernel path give the same world.

**Conversion.** Each bundle was brought to the bundle contract's form by `wardsim run convert`,
which wrote `identity.json` (marked `converted`; build and attached `unknown`) and an empty
`opening.ndjson` (none of them started from a snapshot), and changed no line of `log.ndjson`.
