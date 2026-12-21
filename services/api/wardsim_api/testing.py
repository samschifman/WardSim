# SPDX-License-Identifier: Apache-2.0
"""Test support: a small in-memory FHIR server, enough of one to test the gateway against.

It versions resources, keeps history, and answers the write forms the gateway supports the way
the real server was seen to (``docs/findings/H1-check2-gateway-capture.md``): a
no-op update keeps its version, a conditional delete does not say what it deleted, a transaction
answers with a location per entry. It is an ``httpx`` transport, so the gateway and the engine's
record writer can both talk to the same one.
"""

from __future__ import annotations

import base64
import copy
import json
from typing import Any
from urllib.parse import parse_qsl, unquote

import httpx

FHIR_JSON = "application/fhir+json"


class FakeFhirServer:
    def __init__(self) -> None:
        #: (type, id) -> every version, oldest first; ``None`` is a deletion.
        self.history: dict[tuple[str, str], list[dict[str, Any] | None]] = {}
        self._next_id = 1000
        self.requests: list[tuple[str, str, dict[str, str]]] = []
        #: Searches held for paging, by id: the ids found, in order, and their type. Emptied by
        #: :meth:`expunge`, as the real server's ``$expunge`` empties its searches.
        self.searches: dict[str, tuple[str, list[str]]] = {}
        #: The address the server writes into its answers, as the real one writes its own.
        self.address = "http://fake/fhir"

    # ------------------------------------------------------------------ the store

    def current(self, kind: str, rid: str) -> dict[str, Any] | None:
        versions = self.history.get((kind, rid))
        return versions[-1] if versions else None

    def _stamp(self, resource: dict[str, Any], version: int) -> dict[str, Any]:
        return {**resource, "meta": {"versionId": str(version)}}

    def _write(self, kind: str, rid: str, resource: dict[str, Any]) -> tuple[int, int]:
        """Store a resource. Returns (http status, version)."""
        versions = self.history.setdefault((kind, rid), [])
        clean = {k: v for k, v in resource.items() if k != "meta"}
        clean.update(resourceType=kind, id=rid)
        if versions and versions[-1] is not None:
            previous = {k: v for k, v in versions[-1].items() if k != "meta"}
            if previous == clean:
                return 200, len(versions)  # nothing changed: the version stays
            versions.append(self._stamp(clean, len(versions) + 1))
            return 200, len(versions)
        versions.append(self._stamp(clean, len(versions) + 1))
        return 201, len(versions)

    def _delete(self, kind: str, rid: str) -> int | None:
        versions = self.history.get((kind, rid))
        if not versions or versions[-1] is None:
            return None
        versions.append(None)
        return len(versions)

    def _matching(self, kind: str, query: str) -> list[str]:
        wanted = dict(parse_qsl(query))
        token = wanted.get("identifier")
        found = []
        for (k, rid), versions in sorted(self.history.items()):
            resource = versions[-1]
            if k != kind or resource is None:
                continue
            if token is None:
                found.append(rid)
                continue
            system, _, value = token.partition("|")
            for identifier in resource.get("identifier", []):
                if identifier.get("system") == system and identifier.get("value") == value:
                    found.append(rid)
        return found

    def expunge(self) -> None:
        """Empty the record and every search held for paging, as a new run's wipe does."""
        self.history.clear()
        self.searches.clear()

    def _page(self, search: str, offset: int, count: int, query: str) -> httpx.Response:
        """One page of a held search, with the links and ``fullUrl`` the real server writes."""
        kind, ids = self.searches[search]
        page = ids[offset : offset + count]
        links = [{"relation": "self", "url": f"{self.address}/{kind}?{query}"}]
        if offset + count < len(ids):
            links.append(
                {
                    "relation": "next",
                    "url": f"{self.address}?_getpages={search}"
                    f"&_getpagesoffset={offset + count}&_count={count}&_bundletype=searchset",
                }
            )
        body = {
            "resourceType": "Bundle",
            "type": "searchset",
            "total": len(ids),
            "link": links,
            "entry": [
                {"fullUrl": f"{self.address}/{kind}/{rid}", "resource": self.current(kind, rid)}
                for rid in page
            ],
        }
        return httpx.Response(200, json=body, headers={"content-type": FHIR_JSON})

    def _new_id(self) -> str:
        self._next_id += 1
        return str(self._next_id)

    # ------------------------------------------------------------------ one write

    def _apply(
        self, method: str, url: str, resource: Any, headers: dict[str, str]
    ) -> tuple[int, dict[str, Any] | None, str]:
        """Do one write. Returns (status, body, location)."""
        path, _, query = url.partition("?")
        parts = [p for p in path.strip("/").split("/") if p]
        kind = parts[0]
        rid = parts[1] if len(parts) > 1 else None
        if method == "POST":
            condition = headers.get("if-none-exist") or headers.get("ifNoneExist")
            if condition:
                existing = self._matching(kind, unquote(condition))
                if existing:
                    current = self.current(kind, existing[0])
                    version = len(self.history[(kind, existing[0])])
                    return 200, current, f"{kind}/{existing[0]}/_history/{version}"
            if not isinstance(resource, dict) or resource.get("status") == "nonsense":
                return 400, {"resourceType": "OperationOutcome"}, ""
            rid = self._new_id()
            status, version = self._write(kind, rid, resource)
            return status, self.current(kind, rid), f"{kind}/{rid}/_history/{version}"
        if method == "PUT":
            if rid is None:
                matches = self._matching(kind, unquote(query))
                rid = matches[0] if matches else self._new_id()
            wanted = headers.get("if-match")
            if wanted:
                # A version-aware update, as HAPI answers one that is out of date.
                held = len(self.history.get((kind, rid), []))
                if wanted.strip().removeprefix("W/").strip('"') != str(held):
                    return 409, {"resourceType": "OperationOutcome"}, ""
            status, version = self._write(kind, rid, resource)
            return status, self.current(kind, rid), f"{kind}/{rid}/_history/{version}"
        if method == "PATCH":
            if rid is None:
                matches = self._matching(kind, unquote(query))
                if not matches:
                    return 404, None, ""
                rid = matches[0]
            current = self.current(kind, rid)
            if current is None:
                return 404, None, ""
            patched = copy.deepcopy(current)
            if isinstance(resource, list):  # JSON Patch
                for operation in resource:
                    patched[operation["path"].lstrip("/")] = operation["value"]
            else:  # FHIRPath Patch
                for parameter in resource.get("parameter", []):
                    parts_ = {p["name"]: p for p in parameter.get("part", [])}
                    name = parts_["path"]["valueString"].split(".", 1)[1]
                    value = next(v for k, v in parts_["value"].items() if k.startswith("value"))
                    patched[name] = value
            status, version = self._write(kind, rid, patched)
            return status, self.current(kind, rid), f"{kind}/{rid}/_history/{version}"
        if method == "DELETE":
            targets = [rid] if rid else self._matching(kind, unquote(query))
            deleted_at: int | None = None
            for target in targets:
                deleted_at = self._delete(kind, target)
            location = f"{kind}/{rid}/_history/{deleted_at}" if rid and deleted_at else ""
            return 200, {"resourceType": "OperationOutcome"}, location
        return 405, None, ""

    # ------------------------------------------------------------ the transport

    def __call__(self, request: httpx.Request) -> httpx.Response:
        headers = {k.lower(): v for k, v in request.headers.items()}
        path = request.url.path.rstrip("/")
        if path == "/fhir" or path.startswith("/fhir/"):
            path = path[len("/fhir") :]  # the base address the clients are given
        query = request.url.query.decode()
        self.requests.append((request.method, path + (f"?{query}" if query else ""), headers))
        body: Any = None
        if request.content:
            try:
                body = json.loads(request.content)
            except ValueError:
                body = None
        if request.method in ("GET", "HEAD"):
            return self._get(path, query)
        if "|" in request.url.raw_path.decode():
            return httpx.Response(400, text="<html>HTTP Status 400 – Bad Request</html>")
        representation = "return=representation" in headers.get("prefer", "")
        if path in ("", "/"):
            return self._bundle(body, representation)
        status, resource, location = self._apply(request.method, f"{path}?{query}", body, headers)
        response_headers = {"content-type": FHIR_JSON}
        if location:
            response_headers["location"] = f"{self.address}/{location}"
        content = resource if (representation or request.method == "DELETE") else None
        return httpx.Response(status, json=content, headers=response_headers)

    def _bundle(self, bundle: Any, representation: bool) -> httpx.Response:
        if not isinstance(bundle, dict):
            return httpx.Response(400, json={"resourceType": "OperationOutcome"})
        entries = bundle.get("entry", [])
        ids = [
            f"{e['request']['url']}" for e in entries if e.get("request", {}).get("method") == "PUT"
        ]
        if bundle.get("type") == "transaction" and len(ids) != len(set(ids)):
            diagnostics = "HAPI-0535: Transaction bundle contains multiple resources with ID"
            issue = {"severity": "error", "code": "processing", "diagnostics": diagnostics}
            return httpx.Response(400, json={"resourceType": "OperationOutcome", "issue": [issue]})
        out = []
        for entry in entries:
            request = entry["request"]
            resource = entry.get("resource")
            if request["method"] == "PATCH" and isinstance(resource, dict):
                resource = json.loads(base64.b64decode(resource["data"]))
            headers = {"if-none-exist": request["ifNoneExist"]} if "ifNoneExist" in request else {}
            status, stored, location = self._apply(
                request["method"], request["url"], resource, headers
            )
            answer: dict[str, Any] = {"response": {"status": str(status)}}
            if location:
                answer["response"]["location"] = location
            if representation and stored is not None and request["method"] != "DELETE":
                answer["resource"] = stored
            out.append(answer)
        kind = f"{bundle.get('type')}-response"
        body = {"resourceType": "Bundle", "type": kind, "entry": out}
        return httpx.Response(200, json=body, headers={"content-type": FHIR_JSON})

    def _get(self, path: str, query: str) -> httpx.Response:
        parts = [p for p in path.strip("/").split("/") if p]
        if parts and parts[0] == "fhir":
            parts = parts[1:]
        if not parts:
            wanted = dict(parse_qsl(query))
            search = wanted.get("_getpages")
            if search is None:
                return httpx.Response(404, json={})
            if search not in self.searches:
                outcome = {
                    "resourceType": "OperationOutcome",
                    "issue": [{"severity": "error", "code": "processing"}],
                }
                return httpx.Response(410, json=outcome, headers={"content-type": FHIR_JSON})
            offset, count = int(wanted["_getpagesoffset"]), int(wanted["_count"])
            return self._page(search, offset, count, query)
        if parts == ["metadata"]:
            statement = {
                "resourceType": "CapabilityStatement",
                "status": "active",
                "rest": [
                    {
                        "mode": "server",
                        "resource": [
                            {"type": "Task"},
                            {"type": "Subscription"},
                            {"type": "Patient"},
                        ],
                        "operation": [{"name": "expunge"}, {"name": "validate"}],
                    }
                ],
            }
            return httpx.Response(200, json=statement, headers={"content-type": FHIR_JSON})
        if len(parts) == 4 and parts[2] == "_history":
            versions = self.history.get((parts[0], parts[1]), [])
            index = int(parts[3]) - 1
            if 0 <= index < len(versions) and versions[index] is not None:
                return httpx.Response(200, json=versions[index])
            return httpx.Response(410 if 0 <= index < len(versions) else 404, json={})
        if len(parts) == 3 and parts[2] == "_history":
            versions = self.history.get((parts[0], parts[1]), [])
            entries = [
                {"resource": v} if v is not None else {"request": {"method": "DELETE"}}
                for v in versions
            ]
            return httpx.Response(
                200, json={"resourceType": "Bundle", "entry": list(reversed(entries))}
            )
        if len(parts) == 2:
            current = self.current(parts[0], parts[1])
            if current is None:
                return httpx.Response(404, json={"resourceType": "OperationOutcome"})
            return httpx.Response(200, json=current, headers={"content-type": FHIR_JSON})
        if len(parts) == 1 and "_count" in dict(parse_qsl(query)):
            search = f"s{len(self.searches) + 1}"
            ids = self._matching(parts[0], unquote(query))
            self.searches[search] = (parts[0], ids)
            return self._page(search, 0, int(dict(parse_qsl(query))["_count"]), query)
        if len(parts) == 1:
            found = [
                self.current(parts[0], rid) for rid in self._matching(parts[0], unquote(query))
            ]
            body = {
                "resourceType": "Bundle",
                "type": "searchset",
                "entry": [{"resource": r} for r in found],
            }
            return httpx.Response(200, json=body, headers={"content-type": FHIR_JSON})
        return httpx.Response(404, json={})
