# Prior-art synthesis (pass 2, step 2)

Written 2026-12-07 from the notes in this folder and the pages listed under each answer. Everything here was opened in this session; where only an abstract or summary was available, it says so.

## 1. Does anything already do what this project plans?

No. Nothing found combines (a) a calibrated, multi-unit hospital operations model (ED, OR, PACU, ward, clinic, shared resources), (b) simulated people with delays and limited attention, and (c) an interface where outside AI agents act and are scored.

The nearest pieces each cover one part:

| Closest work | What it has | What it lacks for us |
|---|---|---|
| EDSim | Calibrated ED stage times by CTAS from real (Canadian) data; LLM staff | One unit; staff are the AI; frozen-clock lockstep; no outside agent API |
| CES (Nature Medicine 2026) | The same idea stated: hospital engine + patient engine, LLMs act through EHR interfaces, scored on clinical and operational metrics | Only the library abstract was readable; appears to be a proposal; no code found |
| H-AdminSim, MedAgentBench | Outside agent acts through FHIR (Appointment/Slot; general EHR read/write) | No flow, capacity, or time dynamics |
| HEP, KHP simulator, Lim 2013 | Open or documented DES of theatres/wards/ED with real or configurable parameters | No agents; single service or uncalibrated |

Remaining difference: a whole-hospital operations world whose numbers trace to a register, run as a test bed for agents, with an agent-facing FHIR interface and repeatable scoring. CES is the one to watch; its full text should be read before claiming novelty.

## 2. Options for coupling the simulation clock to slow agents

| Option | How it works | Example | Trade-offs |
|---|---|---|---|
| Paused (frozen) clock, lockstep | World waits while every agent thinks; one fixed step at a time | EDSim (`curr_time += sec_per_step` after all personas act); Generative Agents base | Reproducible and cheap to reason about, but agent latency costs nothing; Reflex First, Reflect Later (arxiv 2506.07223) argues this frozen-world artifact can overstate performance |
| Wall clock | Simulated time = real time | HospitalSim (`time.time()` loop) | Latency is real, but runs cannot be sped up, replayed, or compared across hardware |
| Token clock | Each generated token costs a fixed slice of simulated time | Realtime-Bench (arxiv 2610.22155) offers wall, paused and token clocks | Hardware-independent and repeatable; penalises verbose reasoning; needs a calibrated tokens-per-second rate |
| Per-action time cost, event-driven | Each agent action advances that agent's clock by a fixed cost; idle agents woken by events | CoffeeBench (arxiv 2606.16613): 30 simulated minutes per command, event reactivation | Simple and replayable; ignores real thinking time unless combined with a token clock |
| Hybrid event scheduler | DES event queue plus conditions on agent state; clock does not advance past a running tool call | SCLATE (arxiv 2609.32391) | Fits a DES core like ours; more engineering |
| Think time measured and charged (software-in-the-loop) | Agent CPU/think time measured and inserted into simulated time | SPADES (Georgia Tech repository paper) | Realistic latency in a DES; results vary with hardware unless normalised |
| Agent-side asynchrony | Agent overlaps reasoning with waiting; speculative tool calls | Speculative Interaction Agents (arxiv 2605.13360, abstract): 1.3-2.2x speed-ups | A property of the agent under test, not the simulator; worth allowing, not requiring |

For this project, a DES core with a hybrid scheduler and a token (or measured-latency) charge appears to give both reproducibility and a latency cost. The choice is Sam's; this is the menu.

## 3. How others model human response delay, compliance, fatigue, and trust

