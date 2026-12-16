# H1 check 1 — HAPI batch-write speed on our own setup

Phase H1, check 1 of `DEVELOPMENT_PLAN_PART1.md`. Measured 9 December 2026.

**The question.** The engine writes the record to HAPI as one FHIR transaction per simulated
instant, and the clock waits for it (`DECISIONS.md` §4 [D], `ARCHITECTURE.md` §9). Is that viable at
the estimated tens of thousands of writes per simulated day? `ARCHITECTURE.md` §16 lists it as the
third thing the design is least sure of, and it is one of the two concerns raised before the build.

**The verdict.** **Viable. The decision stands and the fallback was not taken.** One batch per
simulated instant costs about 3 milliseconds for a single resource and about 5 for three, and that
does not grow as the database fills. A four-week run with no agents spends roughly **40 to 80
minutes** waiting for HAPI. That is acceptable for a run with agents, where the agents' thinking
dominates, and slow but workable for a run without. Three findings change how H13 is built, and one
option is recorded that would remove the cost from no-agent runs altogether.

---

## 1. Set-up

| | |
|---|---|
| Server | HAPI FHIR JPA server 7.4.0, the image and settings in `deploy/compose/compose.yaml` (search-result cache off, as in production) |
| Database | PostgreSQL 16, same compose file, on a fresh volume |
| Machine | Apple Silicon laptop; podman machine with 10 CPUs and 24 GB. The HAPI image is `linux/amd64` and runs under emulation, so **these figures are conservative** for a native deployment |
| Client | One connection, one transaction at a time — the engine's clock waits for each batch, so parallel loaders would flatter the answer |
| Resources | A mix by share: 55% Observation, 20% Task, 10% Encounter, 10% Communication, each referring to one of 400 patients |
| Code | `findings/scripts/h1_check1_hapi_batch.py` and `h1_check1_parallel.py`. Throwaway; kept as evidence |

The JVM was warmed with 30 transactions before anything was timed.

## 2. Latency and throughput by bundle size

Milliseconds per transaction, and resources per second, sequential.

| Entries | Style | Median | 90th | 99th | Resources / s | Transactions / s |
|---|---|---|---|---|---|---|
| 1 | POST-create, `urn:uuid` | 4.6 | 5.9 | 8.0 | 213 | 213 |
| 10 | POST-create | 15.2 | 18.1 | 26.4 | 638 | 64 |
| 50 | POST-create | 85.2 | 99.1 | 120.2 | 566 | 11 |
| 200 | POST-create | 644.8 | 697.1 | 753.0 | 306 | 1.5 |
| 1,000 | POST-create | 4,518.7 | 4,698.7 | 4,886.0 | 222 | 0.2 |
| 1 | **PUT-upsert, client IDs** | **3.4** | 4.6 | 6.9 | 276 | 276 |
| 10 | PUT-upsert | 14.6 | 19.0 | 34.7 | 635 | 64 |
| 50 | PUT-upsert | 86.4 | 93.2 | 112.4 | 566 | 11 |
| 200 | PUT-upsert | 665.0 | 706.7 | 834.3 | 296 | 1.5 |
| 1,000 | PUT-upsert | 4,279.9 | 4,452.0 | 4,491.2 | 231 | 0.2 |
| 1 | PUT, 40% updates of existing | 3.5 | 6.0 | 8.7 | 251 | 251 |
| 10 | PUT, 40% updates | 16.9 | 22.9 | 31.9 | 556 | 56 |
| 50 | PUT, 40% updates | 108.4 | 126.8 | 153.3 | 469 | 9.4 |
| 200 | PUT, 40% updates | 855.3 | 896.1 | 963.3 | 232 | 1.2 |
| 1,000 | PUT, 40% updates | 5,928.5 | 6,524.0 | 6,724.1 | 164 | 0.2 |

What the table says:

- **PUT-upsert with engine-assigned IDs is as fast as POST-create, or faster.** The write style the
  architecture chose costs nothing.
- **Updating an existing resource costs about a quarter more than creating one.**
- **Bigger is not faster.** The cost per resource is lowest between 10 and 50 entries (about 1.5 to
  1.8 ms), and rises beyond that: 3.3 ms per resource at 200 entries and 4.3 to 5.9 ms at 1,000.
  HAPI's general guidance that large transactions beat single writes holds only up to about 50
  entries on this setup.

## 3. Does it slow down as the database grows?

The database was grown in steps of 30,000 resources, and at each step 300 three-entry
transactions and 300 one-entry transactions (40% updates) were timed.

| Resources added | 3 entries: median | 3 entries: 99th | 1 entry: median | 1 entry: 99th |
|---|---|---|---|---|
| 30,000 | 6.2 | 14.0 | 2.8 | 6.3 |
| 60,000 | 5.2 | 9.7 | 3.1 | 7.4 |
| 90,000 | 5.2 | 11.0 | 2.9 | 19.0 |
| 120,000 | 5.9 | 11.8 | 2.8 | 6.1 |
| 150,000 | 5.3 | 9.8 | 2.8 | 4.7 |
| 180,000 | 5.5 | 9.1 | 2.9 | 5.0 |
| 210,000 | 5.2 | 10.9 | 2.7 | 4.6 |
| 240,000 | 5.2 | 11.2 | 2.8 | 6.2 |
| 270,000 | 5.4 | 8.8 | 2.5 | 4.7 |
| 300,000 | 5.3 | 16.3 | 2.7 | 5.0 |

