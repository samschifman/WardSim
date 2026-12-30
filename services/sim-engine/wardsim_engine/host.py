# SPDX-License-Identifier: Apache-2.0
"""The engine host: one run at a time, its lifecycle, and its clock.

The lifecycle is the one in ``wardsim_contracts.run_state`` — ``IDLE → SEEDING → RUNNING ⇄
PAUSED → COMPLETED | STOPPED``, with ``reset`` back to ``IDLE``. "The clock is holding" is **not**
a run state: it is a condition inside ``RUNNING``, read from the clock.
"""

from __future__ import annotations

import logging
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_content.offsets import resolve_changes, resolve_offset
from wardsim_content.schema import Measure, Override, Parameter, VocabularyKind
from wardsim_contracts.run_state import RunState, can_reset, can_transition
from wardsim_kernel.bundle import content_hash as bundle_hash
from wardsim_kernel.clock import Wall
from wardsim_world.world import E_ARRIVAL

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_contracts import __version__ as ENGINE_VERSION
from wardsim_kernel import (
    ClockEvent,
    ClockSettings,
    EntryKind,
    Kernel,
    KernelClock,
    LogEntry,
    PackageRef,
    Provenance,
    Randomness,
    RunBundle,
    Visibility,
)
from wardsim_plugins import PluginSet, default_registry
from wardsim_record import (
    Documenter,
    FhirServerBackend,
    MemoryBackend,
    NoServerBackend,
    RecordBackend,
    RecordView,
    RecordWriter,
)
from wardsim_world import RunClock, World

from .following import LEASE_KIND, Following, Instants, lease_entry
from .runlist import RunList
from .snapshots import START, compare, snapshot_hash
from .triggers import Triggers


class LifecycleError(Exception):
    """An operation that the run's current state does not allow."""


class SettleTimeout(LifecycleError):
    """What was put to the engine did not settle in time. It is still queued, and may yet be
    done: the caller cannot take this for a refusal (R2-4)."""


@dataclass(frozen=True)
class RunSettings:
    """What a run is created with. The full run manifest replaces this in phase H8."""

    #: Simulated seconds the run lasts; ``None`` runs until stopped.
    length_seconds: float | None = None
    #: The calendar moment that simulated second zero stands for.
    start: datetime = datetime(2027, 3, 1, tzinfo=UTC)
    clock: ClockSettings = ClockSettings()
    #: The seed; ``None`` draws one, which is recorded in the bundle.
    seed: int | None = None
    #: The request this run was created from, kept verbatim in the bundle.
    manifest: dict[str, Any] | None = None
    #: The content packages the run is made from: id, version and hash of each.
    packages: tuple[PackageRef, ...] = ()
    #: The version of each shared vocabulary in force.
    vocabularies: dict[str, str] | None = None
    #: Where the content is, and which hospital, population and behaviour to build a world from.
    #: With none, the run has a clock and nothing in it.
    content_dir: Path | None = None
    selection: tuple[str, str, str] | None = None
    #: Disruption scripts to lay over the run, by name.
    disruptions: tuple[str, ...] = ()
    #: Measures the run manifest asked for beyond those the unit definitions name.
    extra_measures: tuple[Measure, ...] = ()
    #: The run manifest's parameter overrides.
    overrides: dict[str, Override] | None = None
    #: A snapshot to start from, as loaded, and the name it was asked for by. ``start`` is then
    #: the calendar moment of the snapshot's second zero, so simulated time simply carries on.
    snapshot: dict[str, Any] | None = None
    snapshot_name: str | None = None
    #: Take a snapshot when the run reaches its end, and keep it in the bundle under this name.
    snapshot_at_end: str | None = None
    #: How long an answered message stays in memory (E11); ``None``: the manifest's default.
    answered_kept_seconds: float | None = None
    #: The warm-up the snapshot was made by, if it was made for this run (part 3): a length.
    warm_up: str | None = None
    #: What is attached to the run, by name; empty for nothing (part 3). Recorded, not enforced.
    attached: tuple[str, ...] = ()
    #: What the attached thing is told, with a digest of any script's source (lever audit): part
    #: of the run's identity, so a changed script or option is never served a cached run.
    attach_options: dict[str, Any] = field(default_factory=dict)
    #: The named points patients still present passed during the warm-up (part 3, H61), as the
    #: warm-up logged them: written into the run's opening state.
    opening_points: tuple[dict[str, Any], ...] = ()
    #: The run's id, when the caller chose it before the run was made (part 4: a run made from a
    #: run set answers at once with its id, and is made behind the answer).
    run_id: str | None = None
    #: The clock settings are part of the run's identity (part 4, assumption n): only for a run
    #: made with something attached by a caller that gave them.
    clock_in_spec: bool = False
    #: What each attachment declared, by label (part 4): its issuer and keys, the digests of its
    #: declaration and options, and what it follows. Nothing else about it reaches the engine.
    attachments: tuple[dict[str, Any], ...] = ()


#: Told when a timer fires: ``(topic, requester, sim_seconds, sim_datetime)``.
TimerSink = Callable[[str, str, float, datetime], None]


