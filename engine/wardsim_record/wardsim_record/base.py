# SPDX-License-Identifier: Apache-2.0
"""The general part of the record: what any hospital's places, people, patients and equipment
look like as FHIR, whatever kind of unit they belong to.

This is the only FHIR mapping in the engine, and it is the same for every unit. What a *step*
writes is content (``templates.py``).

Standard codes used here were verified against a terminology server (tx.fhir.org, R4) on
9 December 2026: ``location-physical-type`` ``si`` (Site) and ``area`` (Area), and ``v2-0116``
``O`` (Occupied) and ``U`` (Unoccupied). Everything else is our own, under
``http://wardsim.dev/fhir/``, and is documented in the implementation guide.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from wardsim_record.ids import fhir_id

OURS = "http://wardsim.dev/fhir"
PHYSICAL_TYPE = "http://terminology.hl7.org/CodeSystem/location-physical-type"
BED_STATUS = "http://terminology.hl7.org/CodeSystem/v2-0116"

EXT_STATE = f"{OURS}/StructureDefinition/state"
EXT_NOT_ADDRESSABLE = f"{OURS}/StructureDefinition/not-addressable"
#: A member of staff's own unit, while they work in another (H32).
EXT_HOME_UNIT = f"{OURS}/StructureDefinition/home-unit"
#: The unit that owns a device, wherever it is (H35).
EXT_OWNING_UNIT = f"{OURS}/StructureDefinition/owning-unit"
#: Another unit a member of staff may be moved to work in (H32).
EXT_MAY_WORK_IN = f"{OURS}/StructureDefinition/may-work-in"
CS_ROLE = f"{OURS}/CodeSystem/role"
CS_SERVICE = f"{OURS}/CodeSystem/service"
#: The declared purpose of a message to a person: a fixed list (FHIR_COVERAGE §4.2).
CS_PURPOSE = f"{OURS}/CodeSystem/request-purpose"
SD_ABOUT_FACT = f"{OURS}/StructureDefinition/about-fact"
SD_SIGN_OFF_FOR = f"{OURS}/StructureDefinition/sign-off-for"
SD_UNDERSTOOD = f"{OURS}/StructureDefinition/reply-understood"
SD_REPLY_FACT = f"{OURS}/StructureDefinition/reply-fact"
SD_CAN_ANSWER = f"{OURS}/StructureDefinition/reply-can-answer"
CS_PLACE_KIND = f"{OURS}/CodeSystem/place-kind"
CS_EQUIPMENT_KIND = f"{OURS}/CodeSystem/equipment-kind"
#: Qualifications from the loaded content's qualifications vocabulary (H31).
CS_QUALIFICATION = f"{OURS}/CodeSystem/qualification"

#: The kinds of world entity that have a general FHIR form.
KINDS = ("place", "equipment", "person", "patient", "booking")


def hospital_location(hospital: str) -> dict[str, Any]:
    return {
        "resourceType": "Location",
        "id": fhir_id(f"site-{hospital}"),
        "status": "active",
        "name": hospital,
        "mode": "instance",
        "physicalType": {"coding": [{"system": PHYSICAL_TYPE, "code": "si"}]},
    }


def unit_location(hospital: str, unit: str) -> dict[str, Any]:
    return {
        "resourceType": "Location",
        "id": fhir_id(unit),
        "status": "active",
        "name": unit,
        "mode": "instance",
        "physicalType": {"coding": [{"system": PHYSICAL_TYPE, "code": "area"}]},
        "partOf": {"reference": f"Location/{fhir_id(f'site-{hospital}')}"},
    }


def service(unit: str | None, code: str, *, addressable: bool = True) -> dict[str, Any]:
    """A service the hospital offers. A stand-in is marked: agents cannot act on a drawn delay."""
    where = unit or "stand-in"
    resource: dict[str, Any] = {
        "resourceType": "HealthcareService",
        "id": fhir_id(f"service-{where}-{code}"),
        "active": True,
        "type": [{"coding": [{"system": CS_SERVICE, "code": code}]}],
    }
    if unit:
        resource["location"] = [{"reference": f"Location/{fhir_id(unit)}"}]
    if not addressable:
        resource["extension"] = [{"url": EXT_NOT_ADDRESSABLE, "valueBoolean": True}]
    return resource


def only_for(taken: list[dict[str, tuple[str, ...]]], systems: Mapping[str, str]) -> dict[str, Any]:
    """Which patients a unit gives a service to, as the service's ``specialty``: each value it takes
    of a need content names a code system for. Nothing for one given to anybody, by any of the ways
    to it."""
    said = [{need: vs for need, vs in only.items() if need in systems} for only in taken]
    if not said or not all(said):
        return {}
    codes = dict.fromkeys((need, v) for only in said for need, vs in only.items() for v in vs)
    return {
        "specialty": [
            {"coding": [{"system": systems[need], "code": value}], "text": value}
            for need, value in codes
        ]
    }


def entity(
    kind: str,
    data: dict[str, Any],
    shifts: dict[str, tuple[str, str]],
    getting_ready: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """The FHIR resources for one world entity, from its plain data."""
    if kind == "place":
        return [_place(data, getting_ready)]
    if kind == "equipment":
        return [_equipment(data)]
    if kind == "person":
        return _person(data, shifts)
    if kind == "booking":
        return [_booking(data)]
    if kind == "patient":
        patient: dict[str, Any] = {
            "resourceType": "Patient",
            "id": fhir_id(data["id"]),
            "active": data["status"] != "departed",
        }
        if data.get("returned"):
            # Someone who was here before (part 6): the same person, under their earlier Patient.
            was = {"reference": f"Patient/{fhir_id(data['returned']['was'])}"}
            patient["link"] = [{"other": was, "type": "seealso"}]
        return [patient]
    return []


#: A booking's status, as an Appointment's (H43). ``awaited`` is still booked: not here yet.
APPOINTMENT_STATUS = {
    "booked": "booked",
    "awaited": "booked",
    "started": "arrived",
    "not_attended": "noshow",
    "cancelled": "cancelled",
    "released": "cancelled",
}


def _booking(data: dict[str, Any]) -> dict[str, Any]:
    """A booking as an Appointment (H43): the service, the unit, and its times. The patient is a
    participant once they are here — before that they are not yet in the record. ``start`` and
    ``end`` are seconds of the run; the documenter writes them as times."""
    offered = fhir_id(f"service-{data['unit']}-{data['service']}")
    participants: list[dict[str, Any]] = [
        {"actor": {"reference": f"HealthcareService/{offered}"}, "status": "accepted"}
    ]
    if data["status"] == "started":
        participants.append(
            {"actor": {"reference": f"Patient/{fhir_id(data['subject'])}"}, "status": "accepted"}
        )
    return {
        "resourceType": "Appointment",
        "id": fhir_id(data["id"]),
        "status": APPOINTMENT_STATUS.get(str(data["status"]), "booked"),
        "serviceType": [{"coding": [{"system": CS_SERVICE, "code": data["service"]}]}],
        "start": float(data["start"]),
        "end": float(data["start"]) + float(data.get("duration") or 0.0),
        "participant": participants,
    }


def _state(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"url": EXT_STATE, "valueString": data["state"]}] if data.get("state") else []


def _place(data: dict[str, Any], getting_ready: tuple[str, ...] = ()) -> dict[str, Any]:
    occupied = data["status"] == "held"
    # Free and nobody has room for one more patient (H31): closed, in the bed-status table.
    status = "O" if occupied else ("U" if data.get("staffed", True) else "C")
    if getting_ready and str(data.get("owner") or "").startswith("reserved:"):
        # Kept for someone who has not come (part 6, stage C): empty, which is what this says. An
        # Appointment says who it is kept for.
        status = "U"
    if status != "C" and data.get("state") in getting_ready:
        status = "H"  # housekeeping, in the bed-status table: waiting for it, or being done
    resource: dict[str, Any] = {
        "resourceType": "Location",
        "id": fhir_id(data["id"]),
        "status": "active",
        "name": data["id"],
        "mode": "instance",
        "type": [{"coding": [{"system": CS_PLACE_KIND, "code": data["place_kind"]}]}],
        "operationalStatus": {"system": BED_STATUS, "code": status},
        "partOf": {"reference": f"Location/{fhir_id(data['unit'])}"},
    }
    if _state(data):
        resource["extension"] = _state(data)
    return resource


def device_definition(kind: str, entry: Any = None) -> dict[str, Any]:
    """What a kind of device is (R1, Q5b): its name, our code for it, and its standard code
    where the device library gives one. Each Device points at its kind's."""
    coding = [{"system": CS_EQUIPMENT_KIND, "code": kind}]
    standard = getattr(entry, "standard", None)
    if standard is not None:
        coding.insert(
            0,
            {"system": standard.system, "code": standard.code, "display": standard.display}
            if standard.display
            else {"system": standard.system, "code": standard.code},
        )
    name = getattr(entry, "display", "") or kind.replace("-", " ").capitalize()
    return {
        "resourceType": "DeviceDefinition",
        "id": fhir_id(f"kind-{kind}"),
        "deviceName": [{"name": name, "type": "user-friendly-name"}],
        "type": {"coding": coding},
    }


