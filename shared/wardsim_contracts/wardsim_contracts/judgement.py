# SPDX-License-Identifier: Apache-2.0
"""The judge contracts (part 3, H66–H68): what a judge says it supplies, and what it writes.

Any program honouring these is a judge (§4.2 of the part 3 plan):

- ``<judge> describe`` prints a :class:`JudgeDescription`: its name and version, the commands it
  supports, and each measure it supplies with the same specification fields a standard uses.
- ``<judge> standard --standard <dir> --out <file> <bundles…>``,
  ``<judge> population --standard <dir> --out <file> <samples…>`` and
  ``<judge> baseline --baseline <run-set index> --run <run-set index> --out <file>`` each write a
  :class:`Judgement` and exit non-zero with a message when they cannot.

A judgement gives **no single number**. Per measure it gives the value by seed, the mean and the
spread, the cases, a status, the reference figure and band or the paired difference, and the
difference. What is required, how terms combine and what disqualifies belong to whoever reads it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .run_set import Told, not_told
from .standard import MeasureSpec

Status = Literal["compared", "too_few", "unavailable", "inactive", "not_comparable", "no_figure"]
#: Which way of a measure is the worse (0.10.1): a wait, a delay, a count of harm or of work
#: missed is worse ``higher``; a share of things done in time is worse ``lower``; a throughput, a
#: census, or anything where it is not plain, ``neither``. The judge states a direction; it sets
#: no target.
Worse = Literal["higher", "lower", "neither"]
Command = Literal["describe", "standard", "population", "baseline", "scenario"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class DescribedMeasure(_Model):
    name: str
    description: str
    spec: MeasureSpec
    role: Literal["outcome", "guard", "throughput"] = "outcome"
    #: Who arrives (measured over population samples) or what happens (over run bundles).
    part: Literal["who_arrives", "what_happens"] = "what_happens"
    mechanism: str | None = None
    #: Which way is the worse (0.10.1).
    worse: Worse = "neither"


class ScenarioMeasureDescription(_Model):
    name: str
    description: str
    unit: str
    worse: Worse


class DescribedScenario(_Model):
    """A scenario a judge can judge (0.10.1): its name, what it asks, the mechanisms a run must
    have on for it, and its measures."""

    name: str
    description: str = ""
    mechanisms: tuple[str, ...] = ()
    measures: tuple[ScenarioMeasureDescription, ...] = ()


class JudgeDescription(_Model):
    contract: Literal["wardsim.judge-description/1"] = "wardsim.judge-description/1"
    name: str
    version: str
    #: A digest of the judge's measure definitions: part of every judgement's identity.
    measures_digest: str = Field(alias="measuresDigest")
    commands: tuple[Command, ...]
    measures: tuple[DescribedMeasure, ...]
    #: The scenarios ``scenario --name`` judges (0.10.1). Empty for a judge with none.
    scenarios: tuple[DescribedScenario, ...] = ()


class JudgeIdentity(_Model):
    name: str
    version: str
    measures_digest: str = Field(alias="measuresDigest")


class Judged(_Model):
    """One thing judged: a bundle or a sample, by what actually happened in it."""

    role: Literal["run", "baseline", "test", "sample"]
    seed: int
    #: The bundle's simulation digest, or the sample's digest.
    digest: str
    #: Where it was read from: an execution detail, not part of the judgement's identity.
    path: str = ""


class Reference(_Model):
    kind: Literal["standard", "baseline"]
    #: For a standard: its name, its digest, and the standards it extends, nearest first.
    standard: str | None = None
    digest: str | None = None
    chain: tuple[str, ...] = ()
    #: For a baseline: the declared difference, and the method of the interval.
    declared_difference: str | None = Field(None, alias="declaredDifference")
    method: str | None = None
    #: What each side of a pair was told of its trial (0.12.1): ``baseline`` or ``test`` -> what,
    #: from the side's run-set index. ``{"test": ["baseline"]}``: the test runs were told which
    #: baseline run each is paired with, so they are a test instrument's and not a system's
    #: result. Written, and part of the judgement's identity, only when a side was told something.
    told: dict[Literal["baseline", "test"], tuple[Told, ...]] = Field(
        default_factory=dict, exclude_if=not_told
    )


class Interval(_Model):
    low: float
    high: float
    level: float
    method: str


class MeasureJudgement(_Model):
    name: str
    description: str = ""
    role: Literal["outcome", "guard", "throughput"] = "outcome"
    part: Literal["who_arrives", "what_happens"] = "what_happens"
    status: Status
    reason: str = ""
    #: The measure's unit, as ``describe`` gives it (``minutes``, ``per_day`` …), and which way
    #: is the worse (0.10.1). Absent in a judgement written before 0.10.1.
    unit: str | None = None
    worse: Worse | None = None
    #: Seed -> value; seed -> cases. A seed with nothing to compute from has no value. In a
    #: judgement against a baseline these, and ``mean``, ``spread``, ``low`` and ``high``, are
    #: the **test** side's; the baseline's values are in ``baselineBySeed``.
    by_seed: dict[str, float | None] = Field(default_factory=dict, alias="bySeed")
    #: Against a baseline (0.10.1): the baseline side's value by seed, its repeats averaged.
    baseline_by_seed: dict[str, float | None] | None = Field(None, alias="baselineBySeed")
    cases: dict[str, int] = Field(default_factory=dict)
    mean: float | None = None
    #: The sample standard deviation across seeds, and the lowest and highest seed's value.
    spread: float | None = None
    low: float | None = None
    high: float | None = None
    # Against a standard
    figure_id: str | None = Field(None, alias="figureId")
    figure: float | None = None
    band: tuple[float, float] | None = None
    #: The standard the figure came from (the one judged against, or one it extends).
    from_standard: str | None = Field(None, alias="fromStandard")
    #: The mean's distance from the figure, and from the band (zero inside it), in the
    #: measure's unit; and outside the band as a share of the band's width.
    difference: float | None = None
    outside_band: float | None = Field(None, alias="outsideBand")
    differing_fields: tuple[str, ...] = Field((), alias="differingFields")
    # Against a baseline
    paired_differences: dict[str, float] = Field(default_factory=dict, alias="pairedDifferences")
    interval: Interval | None = None
    shown: bool | None = None
    #: A measure that could be taken on one side of a pair only (part 4, H82): which side. With
    #: every operation stopped, say, the theatre measures exist on the baseline alone.
    only_on: Literal["baseline", "test"] | None = Field(None, alias="onlyOn")
    #: With repeats of a seed: by seed, the standard deviation of a side's repeats; how much a
    #: system differs from itself (part 4, H82).
    within_seed_spread: dict[str, dict[str, float]] = Field(
        default_factory=dict, alias="withinSeedSpread"
    )


class Judgement(_Model):
    contract: Literal["wardsim.judgement/1"] = "wardsim.judgement/1"
    judge: JudgeIdentity
    reference: Reference
    judged: tuple[Judged, ...]
    #: What happened (digests, roles, pairing), who judged and against what: never the runs as
    #: asked for.
    identity: str
    #: How many measures the judge reports and how many the reference has figures for.
    coverage: dict[str, int] = Field(default_factory=dict)
    measures: tuple[MeasureJudgement, ...]
    notes: tuple[str, ...] = ()
