# SPDX-License-Identifier: Apache-2.0
"""Seed bundle builder template for WardSim scenario packs.

This template shows the structure and conventions for building a FHIR
transaction bundle that seeds the initial state for a scenario. See
scenarios/knee_replacement/seed/baseline.py for the worked example.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fhir.resources.R4B.appointment import Appointment
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.location import Location
from fhir.resources.R4B.observation import Observation
from fhir.resources.R4B.organization import Organization
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.practitioner import Practitioner
from fhir.resources.R4B.practitionerrole import PractitionerRole
from fhir.resources.R4B.bundle import Bundle

from wardsim_fhir.bundle_builder import TransactionBundleBuilder


def _snomed(code: str, display: str) -> dict[str, Any]:
    """SNOMED CT coding helper. Every code MUST be verified via tx.fhir.org/r4."""
    return {"system": "http://snomed.info/sct", "code": code, "display": display}


def _loinc(code: str, display: str) -> dict[str, Any]:
    """LOINC coding helper. Every code MUST be verified."""
    return {"system": "http://loinc.org", "code": code, "display": display}


def _cc(*codings: dict[str, Any]) -> dict[str, Any]:
    """Build a CodeableConcept from one or more codings."""
    return {"coding": list(codings)}


def _ref(urn: str) -> dict[str, str]:
    """Build a FHIR reference from a urn:uuid."""
    return {"reference": urn}


def build_baseline_bundle() -> tuple[Bundle, dict[str, str]]:
    """Build the seed FHIR transaction bundle.

    Returns:
        (bundle, labels) where labels maps label names to urn:uuid strings.
        Labels are used by the effect engine to resolve @label references
        in scenario.yaml (e.g., @patient → "Patient/<server-assigned-id>").
    """
    bb = TransactionBundleBuilder()

    # --- Patient ---
    # Always create the patient first; other resources reference them.
    patient = Patient.model_validate(
        {
            "resourceType": "Patient",
            "name": [{"given": ["<FirstName>"], "family": "<LastName>"}],
            "gender": "female",
            "birthDate": "1958-03-12",
        }
    )
    patient_urn = bb.add(patient, label="patient")

    # --- Organization ---
    # The hospital or vendor organization.
    org = Organization.model_validate(
        {
            "resourceType": "Organization",
            "name": "<Organization Name>",
        }
    )
    org_urn = bb.add(org, label="organization")

    # --- Practitioner + PractitionerRole ---
    # Create a Practitioner and link via PractitionerRole.
    # Repeat this pattern for each team member.
    practitioner = Practitioner.model_validate(
        {
            "resourceType": "Practitioner",
            "name": [{"given": ["<FirstName>"], "family": "<LastName>"}],
        }
    )
    practitioner_urn = bb.add(practitioner, label="practitioner")

    practitioner_role = PractitionerRole.model_validate(
        {
            "resourceType": "PractitionerRole",
            "practitioner": _ref(practitioner_urn),
            "organization": _ref(org_urn),
            "code": [_cc(_snomed("<code>", "<role display>"))],
        }
    )
    bb.add(practitioner_role, label="practitioner_role")

    # --- Location ---
    location = Location.model_validate(
        {
            "resourceType": "Location",
            "name": "<Location Name>",
            "mode": "instance",
        }
    )
    location_urn = bb.add(location, label="location")

    # --- Condition ---
    # The patient's diagnosis. Use verified SNOMED codes.
    condition = Condition.model_validate(
        {
            "resourceType": "Condition",
            "clinicalStatus": _cc(
                {
                    "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                    "code": "active",
                }
            ),
            "code": _cc(_snomed("<code>", "<diagnosis display>")),
            "subject": _ref(patient_urn),
        }
    )
    bb.add(condition, label="condition")

    # --- Appointment ---
    appointment = Appointment.model_validate(
        {
            "resourceType": "Appointment",
            "status": "booked",
            "start": "2026-06-15T07:30:00Z",
            "end": "2026-06-15T10:30:00Z",
            "participant": [
                {
                    "actor": _ref(patient_urn),
                    "status": "accepted",
                },
                {
                    "actor": _ref(practitioner_urn),
                    "status": "accepted",
                },
                {
                    "actor": _ref(location_urn),
                    "status": "accepted",
                },
            ],
        }
    )
    bb.add(appointment, label="appointment")

    # --- Device (optional) ---
    # For scenarios involving equipment/instruments.
    device = Device.model_validate(
        {
            "resourceType": "Device",
            "status": "active",
            "type": _cc(_snomed("<code>", "<device display>")),
        }
    )
    bb.add(device, label="device")

    # Add more resources as needed (Observation, Schedule, Slot, etc.)
    # See scenarios/knee_replacement/seed/baseline.py for a complete example.

    return bb.build(), bb.labels
