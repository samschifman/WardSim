# SPDX-License-Identifier: Apache-2.0
"""Integration tests for seed loading and wipe against real HAPI FHIR.

Requires a running compose stack (``make compose-up``) with HAPI on :8080.

HAPI's search index can lag significantly after transaction bundles — searches
may return ``total > 0`` but an empty ``entry`` list. Tests that verify resource
content use direct reads (GET by ID) rather than search to avoid flakiness.
"""

from __future__ import annotations

import sys
import time

import httpx
import pytest

from wardsim_fhir import FHIRClient, load_seed, wipe_all

sys.path.insert(0, "scenarios")
from knee_replacement.seed.baseline import build_baseline_bundle  # noqa: E402


@pytest.fixture(scope="module")
def fhir_client() -> FHIRClient:
    client = FHIRClient(base_url="http://localhost:8080/fhir")
    _wait_for_hapi(client)
    return client


def _wait_for_hapi(client: FHIRClient, timeout: float = 120.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            client.metadata()
            return
        except (httpx.ConnectError, httpx.RemoteProtocolError, httpx.ReadError):
            time.sleep(2)
    raise TimeoutError("HAPI FHIR did not become ready")


def _search_with_retry(
    client: FHIRClient,
    path: str,
    params: dict[str, str] | None = None,
    retries: int = 10,
    delay: float = 1.0,
) -> dict:
    """Search with retries to tolerate HAPI search index lag."""
    for _ in range(retries):
        resp = client._client.get(
            path,
            params=params or {},
            headers={"Accept": "application/fhir+json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("entry"):
                return data
        time.sleep(delay)

    resp = client._client.get(
        path,
        params=params or {},
        headers={"Accept": "application/fhir+json"},
    )
    return resp.json() if resp.status_code == 200 else {}


@pytest.mark.integration
class TestSeedIntegration:
    def test_load_baseline_returns_id_map(self, fhir_client: FHIRClient) -> None:
        wipe_all(fhir_client)
        bundle = build_baseline_bundle()[0]
        id_map = load_seed(fhir_client, bundle)

        assert len(id_map) > 0
        assert any("Patient/" in v for v in id_map.values())
        assert any("Appointment/" in v for v in id_map.values())

        # Store for subsequent tests
        TestSeedIntegration._id_map = id_map

    def test_patient_readable(self, fhir_client: FHIRClient) -> None:
        from fhir.resources.R4B.patient import Patient

        id_map = getattr(TestSeedIntegration, "_id_map", {})
        patient_refs = [v for v in id_map.values() if v.startswith("Patient/")]
        assert len(patient_refs) >= 1

        pid = patient_refs[0].split("/")[1]
        patient = fhir_client.read(Patient, pid)
        assert patient.name is not None
        assert patient.name[0].family == "Thompson"

    def test_condition_has_snomed_code(self, fhir_client: FHIRClient) -> None:
        from fhir.resources.R4B.condition import Condition

        id_map = getattr(TestSeedIntegration, "_id_map", {})
        cond_refs = [v for v in id_map.values() if v.startswith("Condition/")]
        assert len(cond_refs) >= 1

        cid = cond_refs[0].split("/")[1]
        cond = fhir_client.read(Condition, cid)
        assert cond.code is not None
        assert cond.code.coding is not None
        snomed_codes = [c for c in cond.code.coding if c.system == "http://snomed.info/sct"]
        assert len(snomed_codes) >= 1
        assert snomed_codes[0].code == "239873007"

    def test_appointment_has_participants(self, fhir_client: FHIRClient) -> None:
        from fhir.resources.R4B.appointment import Appointment

        id_map = getattr(TestSeedIntegration, "_id_map", {})
        appt_refs = [v for v in id_map.values() if v.startswith("Appointment/")]
        assert len(appt_refs) >= 1

        aid = appt_refs[0].split("/")[1]
        appt = fhir_client.read(Appointment, aid)
        assert len(appt.participant) >= 5

    def test_appointment_search_with_includes(self, fhir_client: FHIRClient) -> None:
        data = _search_with_retry(
            fhir_client, "/Appointment", {"_include": "*", "_count": "50"}
        )
        entries = data.get("entry", [])

        resource_types = {
            e.get("resource", {}).get("resourceType") for e in entries
        }
        assert "Appointment" in resource_types
        assert "Patient" in resource_types or "PractitionerRole" in resource_types

    def test_wipe_removes_all(self, fhir_client: FHIRClient) -> None:
        deleted = wipe_all(fhir_client)
        assert deleted > 0

        # Verify data is actually gone via direct read on known IDs
        id_map = getattr(TestSeedIntegration, "_id_map", {})
        patient_refs = [v for v in id_map.values() if v.startswith("Patient/")]
        for ref in patient_refs:
            pid = ref.split("/")[1]
            resp = fhir_client._client.get(
                f"/Patient/{pid}",
                headers={"Accept": "application/fhir+json"},
            )
            assert resp.status_code in (404, 410)

    def test_reseed_after_wipe(self, fhir_client: FHIRClient) -> None:
        bundle = build_baseline_bundle()[0]
        id_map = load_seed(fhir_client, bundle)
        assert len(id_map) > 0

        from fhir.resources.R4B.patient import Patient

        patient_refs = [v for v in id_map.values() if v.startswith("Patient/")]
        assert len(patient_refs) >= 1
        pid = patient_refs[0].split("/")[1]
        patient = fhir_client.read(Patient, pid)
        assert patient.name is not None
        assert patient.name[0].family == "Thompson"

    def test_wipe_final_cleanup(self, fhir_client: FHIRClient) -> None:
        wipe_all(fhir_client)