- **Stateful rule entities inside a DES (healthcare).** Lim 2013 gave physicians and delegates states and consultation rules; modelling the interaction raised physician utilisation from 23% to 41%. Cheap and calibratable from time-and-motion data.
- **LLM role-play (healthcare).** EDSim, Agent Hospital, H-AdminSim use LLM patients/staff; H-AdminSim adds explicit probabilities (30% first-slot rejection; 10-15% reschedule; 5-10% cancel), all author-chosen.
- **Human reliability analysis (nuclear, beyond healthcare).** SPAR-H (NUREG/CR-6883, 2005) starts from nominal human error probabilities for cognitive vs action tasks and multiplies them by eight performance-shaping factors, including available time and stress, each with nominal/degraded/severely degraded levels (Boring and Blackman; INL papers opened via search results). THERP is the older task-analysis root. This is a ready structure for "error probability rises with time pressure and fatigue". The multiplier values themselves were not opened this session.
- **Trust dynamics (human-automation research).** Lee and Moray (1992) modelled trust as an autoregressive time series driven by automation performance and faults; later work finds failures move trust more than successes and that trust is "difficult to build but can be lost quickly" (summaries in arxiv 2107.07374, PMC10374998, PMC10790856). Newer models use Beta-distributed trust or first-order difference equations with per-person time constants fitted on small samples (e.g. 16 participants, arxiv 2512.05845).
- **Automation bias in healthcare** (first-pass A7 sources, abstracts only): systematic reviews of frequency and mediators exist but give no simulator-ready parameters.

Implication: response delay and interruption load should come from observational data (group H, step 6); error under pressure can borrow SPAR-H's multiplicative structure; trust can use a simple asymmetric update. All of these will be "assumed" in the register unless step 6 finds working-professional data.

## 4. How agent benchmarks score runs and guard against over-fitting

- **Outcome checked on final state.** MedAgentBench and H-AdminSim check the resulting FHIR/server state against expected results; CP-Env uses LLM-judge rubrics (not human-validated).
- **Repeated runs.** tau-bench's pass^k is the chance that all k independent trials succeed; GPT-4o fell from about 61% (pass^1) to under 25% (pass^8) on retail tasks. The metric assumes trials are independent; shared prompts or cache state break that (arxiv 2604.24579).
- **Held-out and secret test sets.** "AI Agents That Matter" (arxiv 2407.01502) found many agent benchmarks lack held-out sets and recommends keeping the test set secret, with the held-out set differing more as the claimed generality rises. Private sets still leak through repeated queries (CapBencher, arxiv 2505.18102); public-dev/private-eval splits with canaries are one remedy (AgentFairBench).
- **Grader gaming and broken tasks.** The Agentic Benchmark Checklist (arxiv 2507.02825) shows tau-bench counting an empty-response agent as successful on impossible tasks; NIST CAISI reports solution contamination and grader gaming in agent evaluations.

For us: seeded scenario families with a hidden evaluation seed set; pass^k over repeated seeds; scoring on simulated outcomes (waits, LOS, cancellations, safety events), not on agent text; include impossible or no-action-needed scenarios and check that doing nothing is not rewarded.

## 5. What the multi-agent failure literature says to inject or measure

MAST (Why Do Multi-Agent LLM Systems Fail?, arxiv html 2503.13657; 1600+ traces, 7 frameworks, kappa 0.88) gives 14 modes in three groups, with these shares of observed failures:

- System design: disobey task spec 11.8%, disobey role 1.5%, step repetition 15.7%, loss of history 2.8%, unaware of termination 12.4%.
- Inter-agent misalignment: conversation reset 2.2%, fail to ask for clarification 6.8%, task derailment 7.4%, information withholding 0.85%, ignored other agent's input 1.9%, reasoning-action mismatch 13.2%.
- Task verification: premature termination 6.2%, no or incomplete verification 8.2%, incorrect verification 9.1%.

What to measure: repeated actions, missed hand-offs between agents, actions that contradict stated reasoning, and whether agents verify before committing (e.g. booking a bed that is not clean). What to inject: ambiguous or incomplete requests (does the agent ask?), messages from simulated staff that conflict with the record, long scenarios that test memory, and silent failures (a transport that never arrives) that only verification would catch.

## Effect on the rest of pass 2

No existing simulator or dataset supplies a whole parameter group, so steps 4-6 proceed as planned. EDSim's per-CTAS stage-time structure is a useful template for the ED, but its parameters are Canadian and unpublished.
