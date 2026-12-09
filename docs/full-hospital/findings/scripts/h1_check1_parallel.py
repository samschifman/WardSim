# SPDX-License-Identifier: Apache-2.0
"""H1 check 1, supplement: does sending several bundles at once help?

The main measurement is sequential, because the engine's clock waits for each batch. But one
*flush* of many independent resources could be split into several bundles sent side by side.
This measures resources per second for a fixed amount of work split across 1, 2, 4 and 8
connections, 50 resources to a bundle.

Usage::

    uv run python docs/full-hospital/findings/scripts/h1_check1_parallel.py \\
        http://localhost:18080/fhir working/h1/check1-parallel.json
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

BUNDLE = 50
BUNDLES = 80


def bundle(seed: int) -> dict[str, Any]:
    entries = []
    for i in range(BUNDLE):
        rid = f"p-{uuid.uuid4().hex[:20]}"
        entries.append(
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": rid,
                    "status": "final",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4"}]},
                    "subject": {"reference": f"Patient/bench-pat-{(seed + i) % 400}"},
                    "valueQuantity": {"value": 60 + i, "unit": "/min"},
                },
                "request": {"method": "PUT", "url": f"Observation/{rid}"},
            }
        )
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}


def main() -> None:
    base, out_path = sys.argv[1].rstrip("/"), Path(sys.argv[2])
    if "working" not in out_path.resolve().parts:
        raise SystemExit("write results under working/")
    rows = []
    with httpx.Client(timeout=300.0, limits=httpx.Limits(max_connections=16)) as client:

        def send(seed: int) -> None:
            r = client.post(
                base, json=bundle(seed), headers={"Content-Type": "application/fhir+json"}
            )
            r.raise_for_status()

        for workers in [1, 2, 4, 8]:
            t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                list(pool.map(send, range(BUNDLES)))
            dt = time.perf_counter() - t0
            row = {
                "connections": workers,
                "resources": BUNDLE * BUNDLES,
                "seconds": round(dt, 2),
                "resources_per_s": round(BUNDLE * BUNDLES / dt, 1),
            }
            rows.append(row)
            print(row, flush=True)
    out_path.write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
