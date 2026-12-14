# Review of part 2.5 — the conditions real hospital failures grow from (M1–M13)

> **After the review (R4, 14 December 2026).** A code review of the sixteen commits found six
> defects (`CHANGES_NEEDED.md` §17): templates not given what the world wrote them with (follow-ups
> on one id, empty levels), worsening begun in the emergency department escaping the harm model,
> night-cover losses counted many times, the team's taking-up never reaching the record, template
> ids over 64 characters, and a rebooked patient operated on twice. All six fixed in an `R4:`
> commit, each with a test that failed first; M12's counts taken again (cover losses 14,786 → 271).
> `.claude/launch.json` was taken back out of the commit that had added it. A second review of R4
> found three more (§17.7–17.9: a discharge stalled while only a nurse who could not act knew the
> patient was ready; a mid-task takeover passed other patients' facts; a reference to a shortened
> id kept the long one) and a miscount in M12's results row (§17.10); all fixed in a second `R4:`
> commit, each with a test that failed first, and M12 taken again. A third review found two more,
> in configurations no content uses yet (§17.11–17.12: a step needing two facts known by two
> people; a booked clinician who need not know), fixed in a third `R4:` commit, and a fourth one
> more (§17.13: a booked clinician acting after their shift), fixed in a fourth. A fifth review
> found three on the conditions manifest; Sam chose to log them and move on (§17.14–17.16, below).
> Sections below are as written at M13 except where R4 changed them.
>
> **Known open issues at the push (14 December 2026):** the `CareTeam` written at take-up is never
> updated on cover nor ended on release (§17.14) — fix before agents are run on
> `hospital-two-weeks-conditions`; M12's median time to take-up rounds the upper middle value
> (§17.16). The agent guide's query for open intentions was corrected (§17.15).
>
> **Both fixed in R5 (14 December 2026)**, before the merge to `main`: the `CareTeam` names whoever
> covers and ends when the team lets the patient go; the median is taken unrounded. M12's figures
> are unchanged but for seed 4's median (3.63). `PROGRESS.md`, "R5".

For Sam. Part 2.5 of the plan (`DEVELOPMENT_PLAN_PART2_5.md`) is built on the branch
`full-hospital-expansion`, one local checkpoint commit a phase, after R3 (`93dbe0e`): `M1:` to
`M13:`. **Nothing has been pushed, merged or tagged**; that is yours to say (§5). `make ci` was green
at every phase (the M13 run is recorded in `PROGRESS.md`). Version 0.7.5 is in every package.

Everything below is in more detail in `PROGRESS.md` ("Part 2.5"), `DECISIONS.md` §26 (decisions
231–235 yours, 236 onward **[A]**) and `ASSUMPTIONS.md` (rows 172 onward).

---

## 1. What contradicts a decision or the plan — read this first

### 1.1 Things the plan asked for that were not done, or not met

| Where | What | Why |
|---|---|---|
| M1 | "Update `CLAUDE.md`" to point at part 2.5 | **Done after M13:** refused at first by the session's permission check; made once you allowed it (`CHANGES_NEEDED.md` §15.2) |
| M2 | "No figure becomes a parameter until M2 has opened its source" | **Met, with most unopened:** 59 of 98 sources were behind publisher walls (BMJ, Elsevier, Wiley, NEJM, JAMA, Springer) or PubMed Central's browser check, which was not got around. No row cites an unopened source; 11 rows are `Assumed`. The sources wanted are listed in `PROGRESS.md`, M2 |
| M3 | The log says `placed_off_service` | **Changed:** `placed_outside_service`, because the same plan forbids "off-service" in the engine and the scan is the rule (decision 238) |
| M8 | Not where recorded; things that travel | **Built and tested in invented hospitals, not set in the shipped content** (M12, §1.2) |
| M11 | "Where the wrong-record behaviour is on, their entries go wrong more often" under load | **Not done:** the documentation plug-in does not see the author's load (`CHANGES_NEEDED.md` §15.3) |
| M11 | A message "may be read and not acted on" | **Applied to what the hospital's people send each other, not to agents' messages**: an agent's message counts toward load and costs reading time, but is always answered (decision 274). Changing that changes the agent interface |
| M12 | "Every candidate in §3 occurs unscripted, or the report says why not" | **Met the second way for about half**: fifteen candidate groups arose; the rest are listed with the reason in `findings/M12-scenarios.md` — mostly capabilities built but not set in content for want of opened research, and medicines and meals, which neither part models |
| M13 | Two examples followed in the viewer, checked once in a browser | **Met after the M13 commit**, once you added the preview entries (`STRESS.md`, "Part 2.5"). The ward's own rule arose without placement outside the service in that seed. Two small viewer defects found and logged (`CHANGES_NEEDED.md` §15.5, §15.6) |
| M13 | V6 (live view indexes have no lookups) and §13.3, §13.4, §13.6 (viewer polish) | **Left in the backlog:** they did not fit beside part 2.5's own viewer work |

