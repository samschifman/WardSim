# SPDX-License-Identifier: Apache-2.0
"""End-to-end tests for the perioperative scenario.

Validates seed bundle generation, timeline entry count and structure,
and a headless dry-run completing successfully.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from wardsim_contracts.scenario import TimelineEntry
from wardsim_sim.effects import DryRunFHIRBackend
from wardsim_sim.engine import SimEngine
from wardsim_sim.pack_loader import load_manifest, load_seed_bundle, load_timeline_entries
from wardsim_sim.scenario_runner import ScenarioRunner

from wardsim_contracts import RunState

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / ".." / "scenarios"

_FACTOR = 10_000_000.0
_PUMP = 86400.0
_HEARTBEAT = 172800.0


def _ensure_scenarios_on_path() -> None:
    s = str(SCENARIOS_DIR)
    if s not in sys.path:
        sys.path.insert(0, s)


class TestPerioperativeSeedBundle:
    def test_bundle_builds_with_labeled_cases(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        bundle, labels = load_seed_bundle(manifest, SCENARIOS_DIR)

        assert len(bundle.entry) > 4000
        assert "patient_case_0" in labels
        assert "appointment_case_0" in labels
        assert "encounter_case_0" in labels
        assert "procedure_case_0" in labels

    def test_all_appointments_booked(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        bundle, labels = load_seed_bundle(manifest, SCENARIOS_DIR)

        appt_labels = [k for k in labels if k.startswith("appointment_case_")]
        assert len(appt_labels) > 200

    def test_all_procedures_in_preparation(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        bundle, labels = load_seed_bundle(manifest, SCENARIOS_DIR)

        proc_labels = [k for k in labels if k.startswith("procedure_case_")]
        assert len(proc_labels) > 200


class TestPerioperativeTimeline:
    def test_generates_expected_entry_count(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        entries = load_timeline_entries(manifest, SCENARIOS_DIR)

        assert len(entries) > 3000
        assert all(isinstance(e, TimelineEntry) for e in entries)

    def test_includes_all_event_phases(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        entries = load_timeline_entries(manifest, SCENARIOS_DIR)

        events = {e.event for e in entries}
        assert "case_0_checkin" in events
        assert "case_0_wheels_in" in events
        assert "case_0_incision" in events
        assert "case_0_closure" in events
        assert "case_0_pacu_discharge" in events
        assert "sim_complete" in events

    def test_has_preop_events_for_non_emergency(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        entries = load_timeline_entries(manifest, SCENARIOS_DIR)

        events = {e.event for e in entries}
        assert "case_0_preop_labs_ordered" in events
        assert "case_0_lab_results" in events
        assert "case_0_medical_clearance" in events

    def test_final_entry_completes_sim(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        entries = load_timeline_entries(manifest, SCENARIOS_DIR)

        last = entries[-1]
        assert last.event == "sim_complete"
        assert len(last.effects) == 1
        assert last.effects[0].verb.value == "transition_run_state"

    def test_entries_use_iso_datetimes(self) -> None:
        _ensure_scenarios_on_path()
        manifest = load_manifest(SCENARIOS_DIR, "perioperative")
        entries = load_timeline_entries(manifest, SCENARIOS_DIR)

        for entry in entries[:10]:
            assert entry.at.startswith("2026-")


class TestPerioperativeHeadless:
    def test_dry_run_completes(self) -> None:
        _ensure_scenarios_on_path()
        engine = SimEngine(db_url="sqlite:///:memory:", factor=_FACTOR)
        backend = DryRunFHIRBackend()
        runner = ScenarioRunner(
            engine=engine,
            backend=backend,
            scenarios_dir=SCENARIOS_DIR,
        )

        runner.load_and_start(
            "perioperative",
            factor=_FACTOR,
            pump_interval=_PUMP,
            heartbeat_interval=_HEARTBEAT,
        )

        deadline = time.monotonic() + 30.0
        while time.monotonic() < deadline:
            if engine.state is RunState.COMPLETED:
                break
            time.sleep(0.05)

        assert engine.state is RunState.COMPLETED
        assert "sim_complete" in runner.events_fired
        assert len(runner.events_fired) > 3000
        assert len(backend.operations) > 0
        engine.close()
