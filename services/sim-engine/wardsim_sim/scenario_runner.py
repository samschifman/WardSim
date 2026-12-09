# SPDX-License-Identifier: Apache-2.0
"""Scenario runner — orchestrates engine, effects, and FHIR for headless runs.

Ties together pack loading, FHIR seeding, timeline scheduling, and command
dispatch into a single lifecycle. Implements the external-command pattern
(ARCHITECTURE §12): thread-safe command queue, SimPy command-pump, heartbeat.
"""

from __future__ import annotations

import importlib
import logging
import queue
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from wardsim_contracts.events import CausedBy, CausedByKind, EventType
from wardsim_contracts.scenario import BranchSpec, EffectVerb, ScenarioManifest, TimelineEntry

from wardsim_contracts import RunState

from .effects import (
    EffectContext,
    EffectResult,
    FHIRBackend,
    LiveFHIRBackend,
    apply_effects,
)
from .engine import SimEngine
from .event_mapping import effect_to_event_type
from .metrics_computer import MetricsComputer
from .pack_loader import (
    load_manifest,
    load_seed_bundle,
    load_timeline_entries,
    resolve_label_refs,
    resolve_params,
)
from .persistence import CommandRow, RunScorecardRow, new_command_id, save_scorecard
from .state_machine import IllegalTransitionError
from .timeline import compute_sim_start, resolve_timeline

logger = logging.getLogger(__name__)

DEFAULT_PUMP_INTERVAL = 1.0
DEFAULT_HEARTBEAT_INTERVAL = 5.0


