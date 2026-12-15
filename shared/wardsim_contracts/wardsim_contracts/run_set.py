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
    """One seed of a run set: the bundle produced, or why there is none."""

    seed: int
    status: Literal["ran", "reused", "failed"]
    bundle: str | None = None
    run_spec_digest: str | None = Field(None, alias="runSpecDigest")
    simulation_digest: str | None = Field(None, alias="simulationDigest")
    wall_seconds: float | None = Field(None, alias="wallSeconds")
    error: str | None = None


class RunSetIndex(_Model):
    """What ``wardsim run set`` writes: the run set as asked and the bundle for each seed."""

    contract: Literal["wardsim.run-set-index/1"] = "wardsim.run-set-index/1"
    run_set: RunSet = Field(alias="runSet")
    #: The build that ran it.
    build: str
    runs: tuple[RunOutcome, ...]

    def bundles(self) -> dict[int, str]:
        return {r.seed: r.bundle for r in self.runs if r.bundle is not None}