class EngineHost:
    """Owns the current run. Safe to call from any thread."""

    def __init__(
        self,
        *,
        wall_factory: Callable[[], Wall] | None = None,
        runs_dir: Path | None = None,
        run_list: RunList | None = None,
        plugins: PluginSet | None = None,
        record_backend: RecordBackend | None = None,
    ) -> None:
        #: Where the record is sent. With none given: a FHIR server if ``FHIR_BASE_URL`` is set
        #: (and ``WARDSIM_RECORD_SERVER`` is not ``none``), otherwise kept in memory.
        self.record_backend = record_backend or default_record_backend()
        self.record: RecordView | None = None
        self.record_writer: RecordWriter | None = None
        self.documenter: Documenter | None = None
        self.triggers: Triggers | None = None
        self._settled: list[threading.Event] = []
        #: The bound behaviour plug-ins. With none given, every plug-in is at its default.
        self.plugins = plugins or default_registry().resolve()
        self._lock = threading.RLock()
        #: Control calls being handled now (25.5): a bundle closed in the background waits until
        #: none is, so the call that stopped the run is in its log before the log is closed.
        self._calls = threading.Condition()
        self._calls_in_flight = 0
        #: Threads the host has started for work behind an answer (a bundle's close, a run being
        #: made): ended and joined by :meth:`close`.
        self._threads: list[threading.Thread] = []
        self._wall_factory = wall_factory
        #: Where run bundles are written. ``None`` keeps a run in memory only.
        self.runs_dir = runs_dir
        self.run_list = run_list
        self._kernel: Kernel | None = None
        self._bundle: RunBundle | None = None
        self._closing = False
        self._world: World | None = None
        self._resolved: dict[str, Parameter] | None = None
        self._provenance: Provenance | None = None
        #: Where the current run's bundle is, kept after the bundle is closed.
        self._bundle_path: Path | None = None
        #: The simulated time this run began at: zero, or the time of the snapshot it began from.
        self._origin = 0.0
        self._initial_truth: dict[str, list[dict[str, Any]]] | None = None
        #: The snapshot taken at the end of the last run that asked for one.
        self.last_snapshot: dict[str, Any] | None = None
        self._state = RunState.IDLE
        self.failure_reason: str | None = None
        self._finishing: set[Path] = set()
        self._run_id: str | None = None
        self._settings = RunSettings()
        self._clock: KernelClock | None = None
        self._clock_listeners: list[Callable[[ClockEvent], None]] = []
        self._entry_listeners: list[Callable[[LogEntry], None]] = []
        self._timer_sinks: list[TimerSink] = []
        #: The id of a run being made behind an answer already given (part 4): no write is
        #: taken while it is, and nothing else may be made or started.
        self.making_run: str | None = None
        #: Told before a run is made, once the record is emptied: whatever else holds the last
        #: run's traces empties them too (part 4: the stored event stream).
        self._clean_listeners: list[Callable[[], None]] = []
        #: Key sets handed in by the trial runner, by label, for the run in hand (part 4, H77).
        self._handed_in: dict[str, dict[str, Any]] = {}
        #: With something attached (part 4, H79): what is followed, and the time of each log
        #: sequence, for late leases. None for a run with nothing attached.
        self.following: Following | None = None
        self.instants: Instants | None = None

    # ------------------------------------------------------------------ reading

    @property
    def state(self) -> RunState:
        return self._state

    @property
    def run_id(self) -> str | None:
        return self._run_id

    @property
    def clock(self) -> KernelClock | None:
        return self._clock

    @property
    def kernel(self) -> Kernel | None:
        return self._kernel

    @property
    def bundle(self) -> RunBundle | None:
        return self._bundle

    @property
    def world(self) -> World | None:
        return self._world

    def _resolve(self) -> tuple[dict[str, Parameter] | None, dict[str, Any]]:
        settings = self._settings
        if settings.selection is None or settings.content_dir is None:
            return None, {}
        library = ContentLibrary(settings.content_dir)
        packages = tuple(
            library.package(kind, name)
            for kind, name in zip(
                (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR),
                settings.selection,
                strict=True,
            )
        )
        return resolve_parameters(packages, settings.overrides)

    def _write_layout(self, bundle: Path) -> None:
        """The hospital's layout as it was for this run (H48): how the viewer draws it. Kept in
        the bundle beside the parameters, and copied into the view index."""
        settings = self._settings
        if settings.selection is None or settings.content_dir is None:
            return
        from wardsim_content.loader import calling_rules_of, layout_of
        from wardsim_kernel.bundle import canonical_json

        hospital = ContentLibrary(settings.content_dir).package(
            PackageKind.HOSPITAL, settings.selection[0]
        )
        built = layout_of(hospital)
        layout = built.model_dump(mode="json", by_alias=True)
        if built.acuity:
            # The acuity need's values, most urgent first as the vocabulary lists them: the
            # viewer's colour ramp follows this order (V1). No colour is named in content.
            library = ContentLibrary(settings.content_dir)
            need = library.vocabularies()[VocabularyKind.NEEDS].entry(built.acuity)
            layout["acuityValues"] = list(need.values) if need is not None else []
        # The hospital's own calling rules and the codes its scores are written under (0.10.1,
        # decision 433): the viewer shades a score by them and names no score or number itself.
        layout.update(calling_rules_of(hospital))
        (bundle / "layout.json").write_text(canonical_json(layout))
        # Each overview strip resolved to what it counts (H54), as the engine's own measures
        # resolve them: for a queue, the (chain, step) pairs that wait for its place or role.
        definitions = {
            u.id: hospital.units.get(u.definition)
            for u in (hospital.hospital.units if hospital.hospital else ())
        }
        strips = []
        for strip in built.strips:
            steps: list[list[str]] = []
            definition = definitions.get(strip.unit)
            if strip.form == "queue" and definition is not None:
                for chain in definition.chains:
                    for step in chain.steps:
                        if (strip.role and strip.role in step.who) or (
                            strip.place
                            and step.where is not None
                            and step.where.kind == strip.place
                        ):
                            steps.append([chain.chain, step.step])
            strips.append({**strip.model_dump(mode="json"), "steps": sorted(steps)})
        (bundle / "strips.json").write_text(canonical_json(strips))

    def _build_world(self, kernel: Kernel) -> World:
        """Build the hospital the run manifest names, on this run's kernel."""
        settings = self._settings
        assert settings.content_dir is not None and settings.selection is not None
        library = ContentLibrary(settings.content_dir)
        hospital, population, behaviour = (
            library.package(kind, name)
            for kind, name in zip(
                (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR),
                settings.selection,
                strict=True,
            )
        )
        # Packages may bind plug-ins: population binds arrivals and clinical course, behaviour
        # binds the staff-facing ones. Anything they do not bind keeps what the host was given.
        binds = {**population.manifest.plugins.binds, **behaviour.manifest.plugins.binds}
        plugins = self.plugins
        if binds:
            registry = default_registry()
            for package in (hospital, population, behaviour):
                for target in package.manifest.plugins.contributes:
                    registry.load(target)
            plugins = registry.resolve({**self.plugins.bound, **binds})
        start = settings.start
        calendar = RunClock(
            start_weekday=start.weekday(),
            start_second_of_day=start.hour * 3600.0 + start.minute * 60.0 + start.second,
            start_ordinal=start.date().toordinal(),
        )
        world = World(
            kernel,
            plugins,
            hospital,
            population,
            behaviour,
            library.vocabularies(),
            calendar=calendar,
            parameters=self._resolved,
            answered_kept_seconds=settings.answered_kept_seconds,
        )
        # The record: the documenter listens before anything is built, so the building itself
        # is written down; the writer sends each instant's changes before the clock moves on.
        self.record = RecordView()
        documenter = Documenter(world, self.record, self.sim_datetime)
        self.documenter = documenter
        self.triggers = Triggers(world, documenter, self.record, self.sim_seconds)
        self.record_writer = RecordWriter(self.record, self.record_backend, kernel.recorder)
        kernel.clock.add_settle_hook(self._flush_record)
        snapshot = settings.snapshot
        if snapshot is None:
            documenter.write_static()
            world.build()
        else:
            self._load_snapshot(kernel, world, snapshot)
        # The hospital as it stands is in the record before the run starts, so the first thing
        # an agent reads is already there.
        self.record_writer.flush(kernel.clock.now)
        run_start = start + timedelta(seconds=self._origin)
        for name in settings.disruptions:
            script = library.disruption(name)
            for event in script.events:
                at = self._origin + resolve_offset(event.at, run_start, script.parameters)
                # Whom a change takes, if it says: those rostered on then (C1).
                changes = resolve_changes(
                    [dict(c) for c in event.changes], run_start, script.parameters, self._origin
                )
                world.schedule_disruption(
                    at,
                    changes,
                    name=event.name or script.disruption,
                    description=event.description or script.description,
                )
        return world

    def _load_snapshot(self, kernel: Kernel, world: World, snapshot: dict[str, Any]) -> None:
        """Put a snapshot's state into a world built from this run's packages."""
        differences = (self._provenance.started_from or {}) if self._provenance else {}
        new_population = "population" in differences.get("differences", {})
        dropped: dict[str, int] = {}

        def keep(kind: str, payload: dict[str, Any]) -> bool:
            if new_population and kind == E_ARRIVAL:
                dropped[str(payload["source"])] = int(payload["ordinal"])
                return False
            return True

        kernel.restore(snapshot, same_seed=False, keep_event=keep)
        if self.documenter is not None:
            self.documenter.rebuild_entities()  # the restore told it nothing (CR5, A11)
        if new_population:
            world.restart_arrivals(dropped)
        self._initial_truth = dict(snapshot["truth"].get("entities", {}))
        # The record server of this run holds nothing yet: send the whole record as it stood.
        assert self.record is not None
        self.record.mark_all_changed()
        kernel.record_run_event(
            "loaded_snapshot",
            name=self._settings.snapshot_name,
            simTime=float(snapshot["simTime"]),
            differences=differences.get("differences", {}),
        )

    def sim_datetime(self, sim_seconds: float | None = None) -> datetime:
        """The calendar moment a simulated time stands for (now, if not given)."""
        seconds = (self._clock.now if self._clock else 0.0) if sim_seconds is None else sim_seconds
        return self._settings.start + timedelta(seconds=seconds)

    def sim_seconds(self, at: datetime) -> float:
        """The simulated time a calendar moment stands for; one with no zone is in the run's."""
        start = self._settings.start
        return ((at if at.tzinfo else at.replace(tzinfo=start.tzinfo)) - start).total_seconds()

    def read_clock(self) -> dict[str, Any]:
        # The clock is read with the host's lock let go: the clock's thread may hold the clock's
        # lock and want the host's, at the end of a run (A18). Never take them the other way.
        with self._lock:
            clock, run_id, state = self._clock, self._run_id, self._state
        reading = clock.read() if clock else None
        return {
            "runId": run_id,
            "runState": state.value,
            "simSeconds": reading.sim_time if reading else 0.0,
            "simTime": self.sim_datetime(reading.sim_time if reading else 0.0).isoformat(),
            "clockState": reading.state.value if reading else "idle",
            "holding": reading.holding if reading else False,
            "inFlight": reading.in_flight if reading else 0,
        }

    def stamp(self) -> dict[str, Any]:
        """The run, its simulated time and its last log sequence number, now (H37)."""
        with self._lock:
            clock, kernel = self._clock, self._kernel
            sim = clock.read().sim_time if clock else 0.0
            return {
                "runId": self._run_id,
                "simSeconds": sim,
                "simTime": self.sim_datetime(sim).isoformat() if self._run_id else None,
                "sequence": kernel.recorder.last_seq if kernel else 0,
            }

    # ------------------------------------------------------------- registration

    def add_clock_listener(self, listener: Callable[[ClockEvent], None]) -> None:
        """Be told of everything every run's clock does."""
        self._clock_listeners.append(listener)

    def add_entry_listener(self, listener: Callable[[LogEntry], None]) -> None:
        """Be told of every entry of every run's log, as it is recorded."""
        self._entry_listeners.append(listener)

    def note(self, note: str, detail: dict[str, Any]) -> dict[str, Any]:
        """An operator's note in the run log: a run-lifecycle entry, outside the simulation
        digest (part 4, H78)."""
        kernel = self._kernel
        if kernel is None:
            raise LifecycleError("no run to note in")
        # A detail key the entry itself uses is left out, never an error (code review).
        kept = {k: v for k, v in detail.items() if k not in ("event", "note")}
        kernel.record_run_event("note", note=note, **kept)
        return {"noted": note}

    def attachments_view(self) -> list[dict[str, Any]]:
        """What the run was told about each attachment, with any key set handed in: public
        keys only. Empty with no run, so trust goes with the run (part 4, H77)."""
        if self._run_id is None or self._state is RunState.IDLE:
            return []
        found = []
        for attachment in self._settings.attachments:
            label = str(attachment.get("label", ""))
            view = {
                k: attachment.get(k) for k in ("label", "issuer", "keys", "audience", "agentClaim")
            }
            if label in self._handed_in:
                view["handedInKeys"] = self._handed_in[label]
            found.append(view)
        return found

    def hand_in_keys(self, label: str, keys: dict[str, Any]) -> dict[str, Any]:
        """A key set for an attachment whose keys are a file the runner reads (part 4, H77).
        Public keys only: a private member is refused, so a secret never enters the engine."""
        labels = {str(a.get("label")) for a in self._settings.attachments}
        if self._run_id is None or label not in labels:
            raise ValueError(f"no attachment '{label}' in the run in hand")
        members = keys.get("keys", [keys]) if isinstance(keys, dict) else []
        if not isinstance(members, list) or not any(
            isinstance(m, dict) and m.get("kty") for m in members
        ):
            # An empty or half-written set would make every token answer an error (finding 9).
            raise ValueError("the key set handed in holds no key")
        private = {"d", "p", "q", "dp", "dq", "qi", "k"}
        if any(isinstance(m, dict) and private & set(m) for m in members):
            raise ValueError("a key set handed in holds public keys only")
        self._handed_in[label] = keys
        return {"label": label, "keys": len(members)}

    def add_clean_listener(self, listener: Callable[[], None]) -> None:
        """Called before each run is made, after the record is emptied (part 4, H76)."""
        self._clean_listeners.append(listener)

    def add_timer_sink(self, sink: TimerSink) -> None:
        self._timer_sinks.append(sink)

    # ---------------------------------------------------------------- lifecycle

    def create_run(self, settings: RunSettings | None = None) -> str:
        """Create a run and its clock. ``IDLE → SEEDING``.

        If the run cannot be made — the record server refuses the opening write, say — the host
        goes back to ``IDLE`` with nothing left behind, and the reason is raised.
        """
        with self._lock:
            self._move(RunState.SEEDING)
            try:
                return self._create_run(settings)
            except BaseException:
                bundle, self._bundle = self._bundle, None
                if bundle is not None:
                    bundle.close()
                if self.run_list is not None and self._run_id is not None:
                    self.run_list.set_state(self._run_id, "FAILED")
                self._kernel = self._world = self._clock = self._run_id = None
                self._state = RunState.IDLE
                raise

    def _create_run(self, settings: RunSettings | None) -> str:
        # Under the host's lock, held by create_run.
        self._settings = settings or RunSettings()
        self._run_id = self._settings.run_id or new_run_id()
        self._handed_in = {}
        wall = self._wall_factory() if self._wall_factory else None
        # Clock pacing is a plug-in: it has the last word on the quiet speed.
        requested = self._settings.clock
        # Every other field is kept as given (R1-17): only the clock's quiet speed changes.
        self._settings = replace(
            self._settings,
            clock=replace(
                requested,
                quiet_speed=self.plugins.clock_pacing.quiet_speed(requested.quiet_speed),
            ),
        )
        snapshot = self._settings.snapshot
        self._origin = float(snapshot["simTime"]) if snapshot else 0.0
        self._initial_truth = None
        started_from = None
        if snapshot is not None:
            started_from = {
                "snapshot": self._settings.snapshot_name,
                "hash": snapshot_hash(snapshot),
                "simTime": self._origin,
                "producedBy": snapshot.get("producedBy"),
                "madeFrom": snapshot.get("provenance"),
                "differences": compare(
                    snapshot, self._settings.packages, self._settings.vocabularies or {}
                ),
            }
        given = self._settings.seed
        seed = Randomness.fresh_seed() if given is None else given
        provenance = Provenance(
            run_id=self._run_id,
            seed=seed,
            seed_drawn=given is None,
            manifest={**(self._settings.manifest or {}), "plugins": dict(self.plugins.bound)},
            packages=self._settings.packages,
            vocabularies=self._settings.vocabularies or {},
            engine_version=ENGINE_VERSION,
            started_from=started_from,
        )
        self._bundle = None
        self._bundle_path = None
        # Every run begins with an empty record server, however it is made: nothing of the last
        # run stays for an agent to find (A13, R1-5). If it cannot be emptied, the run is not
        # made, and no bundle is left behind for it.
        clear = getattr(self.record_backend, "clear", None)
        if clear is not None:
            clear()
        for clean in self._clean_listeners:
            clean()
        # The resolved parameter set: every parameter after extension and override. Its hash,
        # with the seed, is the identity of the run.
        self._resolved, resolved_plain = self._resolve()
        provenance = Provenance(
            **{**provenance.__dict__, "resolved_parameters_hash": bundle_hash(resolved_plain)}
        )
        if self.runs_dir is not None:
            self._bundle = RunBundle.create(
                self.runs_dir / self._run_id, provenance, resolved_plain
            )
            provenance = self._bundle.provenance
            self._bundle_path = self._bundle.path
            self._write_layout(self._bundle.path)
            if snapshot is not None:
                # Kept with the run it started, so where the run began is never in doubt.
                self._bundle.write_snapshot(START, snapshot)
        self._provenance = provenance
        if snapshot is None:
            self._kernel = Kernel(
                seed, clock_settings=self._settings.clock, wall=wall, sink=self._bundle
            )
        else:
            self._kernel = Kernel.from_snapshot(
                snapshot,
                clock_settings=self._settings.clock,
                wall=wall,
                sink=self._bundle,
                seed=seed,
            )
        if self.run_list is not None:
            self.run_list.add(
                self._run_id,
                seed=seed,
                bundle_path=str(self._bundle.path) if self._bundle else "",
                parameters_hash=provenance.resolved_parameters_hash,
            )
        self.following, self.instants = None, None
        if self._settings.attachments:
            from .events import subject_of

            following, instants = Following(lambda e: subject_of(self, e)), Instants()
            for attachment in self._settings.attachments:
                follows = attachment.get("follows") or ()
                following.follow(f"declared:{attachment.get('label')}", follows)
            # Before the publisher: an agent may answer an event as soon as it is published, so
            # the engine must know the event's instant first. The other way round, 18 of 478
            # leases in the short sample trial on the stack were refused as "not yet published".
            self._kernel.recorder.subscribe(following.see)
            self._kernel.recorder.subscribe(instants.see)
            self.following, self.instants = following, instants
        for entry_listener in self._entry_listeners:
            self._kernel.recorder.subscribe(entry_listener)
        self._kernel.record_run_event("created", runId=self._run_id, seed=seed)
        self._world = self._build_world(self._kernel) if self._settings.selection else None
        if self._bundle is not None:
            self._write_identity(self._bundle.path, seed)
        clock = self._kernel.clock
        clock.add_settle_hook(self._on_settle)  # after the record writer's, added earlier
        for listener in self._clock_listeners:
            clock.add_listener(listener)
        clock.add_listener(self._on_clock_event)
        clock.add_timer_listener(self._on_timer)
        if self._settings.length_seconds is not None:
            clock.set_horizon(self._origin + self._settings.length_seconds)
        self._clock = clock
        return self._run_id

    def start(self) -> str:
        """Start the run, creating a default one first if none exists. ``SEEDING → RUNNING``."""
        with self._lock:
            if self._state is RunState.IDLE:
                self.create_run()
            self._move(RunState.RUNNING)
            assert self._clock is not None and self._run_id is not None
            self._note("started")
            self._clock.start()
            return self._run_id

    def pause(self) -> None:
        with self._lock:
            self._move(RunState.PAUSED)
            assert self._clock is not None
            self._note("paused")
            self._clock.pause()

    def resume(self) -> None:
        with self._lock:
            if self._state is not RunState.PAUSED:
                raise LifecycleError(f"cannot resume a run that is {self._state.value}")
            self._move(RunState.RUNNING)
            assert self._clock is not None
            self._note("resumed")
            self._clock.resume()

    def stop(self) -> None:
        with self._lock:
            self._move(RunState.STOPPED)
            clock = self._clock
        if clock is not None:
            clock.stop()
        self._note("stopped")
        self._finish_bundle(background=True)

    def reset(self) -> None:
        """Drop the run and return to ``IDLE``. Allowed from any state but ``IDLE``."""
        with self._lock:
            if not can_reset(self._state):
                raise LifecycleError("nothing to reset")
            clock, self._clock = self._clock, None
            run_id, self._run_id = self._run_id, None
            self._state = RunState.IDLE
        if clock is not None:
            clock.stop()
        self._finish_bundle(background=True)
        if self.run_list is not None and run_id is not None:
            self.run_list.set_state(run_id, "RESET")
        self._kernel = None
        self._world = None

    def set_quiet_speed(self, speed: float | None) -> None:
        """Change the pace between events; ``None`` or zero is "jump"."""
        with self._lock:
            clock = self._require_clock()
            quiet = speed if speed and speed > 0 else None
            clock.settings = ClockSettings(
                tail_seconds=clock.settings.tail_seconds,
                max_hold_seconds=clock.settings.max_hold_seconds,
                default_lease_ttl_seconds=clock.settings.default_lease_ttl_seconds,
                tail_after_publish=clock.settings.tail_after_publish,
                quiet_speed=quiet,
            )

    # ------------------------------------------------------- acting on the world

    def is_live(self) -> bool:
        """True while a run is running or paused: when a write can have an effect."""
        return self._kernel is not None and self._state in (RunState.RUNNING, RunState.PAUSED)

    def run_on_engine(self, action: Callable[[], Any], timeout: float = 30.0) -> None:
        """Run ``action`` on the engine thread at the current simulated time, and wait until
        the instant it ran in has settled — its record batch written and its events published.

        This is how anything from outside acts on the world: between events, never mid-event.
        """
        clock = self._require_clock()
        done = threading.Event()
        failure: list[BaseException] = []

        def run() -> None:
            try:
                action()
            except BaseException as exc:  # carried back to the caller's thread
                failure.append(exc)
            self._settled.append(done)

        clock.inject(run)
        if not done.wait(timeout):
            raise SettleTimeout("the engine did not settle in time")
        if failure:
            raise failure[0]

    def _flush_record(self, sim_time: float) -> bool:
        """Send the instant's record changes. Whether the clock then waits a tail: as always
        with nothing attached; with something attached, only if something followed was
        published (part 4, H79)."""
        assert self.record_writer is not None
        published = self.record_writer.flush(sim_time)
        following = self.following
        return published if following is None else following.take()

    def _on_settle(self, _sim_time: float) -> bool:
        """The last settle hook: tell whoever is waiting that the instant is settled."""
        waiting, self._settled = self._settled, []
        for event in waiting:
            event.set()
        return False

    # ---------------------------------------------------- work in flight, timers

    def start_work(
        self, work_id: str, ttl: float | None = None, *, after: int | None = None, actor: str = ""
    ) -> None:
        clock = self._require_clock()
        instants, kernel = self.instants, self._kernel
        # Which event this work answers (part 4, H79): late if the clock has left it. Only a
        # run with something attached keeps the instants; in any other run ``after`` is ignored,
        # so it stays exactly as it was (code review, finding 8).
        answer: dict[str, Any] | None = None
        if after is not None and instants is not None:
            when = instants.time_of(after)
            if when is None:
                raise ValueError(f"a lease names the event {after}, which is not yet published")
            answer = lease_entry(work_id, after, when, clock.now, ttl)
        clock.start_work(work_id, ttl)
        # Logged once the lease is taken, so a refused lease leaves no answer behind.
        if answer is not None and kernel is not None:
            kernel.recorder.record(LEASE_KIND, answer, visibility=Visibility.INTERNAL, actor=actor)

    def finish_work(self, work_id: str) -> bool:
        return self._require_clock().finish_work(work_id)

    def set_timer(self, at: float | datetime, topic: str, requester: str) -> dict[str, Any]:
        """Publish an event on ``topic`` when simulated time reaches ``at``."""
        clock = self._require_clock()
        if isinstance(at, datetime):
            at = (at - self._settings.start).total_seconds()
        timer_id = clock.wake_at(at, topic, requester)
        fires_at = max(at, clock.now)
        return {
            "timerId": timer_id,
            "firesAtSeconds": fires_at,
            "firesAt": self.sim_datetime(fires_at).isoformat(),
        }

    # ---------------------------------------------------------------- internals

    def _require_clock(self) -> KernelClock:
        clock = self._clock
        # Only a run made and not yet ended has a clock that will still fire (R1-18).
        if clock is None or self._state not in (
            RunState.SEEDING,
            RunState.RUNNING,
            RunState.PAUSED,
        ):
            raise LifecycleError(f"there is no active run (state {self._state.value})")
        return clock

    def _move(self, target: RunState) -> None:
        if not can_transition(self._state, target):
            raise LifecycleError(f"cannot go from {self._state.value} to {target.value}")
        self._state = target

    def _on_clock_event(self, event: ClockEvent) -> None:
        if event.kind == "horizon_reached":
            # Taken before the run is seen to be complete, so whoever waits for that finds it.
            self._snapshot_at_end()
            with self._lock:
                if can_transition(self._state, RunState.COMPLETED):
                    self._state = RunState.COMPLETED
            self._note("completed")
            self._finish_bundle(clock_still_running=True)
        elif event.kind == "failed":
            with self._lock:
                if can_transition(self._state, RunState.FAILED):
                    self._state = RunState.FAILED
            self.failure_reason = str(event.detail.get("reason") or "the run failed")
            if self._kernel is not None:
                self._kernel.record_run_event(
                    "failed", state=RunState.FAILED.value, reason=event.detail.get("reason")
                )
            if self.run_list is not None and self._run_id is not None:
                self.run_list.set_state(self._run_id, RunState.FAILED.value)
            self._finish_bundle()
        elif event.kind == "state_changed" and self._closing and self._bundle is not None:
            if event.detail.get("state") in ("finished", "stopped"):
                self._let_go(self._bundle)

    def _note(self, event: str) -> None:
        """Record a lifecycle event in the run log and the run list."""
        if self._kernel is not None:
            self._kernel.record_run_event(event, state=self._state.value)
        if self.run_list is not None and self._run_id is not None:
            self.run_list.set_state(self._run_id, self._state.value)

    def measures(self) -> dict[str, Any]:
        """Neutral measures of the current run so far: counts, times and durations."""
        return self._measurer()()

    def _measurer(self) -> Callable[[], dict[str, Any]]:
        """Measures of this run, to be taken later: everything they need is held now, so a reset
        meanwhile does not take it away (A3)."""
        world, kernel = self._world, self._kernel
        bundle, bundle_path = self._bundle, self._bundle_path
        extra, origin, initial = self._settings.extra_measures, self._origin, self._initial_truth

        def measure() -> dict[str, Any]:
            if world is None or kernel is None:
                return {}
            # Read one entry at a time, never the whole log at once: a long run's log is far
            # larger than anything the measures keep (H27).
            entries: Iterable[dict[str, Any]]
            if bundle is not None and bundle.path.is_dir():
                bundle.flush()
                entries = (e.to_dict() for e in bundle.log())
            elif bundle_path is not None:
                # The run has ended and its bundle is closed: the whole log is there. The
                # recorder keeps only its most recent entries in memory.
                entries = (e.to_dict() for e in RunBundle(bundle_path).log())
            else:
                entries = (e.to_dict() for e in kernel.recorder.tail(limit=10**9))
            return world.measures(entries, extra, start=origin, initial=initial)

        return measure

    def take_snapshot(self) -> dict[str, Any]:
        """The whole run as it stands, with what it was made from. For the engine thread."""
        kernel, provenance = self._kernel, self._provenance
        if kernel is None or provenance is None:
            raise LifecycleError("there is no run to take a snapshot of")
        made_from = provenance.to_dict()
        produced_by = made_from.pop("runId")
        made_from.pop("startedFrom", None)
        snapshot = kernel.snapshot()
        snapshot["provenance"] = made_from
        snapshot["calendar"] = {"start": self._settings.start.isoformat()}
        snapshot["producedBy"] = produced_by
        return snapshot

    def _snapshot_at_end(self) -> None:
        name = self._settings.snapshot_at_end
        if name is None:
            return
        try:
            snapshot = self.take_snapshot()
        except Exception as exc:  # the run still ends; that there is no snapshot is recorded
            if self._kernel is not None:
                self._kernel.record_run_event("snapshot_failed", reason=str(exc))
            return
        self.last_snapshot = snapshot
        if self._bundle is not None:
            self._bundle.write_snapshot(name, snapshot)
        if self._kernel is not None:
            self._kernel.record_run_event("snapshot_taken", name=name, hash=snapshot_hash(snapshot))

    def _finish_bundle(
        self, *, clock_still_running: bool = False, background: bool = False
    ) -> None:
        """Close the run's bundle: its measures, its log (and Parquet, once), and its finished
        view index. With ``background`` it is done on a thread of its own, so a stop or a reset
        answers at once however long the run was (A3); "no bundle" still means it is all done."""
        bundle = self._bundle
        if bundle is None:
            return
        with self._lock:
            # The first to finish a bundle owns it; a second finish (a reset after a stop)
            # does nothing, so two builders never share its index's working directory (R1-9).
            if bundle.path in self._finishing:
                return
            self._finishing.add(bundle.path)
        measure = self._measurer() if self._world is not None else None

        def work() -> None:
            if background:
                self._wait_for_calls()
            if measure is not None:
                try:
                    bundle.write_measures(measure())
                except Exception:  # a run's bundle must still close if measuring fails
                    bundle.write_measures({"error": "measures could not be computed"})
            bundle.close()
            if clock_still_running:
                # The clock writes that it has finished on its next turn; the bundle is let go,
                # and indexed, once that last entry is in (see _on_clock_event).
                self._closing = True
                return
            self._let_go(bundle)

        if background:
            self.start_thread(work, "wardsim-bundle-close")
        else:
            work()

    def run_spec(self) -> dict[str, Any]:
        """The effective run specification (part 3, §4.5): what the run is, as asked."""
        settings = self._settings
        disruptions: dict[str, str] = {}
        if settings.content_dir is not None:
            library = ContentLibrary(settings.content_dir)
            for name in settings.disruptions:
                script = library.disruption(name)
                disruptions[name] = bundle_hash(script.model_dump(mode="json"))
        started = settings.start + timedelta(seconds=self._origin)
        snapshot = settings.snapshot
        return effective_run_spec(
            packages=[p.to_dict() for p in settings.packages],
            parameters_hash=self._provenance.resolved_parameters_hash if self._provenance else "",
            plugins=dict(self._world.plugins.bound) if self._world else {},
            start=started.isoformat(),
            length=settings.length_seconds,
            warm_up=settings.warm_up,
            # A run from a named snapshot is what that snapshot was; one warmed up for itself is
            # what its own packages, parameters and seed make.
            snapshot_hash=(
                snapshot_hash(snapshot)
                if snapshot is not None and settings.warm_up is None
                else None
            ),
            disruptions=disruptions,
            attached=settings.attached,
            attach_options=settings.attach_options,
            clock=clock_spec(settings.clock) if settings.clock_in_spec else None,
        )

    def _write_identity(self, path: Path, seed: int) -> None:
        """``identity.json`` and ``opening.ndjson`` (part 3, H61), written when the run is made."""
        from wardsim_contracts.bundle import IDENTITY, OPENING, BundleIdentity, canonical

        from .build import build_identity

        spec = self.run_spec()
        snapshot = self._settings.snapshot
        lines = list(opening_entries(snapshot)) if snapshot is not None else []
        for number, point in enumerate(self._settings.opening_points, start=len(lines) + 1):
            lines.append({**point, "seq": number, "wallTime": 0.0, "cause": None})
        (path / OPENING).write_text("".join(canonical(e) + "\n" for e in lines))
        length = self._settings.length_seconds
        identity = BundleIdentity(
            run_id=self._run_id or "",
            build=build_identity(),
            run_spec_digest=bundle_hash(spec),
            seed=seed,
            run_spec=spec,
            mechanisms=self._world.mechanisms() if self._world is not None else (),
            attached=tuple(sorted(self._settings.attached)),
            measured_from=self._origin,
            measured_to=None if length is None else self._origin + length,
        )
        (path / IDENTITY).write_text(identity.model_dump_json(by_alias=True, indent=2))

    def _let_go(self, bundle: RunBundle) -> None:
        """Close the bundle for good, build its view index (H45), and let it go — in that order,
        so "no bundle" means "finished writing", index included."""
        bundle.close()
        try:
            seal_identity(bundle.path)
        except Exception:  # the log is the run; the digest can be taken again by `convert`
            logging.getLogger(__name__).exception("the simulation digest was not written")
        try:
            from wardsim_kernel.view import build as build_view

            build_view(bundle.path)  # rebuilt any time from the log: `wardsim run index`
        except Exception:  # the log is the run; an index that fails can be built later
            logging.getLogger(__name__).exception("the view index was not built")
        with self._lock:
            if self._bundle is bundle:  # not a newer run's, made meanwhile
                self._closing = False
                self._bundle = None

    def start_thread(self, target: Callable[[], None], name: str) -> None:
        """Start work behind an answer already given, on a thread :meth:`close` will join."""
        thread = threading.Thread(target=target, name=name, daemon=True)
        with self._lock:
            self._threads = [t for t in self._threads if t.is_alive()]
            self._threads.append(thread)
        thread.start()

    def close(self, timeout: float = 60.0) -> None:
        """End the host: wait for a run being made, stop the clock and wait for its thread, and
        wait for every thread the host started (a bundle's close among them) to end. What was in
        hand is not reset, and a host closed is not used again. Raises if a thread is still
        alive after ``timeout`` seconds."""
        deadline = time.monotonic() + timeout

        def join_all() -> list[threading.Thread]:
            with self._lock:
                threads = list(self._threads)
            for thread in threads:
                thread.join(max(0.0, deadline - time.monotonic()))
            return threads

        join_all()  # a run being made, a close under way
        clock = self._clock
        if clock is not None:
            clock.stop()
            clock.join(max(0.0, deadline - time.monotonic()))
        left = [t.name for t in join_all() if t.is_alive()]  # and a close the stop started
        if clock is not None and not clock.join(0.0):
            left.append("wardsim-clock")
        if left:
            raise LifecycleError(f"the host's threads did not end: {', '.join(left)}")

    @contextmanager
    def handling_call(self) -> Iterator[None]:
        """Hold a bundle's background close while a control call is handled and recorded
        (CHANGES_NEEDED 25.5): stopping a run starts its close, and the stop itself is written
        to the log only after the host has answered."""
        with self._calls:
            self._calls_in_flight += 1
        try:
            yield
        finally:
            with self._calls:
                self._calls_in_flight -= 1
                self._calls.notify_all()

    def _wait_for_calls(self) -> None:
        with self._calls:
            self._calls.wait_for(lambda: self._calls_in_flight == 0)

    def record_control(self, entry: dict[str, Any]) -> None:
        """Write a control-face call into the run log, with the identity that made it."""
        kernel = self._kernel
        if kernel is not None:
            kernel.recorder.record(
                EntryKind.CONTROL,
                {k: v for k, v in entry.items() if k not in ("simSeconds", "wallTime")},
                visibility=Visibility.INTERNAL,
                actor=str(entry.get("caller") or ""),
            )

    def log_tail(self, since: int = 0, limit: int = 5000) -> list[dict[str, Any]]:
        """Recent log entries, for the live events read path."""
        kernel = self._kernel
        return [e.to_dict() for e in kernel.recorder.tail(since, limit)] if kernel else []

    def _on_timer(self, topic: str, requester: str, sim_seconds: float) -> bool:
        when = self.sim_datetime(sim_seconds)
        if self._kernel is not None:
            # A timer firing is something its requester can observe: it goes on the event stream.
            self._kernel.recorder.record(
                EntryKind.TIMER,
                {"topic": topic, "requester": requester, "simTime": when.isoformat()},
                visibility=Visibility.OBSERVABLE,
                actor=requester,
            )
        for sink in self._timer_sinks:
            sink(topic, requester, sim_seconds, when)
        following = self.following
        return True if following is None else following.take()


