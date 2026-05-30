# SPDX-License-Identifier: Apache-2.0
"""WardSim FHIR extension URIs and CodeSystem constants.

Custom extensions and CodeSystems for OR-specific operational state.
Documented in ``docs/FHIR.md`` §11.
"""

from __future__ import annotations

# -- Base namespace ---------------------------------------------------------------

WARDSIM_FHIR_BASE = "http://wardsim.dev/fhir"

# -- CodeSystem URIs --------------------------------------------------------------

CS_OR_ROOM_STATUS = f"{WARDSIM_FHIR_BASE}/CodeSystem/or-room-status"
CS_SHIFT_TYPE = f"{WARDSIM_FHIR_BASE}/CodeSystem/shift-type"
CS_SURGICAL_PHASE = f"{WARDSIM_FHIR_BASE}/CodeSystem/surgical-phase"

# -- StructureDefinition (extension) URIs -----------------------------------------

EXT_OR_STATUS_SINCE = f"{WARDSIM_FHIR_BASE}/StructureDefinition/or-status-since"
EXT_SHIFT_TYPE = f"{WARDSIM_FHIR_BASE}/StructureDefinition/shift-type"
EXT_SURGICAL_PHASE = f"{WARDSIM_FHIR_BASE}/StructureDefinition/surgical-phase"

# -- OR Room Status codes ---------------------------------------------------------

OR_AVAILABLE = "available"
OR_IN_USE = "in-use"
OR_TURNOVER = "turnover"
OR_BLOCKED = "blocked"

# -- Shift Type codes -------------------------------------------------------------

SHIFT_PRIMARY = "primary"
SHIFT_ON_CALL = "on-call"
SHIFT_OVERTIME = "overtime"

# -- Surgical Phase codes ---------------------------------------------------------

PHASE_PRE_OP = "pre-op"
PHASE_IN_OR = "in-or"
PHASE_SURGERY = "surgery"
PHASE_RECOVERY = "recovery"
PHASE_PACU_DISCHARGE = "pacu-discharge"


def or_status_coding(code: str, display: str | None = None) -> dict[str, str]:
    """Build a Coding for Location.operationalStatus."""
    displays = {
        OR_AVAILABLE: "Available",
        OR_IN_USE: "In Use",
        OR_TURNOVER: "Turnover",
        OR_BLOCKED: "Blocked",
    }
    return {
        "system": CS_OR_ROOM_STATUS,
        "code": code,
        "display": display or displays.get(code, code),
    }


def shift_type_extension(code: str, display: str | None = None) -> dict[str, object]:
    """Build an extension entry for Slot.extension (shift-type)."""
    displays = {SHIFT_PRIMARY: "Primary", SHIFT_ON_CALL: "On Call", SHIFT_OVERTIME: "Overtime"}
    return {
        "url": EXT_SHIFT_TYPE,
        "valueCoding": {
            "system": CS_SHIFT_TYPE,
            "code": code,
            "display": display or displays.get(code, code),
        },
    }


def surgical_phase_extension(code: str, display: str | None = None) -> dict[str, object]:
    """Build an extension entry for Encounter.extension (surgical-phase)."""
    displays = {
        PHASE_PRE_OP: "Pre-Op",
        PHASE_IN_OR: "In OR",
        PHASE_SURGERY: "Surgery",
        PHASE_RECOVERY: "Recovery",
        PHASE_PACU_DISCHARGE: "PACU Discharge",
    }
    return {
        "url": EXT_SURGICAL_PHASE,
        "valueCoding": {
            "system": CS_SURGICAL_PHASE,
            "code": code,
            "display": display or displays.get(code, code),
        },
    }


def or_status_since_extension(instant: str) -> dict[str, str]:
    """Build an extension entry for Location.extension (or-status-since)."""
    return {
        "url": EXT_OR_STATUS_SINCE,
        "valueInstant": instant,
    }
