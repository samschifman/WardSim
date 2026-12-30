# SPDX-License-Identifier: Apache-2.0
"""A trial: arms, comparisons, and the record of running them (part 4, H74; plan §4.8–§4.12).

* ``wardsim.trial/1`` — the **specification**: what every arm shares, the arms (each a run set
  with something attached or nothing), the comparisons, the clock, the limits. It holds no secret:
  a credential is always the name of an environment variable, and an address that could carry
  one is refused.
* ``wardsim.trial-outcome/1`` — one execution's **outcome**: what happened, and whether it may be
  judged.
* ``wardsim.trial-ledger/1`` — every execution, written ahead of each step so a trial can be
  resumed after a crash.
* ``wardsim.trial-pin/1`` — what a trial is pinned to once its first run is made.

The trial runner is an outsider: it reaches the simulator and a judge by command
and the operator's HTTP face, and the attached system by command or network call.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .attachment import ENV_NAME, AttachmentDeclaration, _address
from .run_set import Configuration, Told

NAME = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"


class _Model(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class Command(_Model):
    """A command, as a list of words; relative paths are from the specification's folder."""

    argv: tuple[str, ...] = Field(min_length=1)


class Simulator(_Model):
    """How to reach the simulator by command, as the calibrator names it."""

    argv: tuple[str, ...] = ("uv", "run", "wardsim")
    #: The content folder.
    content: str = "content"


class ManagedStack(_Model):
    """The runner's own stack (decision T12): only the API reachable, credentials required."""

    #: ``containers``: built from the checkout and run under podman; ``processes``: the
    #: installed packages as plain processes beside a NATS and a HAPI container.
    form: Literal["containers", "processes"] = "containers"
    #: The project name: every container and volume is under it, never the development stack's.
    project: str = Field("wardsim-trial", pattern=r"^wardsim-trial[a-z0-9-]*$")
    #: The API's port on the host.
    api_port: int = Field(18000, alias="apiPort", ge=1024, le=65535)
    #: How the system reaches the API, when not as the host does (a container on the stack's
    #: network, say). Default: ``http://127.0.0.1:<apiPort>``.
    api_from_system: str | None = Field(None, alias="apiFromSystem")
    #: Start the broker with a login that may read ``wardsim.event.>`` and nothing else
    #: (assumption m).
    event_login: bool = Field(False, alias="eventLogin")
    viewer: bool = False
    #: Seeds side by side (0.11.0): one stack like this one for each lane.
    lanes: int = Field(
        1,
        ge=1,
        description="Test runs made at once, each on a stack of its own (about 2 GB of memory "
        "each). The first lane's stack has this project and apiPort; each other lane's project "
        "is suffixed and its port is a free one. Not part of any run set, declaration or the "
        "pin: a record may be resumed with another count.",
    )

    @model_validator(mode="after")
    def _safe(self) -> ManagedStack:
        if self.api_from_system is not None:
            _address(self.api_from_system)
        return self


class GivenStack(_Model):
    """A stack that is given. It must be declared dedicated to trials: the runner empties its
    record. What the runner cannot verify about it is reported as declared, not verified."""

    api: str
    #: The name of the environment variable holding an operator token.
    operator_token_env: str = Field(alias="operatorTokenEnv", pattern=ENV_NAME)
    dedicated: bool = False
    #: Where its bundles are, if on this machine; otherwise they are fetched over the API.
    runs_dir: str | None = Field(None, alias="runsDir")
    api_from_system: str | None = Field(None, alias="apiFromSystem")

    @model_validator(mode="after")
    def _safe(self) -> GivenStack:
        _address(self.api)
        if self.api_from_system is not None:
            _address(self.api_from_system)
        if not self.dedicated:
            raise ValueError(
                "a given stack must be declared 'dedicated: true': it is for trials only, and "
                "the runner will empty its record"
            )
        return self


class Stack(_Model):
    managed: ManagedStack | None = None
    given: GivenStack | None = None

    @model_validator(mode="after")
    def _one(self) -> Stack:
        if self.managed is not None and self.given is not None:
            raise ValueError("a stack is managed or given, not both")
        if self.managed is None and self.given is None:
            self.managed = ManagedStack()
        return self