### 1.2 What M12 found that you should know

- **Observations and help did not lapse in the shipped hospital.** With its ward staffing no nurse's
  waiting work passed the dropping threshold. Whether staffing or threshold is wrong is part 3's
  calibration; nothing was tuned.
- **Follow-ups intended at discharge almost never close**, against a register 25%: in this content
  nobody reads a discharge line after the patient has gone. That is the mechanism at its extreme.
- **Placement outside the service is rare** (one seed of five, after R4), because the wards are seldom full
  for four hours in a run that starts empty.
- Two content faults were found and fixed before counting (not tuning): readiness never recorded
  could never reach the nurse; the behaviour had no shift handover.

### 1.3 Against a decision

None.

## 2. How to run it

```bash
make ci
```

The hospital with the conditions on, two weeks, no agents (the operator's run list, or):

```bash
uv run python docs/full-hospital/findings/scripts/m12_scenarios.py 1 14
```

prints, for seed 1, how often each candidate arose, counted from the log. The shipped manifests are
unchanged; `content/tests/test_runs_unchanged.py` holds them to it.

## 3. What was built, phase by phase

| Phase | What | Commit |
|---|---|---|
| M1 | The audit of G1–G15 (`findings/M1-audit.md`); the log-only harness; the neutrality scan extended with the stories' words; quiet entity fields; digests of the shipped runs; `CHANGES_NEEDED.md` renumbered | `1697a39` |
| M2 | `K3-verified.md`; 72 register rows `m2_…` | `565e322` |
| M3 | Teams responsible apart from where patients lie; taking up and who acts before it; placement outside the service (plug-in); a unit's own rule | `ad069f2` |
| M4 | What an ordering sees; `own_first`, `source_order`, `waited_on_first`; put off or declined (plug-in) | `a17f634` |
| M5 | Facts with three moments; knowing per person; handover loss; the believed owner; sent to two (plug-in `knowing`) | `786f7ad` |
| M6 | Intentions that may never close; results as intentions; needs; outside parties with hours; documents (plug-in `closing`) | `bdf40f8` |
| M7 | Timetables; windows; two together; conditions on a slot | `e735b27` |
| M8 | Dues that lapse (plug-in `upkeep`); help asked for; held past need; records of location that are wrong; things that travel | `c2d0660` |
| M9 | An abstract course; observations; a called-for response (plug-in `calling`); consequences rising with delay | `784ebd4` |
| M10 | Shifts by day of the week; cover and what can wait | `9c30b3b` |
| M11 | What a message costs (plug-in `attention`); direct contact | `01cf993` |
| M12 | The hospital given these conditions (new packages beside the old); `findings/M12-scenarios.md` | `3ea8a36` |
| M13 | The viewer's panels; the agent and FHIR guides; `ARCHITECTURE.md`, `DOMAIN.md`, `CHANGELOG.md`, part 3's guard measures; this review; 0.7.5 | the `M13:` commit |

**Seven plug-in families** were added, each with a default that is the world before part 2.5 and a
contract test: placement, deferral, knowing, closing, upkeep, calling, attention. **No scenario,
speciality, medicine or test is named** in `engine/`, `services/` or `shared/`; the scan enforces it.

## 4. Not done, stubbed, or needing you

- The sources M2 could not open, for you to fetch if you want the `Assumed` rows replaced.
- Content not yet set for built capabilities (`CHANGES_NEEDED.md` §15.4), and what part 2.5 left
  for later (§16).
- Dispatch cost grows with a unit's queue (§15.1): watch it if a unit is kept overloaded.

## 5. Waiting for your word

- **Push, merge and tag.** Part 2 and part 2.5 are on `full-hospital-expansion`; nothing has left
  the machine since part 1. The plan says the branch merges to `main` with `--no-ff` once you say.
- The open points of the plan's §6: physiology (no, by design); the ward rule (Assumed); counted
  harm left for later; forum accounts; whether who knows what, load or the true course should ever
  be visible to an agent (this build says no).
- Whether an agent's message should ever go unanswered under load (decision 274).

## 6. The assumptions

`ASSUMPTIONS.md` rows 172 onward, each also in `DECISIONS.md` §26 with its reasoning. The ones that
most shape what a run does: 178 (a patient becomes a team's at the decision to admit), 193 (waiting
costs from when the level truly crossed), 197 (reading is owed against the next step), 199 (which
ward has its own rule), 201 (which capabilities M12 left unset).
