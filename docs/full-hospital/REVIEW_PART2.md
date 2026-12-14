# Review of part 2 — the whole hospital and its viewer (H27–H60)

> **After the review (R1, 11 December 2026).** Two code reviews found 70 defects
> (`CHANGES_NEEDED.md` §9 and §10). All are fixed except one in part — C6: the new devices exist
> but no step uses them yet — each with a test that failed first, in five `R1:` commits after
> H60. `PROGRESS.md` ("Fixes after the review") says what changed and what was checked;
> `STRESS.md` has the browser checks. Sections 1–6 below are as written at H60; where R1 changed
> what they say, it is noted there.
>
> **After the review of R1 (R2, 11 December 2026).** A review of R1 found 19 more defects and Sam's
> look at the viewer five notes (`CHANGES_NEEDED.md` §12): all fixed, in `R2:` commits, with the
> broker's logins removed at his answer to Q16. One older defect found while checking (V6: a live
> record page is empty) is logged for a later round. `PROGRESS.md`, "Fixes after the review of R1".
>
> **After the review of R2 (R3, 11 December 2026).** A review through `ce81ef0` reproduced four
> gateway defects that could wipe out an agent's write or deliver it into the wrong run, and one
> on the compare page (`CHANGES_NEEDED.md` §14). All fixed in an `R3:` commit, each with a test.
> `PROGRESS.md`, "Fixes after the review of R2".

For Sam. Part 2 of the plan (`DEVELOPMENT_PLAN_PART2.md`) is built on the branch
`full-hospital-expansion`, one local checkpoint commit a phase, from `884cb6e` (H27) to the H60
commit. **Nothing has been pushed, merged or tagged since part 1's push**; that is yours to say
(§5). `make ci` is green: 705 Python tests and 101 UI tests, lint, `mypy --strict` and the licence
check. Version 0.7.0 is in every package.

Everything below is in more detail in `PROGRESS.md` (each phase, its acceptance and what it
measured), `DECISIONS.md` §21 (decisions 149–197, each marked **[A]**) and `ASSUMPTIONS.md`
(rows 118–158).

---

## 1. What contradicts a decision or the plan — read this first

### 1.1 Things the plan asked for that were not done, or not met