class RunPart(_Model):
    """What every arm shares: a run set without its name, seeds or what is attached."""

    manifest: str
    configuration: Configuration = Field(default_factory=Configuration)
    overrides: dict[str, Any] = Field(default_factory=dict)
    start: str | None = None
    warm_up: str | None = Field(None, alias="warmUp")
    length: str | None = None
    disruptions: tuple[str, ...] | None = None


class Arm(_Model):
    """A run set with something attached, or nothing."""

    name: str = Field(pattern=NAME)
    attached: AttachmentDeclaration | None = None
    repeats: int = Field(1, ge=1)
    #: What the arm's system is told of the trial (0.12.1; decisions 492, 493).
    tell: tuple[Told, ...] = Field(
        (),
        description="For a declared test instrument and nothing else. 'baseline': each run card "
        "names the baseline run it is paired with, by its simulation digest. Part of the pin; "
        "said wherever the arm's figures are read. Empty: the arm is told nothing.",
    )


class Comparison(_Model):
    """Two arms. The declared difference is ``attached``: one arm has a system, or both have
    different ones, or one system with different options."""

    baseline: str
    test: str

    @property
    def name(self) -> str:
        return f"{self.baseline}-vs-{self.test}"


class TrialClock(_Model):
    """The clock every test run is made with (assumption n; decisions 406, 407). What is not
    given is the simulator's own default, which the attaching guide publishes; never the run
    manifest's clock. Part of each test run's identity, so the judge accepts it in a pair whose
    other side has nothing attached. All in wall-clock seconds."""

    #: How long the clock waits after an instant that published a followed subject, or after the
    #: last lease ends, before it moves on.
    tail_seconds: float | None = Field(
        None,
        alias="tailSeconds",
        ge=0,
        description="Wall-clock seconds the clock waits after a followed publish or the last "
        "lease ends. Not given: the simulator's default.",
    )
    #: The hold limit: the longest one unbroken hold may last, renewals included.
    max_hold_seconds: float | None = Field(
        None,
        alias="maxHoldSeconds",
        gt=0,
        description="The hold limit: wall-clock seconds one unbroken hold may last, from the "
        "first lease taken until none is in hand, renewals included. Past it every lease is "
        "abandoned and the run is `hold-limit` (or `ran-degraded` with `limits.holdLimit: "
        "count`). Not given: the simulator's default.",
    )
    #: The time to live of a lease that states none.
    default_lease_ttl_seconds: float | None = Field(
        None,
        alias="defaultLeaseTtlSeconds",
        gt=0,
        description="The time to live of a lease that states none. Not given: the simulator's "
        "default.",
    )


#: The simulator's own hold limit, in wall-clock seconds: what a trial's test run has when its
#: ``clock.maxHoldSeconds`` is not given (decision 407). The simulator's clock defines it; a test
#: (``services/api/tests/test_attaching_guide.py``) holds this copy to it.
SIMULATOR_MAX_HOLD_SECONDS = 600.0


class Limits(_Model):
    #: The wall-clock limit on one test run. Not given: the runner's default, the longer of six
    #: hours and three hours a simulated day measured (decision 455). Not part of any run's
    #: identity, the pin or the pair.
    run_wall_seconds: float | None = Field(
        None,
        alias="runWallSeconds",
        gt=0,
        description="Wall-clock seconds one test run may take, from the moment the runner asks "
        "the stack to make it (making the run, prepare and the wait for ready included) until "
        "the runner finds it past. Past it the run is `wall-limit`, not judged. Not given: the "
        "longer of 6 hours and 3 hours per simulated day measured. Not part of the run's "
        "identity, the pin or the pair.",
    )
    trial_wall_seconds: float = Field(
        7 * 24 * 3600.0,
        alias="trialWallSeconds",
        gt=0,
        description="Wall-clock seconds the whole trial may take, over every session of the "
        "runner (the ledger's wallSeconds). Default 7 days.",
    )
    minimum_seeds: int = Field(
        3,
        alias="minimumSeeds",
        ge=1,
        description="Below this many seeds valid on both sides a comparison is not judged.",
    )
    attempts: int = Field(
        1, ge=1, description="Attempts at one seed and repeat whose outcome is charged."
    )
    #: What a fired hold limit does: ``drop`` the run (outcome ``hold-limit``) or ``count`` it
    #: (outcome ``ran-degraded``).
    hold_limit: Literal["drop", "count"] = Field("drop", alias="holdLimit")


