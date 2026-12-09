# SPDX-License-Identifier: Apache-2.0
"""H1 check 1: HAPI transaction-bundle write speed on our own setup.

Throwaway measurement code, kept as evidence for ``H1-check1-hapi-batch-writes.md``. It writes
synthetic resources to a HAPI server that holds nothing else and should be discarded afterwards.

Measures, sequentially (the engine's clock blocks on each batch, so parallel loaders would
flatter the answer):

* per-transaction latency and resources per second at bundle sizes 1, 10, 50, 200 and 1,000;
* both write styles: POST-create with ``urn:uuid`` references, and PUT-upsert with
  client-assigned IDs (what the engine will use);
* a realistic mix of resource types, and a mix of first writes and updates to existing resources;
* how latency moves as the database grows towards a simulated fortnight's worth of writes.

Usage::

    uv run python docs/full-hospital/findings/scripts/h1_check1_hapi_batch.py \\
        http://localhost:18080/fhir working/h1/check1.json [growth_resources]
"""

from __future__ import annotations

import json
import statistics
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

SIZES = [1, 10, 50, 200, 1000]
#: Share of each resource type in a batch: mostly charting and step documentation.
MIX = [("Observation", 0.55), ("Task", 0.2), ("Encounter", 0.1), ("Communication", 0.1)]
PATIENTS = 400


def _resource(kind: str, rid: str, n: int, sim_time: str) -> dict[str, Any]:
    patient = f"Patient/bench-pat-{n % PATIENTS}"
    if kind == "Observation":
        return {
            "resourceType": "Observation",
            "id": rid,
            "status": "final",
            "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4"}]},
            "subject": {"reference": patient},
            "effectiveDateTime": sim_time,
            "valueQuantity": {"value": 60 + n % 60, "unit": "/min"},
        }
    if kind == "Task":
        return {
            "resourceType": "Task",
            "id": rid,
            "status": ["requested", "in-progress", "completed"][n % 3],
            "intent": "order",
            "for": {"reference": patient},
            "authoredOn": sim_time,
            "description": f"step {n}",
        }
    if kind == "Encounter":
        return {
            "resourceType": "Encounter",
            "id": rid,
            "status": "in-progress",
            "class": {
                "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                "code": "EMER",
            },
            "subject": {"reference": patient},
            "period": {"start": sim_time},
        }
    return {
        "resourceType": "Communication",
        "id": rid,
        "status": "completed",
        "subject": {"reference": patient},
        "sent": sim_time,
        "payload": [{"contentString": f"message {n}"}],
    }


def _kinds(size: int) -> list[str]:
    out: list[str] = []
    for kind, share in MIX:
        out += [kind] * max(1, round(size * share)) if size > 1 else []
    out = (out or ["Observation"])[:size]
    while len(out) < size:
        out.append("Observation")
    return out