| Where | What | Why |
|---|---|---|
| H41 | "No engine change" | **Not met:** three general engine changes were forced by content — `Chain.patient_comes`, reservations (`Step.reserves`) and place owners for held places (decision 171, rule 8). Two more in H43 (booking sources; table draws for durations) and one in H44 (`close_unit`). All general; none names a unit |
| H42 | Laboratory and CT turnarounds match the register | **Not met, reported:** laboratory request to result 22 min, CT order to report 67 min, against busier academic sources (20–60 and 108). Not tuned |
| H43 | Operating lists overrun as the row says | **Partly met:** first cases start close to the register (47% within 5 min against 60%); the latest room runs past 15:30 on 14 of 15 weekdays against 59%, because every slot is booked the same length. Reported; the fix is in `CHANGES_NEEDED.md` §7 |
| H44 | Measures beside the register | Done; seven outside tolerance are listed with causes in `findings/H44-soak.md` — the ED quicker than national figures, boarding longer, ward occupancy low after an empty start, turnarounds short, lists overrunning, few cancellations |
| H60 | "One command brings the stack up and one starts a run that can be watched" | **Not run here.** Your compose stack (built about 34 hours before) was running, and `make compose-up` would rebuild and replace it, and pull base images. Instead H56 ran the current engine, API and viewer end to end on a throwaway NATS: a run started from the viewer was watched, paused, scrubbed back, resumed, and ended identical to a fresh open. Compose and Helm carry everything the viewer needs (the runs volume read-only in the API, the embed settings) |
| §7 | OpenTelemetry health export | Not done (H39): not cheap; the health endpoints stand |
| §7 | `NamingSystem` for record numbers | Not done: the guide would need it defined |
| §7 | Observer divergence for retired things | Not done: a design question (keep the record's last word about a retired thing, or compare against the log) — see §4 |

### 1.2 Things built differently from a recorded decision or the design

- **View index keyframes every six simulated hours, not every hour** (decision 185). Hourly keys
  would outweigh the log. Seeks are still fast: 81 ms median on four weeks.
- **Live trusts the observer stream only for the hour still open** (decision 195): the stream drops
  entries at full speed (§1.3). Closed hours are read from the partial index on disk.
- **The EHR pages stay** (decision 196). The plan said to remove the old dashboard's pages; the
  dashboard and the staff directory are gone, but the EHR pages read the live FHIR gateway — the
  record as agents read it — and are linked from the viewer.
- **Four of the register's eight operating rooms run lists** (decision 180), sized to what the
  wards can take; the surgical ward grew to 44 beds and direct admissions fell from 7 to 4.4 a day.
- **Booked patients are a new kind of demand source** (H43): the population says how its patients
  keep appointments; the unit's booking demand says the session hours (decision 176), because the
  package rules forbid hours in a population.
- `VIEWER_DESIGN.md` now opens with the full list of how the viewer as built differs.

### 1.3 Defects found and fixed on the way

- **Two memory leaks**, found by the four-week soak (H44): bookings nobody came to, and answered
  messages, never left memory. Both retire now; the truth stays flat after warm-up.
- **The observer stream drops entries at full speed** (H56): the first live end-to-end run ended 28
  patients out. Worked around in the viewer (above); a durable stream is in `CHANGES_NEEDED.md`.
- **The viewer's address dropped `live`, `embed` and `markers`** when the playhead moved, so a live
  or embedded viewer fell back to plain playback (H56, H57). Kept now, with tests.
- **A room being turned over was drawn as a patient** holding it (H55).
- **A unit's "asked of others" counted requests already answered and in hand elsewhere** (H50).
- **The API waited about two minutes for NATS** at start-up, so playback could not serve without the
  engine (H48). It now starts in five seconds and keeps trying.
- **Playback stopped in a hidden or embedded page** because it ran on animation frames (H58). It
  runs on elapsed time now.
- **A part-1 observer test was timing-dependent** under parallel load (H47); it now checks a
  property that does not depend on timing.

### 1.4 Things you may not expect

- **`/` opens the viewer.** The dashboard is gone; the operator's controls are in the viewer.
- **A view index is larger than its log** — 1.1 GB against 0.83 GB for four weeks — because chunk
  entries are kept whole so the viewer can step backwards (decision 186). It is rebuilt any time by
  `wardsim run index`, and deleting it loses nothing.
- **Run bundles carry more:** `layout.json` and `strips.json` written at creation, and `view/` at
  close (with `measures.json` and `disruptions.json` inside).
- **`make ig` works now** (H60): SUSHI compiled the guide's Shorthand — 10 profiles, 10 extensions,
  9 code systems — with 0 errors. It was refused by the environment in part 1.
- **A clinic patient may be late, and a booked case may be cancelled** before the patient sets out;
  the log says `booking_awaited`, `booking_not_attended` and `booking_cancelled` — plain words, as
  the rule against judging asks.
- **The emergency department is quicker than the national figures** (136 min sent home against 183),
  as in part 1.

---

## 2. How to run it

```bash
make install
make ci
```

The stack, with the viewer at http://localhost:8088:

```bash
make compose-build
make compose-up
```

In the viewer, choose a manifest — `hospital-two-weeks-plain`, say — and press **Create and
start**; it opens the run live. A finished run opens from the list; two can be compared.

Without the stack:

```bash
uv run python scripts/soak.py --manifest hospital-four-weeks-disrupted --seed 44
```

```bash
uv run python scripts/soak_report.py working/runs/<run id> --from-day 7
```

```bash
uv run wardsim run index working/runs/<run id>
```

Embedding: `docs/full-hospital/EMBEDDING.md`, with a working page in `embed-example.html`.

---

## 3. What was built, phase by phase

| Phase | What | Commit |
|---|---|---|
| H27 | Finished things retired; triage first come; waits from a named point; the ED baseline | `884cb6e` |
| H28 | Research for all of part 2 (register to 154 rows) | `d9a57a3` |
| H29 | Who things are, in the record only | `498e82b` |
| H30 | Why a patient came | `0d14399` |
| H31 | Qualifications, caseloads, beds nobody can staff | `9d93c8f` |
| H32 | Staff moved; absence with a reason; the roster ahead | `7fe2f8c` |
| H33 | Breaks, handover, staying late, who has noticed | `da1d6b7` |
| H34 | Equipment kinds, location, lending | `fee0afc` |
| H35 | Faults, maintenance, cleaning, device history and record | `530e867` |
| H36 | Patients in transit; waiting areas | `09b95e3` |
| H37 | What a run records about itself, proved complete | `a190f45` |
| H38 | Wrong entries, gaps, local practice; tests in parallel | `4136129` |
| H39 | Small debts from part 1 | `a5b835e` |
| H40 | ED devices; the layout | `527455b` |
| H41 | Wards, critical care, bed management, cleaning | `0802dd4` |
| H42 | Imaging, laboratory, transport; no stand-ins | `49ebd12` |
| H43 | Operating suite and outpatient clinic | `82cb969` |
| H44 | Disruptions library, manifests, four-week soak | `8ccf47b` |
| H45 | The view index | `b4b1dd9` |
| H46 | Playback over the API | `195b64a` |
| H47 | A stream for observers | `74c3dc5` |
| H48 | The player | `58eb25f` |
| H49 | What a unit shows | `223b719` |
| H50 | Selection, detail panel, trail | `705f0f3` |
| H51 | Lists | `c19e81c` |
| H52 | Record pages | `893b1b6` |
| H53 | The lenses | `430a32d` |
| H54 | The timeline in full | `233d009` |
| H55 | Measures, schedules, transit, conversations | `acd7e7c` |
| H56 | Live; the dashboard replaced | `8f90fcf` |
| H57 | Embedding and markers | `dcb5f96` |
| H58 | Clips; two runs side by side | `5122883` |
| H59 | Scale and access | `9526e68` |
| H60 | Documents, 0.7.0, this review | the `H60:` commit |

Measured on the way (all in `STRESS.md` and `PROGRESS.md`): a four-week run of the whole hospital
with every disruption in 214 s, replaying exactly; a two-week run opening in the viewer in 0.38 s
and four weeks in 0.48 s; a seek in 81 ms; every list searched in under 100 ms.

---

## 4. Not done, stubbed, or needing you

- ~~A durable observer stream~~ — done in R1: resumable from the run's files (A7).
- **Operating lists booked by each case's expected length**; cancellations for want of a bed, room
  or surgeon; add-on and emergency operations.
- **The trip to imaging and back**, with its porter (decision 174).
- **Observer divergence for retired things** (still open after R1): since H27 a departed patient leaves memory, so a record
  left wrong about them is no longer listed by `/api/observer/divergence`. The viewer's
  record-behind strip covers places over the whole run; patients are not covered. Your call on
  which way to go.
- **Frame-exact clip capture** (`VIEWER_DESIGN.md` §9 says a later phase), token slides between
  places, fading change highlights and heat colours at high speed were not built.
- **The compose bring-up** was not run here (§1.1).
- `CHANGES_NEEDED.md` marks every item done, or not done with its reason.

## 5. Waiting for your word

- **Push** the branch — the repository is public — and **merge to `main`** with `--no-ff`.
- **Tag `v0.7.0`.**
- The decisions marked **[A]** in `DECISIONS.md` §21 (149–197), in particular 171 (engine changes
  forced by content), 176–180 (bookings and the operating suite's size), 182 (closing a ward),
  185–186 (the index's shape), 195–196 (live and the EHR pages).

## 6. The assumptions

`ASSUMPTIONS.md` rows 118 to 158 are part 2's, each with what would change it. The ones most worth
a look: 143–144 (imaging and transport), 145–150 (bookings, session hours, slot lengths, which
cancellations are drawn, four operating rooms, the share of planned operations that stay), 151
(closing a ward), 153 (keyframes every six hours), 155 (labels in a large record graph), 156 (night
on the timeline), 157 (what a live watcher trusts) and 158 (what counts as two runs diverging).