class Baselines(_Model):
    """Where baselines are kept (0.10.2). Not given: in the trial's own record."""

    #: A folder, relative to the specification, shared by trials: headless runs and warm-ups are
    #: kept there and reused by the simulator, by identity, never by the runner's say-so.
    store: str | None = Field(
        None,
        description="A folder (relative to the specification) holding headless-runs/ and "
        "warm-ups/, used in place of the record's own, so trials of one build and run "
        "specification share their baselines. Not part of the pin.",
    )


class TrialSpec(_Model):
    """``wardsim.trial/1``: one trial (plan §4.11)."""

    contract: Literal["wardsim.trial/1"] = "wardsim.trial/1"
    name: str = Field(pattern=NAME)
    simulator: Simulator = Field(default_factory=Simulator)
    #: The judge's command; the runner's default when absent.
    judge: Command | None = None
    #: A standard to judge each arm against too (a folder, relative to the specification).
    standard: str | None = None
    stack: Stack = Field(default_factory=Stack)
    run: RunPart
    seeds: tuple[int, ...] = Field(min_length=1)
    arms: tuple[Arm, ...] = Field(min_length=1)
    comparisons: tuple[Comparison, ...] = ()
    clock: TrialClock = Field(default_factory=TrialClock)
    limits: Limits = Field(default_factory=Limits)
    baselines: Baselines = Field(default_factory=Baselines)
    #: Thresholds for the judge's markers, by measure.
    markers: dict[str, float] = Field(default_factory=dict)
    #: Scenarios to judge each comparison on too, by name, as the judge's ``describe`` lists them
    #: (0.10.1). Empty: the flow judgement only.
    scenarios: tuple[str, ...] = ()
    #: A link form to the system's traces, with ``{traceId}``; taken from here, never a card.
    trace_link: str | None = Field(None, alias="traceLink")

    @model_validator(mode="after")
    def _coherent(self) -> TrialSpec:
        names = [a.name for a in self.arms]
        if len(set(names)) != len(names):
            raise ValueError("arm names must be distinct")
        if len(set(self.seeds)) != len(self.seeds):
            raise ValueError("a trial's seeds must be distinct")
        if len(set(self.scenarios)) != len(self.scenarios):
            raise ValueError("a scenario is named twice")
        for comparison in self.comparisons:
            for side in (comparison.baseline, comparison.test):
                if side not in names:
                    raise ValueError(f"comparison {comparison.name}: no arm is called '{side}'")
            if comparison.baseline == comparison.test:
                raise ValueError(f"comparison {comparison.name}: an arm against itself")
            a, b = self.arm(comparison.baseline), self.arm(comparison.test)
            if a.attached is None and b.attached is None:
                raise ValueError(f"comparison {comparison.name}: neither arm has anything attached")
        for arm in self.arms:
            if arm.attached is not None and arm.attached.state.mode == "within-trial":
                if arm.repeats > 1:
                    raise ValueError(
                        f"arm {arm.name}: repeats are refused with carried state: runs are "
                        "not independent"
                    )
        for arm in self.arms:
            self._may_be_told(arm)
        if self.trace_link is not None and "{traceId}" not in self.trace_link:
            raise ValueError("traceLink must contain {traceId}")
        if self.trace_link is not None:
            _address(self.trace_link.replace("{traceId}", "x"))
        return self

    def _may_be_told(self, arm: Arm) -> None:
        """An arm told its baseline has exactly one, made before any test run (decision 493)."""
        if not arm.tell:
            return
        where = f"arm {arm.name}: tell"
        if len(set(arm.tell)) != len(arm.tell):
            raise ValueError(f"{where}: the same thing is named twice")
        if arm.attached is None:
            raise ValueError(f"{where}: nothing is attached to it, so there is nobody to tell")
        baselines = sorted({c.baseline for c in self.comparisons if c.test == arm.name})
        if not baselines:
            raise ValueError(
                f"{where}: it is the test of no comparison, so no baseline run is its own"
            )
        if len(baselines) > 1:
            raise ValueError(
                f"{where}: it is compared with more than one baseline arm "
                f"({', '.join(baselines)}), and its run card can name one run only"
            )
        if self.arm(baselines[0]).attached is not None:
            raise ValueError(
                f"{where}: its baseline arm {baselines[0]} has something attached, so its runs "
                "are made among the test runs and may not exist yet"
            )

    def arm(self, name: str) -> Arm:
        for arm in self.arms:
            if arm.name == name:
                return arm
        raise KeyError(name)


