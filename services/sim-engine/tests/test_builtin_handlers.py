# SPDX-License-Identifier: Apache-2.0
"""Tests for built-in command handlers using an in-memory fake backend."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from wardsim_sim.builtin_handlers import (
    _check_or_overlap,
    handle_swap_into_slot,
)
from wardsim_sim.effects import EffectContext, SearchParams


class FakeBackend:
    """Minimal FHIRBackend with canned resources and operation recording."""

    def __init__(self, resources: dict[str, dict[str, Any]] | None = None) -> None:
        self.resources = resources or {}
        self.updates: list[tuple[str, str, dict[str, Any]]] = []
        self.searches: list[tuple[str, SearchParams]] = []
        self.search_results: dict[str, list[dict[str, Any]]] = {}

    def create(self, resource_type: str, data: dict[str, Any]) -> dict[str, Any]:
        return {"resourceType": resource_type, "id": "new", **data}

    def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        key = f"{resource_type}/{resource_id}"
        if key not in self.resources:
            raise KeyError(key)
        return dict(self.resources[key])

    def update(
        self, resource_type: str, resource_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        self.updates.append((resource_type, resource_id, data))
        key = f"{resource_type}/{resource_id}"
        merged = {**self.resources.get(key, {}), **data}
        self.resources[key] = merged
        return {"resourceType": resource_type, "id": resource_id, **merged}

    def search(
        self, resource_type: str, params: SearchParams
    ) -> list[dict[str, Any]]:
        self.searches.append((resource_type, params))
        return self.search_results.get(resource_type, [])


def _context() -> EffectContext:
    return EffectContext(
        label_refs={},
        params={},
        run_id="run-1",
        sim_time=datetime(2026, 6, 10, 8, 0, tzinfo=UTC),
    )


class TestCheckOrOverlap:
    def test_date_range_uses_repeated_params(self) -> None:
        """FHIR date ranges must repeat the `date` key, not use `date:lt`."""
        backend = FakeBackend()
        _check_or_overlap(
            backend,
            "Location/5",
            datetime(2026, 6, 10, 9, 0, tzinfo=UTC),
            datetime(2026, 6, 10, 11, 0, tzinfo=UTC),
        )

        assert len(backend.searches) == 1
        _, params = backend.searches[0]
        assert isinstance(params, list)
        keys = [k for k, _ in params]
        assert keys.count("date") == 2
        assert ("date", "ge2026-06-10") in params
        assert ("date", "lt2026-06-11") in params

    def test_detects_conflict(self) -> None:
        backend = FakeBackend()
        backend.search_results["Appointment"] = [{
            "id": "77",
            "status": "booked",
            "start": "2026-06-10T09:30:00+00:00",
            "end": "2026-06-10T10:30:00+00:00",
            "participant": [
                {"actor": {"reference": "Location/5", "display": "OR Suite 5"}},
                {"actor": {"reference": "Patient/1", "display": "Pat One"}},
            ],
        }]
        conflict = _check_or_overlap(
            backend,
            "Location/5",
            datetime(2026, 6, 10, 9, 0, tzinfo=UTC),
            datetime(2026, 6, 10, 11, 0, tzinfo=UTC),
        )
        assert conflict is not None
        assert "OR Suite 5" in conflict


class TestSwapIntoSlot:
    def _backend(self, slot_status: str = "busy") -> FakeBackend:
        return FakeBackend({
            "Slot/50": {
                "resourceType": "Slot",
                "id": "50",
                "status": slot_status,
                "start": "2026-06-16T11:00:00+00:00",
                "end": "2026-06-16T14:00:00+00:00",
            },
            "Appointment/9": {
                "resourceType": "Appointment",
                "id": "9",
                "status": "waitlist",
                "start": "2026-06-16T08:00:00+00:00",
                "end": "2026-06-16T10:00:00+00:00",
                "participant": [
                    {"actor": {"reference": "Patient/1", "display": "Pat One"}},
                    {"actor": {"reference": "Location/5", "display": "OR Suite 5"}},
                ],
            },
        })

    def test_books_appointment_into_slot(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(
            backend, _context(), {"appointmentId": "9", "slotId": "50"}
        )

        assert result["status"] == "applied"
        appt_update = next(
            data for rt, rid, data in backend.updates
            if rt == "Appointment" and rid == "9"
        )
        assert appt_update["status"] == "booked"
        assert appt_update["start"] == "2026-06-16T11:00:00+00:00"
        assert appt_update["end"] == "2026-06-16T14:00:00+00:00"
        slot_update = next(
            data for rt, rid, data in backend.updates
            if rt == "Slot" and rid == "50"
        )
        assert slot_update["status"] == "busy"

    def test_rejects_missing_slot_id(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(backend, _context(), {"appointmentId": "9"})
        assert result["status"] == "rejected"
        assert "slotId" in result["reason"]

    def test_rejects_unknown_slot(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(
            backend, _context(), {"appointmentId": "9", "slotId": "404"}
        )
        assert result["status"] == "rejected"

    def test_rejects_blocked_slot(self) -> None:
        backend = self._backend(slot_status="busy-unavailable")
        result = handle_swap_into_slot(
            backend, _context(), {"appointmentId": "9", "slotId": "50"}
        )
        assert result["status"] == "rejected"
        assert "busy-unavailable" in result["reason"]
