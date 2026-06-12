# SPDX-License-Identifier: Apache-2.0
"""Effect-verb engine — apply scenario effects to FHIR (or dry-run).

Implements the ARCHITECTURE §6 effect-verb catalog. Each verb is a small
function that operates through a ``FHIRBackend`` protocol, allowing both
live FHIR writes and dry-run recording.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from typing import Any, Protocol, runtime_checkable

from wardsim_contracts.scenario import EffectSpec, EffectVerb

#: FHIR search parameters — a list of pairs allows repeated keys
#: (e.g. ``date=ge…&date=lt…`` range searches).
SearchParams = dict[str, str] | list[tuple[str, str]]


@dataclass
class EffectContext:
    """Shared context passed to every effect application."""

    label_refs: dict[str, str]
    params: dict[str, Any]
    run_id: str
    sim_time: datetime


@runtime_checkable
class FHIRBackend(Protocol):
    """Protocol for FHIR operations — live or dry-run."""

    def create(
        self, resource_type: str, data: dict[str, Any]
    ) -> dict[str, Any]: ...

    def read(self, resource_type: str, resource_id: str) -> dict[str, Any]: ...

    def update(
        self, resource_type: str, resource_id: str, data: dict[str, Any]
    ) -> dict[str, Any]: ...

    def search(
        self, resource_type: str, params: SearchParams
    ) -> list[dict[str, Any]]: ...


@dataclass
class RecordedOperation:
    """A single FHIR operation recorded by the dry-run backend."""

    method: str
    resource_type: str
    resource_id: str | None
    data: dict[str, Any] | list[tuple[str, str]]


class DryRunFHIRBackend:
    """Records FHIR operations without making network calls."""

    def __init__(self) -> None:
        self.operations: list[RecordedOperation] = []
        self._counter: int = 0

    def create(
        self, resource_type: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        self._counter += 1
        fake_id = f"dry-{self._counter}"
        self.operations.append(
            RecordedOperation("CREATE", resource_type, fake_id, data)
        )
        return {"resourceType": resource_type, "id": fake_id, **data}

    def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        self.operations.append(
            RecordedOperation("READ", resource_type, resource_id, {})
        )
        return {"resourceType": resource_type, "id": resource_id}

    def update(
        self, resource_type: str, resource_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        self.operations.append(
            RecordedOperation("UPDATE", resource_type, resource_id, data)
        )
        return {"resourceType": resource_type, "id": resource_id, **data}

    def search(
        self, resource_type: str, params: SearchParams
    ) -> list[dict[str, Any]]:
        self.operations.append(
            RecordedOperation("SEARCH", resource_type, None, params)
        )
        return []


@cache
def _resource_class(resource_type: str) -> Any:
    """Return the ``fhir.resources.R4B`` model class for a resource type."""
    import importlib

    mod = importlib.import_module(
        f"fhir.resources.R4B.{resource_type.lower()}"
    )
    return getattr(mod, resource_type)


class LiveFHIRBackend:
    """Wraps a FHIRClient for real FHIR operations."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def create(
        self, resource_type: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        cls = _resource_class(resource_type)
        resource = cls.model_validate(data)
        result: dict[str, Any] = self._client.create(resource).model_dump(
            mode="json"
        )
        return result

    def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        cls = _resource_class(resource_type)
        result: dict[str, Any] = self._client.read(cls, resource_id).model_dump(
            mode="json"
        )
        return result

    def update(
        self, resource_type: str, resource_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        current = self.read(resource_type, resource_id)
        current.update(data)
        cls = _resource_class(resource_type)
        resource = cls.model_validate(current)
        result: dict[str, Any] = self._client.update(resource).model_dump(
            mode="json"
        )
        return result

    def search(
        self, resource_type: str, params: SearchParams
    ) -> list[dict[str, Any]]:
        cls = _resource_class(resource_type)
        resources = self._client.search(cls, params)
        return [r.model_dump(mode="json") for r in resources]


def resolve_ref(value: str, label_refs: dict[str, str]) -> str:
    """Resolve a ``@label`` reference to its server-assigned FHIR ref."""
    if value.startswith("@"):
        label = value[1:]
        if label not in label_refs:
            raise ValueError(f"Unknown label reference: {value!r}")
        return label_refs[label]
    return value


def _resolve_value(value: Any, label_refs: dict[str, str]) -> Any:
    """Recursively resolve ``@label`` references in a value."""
    if isinstance(value, str):
        return resolve_ref(value, label_refs)
    if isinstance(value, dict):
        return {k: _resolve_value(v, label_refs) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_value(item, label_refs) for item in value]
    return value


def _resolve_params(
    params: dict[str, Any], label_refs: dict[str, str]
) -> dict[str, Any]:
    """Resolve all ``@label`` references in effect params, recursively."""
    return {k: _resolve_value(v, label_refs) for k, v in params.items()}


@dataclass
class EffectResult:
    """Result of applying a single effect."""

    verb: str
    params: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] = field(default_factory=dict)


def apply_effect(
    backend: FHIRBackend,
    effect: EffectSpec,
    context: EffectContext,
) -> EffectResult:
    """Apply a single effect verb, returning the result."""
    resolved = _resolve_params(effect.params, context.label_refs)
    handler = _VERB_HANDLERS.get(effect.verb)
    if handler is None:
        raise ValueError(f"Unknown effect verb: {effect.verb!r}")
    result = handler(backend, resolved, context)
    return EffectResult(verb=effect.verb.value, params=resolved, result=result)


