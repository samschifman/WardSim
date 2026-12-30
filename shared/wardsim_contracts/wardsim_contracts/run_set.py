# SPDX-License-Identifier: Apache-2.0
"""The run set contract (part 3, H61): a described set of runs, and the index of what ran.

A **run set** is what a calibrator or a trial asks the simulator for: a manifest, the
configuration to run it on, overrides, seeds, length, calendar start, warm-up, disruption scripts,
and what is attached — nothing by default. ``wardsim run set <file>`` runs every seed and writes a
**run-set index**: the run set as asked and, for each seed, the bundle produced.

A run set may declare **one difference** from another run set (§4.4 of the part 3 plan): a pair
is two run sets alike in everything else, and a judge accepts the pair only when their bundles
show exactly that difference.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


#: What a trial's arm may be told of the trial it is in, beyond its run card's usual fields
#: (0.12.1, decision 492). ``baseline``: which baseline run it is paired with, by digest.
Told = Literal["baseline"]

#: What is said of an arm that was told something, in the same words wherever a figure of it is
#: read: the trial's report, the judgements and their reports (decision 495).
TOLD_WORDS: dict[Told, str] = {
    "baseline": "told its paired baseline run: it is a test instrument, and its figures are not a "
    "system's result"
}


def told_words(told: tuple[Told, ...]) -> str:
    return "; ".join(TOLD_WORDS[t] for t in told)


def not_told(value: object) -> bool:
    """Whether a field saying what was told is left out when written: always when it is empty, so
    whatever was written before 0.12.1 is written the same."""
    return not value


class Configuration(_Model):
    """Packages to use in place of those the manifest names, by id (and hash, if pinned).

    ``file`` names a configuration under ``content/configurations/`` that gives all three; the
    single fields give one each and win over the file's."""

    file: str | None = None
    hospital: str | None = None
    population: str | None = None
    behaviour: str | None = None


class DeclaredDifference(_Model):
    """The one way a run set differs from another, its baseline."""

    #: The baseline: a run set file or a run-set index, by path.
    baseline: str
    #: ``none``: the two are the same experiment; ``attached``: something is attached to this
    #: one; ``disruptions``: this one lays different disruption scripts over the run;
    #: ``overrides``: this one overrides parameters differently; ``configuration``: it runs on
    #: other packages.
    kind: Literal["none", "attached", "disruptions", "overrides", "configuration"]
    description: str = ""


class RunSet(_Model):
    """A described set of runs. Everything but ``manifest`` and ``seeds`` is optional."""

    contract: Literal["wardsim.run-set/1"] = "wardsim.run-set/1"
    name: str = ""
    #: The run manifest, by name, from the content directory.
    manifest: str
    configuration: Configuration = Field(default_factory=Configuration)
    #: Parameter overrides: by parameter name (a whole value), or by address once tunable values
    #: have addresses (``kind/parameter[key].field``). Applied to the warm-up as well.
    overrides: dict[str, Any] = Field(default_factory=dict)
    seeds: tuple[int, ...]
    #: ``14d`` and the like; the manifest's if left out.
    length: str | None = None
    #: The calendar moment the measured period starts; the manifest's if left out.
    start: str | None = None
    #: How long to run from empty first, under the run's own configuration, overrides and seed.
    #: ``none`` for no warm-up; the manifest's if left out.
    warm_up: str | None = Field(None, alias="warmUp")
    #: Disruption scripts to lay over the measured period; the manifest's if left out.
    disruptions: tuple[str, ...] | None = None
    #: What is attached. Nothing by default; ``scripted-client`` is the one the simulator offers.
    attached: tuple[str, ...] = ()
    #: What the attached thing is told: for the scripted client, the role it asks, the kind of
    #: place it gives (``place_kind``), the encounter status that means waiting, and how often.
    attach_options: dict[str, Any] = Field(default_factory=dict, alias="attachOptions")
    #: How many runs at once, one process each.
    parallel: int = Field(1, ge=1)
    declared_difference: DeclaredDifference | None = Field(None, alias="declaredDifference")

    @model_validator(mode="after")
    def _seeds_distinct(self) -> RunSet:
        if not self.seeds:
            raise ValueError("a run set needs at least one seed")
        if len(set(self.seeds)) != len(self.seeds):
            raise ValueError("a run set's seeds must be distinct")
        return self


class RunOutcome(_Model):
    """One seed of a run set: the bundle produced, or why there is none. In an index of form 2
    (a trial's), one execution: a seed may have several repeats, and ``status`` is the trial's
    outcome (``wardsim_contracts.trial.OutcomeKind``)."""

    seed: int
    status: Literal[
        "ran",
        "reused",
        "failed",
        "ran-degraded",
        "not-ready",
        "lost",
        "hold-limit",
        "silent",
        "wall-limit",
        "interrupted",
    ]
    #: Form 2: which repeat of the seed (0 for the first).
    repeat: int | None = Field(None, ge=0)
    #: Form 2: counts from the run's log that make a run degraded (late leases and the like).
    health: dict[str, int] | None = None
    bundle: str | None = None
    run_spec_digest: str | None = Field(None, alias="runSpecDigest")
    simulation_digest: str | None = Field(None, alias="simulationDigest")
    wall_seconds: float | None = Field(None, alias="wallSeconds")
    error: str | None = None


#: The outcomes whose bundles may be judged.
JUDGED_STATUSES = frozenset({"ran", "reused", "ran-degraded"})


class RunSetIndex(_Model):
    """What ``wardsim run set`` writes: the run set as asked and the bundle for each seed.

    Form 2 (``wardsim.run-set-index/2``, part 4) is what the trial runner writes: a run is keyed
    by seed **and repeat**, and its status is the trial's outcome. Form 1 is still read."""

    contract: Literal["wardsim.run-set-index/1", "wardsim.run-set-index/2"] = (
        "wardsim.run-set-index/1"
    )
    run_set: RunSet = Field(alias="runSet")
    #: The build that ran it.
    build: str
    runs: tuple[RunOutcome, ...]
    #: Form 2: the runs carried state from one to the next (decision T11), so they are not
    #: independent: a pair of them is given differences and no interval.
    dependent: bool | None = None
    #: What the arm was told of its trial (0.12.1). Written only when it was told something.
    told: tuple[Told, ...] = Field((), exclude_if=not_told)

    def bundles(self) -> dict[int, str]:
        """One bundle per seed: the first repeat that may be judged."""
        found: dict[int, str] = {}
        for seed, bundles in self.repeats().items():
            if bundles:
                found[seed] = bundles[0]
        return found

    def repeats(self) -> dict[int, list[str]]:
        """Every judged bundle of each seed, in repeat order."""
        found: dict[int, list[str]] = {}
        for r in sorted(self.runs, key=lambda r: (r.seed, r.repeat or 0)):
            if r.bundle is not None and r.status in JUDGED_STATUSES:
                found.setdefault(r.seed, []).append(r.bundle)
        return found
