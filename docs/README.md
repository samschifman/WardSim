# WardSim's documentation

One line for each document. **Current** documents say what is true now and are kept true;
**records** grow and are not rewritten; **history** is how it got here, frozen.

## Current

| Document | What it is |
|---|---|
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | The design: kernel, world, plug-ins, content packages, the record, the gateway, events, the faces, and the outsiders (judge, calibrator, trial runner). Code cites its sections by number |
| [`DOMAIN.md`](./DOMAIN.md) | How hospitals work, as grounding for content. Read before authoring content |
| [`DEPENDENCIES.md`](./DEPENDENCIES.md) | Every dependency and its licence; the open-source-only rule |
| [`VIEWER_DESIGN.md`](./VIEWER_DESIGN.md) | The viewer: its design, and where what was built differs |
| [`FHIR_COVERAGE.md`](./FHIR_COVERAGE.md) | The check, before building, that FHIR could carry every interaction between agents and the hospital |
| [`fhir-ig/`](./fhir-ig/README.md) | **For agent builders.** The FHIR implementation guide's source: the agent guide, every variation from standard FHIR, the event stream, the API reference, the profiles. Tests hold it true |

## Guides

| Guide | For |
|---|---|
| [`guides/ATTACHING.md`](./guides/ATTACHING.md) | Whoever builds an agent system: attaching it to WardSim's runs through the trial runner |
| [`guides/SCENARIO_1.md`](./guides/SCENARIO_1.md) | Whoever builds a system to catch a patient getting worse: what the clinical set-ups let an agent read, do and know (part 5; not clinically reviewed) |
| [`guides/SCENARIO_2.md`](./guides/SCENARIO_2.md) | Whoever builds a system to get patients home when they are ready: what part 6's wards let an agent read, do and know (not clinically reviewed) |
| [`guides/SCENARIO_4.md`](./guides/SCENARIO_4.md) | Whoever builds a system so that no result is missed: what part 6's ward tests let an agent read, ask and know (not clinically reviewed) |
| [`guides/SCENARIO_5.md`](./guides/SCENARIO_5.md) | Whoever builds a system to put each patient in the right bed at the right time: what part 6's placement office lets an agent read, ask and know (not clinically reviewed) |
| [`guides/TRIALS.md`](./guides/TRIALS.md) | Running a trial: a baseline and a set with a system attached, on the same seeds, judged against each other |
| [`guides/JUDGE.md`](./guides/JUDGE.md) | Judging runs against a standard or a baseline |
| [`guides/CALIBRATOR.md`](./guides/CALIBRATOR.md) | Calibrating a configuration to a standard, on average |
| [`guides/STRESS.md`](./guides/STRESS.md) | Where each item of the STRESS simulation-reporting checklist is produced |
| [`guides/EMBEDDING.md`](./guides/EMBEDDING.md) | Embedding the viewer in another system's page, with [an example](./guides/embed-example.html) and [markers](./guides/embed-markers.json) |
| [`guides/UI_LOOK.md`](./guides/UI_LOOK.md) | The viewer's look and feel: the type, colour and layout rules from its one round |

Beside the code: [`content/README.md`](../content/README.md) (the content packages),
[`standards/README.md`](../standards/README.md) (published figures as data),
[`deploy/README.md`](../deploy/README.md) (the stack: services, order, health, settings).

## Records

| Record | What it holds |
|---|---|
| [`DECISIONS.md`](./DECISIONS.md) | Every decision, numbered: Sam's **[D]**, and assumptions taken while building **[A]** |
| [`ASSUMPTIONS.md`](./ASSUMPTIONS.md) | The running list of answers assumed while building, numbered |
| [`CHANGES_NEEDED.md`](./CHANGES_NEEDED.md) | The backlog of changes found to be needed, with where each came from. The top lists the sections with open items |
| [`research/`](./research/RESEARCH_REPORT.md) | The parameter register (every number traces to a row of [`parameter-register.csv`](./research/parameter-register.csv)), research findings, prior art, analysis scripts |
| [`findings/`](./findings/) | Evidence from phases: reports, pinned results, the lever run sets, scripts |

## History

Plans, reviews and prompts for the parts that are built, and the record of the build. Code and the
records cite them by name. Parts 1 to 4 are merged to `main`.

