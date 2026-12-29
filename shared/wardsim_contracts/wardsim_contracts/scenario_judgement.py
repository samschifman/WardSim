# SPDX-License-Identifier: Apache-2.0
"""A scenario's judgement (0.10.1): ``wardsim.scenario-judgement/1``.

A judge may supply, beside its measures of the hospital's flow, the measures of a **scenario**:
a named question about what the hospital does (a judge's ``describe`` lists the scenarios it
has, and the mechanism each needs). ``<judge> scenario --name <scenario> --baseline <index>
[--run <index>] --out <file>`` writes one of these.

Like a :class:`~wardsim_contracts.judgement.Judgement`, it gives **no single number**. Per
measure: its unit and which way is the worse, each side's value by seed and its mean, and for a
pair the paired differences by seed (test minus baseline), their mean, an interval and whether a
difference is shown; the cases behind each count, by side and seed, so a result can be told as
a story; and, for a pair, the cases found in one arm and not the other. The contract names no
scenario: a scenario is a name, a string.

**What a case says** (0.11.0, additive: a judgement written before it still loads, with these left
out): when the trouble began in the truth, what the record then held that pointed to it, each act
with who asked for it, and how it ended. A case reads the **truth**: it is for whoever ran the
experiment, never for an attached system to read during a run.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .judgement import Interval, Judged, JudgeIdentity, Reference, Worse

ScenarioStatus = Literal["measured", "compared", "missing"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class CaseMoment(_Model):
    """Something in a case that has one moment."""

    #: Simulated seconds, as ``ScenarioCase.at``.
    at: float
    #: A short code of the judge's, so a program can tell one sort of moment from another.
    kind: str
    #: The same in words.
    what: str = ""
    #: The resource of the record that held it (``Observation/…``), where one did.
    reference: str | None = None


class AskedBy(_Model):
    """Who asked for a piece of work: the hospital's own practice, or something attached."""

    kind: Literal["hospital", "attached"] = "hospital"
    #: For ``attached``: the identity that wrote the request in the record (``system:agent``).
    identity: str | None = None


class CaseWork(_Model):
    """A piece of work somebody did, with who had asked for it."""

    #: What it was, as content names the step.
    what: str
    subject: str = ""
    started: float
    #: None: still at it when the run ended.
    finished: float | None = None
    asked_by: AskedBy = Field(default_factory=AskedBy, alias="askedBy")


class CaseAct(_Model):
    """Something asked for, for the case's patient: when, what, by whom, and what became of it."""

    #: When it was asked for.
    at: float
    #: The service asked, as content names it.
    kind: str
    what: str = ""
    asked_by: AskedBy = Field(default_factory=AskedBy, alias="askedBy")
    #: The request's id in the run's log. Not the same in another arm of the seed.
    request: str | None = None
    #: When its first piece of work could have begun, when it did, and when its last ended.
    #: ``started`` None: nobody had begun it. ``finished`` None: some of its work was still to do,
    #: begun or not; work cancelled before it began is not still to do.
    ready: float | None = None
    started: float | None = None
    finished: float | None = None
    #: Who took it: the people who began its first piece of work.
    takers: tuple[str, ...] = ()
    #: For a request that waited: what its takers worked on between ``ready`` and ``started``,
    #: each with who had asked for it. **Not a claim that any of it caused the wait**: a taker may
    #: have been off shift, on a break or not yet aware of the request.
    meanwhile: tuple[CaseWork, ...] = ()
    #: What became of it, in words; empty when the log does not say.
    outcome: str = ""