The run ended with about **393,000 resources** in the server (243,000 Observation, 75,000 Task,
38,000 Encounter, 38,000 Communication) in a 1.7 GB database — the order of a simulated fortnight.
**Latency did not move.** Small writes are found by ID and do not get slower as the tables grow.

## 4. What one batch per instant costs a run

The plan's estimate is tens of thousands of writes per simulated day. Taking 30,000 to 50,000:

| How the writes fall | Transactions a day | HAPI time per simulated day | Per four simulated weeks |
|---|---|---|---|
| 30,000 writes, three to an instant | 10,000 at about 5.5 ms | about 55 s | about 26 minutes |
| 50,000 writes, three to an instant | 16,700 at about 5.5 ms | about 92 s | about 43 minutes |
| 50,000 writes, one to an instant (the worst case) | 50,000 at about 3.3 ms | about 165 s | about 77 minutes |

So a four-week run costs **roughly 40 to 80 minutes of waiting for HAPI**, whatever the agents do.
The engine's own work for the same run is expected to be seconds to minutes.

- **With agents attached**, this is small: every instant an agent reacts to holds the clock for
  seconds of thinking.
- **With no agents** — warm-ups, baselines, sensitivity sweeps — HAPI is the whole cost of the run.
  It is workable, not quick.

## 5. Would the fallback have helped?

The fallback named in the plan was to buffer record changes and flush them before any agent could
observe them, so instants nobody can see are written together.

Section 2 shows it would have bought little **on its own**: the best sequential rate is about 570
to 640 resources a second at 10 to 50 entries, against about 275 a second one at a time — a factor
of two. Fifty thousand writes a day would still cost about 85 seconds.

What does help is sending independent bundles **side by side**. The same 4,000 resources, 50 to a
bundle:

| Connections | Seconds | Resources / s |
|---|---|---|
| 1 | 8.46 | 473 |
| 2 | 4.16 | 962 |
| 4 | 2.66 | 1,505 |
| 8 | 1.20 | 3,323 |

Throughput scales almost with the number of connections, to about 3,300 resources a second at
eight — in line with the published benchmark the architecture cites (about 2,200 a second with 20
loaders on other hardware).

## 6. Findings that change how H13 is built

1. **A transaction may not name the same resource twice.** HAPI refuses it (`HAPI-0535:
   Transaction bundle contains multiple resources with ID …`). An instant in which a step starts
   and finishes, or two steps touch the same Encounter, must be **merged into one write per
   resource** before the batch is sent. The record view is the natural place: it holds the latest
   state of each resource, and the batch is "every resource that changed this instant, as it now
   is".
2. **Cap a bundle at about 50 entries and split anything larger.** A big instant — a shift change,
   the first instant of a run, loading a snapshot — should go as several bundles of up to 50, not
   one of a thousand. Past about 50 entries each resource costs more, not less.
3. **Send the bundles of one instant side by side when there is more than one.** They are
   independent once merged by resource, and four to eight connections bring a large instant down by
   that factor. The clock still waits for all of them, so nothing about the ordering guarantee
   changes. References between resources in different bundles are safe because the engine assigns
   every ID before it writes, and this server does not enforce that a referenced resource already
   exists — to be confirmed in H13 with a test that writes a reference ahead of its target.

## 7. An option for no-agent runs, recorded and not taken

A run with no agents has nobody reading FHIR. The engine's record view already holds the whole
record, and the run log holds every change to it. Such a run could therefore **not write to HAPI at
all**, and the record could be loaded into HAPI in one go when it is first needed — for instance
when a warm-up's snapshot is loaded for a run with agents. At 3,300 resources a second, a
fortnight's record of 400,000 resources loads in about two minutes.

That would cut a four-week baseline from tens of minutes to the engine's own run time. It does not
contradict the decision that agents never see a record that lags the world, because there are no
agents; but it is a change to "the record is always in HAPI", so it is **logged as an option for
H13 and H19 behind a setting, with writing to HAPI as the default** (`ASSUMPTIONS.md`). The
`FHIRBackend` protocol and `DryRunFHIRBackend` that the plan already keeps from v0.5 are the seam.

## 8. Limits of this measurement

- One machine, HAPI under CPU emulation, a synthetic mix of four resource types. Real content will
  have larger resources (an Encounter with its location history) and more types.
- Search was not measured. Agents search through the gateway, and HAPI's search indexes are what
  make each write cost what it does; the two were not traded off.
- The write volume per simulated day is still the plan's estimate. H13's acceptance repeats the
  measurement with real output, and H26's soak with a full four weeks.
