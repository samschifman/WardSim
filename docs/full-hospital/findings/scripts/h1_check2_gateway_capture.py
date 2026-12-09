# SPDX-License-Identifier: Apache-2.0
"""H1 check 2: can a proxy in front of HAPI report what an agent's write changed?

Throwaway code, kept as evidence for ``H1-check2-gateway-capture.md``. It stands a small proxy
(an ASGI application) in front of a HAPI server, pushes each awkward FHIR write form through it,
and records for each whether the proxy could establish:

* the **after** state — the resource as stored;
* the **before** state — the resource as it was, or the fact that it did not exist;
* the **caller** — taken from the Authorization header.

The proxy's method, which is the finding:

* it forces ``Prefer: return=representation`` on every write, so HAPI's answer carries the stored
  resource and its new version number;
* the before state is read from **history** — version N-1 of the same resource — *after* the
  write, so there is no read-then-write race with another caller;
* for a transaction or batch bundle it does the same per entry, from the response bundle.

Usage::

    uv run python docs/full-hospital/findings/scripts/h1_check2_gateway_capture.py \\
        http://localhost:18080/fhir working/h1/check2.json
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

LOCATION = re.compile(r"(?P<type>[A-Za-z]+)/(?P<id>[A-Za-z0-9\-.]+)/_history/(?P<v>\d+)")
CAPTURED: list[dict[str, Any]] = []
HOP_HEADERS = {"content-length", "transfer-encoding", "content-encoding", "connection", "host"}


def build_proxy(upstream: str) -> Starlette:
    client = httpx.AsyncClient(base_url=upstream, timeout=60.0)

    async def version(rtype: str, rid: str, v: int) -> dict[str, Any] | None:
        if v < 1:
            return None
        r = await client.get(f"/{rtype}/{rid}/_history/{v}")
        if r.status_code == 200:
            body: dict[str, Any] = r.json()
            return body
        return None  # 410 Gone: that version is a deletion marker

    async def change(rtype: str, rid: str, v: int, after: dict[str, Any] | None) -> dict[str, Any]:
        return {
            "type": rtype,
            "id": rid,
            "version": v,
            "before": await version(rtype, rid, v - 1),
            "after": after,
        }

    async def handle(request: Request) -> Response:
        body = await request.body()
        headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_HEADERS}
        caller = headers.get("authorization", "")
        wants_minimal = "return=minimal" in headers.get("prefer", "")
        is_write = request.method in {"POST", "PUT", "PATCH", "DELETE"}
        if is_write:
            headers["prefer"] = "return=representation"
        url = "/" + request.path_params["path"]
        if request.url.query:
            url += "?" + request.url.query
        r = await client.request(request.method, url, content=body, headers=headers)

        changes: list[dict[str, Any]] = []
        note = ""
        if is_write and r.status_code < 300:
            payload: Any = None
            if r.content:
                try:
                    payload = r.json()
                except ValueError:
                    payload = None
            if isinstance(payload, dict) and payload.get("resourceType") == "Bundle":
                for entry in payload.get("entry", []):
                    loc = LOCATION.search(entry.get("response", {}).get("location", ""))
                    if loc:
                        changes.append(
                            await change(
                                loc["type"], loc["id"], int(loc["v"]), entry.get("resource")
                            )
                        )
                    else:
                        note = "a bundle entry carried no location"
            else:
                loc = LOCATION.search(
                    r.headers.get("content-location", "") or r.headers.get("location", "")
                )
                if loc is None and isinstance(payload, dict) and "meta" in payload:
                    rid, ver = payload.get("id"), payload["meta"].get("versionId")
                    if rid and ver:
                        loc = LOCATION.search(f"{payload['resourceType']}/{rid}/_history/{ver}")
                if request.method == "DELETE":
                    path_match = re.fullmatch(r"/([A-Za-z]+)/([A-Za-z0-9\-.]+)", url.split("?")[0])
                    if path_match:
                        hist = await client.get(
                            f"/{path_match[1]}/{path_match[2]}/_history?_count=2"
                        )
                        entries = hist.json().get("entry", []) if hist.status_code == 200 else []
                        before = next((e["resource"] for e in entries if "resource" in e), None)
                        changes.append(
                            {
                                "type": path_match[1],
                                "id": path_match[2],
                                "version": None,
                                "before": before,
                                "after": None,
                            }
                        )
                    else:
                        note = "a conditional delete names no resource; ids are not returned"
                elif loc:
                    after = payload if isinstance(payload, dict) and "id" in payload else None
                    changes.append(await change(loc["type"], loc["id"], int(loc["v"]), after))
                else:
                    note = "no version could be read from the response"
        CAPTURED.append(
            {
                "method": request.method,
                "url": url,
                "status": r.status_code,
                "caller": caller,
                "changes": changes,
                "note": note,
            }
        )
        out_headers = {k: v for k, v in r.headers.items() if k.lower() not in HOP_HEADERS}
        content = b"" if (wants_minimal and r.status_code < 300) else r.content
        return Response(content=content, status_code=r.status_code, headers=out_headers)

    return Starlette(
        routes=[
            Route(
                "/{path:path}",
                handle,
                methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            )
        ]
    )


def task(rid: str | None, status: str, tag: str) -> dict[str, Any]:
    res: dict[str, Any] = {
        "resourceType": "Task",
        "status": status,
        "intent": "order",
        "description": tag,
        "identifier": [{"system": "urn:h1", "value": tag}],
    }
    if rid:
        res["id"] = rid
    return res


def summarise(name: str, expect_before: bool, expect_after: bool) -> dict[str, Any]:
    cap = CAPTURED[-1]
    ch = cap["changes"]
    return {
        "form": name,
        "status": cap["status"],
        "changes_reported": len(ch),
        "after_captured": all(c["after"] is not None for c in ch) if ch else False,
        "before_captured": all(c["before"] is not None for c in ch) if ch else False,
        "expected_before": expect_before,
        "expected_after": expect_after,
        "caller_captured": cap["caller"] == "Bearer agent-7",
        "note": cap["note"],
        "detail": [
            {
                "ref": f"{c['type']}/{c['id']}",
                "version": c["version"],
                "before_status": (c["before"] or {}).get("status"),
                "after_status": (c["after"] or {}).get("status"),
            }
            for c in ch
        ],
    }


async def main() -> None:
    upstream, out_path = sys.argv[1], Path(sys.argv[2])
    if "working" not in out_path.resolve().parts:
        raise SystemExit("write results under working/")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    app = build_proxy(upstream.rstrip("/"))
    transport = httpx.ASGITransport(app=app)
    fhir = {"Content-Type": "application/fhir+json", "Authorization": "Bearer agent-7"}
    run = uuid.uuid4().hex[:8]
    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(transport=transport, base_url="http://proxy") as c:
        # 1. create
        r = await c.post("/Task", json=task(None, "requested", f"{run}-a"), headers=fhir)
        results.append(summarise("create (POST)", False, True))
        a_id = r.json()["id"]

        # 2. create, caller asked for a minimal response
        await c.post(
            "/Task",
            json=task(None, "requested", f"{run}-min"),
            headers={**fhir, "Prefer": "return=minimal"},
        )
        results.append(summarise("create, client sent Prefer: return=minimal", False, True))

        # 3. update by id
        await c.put(f"/Task/{a_id}", json=task(a_id, "in-progress", f"{run}-a"), headers=fhir)
        results.append(summarise("update (PUT by id)", True, True))

        # 4. update-as-create with a client-chosen id
        b_id = f"h1-{run}-b"
        await c.put(f"/Task/{b_id}", json=task(b_id, "requested", f"{run}-b"), headers=fhir)
        results.append(summarise("create by PUT with a client-assigned id", False, True))

        # 5. no-op update: identical content
        await c.put(f"/Task/{b_id}", json=task(b_id, "requested", f"{run}-b"), headers=fhir)
        results.append(summarise("update with identical content (no new version)", True, True))

        # 6. conditional create, no match
        await c.post(
            "/Task",
            json=task(None, "requested", f"{run}-c"),
            headers={**fhir, "If-None-Exist": f"identifier=urn:h1|{run}-c"},
        )
        results.append(summarise("conditional create, nothing matches", False, True))

        # 7. conditional create, already exists
        await c.post(
            "/Task",
            json=task(None, "requested", f"{run}-c"),
            headers={**fhir, "If-None-Exist": f"identifier=urn:h1|{run}-c"},
        )
        results.append(
            summarise("conditional create, already exists (nothing written)", True, True)
        )

        # 8. conditional update, one match
        await c.put(
            f"/Task?identifier=urn:h1%7C{run}-c",
            json=task(None, "completed", f"{run}-c"),
            headers=fhir,
        )
        results.append(summarise("conditional update, one match", True, True))

        # 9. conditional update, no match (creates)
        await c.put(
            f"/Task?identifier=urn:h1%7C{run}-d",
            json=task(None, "requested", f"{run}-d"),
            headers=fhir,
        )
        results.append(summarise("conditional update, nothing matches (creates)", False, True))

        # 10. JSON Patch
        await c.patch(
            f"/Task/{a_id}",
            content=json.dumps([{"op": "replace", "path": "/status", "value": "on-hold"}]),
            headers={**fhir, "Content-Type": "application/json-patch+json"},
        )
        results.append(summarise("PATCH (JSON Patch)", True, True))

        # 11. FHIRPath Patch
        params = {
            "resourceType": "Parameters",
            "parameter": [
                {
                    "name": "operation",
                    "part": [
                        {"name": "type", "valueCode": "replace"},
                        {"name": "path", "valueString": "Task.status"},
                        {"name": "value", "valueCode": "completed"},
                    ],
                }
            ],
        }
        await c.patch(f"/Task/{a_id}", json=params, headers=fhir)
        results.append(summarise("PATCH (FHIRPath Patch)", True, True))

        # 12. conditional patch
        await c.patch(
            f"/Task?identifier=urn:h1%7C{run}-d",
            content=json.dumps([{"op": "replace", "path": "/status", "value": "accepted"}]),
            headers={**fhir, "Content-Type": "application/json-patch+json"},
        )
        results.append(summarise("conditional PATCH, one match", True, True))

        # 13. delete by id
        await c.delete(f"/Task/{b_id}", headers=fhir)
        results.append(summarise("delete by id", True, False))

        # 14. conditional delete
        await c.delete(f"/Task?identifier=urn:h1%7C{run}-d", headers=fhir)
        results.append(summarise("conditional delete", True, False))

        # 15. transaction mixing create, update, patch-free delete and conditional create
        e_id = f"h1-{run}-e"
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": [
                {
                    "fullUrl": f"urn:uuid:{uuid.uuid4()}",
                    "resource": task(None, "requested", f"{run}-t1"),
                    "request": {"method": "POST", "url": "Task"},
                },
                {
                    "resource": task(a_id, "failed", f"{run}-a"),
                    "request": {"method": "PUT", "url": f"Task/{a_id}"},
                },
                {
                    "resource": task(e_id, "requested", f"{run}-e"),
                    "request": {"method": "PUT", "url": f"Task/{e_id}"},
                },
                {
                    "fullUrl": f"urn:uuid:{uuid.uuid4()}",
                    "resource": task(None, "requested", f"{run}-t2"),
                    "request": {
                        "method": "POST",
                        "url": "Task",
                        "ifNoneExist": f"identifier=urn:h1|{run}-t2",
                    },
                },
            ],
        }
        await c.post("/", json=bundle, headers=fhir)
        results.append(
            summarise("transaction: two creates, an update, a conditional create", True, True)
        )

        # 16. transaction containing a delete
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": [
                {"request": {"method": "DELETE", "url": f"Task/{e_id}"}},
                {
                    "resource": task(a_id, "completed", f"{run}-a"),
                    "request": {"method": "PUT", "url": f"Task/{a_id}"},
                },
            ],
        }
        await c.post("/", json=bundle, headers=fhir)
        results.append(summarise("transaction containing a delete", True, True))

        # 17. transaction containing a patch
        patch_body = json.dumps([{"op": "replace", "path": "/status", "value": "on-hold"}])
        import base64

        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": [
                {
                    "resource": {
                        "resourceType": "Binary",
                        "contentType": "application/json-patch+json",
                        "data": base64.b64encode(patch_body.encode()).decode(),
                    },
                    "request": {"method": "PATCH", "url": f"Task/{a_id}"},
                }
            ],
        }
        await c.post("/", json=bundle, headers=fhir)
        results.append(summarise("transaction containing a PATCH", True, True))

        # 18. batch bundle (independent entries)
        bundle = {
            "resourceType": "Bundle",
            "type": "batch",
            "entry": [
                {
                    "resource": task(None, "requested", f"{run}-b1"),
                    "request": {"method": "POST", "url": "Task"},
                },
                {
                    "resource": task(a_id, "in-progress", f"{run}-a"),
                    "request": {"method": "PUT", "url": f"Task/{a_id}"},
                },
            ],
        }
        await c.post("/", json=bundle, headers=fhir)
        results.append(summarise("batch bundle: a create and an update", True, True))

        # 19. a refused write: invalid resource
        await c.post("/Task", json={"resourceType": "Task", "status": "nonsense"}, headers=fhir)
        results.append(summarise("invalid resource (HAPI refuses)", False, False))

    out_path.write_text(json.dumps(results, indent=2))
    for row in results:
        print(
            f"{row['form']:<62} http {row['status']} changes={row['changes_reported']} "
            f"after={row['after_captured']} before={row['before_captured']} "
            f"caller={row['caller_captured']} {row['note']}"
        )
        for d in row["detail"]:
            print(f"      {d}")


if __name__ == "__main__":
    asyncio.run(main())