class ScenarioCase(_Model):
    """One case behind a measure: whose, when (simulated seconds), and what."""

    subject: str
    at: float
    detail: str = ""
    #: With repeats of a seed: which repeat it was seen in, counting from 1.
    repeat: int | None = None
    #: When the trouble began **in the truth**, and what it was (0.11.0). None: none had begun, so
    #: an act listed as a case with no trouble is one made for a patient with nothing wrong.
    trouble_began: CaseMoment | None = Field(None, alias="troubleBegan")
    #: What the record held, from then on, that pointed to the trouble: the first of each sort the
    #: judge looks for, oldest first, so the first entry is the first pointer. ``at`` is when the
    #: record held it, not when it was measured. Seen looking back: that it came after the trouble
    #: began does not say the trouble caused it.
    record_held: tuple[CaseMoment, ...] = Field((), alias="recordHeld")
    #: What was asked for the patient, from when the trouble began to how it ended, oldest first;
    #: for a case that is itself an act, that act.
    acts: tuple[CaseAct, ...] = ()
    #: How it ended, and when; ``kind`` ``open`` when it had not by the end of the period.
    ended: CaseMoment | None = None


class Differing(_Model):
    """The patients in one arm's cases of a measure and not the other's, for one seed."""

    only_in_baseline: tuple[ScenarioCase, ...] = Field((), alias="onlyInBaseline")
    only_in_test: tuple[ScenarioCase, ...] = Field((), alias="onlyInTest")


class ScenarioMeasure(_Model):
    name: str
    description: str = ""
    unit: str
    worse: Worse
    #: The measure rests on an assumption of the content (harm, say), and says so.
    assumed: bool = False
    #: ``measured`` (one run set), ``compared`` (a pair, with a paired difference on at least one
    #: seed) or ``missing`` (nothing to compute from), with the reason.
    status: ScenarioStatus
    reason: str = ""
    #: Seed -> value: for a pair, the **test** side's; for one run set, its own. A seed's repeats
    #: are averaged. A seed with nothing to compute from has ``null``.
    by_seed: dict[str, float | None] = Field(default_factory=dict, alias="bySeed")
    #: For a pair: the baseline side's value by seed.
    baseline_by_seed: dict[str, float | None] | None = Field(None, alias="baselineBySeed")
    #: The mean over the seeds that have a value; for a pair, each side's.
    mean: float | None = None
    baseline_mean: float | None = Field(None, alias="baselineMean")
    #: For a pair: test minus baseline, by seed, on the seeds with a value on both sides only; how
    #: many seeds that is; the mean difference, its interval, and whether it is shown (the
    #: interval excludes zero). No interval for runs that carried state from one to the next.
    paired_differences: dict[str, float] = Field(default_factory=dict, alias="pairedDifferences")
    seeds_used: int | None = Field(None, alias="seedsUsed")
    difference: float | None = None
    interval: Interval | None = None
    shown: bool | None = None
    #: With repeats of a seed: by side and seed, the standard deviation of the repeats' values.
    within_seed_spread: dict[str, dict[str, float]] = Field(
        default_factory=dict, alias="withinSeedSpread"
    )
    #: The cases behind the measure: side (``baseline``, ``test``, or ``run``) -> seed -> cases.
    cases: dict[str, dict[str, tuple[ScenarioCase, ...]]] = Field(default_factory=dict)
    #: For a pair: seed -> the cases found in one arm and not the other. Seeds with repeats on
    #: either side have none (which repeat would be compared is not a question with one answer).
    differing: dict[str, Differing] = Field(default_factory=dict)


class ScenarioJudgement(_Model):
    contract: Literal["wardsim.scenario-judgement/1"] = "wardsim.scenario-judgement/1"
    judge: JudgeIdentity
    #: The scenario judged, by name.
    scenario: str
    #: For a pair: the baseline, the declared difference and the interval's method. For one run
    #: set: none.
    reference: Reference | None = None
    judged: tuple[Judged, ...]
    #: What happened (digests, roles, seeds), who judged, which scenario, and against what.
    identity: str
    measures: tuple[ScenarioMeasure, ...]
    #: What every scenario of the hospital draws on, by who asked for it (0.12.0, additive): the
    #: same for one pair whichever scenario was judged, so whoever reads several counts it once.
    shared: tuple[ScenarioMeasure, ...] = ()
    notes: tuple[str, ...] = ()
