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
    """In-memory FHIRBackend: stores writes, reflects them in searches.

    Unlike a cached HAPI search, ``search()`` always sees the latest writes
    (canned ``search_results`` take precedence per resource type when set).
    """

    def __init__(self, resources: dict[str, dict[str, Any]] | None = None) -> None:
        self.resources = resources or {}
        self.updates: list[tuple[str, str, dict[str, Any]]] = []
        self.searches: list[tuple[str, SearchParams]] = []
        self.search_results: dict[str, list[dict[str, Any]]] = {}
        self._counter = 0

    def create(self, resource_type: str, data: dict[str, Any]) -> dict[str, Any]:
        self._counter += 1
        rid = f"new-{self._counter}"
        resource = {"resourceType": resource_type, "id": rid, **data}
        self.resources[f"{resource_type}/{rid}"] = resource
        return dict(resource)

    def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        key = f"{resource_type}/{resource_id}"
        if key not in self.resources:
            raise KeyError(key)
        return dict(self.resources[key])

    def update(self, resource_type: str, resource_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self.updates.append((resource_type, resource_id, data))
        key = f"{resource_type}/{resource_id}"
        merged = {**self.resources.get(key, {}), **data}
        self.resources[key] = merged
        return {"resourceType": resource_type, "id": resource_id, **merged}

    def search(self, resource_type: str, params: SearchParams) -> list[dict[str, Any]]:
        self.searches.append((resource_type, params))
        if resource_type in self.search_results:
            return self.search_results[resource_type]
        prefix = f"{resource_type}/"
        return [dict(r) for k, r in self.resources.items() if k.startswith(prefix)]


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
        backend.search_results["Appointment"] = [
            {
                "id": "77",
                "status": "booked",
                "start": "2026-06-10T09:30:00+00:00",
                "end": "2026-06-10T10:30:00+00:00",
                "participant": [
                    {"actor": {"reference": "Location/5", "display": "OR Suite 5"}},
                    {"actor": {"reference": "Patient/1", "display": "Pat One"}},
                ],
            }
        ]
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
        return FakeBackend(
            {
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
            }
        )

    def test_books_appointment_into_slot(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(backend, _context(), {"appointmentId": "9", "slotId": "50"})

        assert result["status"] == "applied"
        appt_update = next(
            data for rt, rid, data in backend.updates if rt == "Appointment" and rid == "9"
        )
        assert appt_update["status"] == "booked"
        assert appt_update["start"] == "2026-06-16T11:00:00+00:00"
        assert appt_update["end"] == "2026-06-16T14:00:00+00:00"
        slot_update = next(
            data for rt, rid, data in backend.updates if rt == "Slot" and rid == "50"
        )
        assert slot_update["status"] == "busy"

    def test_rejects_missing_slot_id(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(backend, _context(), {"appointmentId": "9"})
        assert result["status"] == "rejected"
        assert "slotId" in result["reason"]

    def test_rejects_unknown_slot(self) -> None:
        backend = self._backend()
        result = handle_swap_into_slot(backend, _context(), {"appointmentId": "9", "slotId": "404"})
        assert result["status"] == "rejected"

    def test_rejects_blocked_slot(self) -> None:
        backend = self._backend(slot_status="busy-unavailable")
        result = handle_swap_into_slot(backend, _context(), {"appointmentId": "9", "slotId": "50"})
        assert result["status"] == "rejected"
        assert "busy-unavailable" in result["reason"]


class TestRescheduleEventEcho:
    """A reschedule must not echo back as an appointment.cancelled event."""

    def _backend(self) -> FakeBackend:
        return FakeBackend(
            {
                "Appointment/100": {
                    "resourceType": "Appointment",
                    "id": "100",
                    "status": "booked",
                    "start": "2026-06-10T11:30:00+00:00",
                    "end": "2026-06-10T13:30:00+00:00",
                    "serviceType": [{"text": "Laparoscopic Cholecystectomy"}],
                    "participant": [
                        {"actor": {"reference": "Patient/1", "display": "Patricia Adams"}},
                        {"actor": {"reference": "Location/5", "display": "OR Suite 5"}},
                    ],
                },
            }
        )

    def _event_types(self, result: dict[str, Any]) -> list[Any]:
        from wardsim_sim.event_mapping import effect_to_event_type

        return [effect_to_event_type(r.verb, r.params) for r in result["effect_results"]]

    def test_reschedule_emits_rescheduled_not_cancelled(self) -> None:
        from wardsim_contracts.events import EventType
        from wardsim_sim.builtin_handlers import handle_reschedule_appointment

        backend = self._backend()
        result = handle_reschedule_appointment(
            backend,
            _context(),
            {"appointmentId": "100", "newStart": "2026-06-11T09:00:00+00:00"},
        )

        assert result["status"] == "applied"
        event_types = self._event_types(result)
        assert EventType.APPOINTMENT_CANCELLED not in event_types
        assert event_types.count(EventType.APPOINTMENT_RESCHEDULED) == 1

    def test_rescheduled_event_payload_carries_both_sides(self) -> None:
        from wardsim_contracts.events import EventType
        from wardsim_sim.builtin_handlers import handle_reschedule_appointment
        from wardsim_sim.event_mapping import effect_to_event_type

        backend = self._backend()
        result = handle_reschedule_appointment(
            backend,
            _context(),
            {"appointmentId": "100", "newStart": "2026-06-11T09:00:00+00:00"},
        )

        rescheduled = next(
            r
            for r in result["effect_results"]
            if effect_to_event_type(r.verb, r.params) == EventType.APPOINTMENT_RESCHEDULED
        )
        assert rescheduled.result["original"] == "Appointment/100"
        assert rescheduled.result["newAppointment"].startswith("Appointment/")
        assert rescheduled.result["newAppointment"] != "Appointment/100"
        assert rescheduled.result["newStart"] == "2026-06-11T09:00:00+00:00"
        assert rescheduled.result["reason"] == "rescheduled"

    def test_reschedule_sets_fhir_cancelation_reason(self) -> None:
        from wardsim_sim.builtin_handlers import handle_reschedule_appointment

        backend = self._backend()
        handle_reschedule_appointment(
            backend,
            _context(),
            {"appointmentId": "100", "newStart": "2026-06-11T09:00:00+00:00"},
        )

        cancel_write = next(
            data for rt, rid, data in backend.updates if rt == "Appointment" and rid == "100"
        )
        assert cancel_write["status"] == "cancelled"
        assert cancel_write["cancelationReason"] == {"text": "Rescheduled"}

    def test_plain_cancellation_still_emits_cancelled(self) -> None:
        from wardsim_contracts.events import EventType
        from wardsim_sim.builtin_handlers import handle_cancel_appointment

        backend = self._backend()
        result = handle_cancel_appointment(
            backend,
            _context(),
            {"appointmentId": "100", "reason": "No replacement available"},
        )

        assert result["status"] == "applied"
        event_types = self._event_types(result)
        assert EventType.APPOINTMENT_CANCELLED in event_types
        assert EventType.APPOINTMENT_RESCHEDULED not in event_types


class TestDoubleBookingRejected:
    """Regression for a soak-run double-booking.

    Two back-to-back reschedules into the same OR and overlapping window:
    the second must be rejected by _check_or_overlap. The backend here
    always reflects the first write (the HAPI search-cache bypass that
    guarantees this against a live server is covered by the
    Cache-Control header tests in wardsim_fhir).
    """

    def _backend(self) -> FakeBackend:
        def appt(rid: str, name: str, start: str, end: str) -> dict[str, Any]:
            return {
                "resourceType": "Appointment",
                "id": rid,
                "status": "booked",
                "start": start,
                "end": end,
                "serviceType": [{"text": "Procedure"}],
                "participant": [
                    {"actor": {"reference": f"Patient/{rid}", "display": name}},
                    {"actor": {"reference": "Location/30074", "display": "OR Suite 1"}},
                ],
            }

        return FakeBackend(
            {
                "Appointment/32425": appt(
                    "32425",
                    "Diana Martinez",
                    "2026-06-10T09:00:00+00:00",
                    "2026-06-10T11:30:00+00:00",
                ),
                "Appointment/32431": appt(
                    "32431",
                    "Patricia Adams",
                    "2026-06-10T12:00:00+00:00",
                    "2026-06-10T13:30:00+00:00",
                ),
            }
        )

    def test_second_overlapping_reschedule_rejected(self) -> None:
        from wardsim_sim.builtin_handlers import handle_reschedule_appointment

        backend = self._backend()

        first = handle_reschedule_appointment(
            backend,
            _context(),
            {
                "appointmentId": "32425",
                "newStart": "2026-06-11T13:00:00+00:00",
                "newEnd": "2026-06-11T15:30:00+00:00",
            },
        )
        assert first["status"] == "applied"

        second = handle_reschedule_appointment(
            backend,
            _context(),
            {
                "appointmentId": "32431",
                "newStart": "2026-06-11T13:00:00+00:00",
                "newEnd": "2026-06-11T14:30:00+00:00",
            },
        )
        assert second["status"] == "rejected"
        assert "occupied" in second["reason"]
        assert "OR Suite 1" in second["reason"]

    def test_non_overlapping_reschedule_still_allowed(self) -> None:
        from wardsim_sim.builtin_handlers import handle_reschedule_appointment

        backend = self._backend()

        first = handle_reschedule_appointment(
            backend,
            _context(),
            {
                "appointmentId": "32425",
                "newStart": "2026-06-11T13:00:00+00:00",
                "newEnd": "2026-06-11T15:30:00+00:00",
            },
        )
        assert first["status"] == "applied"

        second = handle_reschedule_appointment(
            backend,
            _context(),
            {
                "appointmentId": "32431",
                "newStart": "2026-06-11T15:30:00+00:00",
                "newEnd": "2026-06-11T17:00:00+00:00",
            },
        )
        assert second["status"] == "applied"