def effective_run_spec(
    *,
    packages: list[dict[str, str]],
    parameters_hash: str,
    plugins: dict[str, str],
    start: str,
    length: float | None,
    warm_up: str | None,
    snapshot_hash: str | None,
    disruptions: dict[str, str],
    attached: Iterable[str],
    attach_options: dict[str, Any] | None = None,
    clock: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The effective run specification, in one form wherever it is worked out (part 3, §4.5).

    What the attached thing is told is part of it when anything is attached; a run with nothing
    attached has no such field, so its specification is what it always was."""
    attached = sorted(attached)
    spec: dict[str, Any] = {
        "packages": sorted(packages, key=lambda p: (p["kind"], p["id"])),
        "parameters": parameters_hash,
        "plugins": dict(sorted(plugins.items())),
        "start": start,
        "length": length,
        "warmUp": warm_up,
        "snapshot": snapshot_hash,
        "disruptions": dict(sorted(disruptions.items())),
        "attached": attached,
    }
    if attached and attach_options:
        spec["attachOptions"] = dict(sorted(attach_options.items()))
    if attached and clock:
        # Part 4, assumption n: how long the clock waits for what is attached changes what it
        # can do, so a test run's clock is part of what it is. Never when nothing is attached.
        spec["clock"] = dict(sorted(clock.items()))
    return spec


def clock_spec(settings: ClockSettings) -> dict[str, Any]:
    """The clock settings that are part of an attached run's identity: what the clock waits
    for. The quiet speed is pacing for a viewer, not what the run is."""
    return {
        "tailSeconds": settings.tail_seconds,
        "maxHoldSeconds": settings.max_hold_seconds,
        "defaultLeaseTtlSeconds": settings.default_lease_ttl_seconds,
        "tailAfterPublish": settings.tail_after_publish,
    }


def new_run_id() -> str:
    return f"run-{datetime.now(UTC):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"


def opening_entries(snapshot: dict[str, Any]) -> Iterable[dict[str, Any]]:
    """The opening state of a run from a snapshot, as log entries (part 3, H61): one ``create``
    of each entity that was in the truth when measuring began, in a stable order. A judge reads
    them as it reads the log, and needs nothing of the engine's model."""
    at = float(snapshot["simTime"])
    seq = 0
    entities: dict[str, list[dict[str, Any]]] = snapshot["truth"].get("entities", {})
    for kind in sorted(entities):
        for entity in entities[kind]:
            seq += 1
            yield {
                "seq": seq,
                "simTime": at,
                "wallTime": 0.0,
                "kind": "truth",
                "visibility": "internal",
                "actor": "opening",
                "cause": None,
                "payload": {
                    "change": "create",
                    "entityKind": kind,
                    "entityId": str(entity.get("id", "")),
                    "before": None,
                    "after": entity,
                },
            }


def seal_identity(path: Path) -> dict[str, Any]:
    """Write the simulation digest of a closed bundle into its ``identity.json``."""
    import json

    from wardsim_contracts.bundle import (
        IDENTITY,
        LOG,
        OPENING,
        read_entries,
        run_completed,
        simulation_digest,
    )

    clock: list[dict[str, Any]] = []

    def watched() -> Iterator[dict[str, Any]]:
        for entry in read_entries(path / LOG):
            if entry.get("kind") == "clock":
                clock.append(entry)
            yield entry

    digest, count = simulation_digest(read_entries(path / OPENING), watched())
    target = path / IDENTITY
    data: dict[str, Any] = json.loads(target.read_text())
    data.update({"simulationDigest": digest, "entries": count, "completed": run_completed(clock)})
    target.write_text(json.dumps(data, indent=2, sort_keys=True))
    return data


def default_record_backend() -> RecordBackend:
    """Where the record goes, from the environment.

    ``WARDSIM_RECORD_SERVER=none`` sends nothing: for a run with no agents, where nobody reads
    FHIR and the record lives in the run log. Otherwise a FHIR server if ``FHIR_BASE_URL`` is
    set, and memory if not.
    """
    if os.environ.get("WARDSIM_RECORD_SERVER", "").lower() == "none":
        return NoServerBackend()
    base_url = os.environ.get("FHIR_BASE_URL", "")
    if base_url:
        from wardsim_fhir.wipe import empty_the_server

        from wardsim_fhir import FHIRClient

        client = FHIRClient(base_url=base_url)
        return FhirServerBackend(client.upsert, lambda: empty_the_server(client))
    return MemoryBackend()


def default_runs_dir() -> Path:
    """Where the service writes run bundles: ``WARDSIM_RUNS_DIR``, else ``working/runs``."""
    return Path(os.environ.get("WARDSIM_RUNS_DIR", str(Path("working") / "runs")))


def wall_now() -> float:
    """Wall-clock seconds since the epoch; separate so tests can replace it."""
    return time.time()