class Bench:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.client = httpx.Client(timeout=300.0)
        self.counter = 0
        self.known: list[tuple[str, str]] = []

    def post(self, bundle: dict[str, Any]) -> float:
        t0 = time.perf_counter()
        r = self.client.post(
            self.base, json=bundle, headers={"Content-Type": "application/fhir+json"}
        )
        dt = time.perf_counter() - t0
        if r.status_code >= 300:
            raise SystemExit(f"HAPI refused the bundle: {r.status_code} {r.text[:400]}")
        return dt

    def seed_patients(self) -> None:
        entries = [
            {
                "resource": {"resourceType": "Patient", "id": f"bench-pat-{i}"},
                "request": {"method": "PUT", "url": f"Patient/bench-pat-{i}"},
            }
            for i in range(PATIENTS)
        ]
        self.post({"resourceType": "Bundle", "type": "transaction", "entry": entries})

    def bundle(self, size: int, style: str, update_share: float) -> dict[str, Any]:
        entries: list[dict[str, Any]] = []
        used: set[str] = set()  # HAPI refuses a transaction naming one resource twice (HAPI-0535)
        for kind in _kinds(size):
            self.counter += 1
            n = self.counter
            sim_time = f"2027-03-{1 + n % 28:02d}T{n % 24:02d}:{n % 60:02d}:00Z"
            if style == "put":
                reuse = self.known and (n % 100) < update_share * 100
                if reuse:
                    kind, rid = self.known[n % len(self.known)]
                    reuse = rid not in used
                if not reuse:
                    rid = f"b-{uuid.uuid4().hex[:20]}"
                    self.known.append((kind, rid))
                    if len(self.known) > 5000:
                        self.known = self.known[-5000:]
                used.add(rid)
                entries.append(
                    {
                        "resource": _resource(kind, rid, n, sim_time),
                        "request": {"method": "PUT", "url": f"{kind}/{rid}"},
                    }
                )
            else:
                res = _resource(kind, "x", n, sim_time)
                del res["id"]
                entries.append(
                    {
                        "fullUrl": f"urn:uuid:{uuid.uuid4()}",
                        "resource": res,
                        "request": {"method": "POST", "url": kind},
                    }
                )
        return {"resourceType": "Bundle", "type": "transaction", "entry": entries}

    def run(self, size: int, style: str, reps: int, update_share: float) -> dict[str, Any]:
        lat = [self.post(self.bundle(size, style, update_share)) for _ in range(reps)]
        lat_ms = sorted(x * 1000 for x in lat)
        return {
            "size": size,
            "style": style,
            "update_share": update_share,
            "transactions": reps,
            "p50_ms": round(statistics.median(lat_ms), 1),
            "p90_ms": round(lat_ms[int(0.9 * (reps - 1))], 1),
            "p99_ms": round(lat_ms[int(0.99 * (reps - 1))], 1),
            "max_ms": round(lat_ms[-1], 1),
            "resources_per_s": round(size * reps / sum(lat), 1),
            "transactions_per_s": round(reps / sum(lat), 1),
        }


def main() -> None:
    base, out_path = sys.argv[1], Path(sys.argv[2])
    growth_target = int(sys.argv[3]) if len(sys.argv) > 3 else 300_000
    growth_only = len(sys.argv) > 4 and sys.argv[4] == "growth-only"
    if "working" not in out_path.resolve().parts:
        raise SystemExit("write results under working/")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    b = Bench(base)
    b.seed_patients()
    for _ in range(30):  # warm the JVM before measuring anything
        b.post(b.bundle(10, "put", 0.0))

    results: dict[str, Any] = {"base": base, "sizes": [], "growth": []}
    reps = {1: 400, 10: 300, 50: 150, 200: 60, 1000: 15}
    plan = [("post", 0.0), ("put", 0.0), ("put", 0.4)]
    for style, update_share in [("put", 0.4)] if growth_only else plan:
        for size in [1000] if growth_only else SIZES:
            row = b.run(size, style, reps[size], update_share)
            results["sizes"].append(row)
            print(row, flush=True)

    # Growth: realistic small batches (3 entries, 40% updates) until the database holds a
    # simulated fortnight's worth, sampling latency as it grows.
    written = 0
    checkpoint = growth_target // 10
    while written < growth_target:
        # Bulk the database up quickly with large bundles, then sample small ones.
        while written % checkpoint < checkpoint - 3000 and written < growth_target:
            b.post(b.bundle(50, "put", 0.0))  # 50 is this server's fastest size per resource
            written += 50
        small = b.run(3, "put", 300, 0.4)
        one = b.run(1, "put", 300, 0.4)
        written += 3 * 300 + 300
        written = (written // checkpoint + 1) * checkpoint if written % checkpoint else written
        row = {"resources_in_db_approx": written, "batch3": small, "batch1": one}
        results["growth"].append(row)
        print(
            written,
            "batch3 p50",
            small["p50_ms"],
            "p99",
            small["p99_ms"],
            "| batch1 p50",
            one["p50_ms"],
            "p99",
            one["p99_ms"],
            flush=True,
        )
    out_path.write_text(json.dumps(results, indent=2))
    print("wrote", out_path)


if __name__ == "__main__":
    main()