| Document | What it is |
|---|---|
| [`history/plans/DEVELOPMENT_PLAN_PART1.md`](./history/plans/DEVELOPMENT_PLAN_PART1.md) | Part 1, H0–H26: the engine and the first hospital. §0 is how the plans are run |
| [`history/plans/DEVELOPMENT_PLAN_PART2.md`](./history/plans/DEVELOPMENT_PLAN_PART2.md) | Part 2, H27–H60: the whole hospital and its viewer |
| [`history/plans/DEVELOPMENT_PLAN_PART2_5.md`](./history/plans/DEVELOPMENT_PLAN_PART2_5.md) | Part 2.5, M1–M13: the general conditions documented hospital failures grow from |
| [`history/plans/DEVELOPMENT_PLAN_PART3.md`](./history/plans/DEVELOPMENT_PLAN_PART3.md) | Part 3, H61–H73: judges, a calibrator and trials. Frozen part-done |
| [`history/plans/DEVELOPMENT_PLAN_PART4.md`](./history/plans/DEVELOPMENT_PLAN_PART4.md) | Part 4, H74–H85: the trial runner |
| [`history/plans/DEVELOPMENT_PLAN_PART5.md`](./history/plans/DEVELOPMENT_PLAN_PART5.md) | Part 5, H86–H98: a patient who changes, and can be read — done, released as 0.10.0. Its record is [`history/PROGRESS_PART5.md`](./history/PROGRESS_PART5.md); its research is [`research/findings/L/`](./research/findings/L/L0-protocol.md) |
| [`history/plans/DEVELOPMENT_PLAN_PART6.md`](./history/plans/DEVELOPMENT_PLAN_PART6.md) | Part 6, H99–H117: a hospital with more in it. Stage A (H99–H103, foundations) is released as 0.11.0 ([review](./history/reviews/REVIEW_PART6A.md)); stage B (H104–H117, the wards and getting home) is released as 0.12.0 ([review](./history/reviews/REVIEW_PART6B.md)). Its record is [`PROGRESS.md`](./PROGRESS.md) |
| [`history/plans/DEVELOPMENT_PLAN_PART6C.md`](./history/plans/DEVELOPMENT_PLAN_PART6C.md) | Part 6, stage C (H118–H128): a bed for each patient, for scenario 5. Released as 0.13.0. Its record is [`PROGRESS.md`](./PROGRESS.md) |
| [`history/reviews/REVIEW_PART6C.md`](./history/reviews/REVIEW_PART6C.md) | The hand-over for its review: what was found, built, decided otherwise and not checked |
| [`history/plans/DEVELOPMENT_PLAN_PART6D.md`](./history/plans/DEVELOPMENT_PLAN_PART6D.md) | Part 6, stage D (H129–H141): no result missed, for scenario 4. Released as 0.14.0. Its record is [`PROGRESS.md`](./PROGRESS.md) |
| [`history/reviews/REVIEW_PART6D.md`](./history/reviews/REVIEW_PART6D.md) | The hand-over for its review: what was found, built, decided otherwise and not checked |
| [`history/plans/PLAN_NOTES.md`](./history/plans/PLAN_NOTES.md), [`HANDOFF.md`](./history/plans/HANDOFF.md) | The notes and the hand-over the first plan was written from |
| [`history/reviews/REVIEW_PART1.md`](./history/reviews/REVIEW_PART1.md) | The review of part 1 |
| [`history/reviews/REVIEW_PART2.md`](./history/reviews/REVIEW_PART2.md), [`REVIEW_PART2_5.md`](./history/reviews/REVIEW_PART2_5.md) | The reviews of part 2 and part 2.5 |
| [`history/reviews/REVIEW_PART3.md`](./history/reviews/REVIEW_PART3.md) | **Open.** The review of part 3; its §6 is what is left of part 3, to resume on a branch of its own |
| [`history/reviews/REVIEW_PART4.md`](./history/reviews/REVIEW_PART4.md) | **Open.** The review of part 4 and its real-stack checks |
| [`history/reviews/CODE_REVIEW_2026-12-11.md`](./history/reviews/CODE_REVIEW_2026-12-11.md), [`CODE_REVIEW_R1.md`](./history/reviews/CODE_REVIEW_R1.md) | Code reviews of part 2 and of the R1 fixes |
| [`history/reviews/LEVER_AUDIT.md`](./history/reviews/LEVER_AUDIT.md) | Can something attached to a run change what happens? The audit of every lever |
| [`history/prompts/`](./history/prompts/PROMPT_REVIEW_PART2_5.md) | Prompts that started a review of part 2.5 and the viewer's look round |
| [`history/viewer/`](./history/viewer/mockups/viewer-mockup.html) | The viewer's mock-up, and screenshots before and after its look round |
| [`history/PROGRESS.md`](./history/PROGRESS.md) | What each phase of parts 1 to 4 built and did not, frozen. Part 5's is [`history/PROGRESS_PART5.md`](./history/PROGRESS_PART5.md); a new, short one starts with each plan |

The v0.5 operating-room simulator's documents were deleted; they are at the tag `v0.5.0`.