def _equipment(data: dict[str, Any]) -> dict[str, Any]:
    # Out of service — a fault or maintenance — is the one thing about a device's availability the
    # record says (H35); where it is, it says too, so the record can be wrong about it.
    usable = data.get("status") not in ("faulty", "maintenance")
    where = data.get("location") or data["unit"]
    resource: dict[str, Any] = {
        "resourceType": "Device",
        "id": fhir_id(data["id"]),
        "status": "active" if usable else "inactive",
        "type": {"coding": [{"system": CS_EQUIPMENT_KIND, "code": data["equipment_kind"]}]},
        "definition": {
            "reference": f"DeviceDefinition/{fhir_id('kind-' + data['equipment_kind'])}"
        },
        "location": {"reference": f"Location/{fhir_id(where)}"},
    }
    extensions = [
        *_state(data),
        {
            "url": EXT_OWNING_UNIT,
            "valueReference": {"reference": f"Location/{fhir_id(data['unit'])}"},
        },
    ]
    resource["extension"] = extensions
    return resource


def _person(data: dict[str, Any], shifts: dict[str, tuple[str, str]]) -> list[dict[str, Any]]:
    person = fhir_id(data["id"])
    role: dict[str, Any] = {
        "resourceType": "PractitionerRole",
        "id": fhir_id(f"role-{data['id']}"),
        # Absent (a sick call) is the one thing about a person's availability the record shows.
        "active": data["status"] != "absent",
        "practitioner": {"reference": f"Practitioner/{person}"},
        "location": [{"reference": f"Location/{fhir_id(data['unit'])}"}],
        "code": [{"coding": [{"system": CS_ROLE, "code": r}]} for r in data["roles"]],
    }
    extensions = []
    home = data.get("home_unit")
    if home and home != data["unit"]:
        extensions.append(
            {"url": EXT_HOME_UNIT, "valueReference": {"reference": f"Location/{fhir_id(home)}"}}
        )
    for other in data.get("may_work_in") or ():
        extensions.append(
            {"url": EXT_MAY_WORK_IN, "valueReference": {"reference": f"Location/{fhir_id(other)}"}}
        )
    if extensions:
        role["extension"] = extensions
    if data.get("status") == "absent":
        # Why, and since when, are added by the documenter from what content calls the reason.
        role["notAvailable"] = [{"description": data.get("absence") or "absent"}]
    hours = shifts.get(data.get("shift", ""))
    if hours:
        start, end = hours
        if start == end or (start == "00:00" and end == "24:00"):
            role["availableTime"] = [{"allDay": True}]
        else:
            role["availableTime"] = [
                {"availableStartTime": f"{start}:00", "availableEndTime": f"{end}:00"}
            ]
    practitioner: dict[str, Any] = {"resourceType": "Practitioner", "id": person, "active": True}
    if data.get("qualifications"):
        practitioner["qualification"] = [
            {"code": {"coding": [{"system": CS_QUALIFICATION, "code": q}]}}
            for q in data["qualifications"]
        ]
    return [practitioner, role]
