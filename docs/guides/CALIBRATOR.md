# The calibrator

`wardsim-calibrate` (`calibrator/wardsim_calibrator`) makes a configuration behave like a
standard **on average**. It pushes averages; it scripts nothing (decision v): it changes only the
values of numbers that are already parameters, never a chain, step, journey, plug-in binding or
disruption, and nothing it writes is keyed to a seed, a time or a patient. It never strives for a
complete match: inside a band every value is equally good, and a partly fitted hospital is an
ordinary result (decision x). It reaches the simulator and a judge **by command only**, and
imports neither.

It is run rarely; trials are run often, and a calibration is never based on a trial (decision k).

## The two stages, and why the population comes first

Who arrives and what they need is fitted to the standard's own figures **by generating patients,
with no hospital** (`wardsim population sample`). For most such figures the published number is
the setting, so stage one is mostly a check. Then the hospital is calibrated **with the
population fixed**: a hospital calibration may not move a setting stage one settled. Fitting the
hospital first would let it absorb a wrong population (decision q).

Some population settings cannot be seen without a hospital — the stay patients need (only the
stay as lived is published), the share who worsen and how fast. Stage one **holds them back** and
stage two may move them (assumption s).

### Stage one — `wardsim-calibrate population <specification>`

Inputs: the population and calendar start; the standard and judge; days, bookings and seeds;
**what sets what** — a figure, the setting's address and the conversion between them (units
checked in preflight); the values to fit, with bounds; the required figures; the held-back
addresses. Workflow: preflight; generate and judge; set what is given (inside its range; outside
it, a gap); fit what is not (a pattern search, a group that keeps its sum moved together); check
on new seeds. Outputs: a package `<population>-<standard>-arrivals` if anything changed; the
**population result** (always): the population to run on, the frozen addresses, the held-back
ones, the ending; a report.

### Stage two — `wardsim-calibrate hospital <specification>`

The specification, field by field (`calibrator/wardsim_calibrator/spec.py`):

| Field | What |
|---|---|
| `population_result` | Stage one's result. Refused without one |
| `hospital`, `behaviour`, `manifest`, `length` (14d), `warm_up` (28d), `start` | What is run |
| `standard`, `judge`, `simulator` | Folders and commands |
| `shortlist` | The values to screen, each an address with what it drives and why. Only Assumed and Low values move (A1), never physical capacity (A2), never a frozen population value |
| `most_tuned` | The most the search may tune (12; decision A3) |
| `required` | Figures of the standard, with weights |
| `disqualifiers` | Guards with a limit on their mean over the seeds; each is required |
| `tuning`, `validation`, `final`, `screening` | Seeds: five each and three for screening by default, drawn from `seed`; or lists |
| `margin` | How far validation and final distance may exceed tuning distance |
| `stopping` | Improvement and rounds; the smallest step |
| `budget` | Runs, parallelism, candidates validated (3), rounds of revision (2) |

**The objective.** From each judgement: for each required figure, zero inside its band, the
squared excess outside it in band-widths, times its weight; summed. A required measure or a
disqualifying guard not `compared` puts the candidate out, and so does a guard past its limit.
Ties: fewest settings moved, then least far (assumption n). The distance is never called a
score.

**The three seed sets.** Every candidate runs on the same tuning seeds (common random numbers:
a difference between two candidates is their settings, not luck). The best few are judged on
validation seeds; the chosen one once on final seeds it has never seen.

**Workflow.** Preflight (no runs): the judge supplies the measures, the values are tunable, and
the budget is split — starting point, screening, validation and final set aside; what is left is
the search's; the most the calibration can cost is printed, and a budget with nothing left to
search is refused. Then: starting point (with a regional standard's `inputs.yaml`); screening
(each value probed halfway toward each bound); the search (a pattern search, decision 332);
validation; revision if nothing passes; the final check; the ending.

**What screening keeps (decisions 346, 347).** A probe has an effect only if it moves a required
figure further than the seeds' own spread. That spread is measured as the seed-by-seed difference
from the starting point, pooled over every probe, as a 95% limit, and never less than a tenth of a
band. Only values with an effect are tuned. A required figure outside its band that no value moves
toward the band is **out of reach**. The report names it, the search leaves it out of its
distance, and the ending is still judged on every required figure, so such a calibration is at
best partly fitted. In the first regional calibration, this cut the values tuned from twelve to
five and found critical-care occupancy out of reach.

### The four endings

| Ending | When | What is written | What to do next |
|---|---|---|---|
| Fitted | Final check passed; every required mean inside its band | The configuration | Use it |
| Partly fitted | Final check passed; some outside | The configuration; `unreached.md` | Read `unreached.md`: a model gap (to `CHANGES_NEEDED.md`), a figure that does not fit this hospital, or a range too narrow |
| Not fitted | Nothing feasible, or the final check failed its margin | No configuration | Revise the specification; name fresh final seeds |
| Interrupted | Stopped by the operator (`STOP` in the record), or the search's budget spent | No configuration | `resume <name>`, or `resume <name> --add-budget <runs>`: nothing is run twice |

Every report leads with two separate facts: how many required targets were met, and how many of
the measures reported the standard has figures for. Coverage never changes the ending.

### Outputs

- In `content/`: a hospital and a behaviour package extending the ones calibrated, holding only
  what moved (written by the simulator's `wardsim content extend`: parameter values only, each
  with `calibrated` — what it replaced, the standard, the calibration's name and digest); a
  population package extending stage one's if a held-back value moved; and
  `content/configurations/<name>.yaml`, the three by id and hash. A run uses them by naming the
  configuration (`wardsim run start <manifest> --configuration <name>`, or in the viewer).
- In `calibrator/calibrations/<name>/`: the specification, `provenance.json` (identities, the
  ending, every candidate with its settings, judgement identity and distance), `report.md`,
  `unreached.md`, and `ledger.json` (what resume replays).

## When to calibrate again, and what `check` says

A calibration's identity is its specification (without the budget), the calibrator's version,
the simulator build, the base configuration's hashes, the judge's identity and the standard's
digest. `wardsim-calibrate check <name>` regenerates the packages from the provenance and says
whether the committed ones match, and whether the simulator build or a base package has changed
since — then the calibration is stale and should be run again.

## Saying what a specification will cost before running it

`wardsim-calibrate hospital <spec> --preflight-only` prints the split: starting point (tuning
seeds), screening (2 × shortlist × screening seeds), validation (candidates × validation seeds ×
(1 + revisions)), final (final seeds), and the search's share; the most it can cost is the budget.
Multiply by the time of one run (H62: about 8–10 minutes for a 28-day warm-up and two weeks of
the conditions hospital at twelve at once) and divide by the parallelism.