class ScenarioRunner:
    """Orchestrate a full headless scenario run.

    Wraps a :class:`SimEngine` with scenario-specific lifecycle: pack loading,
    FHIR seeding, timeline scheduling, and the external-command pattern
    (thread-safe queue + SimPy command-pump + heartbeat).
    """

    def __init__(
        self,
        *,
        engine: SimEngine,
        backend: FHIRBackend,
        scenarios_dir: Path,
    ) -> None:
        self._engine = engine
        self._backend = backend
        self._scenarios_dir = scenarios_dir

        self._command_queue: queue.Queue[tuple[str, str, dict[str, Any]]] = queue.Queue()
        # Apply-time command outcomes for synchronous waiters (NATS
        # request/reply): cmd_id -> threading.Event / result dict, guarded
        # by _result_lock. Entries are removed by wait_for_result().
        self._result_lock = threading.Lock()
        self._result_events: dict[str, threading.Event] = {}
        self._command_results: dict[str, dict[str, Any]] = {}
        self._manifest: ScenarioManifest | None = None
        self._label_refs: dict[str, str] = {}
        self._params: dict[str, Any] = {}
        self._branches: dict[str, BranchSpec] = {}
        self._events_fired: list[str] = []
        self._active_flags: set[str] = set()
        self._cancelled_refs: set[str] = set()
        self._metrics = MetricsComputer()

    @property
    def engine(self) -> SimEngine:
        return self._engine

    @property
    def manifest(self) -> ScenarioManifest | None:
        return self._manifest

    @property
    def label_refs(self) -> dict[str, str]:
        return dict(self._label_refs)

    @property
    def params(self) -> dict[str, Any]:
        return dict(self._params)

    @property
    def events_fired(self) -> list[str]:
        return list(self._events_fired)

    @property
    def metrics(self) -> MetricsComputer:
        return self._metrics

    def reset(self) -> None:
        """Clear scenario state so a fresh scenario can be loaded."""
        with self._result_lock:
            self._result_events.clear()
            self._command_results.clear()
        self._manifest = None
        self._label_refs = {}
        self._params = {}
        self._branches = {}
        self._events_fired = []
        self._active_flags = set()
        self._cancelled_refs = set()
        self._metrics = MetricsComputer()

    def load_and_start(
        self,
        pack_id: str,
        overrides: dict[str, Any] | None = None,
        *,
        fhir_client: Any = None,
        rng_seed: int | None = None,
        factor: float | None = None,
        pump_interval: float = DEFAULT_PUMP_INTERVAL,
        heartbeat_interval: float = DEFAULT_HEARTBEAT_INTERVAL,
    ) -> str:
        """Load a scenario pack, seed FHIR, schedule timeline, and start.

        If *fhir_client* is provided (a :class:`wardsim_fhir.FHIRClient`),
        the seed bundle is POSTed to FHIR and label refs are resolved from
        server-assigned IDs. Otherwise, synthetic label refs are used
        (suitable for dry-run / testing).

        Returns the run ID.
        """
        # Refuse before any side effects: seeding wipes FHIR, which must not
        # happen while another run is live (IDLE -> SEEDING is the only legal
        # entry transition; see wardsim_contracts.run_state).
        if self._engine.state is not RunState.IDLE:
            raise IllegalTransitionError(self._engine.state, RunState.SEEDING)

        self._events_fired = []
        self._active_flags = set()
        self._cancelled_refs = set()
        self._metrics = MetricsComputer()

        manifest = load_manifest(self._scenarios_dir, pack_id)
        self._manifest = manifest
        params = resolve_params(manifest, overrides)
        self._params = params

        bundle, labels = load_seed_bundle(manifest, self._scenarios_dir)

        if fhir_client is None and isinstance(self._backend, LiveFHIRBackend):
            fhir_client = self._backend._client  # noqa: SLF001

        if fhir_client is not None:
            from wardsim_fhir.seed_loader import load_seed

            from wardsim_fhir import wipe_all

            wipe_all(fhir_client)
            urn_to_server = load_seed(fhir_client, bundle)
            self._label_refs = resolve_label_refs(labels, urn_to_server)
        else:
            self._label_refs = {label: f"Resource/{label}" for label in labels}

        self._branches = {b.on_command: b for b in manifest.branches}

        self._metrics.initialize(backend=self._backend)

        anchor_dt = _parse_datetime(params[manifest.anchor])
        all_entries = list(manifest.timeline)
        all_entries.extend(load_timeline_entries(manifest, self._scenarios_dir))
        resolved = resolve_timeline(all_entries, params, anchor_dt)
        sim_start = compute_sim_start(resolved)

        run_id = self._engine.start(
            scenario_id=pack_id,
            params=params,
            rng_seed=rng_seed,
            factor=factor,
            initial_time=sim_start.timestamp(),
        )

        clock = self._engine.clock
        assert clock is not None

        for event_dt, entry in resolved:
            delay = (event_dt - sim_start).total_seconds()
            clock.schedule(delay, _make_timeline_callback(self, entry, event_dt))

        self._pump_interval = pump_interval
        self._heartbeat_interval = heartbeat_interval
        clock.schedule(pump_interval, _make_pump_callback(self))
        clock.schedule(heartbeat_interval, _make_heartbeat_callback(self))

        return run_id

    def inject_command(self, name: str, body: dict[str, Any]) -> str:
        """Submit a command for processing. Thread-safe.

        Returns the command ID. Schedules an immediate pump tick so the
        command is processed at the next sim clock advance.
        """
        cmd_id = new_command_id()
        with self._result_lock:
            self._result_events[cmd_id] = threading.Event()
        self._command_queue.put((cmd_id, name, body))
        clock = self._engine.clock
        if clock is not None:
            clock.schedule(0.001, _make_pump_callback(self))
        return cmd_id

    def wait_for_result(self, cmd_id: str, timeout: float = 8.0) -> dict[str, Any] | None:
        """Block until the command's apply-time outcome is known.

        Returns the result dict ({"status": "applied"|"rejected", ...}) or
        ``None`` on timeout (command still queued — e.g. the sim is paused).
        Thread-safe; intended for the NATS request/reply path so agents get
        the authoritative outcome instead of an optimistic acceptance.
        """
        with self._result_lock:
            event = self._result_events.get(cmd_id)
        if event is None:
            return None
        event.wait(timeout)
        with self._result_lock:
            self._result_events.pop(cmd_id, None)
            return self._command_results.pop(cmd_id, None)

    _MAX_PENDING_RESULTS = 256

    def _set_result(self, cmd_id: str, result: dict[str, Any]) -> None:
        """Record a command outcome and release any synchronous waiter."""
        with self._result_lock:
            event = self._result_events.get(cmd_id)
            if event is None:
                return  # waiter already timed out and cleaned up
            self._command_results[cmd_id] = result
            event.set()
            # Callers that never wait (in-process CLI) would otherwise leak
            # entries; evict oldest beyond a small cap (dicts are
            # insertion-ordered).
            while len(self._command_results) > self._MAX_PENDING_RESULTS:
                oldest = next(iter(self._command_results))
                self._command_results.pop(oldest, None)
                self._result_events.pop(oldest, None)

    def _fire_timeline(self, entry: TimelineEntry, event_dt: datetime) -> None:
        """Apply a timeline entry's effects and emit domain events."""
        if self._engine.state in (RunState.COMPLETED, RunState.STOPPED):
            return

        if entry.condition:
            # Process pending agent commands so flag state is current
            # before evaluating the condition.
            self._drain_command_queue()

        if entry.condition and not self._evaluate_condition(entry.condition):
            logger.info(
                "Skipping timeline event %s (condition %r not met)",
                entry.event,
                entry.condition,
            )
            return

        self._events_fired.append(entry.event)
        context = self._build_context(event_dt)
        caused_by = CausedBy(kind=CausedByKind.TIMELINE, event=entry.event)

        try:
            results = apply_effects(self._backend, entry.effects, context)
        except Exception:
            logger.exception("Failed to apply effects for timeline event %s", entry.event)
            return
        self._capture_runtime_refs(results)
        self._emit_effect_events(results, caused_by, sim_time=event_dt)
        self._handle_transition_signals(results)

    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate a guard condition on a timeline entry.

        Supports ``&&`` for conjunctions:
        ``flag_inactive:X && appointment_active:@appt_1``
        """
        if "&&" in condition:
            return all(self._evaluate_single(c.strip()) for c in condition.split("&&"))
        return self._evaluate_single(condition)

    def _evaluate_single(self, condition: str) -> bool:
        """Evaluate one atomic condition term."""
        if condition.startswith("flag_active:"):
            code = condition[len("flag_active:") :]
            return code in self._active_flags
        if condition.startswith("flag_inactive:"):
            code = condition[len("flag_inactive:") :]
            return code not in self._active_flags
        if condition.startswith("appointment_active:"):
            label = condition[len("appointment_active:") :]
            ref = self._label_refs.get(label, label)
            return ref not in self._cancelled_refs
        logger.warning("Unknown condition format: %r — allowing event", condition)
        return True

    def _drain_command_queue(self) -> None:
        """Process all queued commands. Called on the SimPy thread."""
        while True:
            try:
                cmd_id, name, body = self._command_queue.get_nowait()
            except queue.Empty:
                break

            if self._engine.state in (RunState.COMPLETED, RunState.STOPPED):
                self._reject_late_command(cmd_id, name, body)
                continue

            try:
                self._process_command(cmd_id, name, body)
            except Exception as exc:
                logger.exception("Failed to process command %s (%s)", name, cmd_id)
                self._set_result(
                    cmd_id,
                    {
                        "status": "rejected",
                        "reason": f"{type(exc).__name__}: {exc}",
                    },
                )

    def _reject_late_command(self, cmd_id: str, name: str, body: dict[str, Any]) -> None:
        """Reject a command that arrived after the run ended."""
        caused_by = CausedBy(kind=CausedByKind.COMMAND, command_id=cmd_id)
        reason = f"Run already {self._engine.state.value}"
        cmd_row = CommandRow(
            id=cmd_id,
            run_id=self._engine.run_id or "",
            name=name,
            body=body,
            status="rejected",
            rejection_reason=reason,
            submitted_at=datetime.now(UTC),
            applied_at=datetime.now(UTC),
        )
        self._engine.save_command(cmd_row)
        self._engine.emit_event(
            EventType.COMMAND_REJECTED,
            {"commandId": cmd_id, "reason": reason},
            caused_by,
        )
        self._set_result(cmd_id, {"status": "rejected", "reason": reason})

    def _process_command(self, cmd_id: str, name: str, body: dict[str, Any]) -> None:
        branch = self._branches.get(name)
        caused_by = CausedBy(kind=CausedByKind.COMMAND, command_id=cmd_id)
        now = datetime.now(UTC)
        sim_dt = self._current_sim_datetime()

        cmd_row = CommandRow(
            id=cmd_id,
            run_id=self._engine.run_id or "",
            name=name,
            body=body,
            status="accepted",
            submitted_at=now,
        )
        self._engine.save_command(cmd_row)

        self._engine.emit_event(
            EventType.COMMAND_ACCEPTED,
            {"commandId": cmd_id, "name": name},
            caused_by,
        )

        if branch is None:
            cmd_row.status = "rejected"
            cmd_row.rejection_reason = f"Unknown command: {name!r}"
            cmd_row.applied_at = datetime.now(UTC)
            self._engine.update_command(cmd_row)
            self._engine.emit_event(
                EventType.COMMAND_REJECTED,
                {"commandId": cmd_id, "reason": cmd_row.rejection_reason},
                caused_by,
            )
            self._set_result(
                cmd_id,
                {"status": "rejected", "reason": cmd_row.rejection_reason},
            )
            return

        context = self._build_context(sim_dt)

        if branch.handler:
            handler_fn = _import_handler(branch.handler)
            try:
                result = handler_fn(self._backend, context, body)
            except Exception as exc:
                logger.exception("Handler %s failed", branch.handler)
                result = {
                    "status": "rejected",
                    "reason": f"{type(exc).__name__}: {exc}",
                }
            if result.get("status") == "rejected":
                cmd_row.status = "rejected"
                cmd_row.rejection_reason = result.get("reason", "rejected by handler")
                cmd_row.applied_at = datetime.now(UTC)
                self._engine.update_command(cmd_row)
                self._engine.emit_event(
                    EventType.COMMAND_REJECTED,
                    {"commandId": cmd_id, "reason": cmd_row.rejection_reason},
                    caused_by,
                )
                self._set_result(
                    cmd_id,
                    {
                        "status": "rejected",
                        "reason": cmd_row.rejection_reason,
                    },
                )
                return

            cmd_row.status = "applied"
            cmd_row.applied_at = datetime.now(UTC)
            self._engine.update_command(cmd_row)
            effect_results = _handler_result_to_effect_results(result)
            payload = {
                k: v for k, v in result.items() if k not in ("effect_results", "schedule_events")
            }
            self._engine.emit_event(
                EventType.COMMAND_APPLIED,
                {"commandId": cmd_id, "result": payload},
                caused_by,
            )
            self._capture_runtime_refs(effect_results)
            self._emit_effect_events(effect_results, caused_by, sim_time=sim_dt)
            self._handle_transition_signals(effect_results)
            self._schedule_dynamic_events(result.get("schedule_events"))
            if self._metrics.on_command_result(name, result, body):
                self._engine.emit_event(
                    EventType.METRICS_UPDATED,
                    self._metrics.snapshot.model_dump(
                        mode="json",
                        by_alias=True,
                    ),
                    caused_by,
                )
            self._set_result(cmd_id, payload)
            return

        results = apply_effects(self._backend, branch.effects, context)
        cmd_row.status = "applied"
        cmd_row.applied_at = datetime.now(UTC)
        self._engine.update_command(cmd_row)
        self._engine.emit_event(
            EventType.COMMAND_APPLIED,
            {"commandId": cmd_id, "effects_applied": len(results)},
            caused_by,
        )
        self._capture_runtime_refs(results)
        self._emit_effect_events(results, caused_by, sim_time=sim_dt)
        self._handle_transition_signals(results)
        self._set_result(cmd_id, {"status": "applied", "effects_applied": len(results)})

    def _build_context(self, sim_dt: datetime) -> EffectContext:
        return EffectContext(
            label_refs=self._label_refs,
            params=self._params,
            run_id=self._engine.run_id or "",
            sim_time=sim_dt,
        )

    def _current_sim_datetime(self) -> datetime:
        clock = self._engine.clock
        if clock is None:
            return datetime.now(UTC)
        return datetime.fromtimestamp(clock.now, tz=UTC)

    def _capture_runtime_refs(self, results: list[EffectResult]) -> None:
        """Register runtime-created resources as label refs.

        When effects create resources (e.g. raise_flag), capture the
        server-assigned ID so handlers can resolve it via ``@label``
        without requiring the client to supply an opaque FHIR ID.
        """
        for r in results:
            resource_type = r.result.get("resourceType")
            resource_id = r.result.get("id")
            if not resource_type or not resource_id:
                continue
            ref = f"{resource_type}/{resource_id}"
            if r.verb == EffectVerb.RAISE_FLAG.value:
                code = r.params.get("code", "flag")
                self._label_refs[f"flag_{code}"] = ref
                self._active_flags.add(code)
            elif r.verb == EffectVerb.CLEAR_FLAG.value:
                flag_ref = r.params.get("ref", "")
                for key, val in list(self._label_refs.items()):
                    if key.startswith("flag_") and val == flag_ref:
                        self._active_flags.discard(key[len("flag_") :])
            elif r.verb == EffectVerb.SET_APPOINTMENT_STATUS.value:
                if r.params.get("status") == "cancelled":
                    self._cancelled_refs.add(ref)
            elif r.verb == EffectVerb.OPEN_TASK.value:
                self._label_refs.setdefault("active_task", ref)
            elif r.verb == EffectVerb.CREATE_RESOURCE.value:
                rt = resource_type.lower()
                self._label_refs.setdefault(f"created_{rt}", ref)

    def _emit_effect_events(
        self,
        results: list[EffectResult],
        caused_by: CausedBy,
        sim_time: datetime | None = None,
    ) -> None:
        for r in results:
            event_type = effect_to_event_type(r.verb, r.params)
            if event_type is not None:
                self._engine.emit_event(event_type, r.result, caused_by)
            changed = False
            if sim_time is not None:
                changed = self._metrics.on_effect_with_time(
                    r.verb,
                    r.params,
                    sim_time,
                )
            else:
                changed = self._metrics.on_effect(r.verb, r.params)
            if changed:
                self._engine.emit_event(
                    EventType.METRICS_UPDATED,
                    self._metrics.snapshot.model_dump(mode="json", by_alias=True),
                    caused_by,
                )

    def _handle_transition_signals(self, results: list[EffectResult]) -> None:
        for r in results:
            if r.verb == EffectVerb.TRANSITION_RUN_STATE.value:
                target = r.result.get("target")
                if target == "completed":
                    self._complete_from_callback()
                    return

    def _schedule_dynamic_events(self, events: list[dict[str, Any]] | None) -> None:
        """Schedule handler-provided timeline events on the clock."""
        if not events:
            return
        clock = self._engine.clock
        if clock is None:
            return
        for evt_dict in events:
            entry = TimelineEntry(**evt_dict)
            event_dt = _parse_datetime(evt_dict["at"])
            delay = event_dt.timestamp() - clock.now
            if delay < 0:
                delay = 0.001
            clock.schedule(delay, _make_timeline_callback(self, entry, event_dt))

    def _save_scorecard(self) -> None:
        """Persist a RunScorecard at the end of a completed run."""
        run_id = self._engine.run_id
        if not run_id:
            return
        snapshot = self._metrics.snapshot
        if snapshot.run_score is None:
            return
        scenario_id = ""
        if self._manifest:
            scenario_id = self._manifest.id
        scorecard_data = {
            "runId": run_id,
            "scenarioId": scenario_id,
            "completedAt": datetime.now(UTC).isoformat(),
            "runScore": snapshot.run_score,
            "finalMetrics": snapshot.model_dump(mode="json", by_alias=True),
        }
        row = RunScorecardRow(
            run_id=run_id,
            scenario_id=scenario_id,
            completed_at=datetime.now(UTC),
            run_score=snapshot.run_score,
            scorecard_json=scorecard_data,
        )
        try:
            with self._engine._db_lock:  # noqa: SLF001
                save_scorecard(self._engine._session, row)  # noqa: SLF001
        except Exception:
            logger.exception("Failed to save run scorecard")

    def _complete_from_callback(self) -> None:
        """Transition to COMPLETED without blocking the clock thread.

        ``engine.complete()`` calls ``clock.stop()`` which joins the clock
        thread. When called from a SimPy callback (which runs ON that thread),
        joining would deadlock. Instead, signal the clock to stop and
        transition the state machine directly.
        """
        self._engine._state_machine.transition(RunState.COMPLETED)  # noqa: SLF001
        if self._engine.clock:
            self._engine.clock._stop_requested.set()  # noqa: SLF001
            self._engine.clock._paused.clear()  # noqa: SLF001
        self._engine._persist_run_state()  # noqa: SLF001
        self._save_scorecard()


def _make_timeline_callback(
    runner: ScenarioRunner, entry: TimelineEntry, event_dt: datetime
) -> Any:
    def callback() -> None:
        runner._fire_timeline(entry, event_dt)  # noqa: SLF001

    return callback


def _effective_interval(base_interval: float, factor: float) -> float:
    """Scale a sim-time interval so it fires at a consistent wall-clock rate.

    At high factors the base interval is too small in sim-time, causing
    thousands of events per real second.  We ensure at least ``factor * 0.1``
    sim-seconds between fires (~10 Hz wall-clock).
    """
    return max(base_interval, factor * 0.1)


def _make_pump_callback(runner: ScenarioRunner) -> Any:
    def callback() -> None:
        runner._drain_command_queue()  # noqa: SLF001
        if runner.engine.state not in (RunState.COMPLETED, RunState.STOPPED):
            clock = runner.engine.clock
            if clock is not None:
                interval = _effective_interval(runner._pump_interval, clock.factor)  # noqa: SLF001
                clock.schedule(interval, _make_pump_callback(runner))

    return callback


def _make_heartbeat_callback(runner: ScenarioRunner) -> Any:
    def callback() -> None:
        if runner.engine.state not in (RunState.COMPLETED, RunState.STOPPED):
            clock = runner.engine.clock
            if clock is not None:
                interval = _effective_interval(runner._heartbeat_interval, clock.factor)  # noqa: SLF001
                clock.schedule(interval, _make_heartbeat_callback(runner))

    return callback


def _import_handler(spec: str) -> Any:
    """Import a handler callable from a spec string.

    Supports two forms:
    - ``builtin:function_name`` — loads from ``wardsim_sim.builtin_handlers``
    - ``module.path:function_name`` — loads from an external module
    """
    if spec.startswith("builtin:"):
        func_name = spec[len("builtin:") :]
        from . import builtin_handlers

        func = getattr(builtin_handlers, func_name, None)
        if func is None:
            raise ValueError(f"Built-in handler {func_name!r} not found")
        return func

    module_path, _, func_name = spec.rpartition(":")
    if not module_path or not func_name:
        raise ValueError(f"Invalid handler spec {spec!r}: expected 'module.path:function_name'")
    mod = importlib.import_module(module_path)
    func = getattr(mod, func_name, None)
    if func is None:
        raise ValueError(f"Handler {func_name!r} not found in {module_path!r}")
    return func


def _handler_result_to_effect_results(result: dict[str, Any]) -> list[EffectResult]:
    """Extract effect results from a handler return dict.

    Handlers apply effects internally via ``apply_effects()`` and should
    return the ``EffectResult`` list under ``effect_results`` so the runner
    can emit domain events and update metrics. Falls back to synthesizing
    a transition signal from the ``transition`` key for backwards compat.
    """
    if result.get("status") == "applied" and "effect_results" in result:
        return list(result["effect_results"])

    results: list[EffectResult] = []
    if result.get("status") == "applied" and "transition" in result:
        results.append(
            EffectResult(
                verb=EffectVerb.TRANSITION_RUN_STATE.value,
                result={"signal": "transition_run_state", "target": result["transition"]},
            )
        )
    return results


def _parse_datetime(value: Any) -> datetime:
    """Parse a datetime string or return as-is.

    Preserves an explicit UTC offset; only naive values are assumed UTC.
    """
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        value = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    raise ValueError(f"Cannot parse as datetime: {value!r}")
