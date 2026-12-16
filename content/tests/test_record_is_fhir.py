# SPDX-License-Identifier: Apache-2.0
"""Everything the simulator writes in a two-week run is FHIR, and uses only what the guide defines.

This is a structural check: each resource is parsed by the FHIR R4B models of ``fhir.resources``,
which reject unknown elements, wrong types and wrong cardinalities. It is not validation against
the guide's profiles — that needs the compiled guide and a validator (see PROGRESS, H25).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from fhir.resources.R4B import get_fhir_model_class
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_testing import wait_until

from wardsim_record import MemoryBackend

REPO = Path(__file__).resolve().parents[2]
CONTENT = REPO / "content"
FSH = "\n".join(p.read_text() for p in sorted((REPO / "docs/fhir-ig/input/fsh").glob("*.fsh")))
OPERATOR = {"id": "sam", "role": "operator"}
OURS = "http://wardsim.dev/fhir/"


@pytest.fixture(scope="module")
def written() -> list[dict[str, Any]]:
    """Every version of every resource written in two days of the emergency department, with a
    lagging record and a question to a member of staff thrown in. Two days write every kind of
    resource the two weeks do; more days only repeat the shapes."""
    host = EngineHost(record_backend=MemoryBackend())
    versions: list[dict[str, Any]] = []
    host.add_entry_listener(
        lambda e: versions.append(e.payload["resource"]) if e.kind.value == "record" else None
    )
    face = ControlFace(host, content_dir=CONTENT)
    made = face.handle(
        "run_create", {"caller": OPERATOR, "manifest": "ed-two-weeks-stale-record", "seed": 7}
    )
    assert made["status"] == "ok", made
    assert host.triggers is not None and host.record is not None
    question = {
        "resourceType": "Communication",
        "id": "q1",
        "status": "completed",
        "recipient": [{"reference": "Practitioner/ed-1-emergency-nurse-night-1"}],
        "payload": [{"contentString": "What is the meaning of life?"}],
    }
    host.record.put(question, "agent-7")
    host.triggers.apply(None, question, "agent-7")
    assert host.clock is not None
    host.clock.set_horizon(2 * 86400.0)
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED", timeout=600)
    assert host.state.value == "COMPLETED"
    return versions


def test_every_resource_written_in_two_days_is_well_formed_fhir(
    written: list[dict[str, Any]],
) -> None:
    assert len(written) > 2000
    kinds = {r["resourceType"] for r in written}
    # At least these; a kind added later is checked below like the rest.
    assert kinds >= {
        "Location",
        "HealthcareService",
        "Practitioner",
        "PractitionerRole",
        "Patient",
        "Encounter",
        "ServiceRequest",
        "Communication",
        "Condition",  # H30
        "Device",  # H40
        "DeviceDefinition",  # R1, Q5b
        "Appointment",  # H43
        "Procedure",  # H43
    }
    # Each distinct shape once: the same body twice proves nothing more.
    distinct = {json.dumps(r, sort_keys=True) for r in written}
    for body in distinct:
        resource = json.loads(body)
        get_fhir_model_class(resource["resourceType"]).model_validate(resource)
    assert len(distinct) > 2000


def test_it_uses_only_extensions_and_code_systems_the_guide_defines(
    written: list[dict[str, Any]],
) -> None:
    defined = set(re.findall(r'\^url = "([^"]+)"', FSH))
    used = set()
    for body in {json.dumps(r, sort_keys=True) for r in written}:
        used.update(re.findall(rf'"({re.escape(OURS)}[^"]+)"', body))
    assert used and used <= defined, used - defined
    # A reply that did not understand carries the list of what the person can answer.
    assert f"{OURS}StructureDefinition/reply-can-answer" in used


def test_the_models_would_have_caught_a_malformed_resource() -> None:
    wrong = {"resourceType": "Encounter", "id": "x", "status": "arrived", "klass": {}}
    with pytest.raises(ValueError):
        get_fhir_model_class("Encounter").model_validate(wrong)
    missing = {"resourceType": "Encounter", "id": "x"}  # status and class are required in R4
    with pytest.raises(ValueError):
        get_fhir_model_class("Encounter").model_validate(missing)
