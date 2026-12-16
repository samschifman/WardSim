# Prompt: the next review of part 2.5 — what is in scope

For the model reviewing WardSim's part 2.5 (`DEVELOPMENT_PLAN_PART2_5.md`, phases M1–M13, and the
`R4:` fixes after four rounds of review). Read this before reviewing; it replaces any wider brief.

## The question the review answers

**May the branch be pushed?** A finding blocks the push only if it changes what a run of the
shipped content does: what the record holds, what an agent can read or do, what happens to a
patient, or a number in `findings/M12-scenarios.md`.

## In scope: what the content exercises

Review the engine (`engine/`, `services/`, `shared/`), the viewer, and the content, **along the
paths that these runs actually take**:

- the shipped manifests in `content/runs/` (their logs are held byte-identical to `93dbe0e` by
  `content/tests/test_runs_unchanged.py`: any change to them is a finding);
- `content/runs/hospital-two-weeks-conditions.yaml`, which runs `community-200-conditions`,
  `community-adults-conditions` and `conditions`.

Part 2.5 features those packages use, and so in scope: teams, taking up and who acts before it
(`teams`, `who_from`); placement outside the service (`after_wait`); `own_first` ordering;
deferral by rate (`put-off-share`, `decline-share`); facts, `needs_known` (**one fact a step**),
`records`, `tells` (**by message**), the `imperfect` knowing settings and handover loss at shift
change and at cover; intentions as **lines** and **messages**, and results as intentions
(`AsksFor.result`); timetables and **one window** (critical care); `together` (the operating
suite's sign-in); dues with `observes` and help raised at a rate, dropped by `least_visible`;
courses, `calls`, `treats`; the `costly` attention settings; the M13 viewer panels; the record
templates of those packages and the FHIR guide entries for them.

To check whether a feature is used: `grep -rn '<field>' content/hospitals content/behaviours
content/populations`.

## Out of scope as blockers: built, tested, and used by no content yet

These are general capabilities with tests on invented hospitals, which no package sets:
`who_binding` (named bookings); `Books.conditions` (slot conditions); `need_ends`, `gives`,
`needs_things`; `equipment-find-time`; `Step.document` and documents; outside parties with
`hours`, `not_yet` or `places`; `Tell.by` / `Intention.by` set to `direct`; `Shift.days`;
`can_wait`; `needs_known` with more than one fact a step; intentions that become **tasks**.

A defect on these paths is **not a blocker**. Report it in a separate section, "Latent: paths no
content uses", with a reproduction, so it can go into `CHANGES_NEEDED.md` for the content round that
first uses the feature. Do not hold the push for it.

## Also not findings

- Behaviour older than part 2.5 (present at `93dbe0e`), unless part 2.5 changed it or now depends
  on it. Check with `git show 93dbe0e:<path>`; say which it is.
- Modelling choices recorded as decisions or assumptions (`DECISIONS.md` §26–27, `ASSUMPTIONS.md`
  from row 172): disagree with one in a short "Questions for Sam" section, not as a defect.
- What `findings/M12-scenarios.md` says did not arise, and why: it is reported, not hidden.
- Calibration: a figure that differs from the register is not a defect (`DEVELOPMENT_PLAN_PART3.md`).

## How to report

1. **Blockers** — in scope, with a reproduction from the shipped or conditions content (a
   manifest, a seed and a time, or a test using those packages), what goes wrong, and why it
   changes a run.
2. **Latent: paths no content uses** — as above, not blocking.
3. **Questions for Sam** — disagreements with recorded choices.

State for each finding which content path reaches it. If none does, it is not a blocker. If the
blockers section is empty, say plainly that the branch may be pushed as far as this review goes.