# ------------------------------------------------------------------------------ outcomes

#: What became of one execution (plan §4.8).
OutcomeKind = Literal[
    "ran",
    "ran-degraded",
    "not-ready",
    "lost",
    "hold-limit",
    "silent",
    "wall-limit",
    "failed",
    "interrupted",
]
#: The outcomes that may be judged.
JUDGED: frozenset[str] = frozenset({"ran", "ran-degraded"})
#: The outcomes that say nothing about the system and do not count against ``attempts``.
NOT_THE_SYSTEMS: frozenset[str] = frozenset({"interrupted"})


class TrialOutcome(_Model):
    """``wardsim.trial-outcome/1``: one execution of one seed of one arm."""

    contract: Literal["wardsim.trial-outcome/1"] = "wardsim.trial-outcome/1"
    attempt_id: str = Field(alias="attemptId")
    arm: str
    seed: int
    repeat: int = Field(0, ge=0)
    attempt: int = Field(1, ge=1)
    outcome: OutcomeKind
    #: Why, in words: every reason a run is degraded or was dropped.
    reasons: tuple[str, ...] = ()
    run_id: str | None = Field(None, alias="runId")
    bundle: str | None = None
    run_spec_digest: str | None = Field(None, alias="runSpecDigest")
    simulation_digest: str | None = Field(None, alias="simulationDigest")
    #: Wall-clock seconds by step: made, prepared, ready, ran, stopped.
    times: dict[str, float] = Field(default_factory=dict)
    #: Late leases, unanswered leases, and the like, counted from the run's log.
    health: dict[str, int] = Field(default_factory=dict)
    #: How far the run got (0.10.2), in simulated seconds as the bundle's identity counts them:
    #: zero is the moment the run's warm-up began (its start, with no warm-up).
    measured_from: float | None = Field(
        None,
        alias="measuredFrom",
        description="Simulated seconds at which the measured part began; zero is the start of "
        "the warm-up (of the run, with none). As the bundle's identity counts them.",
    )
    measured_to: float | None = Field(
        None,
        alias="measuredTo",
        description="Simulated seconds the measured part was to reach.",
    )
    reached: float | None = Field(
        None,
        description="Simulated seconds the run had reached when it ended or was stopped; "
        "None when no run was made or the stack could not say.",
    )

    @property
    def judged(self) -> bool:
        return self.outcome in JUDGED


#: The steps of one execution, saved as each is passed (plan §4.12).
Step = Literal["intended", "made", "prepared", "ready", "started", "ended", "stopped", "closed"]


class LedgerEntry(_Model):
    attempt_id: str = Field(alias="attemptId")
    arm: str
    seed: int
    repeat: int = 0
    attempt: int = 1
    #: The order runs were made in; carried state goes in this order.
    ordinal: int = 0
    steps: tuple[Step, ...] = ()
    run_id: str | None = Field(None, alias="runId")
    outcome: TrialOutcome | None = None
    #: When the seed was added: 0 for the first ``run``, then 1, 2… for each ``add-seeds``.
    batch: int = 0
    #: The lane whose stack made it (0.11.0), counted from 1.
    lane: int = Field(1, ge=1, description="The lane whose stack made this run, from 1.")

    @property
    def closed(self) -> bool:
        return "closed" in self.steps


class Ledger(_Model):
    """``wardsim.trial-ledger/1``: every execution of a trial, written ahead."""

    contract: Literal["wardsim.trial-ledger/1"] = "wardsim.trial-ledger/1"
    trial: str
    entries: tuple[LedgerEntry, ...] = ()
    #: Wall-clock seconds spent so far, over every session of the runner.
    wall_seconds: float = Field(0.0, alias="wallSeconds", ge=0)


class Pin(_Model):
    """``wardsim.trial-pin/1``: what a trial is pinned to once its first run is made. ``resume``
    and ``add-seeds`` refuse to add runs to a trial whose pin has changed."""

    contract: Literal["wardsim.trial-pin/1"] = "wardsim.trial-pin/1"
    build: str
    #: By arm: the digest of the effective run specification without the seed, and of the
    #: manifest as the run set resolves it.
    arms: dict[str, dict[str, str]]
    #: Every digest the runner took itself: sources, images, state handed in.
    taken: dict[str, str] = Field(default_factory=dict)