def apply_effects(
    backend: FHIRBackend,
    effects: list[EffectSpec],
    context: EffectContext,
) -> list[EffectResult]:
    """Apply a list of effects in order."""
    return [apply_effect(backend, e, context) for e in effects]


def _create_resource(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    rt = params.get("resourceType", "")
    data = {k: v for k, v in params.items() if k != "resourceType"}
    return backend.create(rt, data)


def _update_resource(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    rt, rid = _parse_ref(ref)
    data = {k: v for k, v in params.items() if k != "ref"}
    return backend.update(rt, rid, data)


#: Reschedule-context keys passed through to the emitted event payload so
#: consumers see both sides of a cancel-then-rebook (ARCHITECTURE §8).
_RESCHEDULE_CONTEXT_KEYS = ("reason", "original", "newAppointment", "newStart", "newEnd")


def _set_appointment_status(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    status = params.get("status", "cancelled")
    rt, rid = _parse_ref(ref)
    data: dict[str, Any] = {"status": status}
    if status == "cancelled" and params.get("reason") == "rescheduled":
        # Record the distinction on the FHIR resource itself, not just the
        # event stream (R4 Appointment.cancelationReason).
        data["cancelationReason"] = {"text": "Rescheduled"}
    result = backend.update(rt, rid, data)
    for key in _RESCHEDULE_CONTEXT_KEYS:
        if key in params:
            result[key] = params[key]
    return result


def _emit_communication(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "status": "completed",
        "category": params.get("category", []),
        "payload": [
            {"contentString": params.get("message", "")}
        ],
    }
    if "patient" in params:
        data["subject"] = {"reference": params["patient"]}
    if "subject" in params:
        data["about"] = [{"reference": params["subject"]}]
    if "recipient" in params:
        data["recipient"] = [{"reference": params["recipient"]}]
    if "sender" in params:
        data["sender"] = {"reference": params["sender"]}
    return backend.create("Communication", data)


def _raise_flag(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "status": "active",
        "code": {
            "coding": [{"code": params.get("code", "alert")}],
            "text": params.get("text", ""),
        },
    }
    if "subject" in params:
        data["subject"] = {"reference": params["subject"]}
    return backend.create("Flag", data)


def _clear_flag(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    rt, rid = _parse_ref(ref)
    return backend.update(rt, rid, {"status": "inactive"})


def _open_task(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "status": "requested",
        "intent": "order",
        "description": params.get("description", ""),
    }
    if "for" in params:
        data["for"] = {"reference": params["for"]}
    if "owner" in params:
        data["owner"] = {"reference": params["owner"]}
    return backend.create("Task", data)


def _close_task(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    rt, rid = _parse_ref(ref)
    return backend.update(rt, rid, {"status": "completed"})


def _mark_device_unavailable(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    rt, rid = _parse_ref(ref)
    result = backend.update(rt, rid, {"status": "inactive"})
    for key in ("patient", "appointment"):
        if key in params:
            result[key] = params[key]
    return result


def _mark_device_available(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    ref = params.get("ref", "")
    rt, rid = _parse_ref(ref)
    result = backend.update(rt, rid, {"status": "active"})
    for key in ("patient", "appointment"):
        if key in params:
            result[key] = params[key]
    return result


def _cancel_slot(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    schedule_ref = params.get("schedule", "")
    date = params.get("date", "")
    slots = backend.search("Slot", {
        "schedule": schedule_ref,
        "status": "busy",
        "_count": "100",
    })
    cancelled = 0
    for slot in slots:
        start = slot.get("start", "")
        if isinstance(start, str) and start.startswith(date):
            slot_id = slot.get("id")
            if slot_id:
                backend.update("Slot", slot_id, {"status": "busy-unavailable"})
                cancelled += 1
    return {"cancelled": cancelled, "resourceType": "Slot"}


def _transition_run_state(
    backend: FHIRBackend,
    params: dict[str, Any],
    context: EffectContext,
) -> dict[str, Any]:
    return {"signal": "transition_run_state", "target": params.get("target")}


def _parse_ref(ref: str) -> tuple[str, str]:
    """Parse ``ResourceType/id`` into ``(type, id)``."""
    if "/" not in ref:
        raise ValueError(f"Invalid FHIR reference: {ref!r}")
    parts = ref.split("/", 1)
    return parts[0], parts[1]


_VERB_HANDLERS: dict[EffectVerb, Any] = {
    EffectVerb.CREATE_RESOURCE: _create_resource,
    EffectVerb.UPDATE_RESOURCE: _update_resource,
    EffectVerb.SET_APPOINTMENT_STATUS: _set_appointment_status,
    EffectVerb.EMIT_COMMUNICATION: _emit_communication,
    EffectVerb.RAISE_FLAG: _raise_flag,
    EffectVerb.CLEAR_FLAG: _clear_flag,
    EffectVerb.OPEN_TASK: _open_task,
    EffectVerb.CLOSE_TASK: _close_task,
    EffectVerb.MARK_DEVICE_UNAVAILABLE: _mark_device_unavailable,
    EffectVerb.MARK_DEVICE_AVAILABLE: _mark_device_available,
    EffectVerb.CANCEL_SLOT: _cancel_slot,
    EffectVerb.TRANSITION_RUN_STATE: _transition_run_state,
}
