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
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .judgement import Interval, Judged, JudgeIdentity, Reference, Worse

ScenarioStatus = Literal["measured", "compared", "missing"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ScenarioCase(_Model):
    """One case behind a measure: whose, when (simulated seconds), and what."""

    subject: str
    at: float
    detail: str = ""
    #: With repeats of a seed: which repeat it was seen in, counting from 1.
    repeat: int | None = None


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
    notes: tuple[str, ...] = ()
