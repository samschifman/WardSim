# SPDX-License-Identifier: Apache-2.0
"""The FHIR gateway: the world face (full-hospital ARCHITECTURE §10.1).

Agents read and act entirely through FHIR, at this service's ``/fhir`` address. The gateway sits
in front of the FHIR server and does three things.

**Reads pass straight through**, so agents have the whole FHIR search API. The gateway adds an
identity check and tells the engine, which records the read.

**Writes are forwarded, and the engine is told what changed before the agent is answered.** How
the change is established is the finding of ``findings/H1-check2-gateway-capture.md``:

1. ``Prefer: return=representation`` is forced on every write, so the server's answer carries the
   stored resource and its new version.
2. The before state is read from **history** — the version before — after the write, so there is
   no read-then-write race.
3. A transaction or batch bundle is handled the same way, entry by entry.

**A short list of writes is refused**, each with an OperationOutcome saying why: conditional
delete, cascading delete, Subscriptions, administrative operations, bundles that are not
transactions or batches, XML Patch, asynchronous requests, method overrides, and any form of
write not on the tested list. Refusals are about *form*. Nothing an agent writes is refused for
making no sense: valid FHIR is stored, and the world's consequences are the only feedback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .identity import Caller

logger = logging.getLogger(__name__)

LOCATION = re.compile(r"(?P<type>[A-Za-z]+)/(?P<id>[A-Za-z0-9\-.]+)/_history/(?P<v>\d+)")
RESOURCE_PATH = re.compile(r"^([A-Z][A-Za-z]+)(?:/([A-Za-z0-9\-.]+))?$")
HOP_HEADERS = {"content-length", "transfer-encoding", "content-encoding", "connection", "host"}
FHIR_JSON = "application/fhir+json"
#: Operations that may be invoked with a write method.
ALLOWED_OPERATIONS = {"$validate"}

REFUSALS = {
    "conditional_delete": (
        422,
        "WardSim does not support conditional delete. "
        "Search for the resource, then delete it by id.",
    ),
    "cascade": (422, "WardSim does not support cascading delete. Delete each resource by id."),
    "subscription": (
        422,
        "WardSim does not support FHIR Subscriptions. "
        "Changes are published on the WardSim event stream.",
    ),
    "operation": (405, "WardSim does not allow this operation."),
    "bundle_type": (422, "WardSim accepts only transaction and batch bundles at the server base."),
    "xml_patch": (422, "WardSim supports JSON Patch and FHIRPath Patch only."),
    "async": (422, "WardSim does not support asynchronous requests."),
    "override": (422, "WardSim does not support method override headers."),
    "unknown": (422, "WardSim does not support this form of write."),
    "forbidden": (403, "An identity with access is required."),
    "unavailable": (
        503,
        "The simulated hospital did not take this write, so it was not kept: nothing changed. "
        "Send it again.",
    ),
}


def outcome(code: str, text: str) -> dict[str, Any]:
    return {
        "resourceType": "OperationOutcome",
        "issue": [{"severity": "error", "code": code, "diagnostics": text}],
    }


@dataclass
class Result:
    """What the gateway answers with."""

    status: int
    content: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def refused(cls, reason: str) -> Result:
        status, text = REFUSALS[reason]
        code = {"forbidden": "forbidden", "unavailable": "transient"}.get(reason, "not-supported")
        headers = {"content-type": FHIR_JSON}
        if reason == "unavailable":
            headers["retry-after"] = "1"
        return cls(status, json.dumps(outcome(code, text)).encode(), headers)


class EngineLink(Protocol):
    """How the gateway tells the engine things: the internal contract."""

    async def started(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def read(self, message: dict[str, Any]) -> None: ...


def refusal_for(
    method: str, path: str, query: str, headers: dict[str, str], body: bytes
) -> str | None:
    """The reason a write is refused, or ``None`` if its form is supported."""
    lower = {k.lower(): v for k, v in headers.items()}
    if "x-http-method-override" in lower or "x-http-method" in lower:
        return "override"
    if "respond-async" in lower.get("prefer", ""):
        return "async"
    segments = [s for s in path.split("/") if s]
    operation = next((s for s in segments if s.startswith("$")), None)
    if operation is not None:
        return None if operation in ALLOWED_OPERATIONS else "operation"
    if segments and segments[0] == "Subscription":
        return "subscription"
    if method == "POST" and not segments:
        return _bundle_refusal(body)
    match = RESOURCE_PATH.match("/".join(segments))
    if match is None:
        return "unknown"
    has_id = match.group(2) is not None
    if method == "DELETE":
        if "_cascade" in query or "x-cascade" in lower:
            return "cascade"
        return None if has_id and not query else "conditional_delete"
    if method == "PATCH":
        if "xml-patch" in lower.get("content-type", ""):
            return "xml_patch"
        return None if has_id or query else "unknown"
    if method == "PUT":
        return None if has_id or query else "unknown"
    if method == "POST":
        return None if not has_id else "unknown"
    return "unknown"


def _bundle_refusal(body: bytes) -> str | None:
    try:
        bundle = json.loads(body)
    except ValueError:
        return None  # not JSON: the server will say what is wrong with it
    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        return "unknown"
    if bundle.get("type") not in ("transaction", "batch"):
        return "bundle_type"
    for entry in bundle.get("entry", []):
        request = entry.get("request", {}) if isinstance(entry, dict) else {}
        method, url = str(request.get("method", "")), str(request.get("url", ""))
        resource = entry.get("resource") or {}
        if (
            url.split("?")[0].split("/")[0] == "Subscription"
            or resource.get("resourceType") == "Subscription"
        ):
            return "subscription"
        if method == "DELETE" and "?" in url:
            return "conditional_delete"
        if "$" in url and method != "GET":
            return "operation"
    return None


def _resources_written(method: str, path: str, body: bytes) -> set[str]:
    """The resources a write names by id — ``Type/id`` — to be written one at a time (A14). A
    create gets a new id from the server, so nothing else can be writing to it."""
    if method in ("PUT", "PATCH", "DELETE"):
        match = RESOURCE_PATH.match(path)
        return {f"{match.group(1)}/{match.group(2)}"} if match and match.group(2) else set()
    if method == "POST" and not path:
        try:
            bundle = json.loads(body)
        except ValueError:
            return set()
        found = set()
        for entry in (bundle.get("entry") or []) if isinstance(bundle, dict) else []:
            request = entry.get("request", {}) if isinstance(entry, dict) else {}
            url = str(request.get("url", "")).split("?")[0]
            match = RESOURCE_PATH.match(url.strip("/"))
            if request.get("method") in ("PUT", "PATCH", "DELETE") and match and match.group(2):
                found.add(f"{match.group(1)}/{match.group(2)}")
        return found
    return set()


class Gateway:
    """Forwards FHIR to the server and reports changes to the engine."""

    def __init__(self, http: httpx.AsyncClient, engine: EngineLink) -> None:
        self._http = http
        self._engine = engine
        #: One write at a time to a resource, from the server's commit to the engine's taking
        #: it in, so the engine sees each resource's versions in the order they were made (A14).
        self._locks: dict[str, asyncio.Lock] = {}

    async def handle(
        self,
        method: str,
        path: str,
        query: str,
        headers: dict[str, str],
        body: bytes,
        caller: Caller,
    ) -> Result:
        method = method.upper()
        path = path.strip("/")
        segments = [s for s in path.split("/") if s]
        is_search = method == "POST" and bool(segments) and segments[-1] == "_search"
        if method in ("GET", "HEAD") or is_search:
            return await self._read(method, path, query, headers, body, caller)
        reason = refusal_for(method, path, query, headers, body)
        if reason is not None:
            return Result.refused(reason)
        return await self._write(method, path, query, headers, body, caller)

    # -------------------------------------------------------------------- reads

    async def _read(
        self,
        method: str,
        path: str,
        query: str,
        headers: dict[str, str],
        body: bytes,
        caller: Caller,
    ) -> Result:
        if path == "metadata":
            return await self.capability_statement()
        forward = self._forward_headers(headers)
        # The server caches search results per URL; an agent must see writes made a moment ago.
        forward["cache-control"] = "no-cache"
        response = await self._http.request(
            method, self._url(path, query), content=body, headers=forward
        )
        await self._engine.read(
            {
                "method": method,
                "path": self._url(path, query),
                "status": response.status_code,
                "caller": caller.as_body(),
                "traceparent": headers.get("traceparent"),
            }
        )
        return self._result(response, response.content)

    # ------------------------------------------------------------------- writes

    async def _write(
        self,
        method: str,
        path: str,
        query: str,
        headers: dict[str, str],
        body: bytes,
        caller: Caller,
    ) -> Result:
        request_id = uuid.uuid4().hex
        about = {
            "requestId": request_id,
            "method": method,
            "path": self._url(path, query),
            "caller": caller.as_body(),
            "traceparent": headers.get("traceparent"),
        }
        # 1. Request started. The engine holds its clock and finishes the instant in hand before
        #    it answers, so this write and the engine's own batch never race for one resource.
        #    If it does not answer, nothing is written (A15).
        started = await self._engine.started(about)
        if started.get("status") != "ok":
            forbidden = started.get("code") == "forbidden"
            return Result.refused("forbidden" if forbidden else "unavailable")
        locks = [self._lock(key) for key in sorted(_resources_written(method, path, body))]
        try:
            for lock in locks:
                await lock.acquire()
            wants_minimal = "return=minimal" in headers.get("prefer", "")
            forward = self._forward_headers(headers)
            forward["prefer"] = "return=representation"
            response = await self._http.request(
                method, self._url(path, query), content=body, headers=forward
            )
            if response.status_code < 300:
                # 2. Resource changed: from this, to that, by this caller. The engine reacts —
                #    and settles — before this returns. If it does not take it in, the write is
                #    undone on the server, so the record never holds what the hospital never saw,
                #    and the agent is told to send it again (A15).
                changes = await self._changes(method, path, response)
                if changes:
                    taken = await self._engine.changed({**about, "changes": changes})
                    if taken.get("status") != "ok":
                        await self._undo(changes)
                        return Result.refused("unavailable")
            content = b"" if (wants_minimal and response.status_code < 300) else response.content
            result = self._result(response, content)
            # The id the events this write causes will carry in `causedby` (H37).
            result.headers["x-wardsim-request"] = request_id
            return result
        finally:
            for lock in reversed(locks):
                if lock.locked():
                    lock.release()
            # 3. Request finished.
            await self._engine.finished(about)

    def _lock(self, key: str) -> asyncio.Lock:
        lock = self._locks.get(key)
        if lock is None:
            lock = self._locks[key] = asyncio.Lock()
        if len(self._locks) > 4096:  # let go of those nobody holds
            self._locks = {k: v for k, v in self._locks.items() if v.locked() or k == key}
        return lock

    async def _undo(self, changes: list[dict[str, Any]]) -> None:
        """Put the server back as it was before a write the engine did not take in (A15)."""
        for change in reversed(changes):
            kind, resource_id, before = change["type"], change["id"], change.get("before")
            try:
                if before is None:
                    response = await self._http.delete(f"/{kind}/{resource_id}")
                else:
                    restored = {k: v for k, v in before.items() if k != "meta"}
                    response = await self._http.put(
                        f"/{kind}/{resource_id}",
                        content=json.dumps(restored).encode(),
                        headers={"content-type": FHIR_JSON},
                    )
                if response.status_code >= 300:
                    raise RuntimeError(f"{response.status_code} {response.text[:200]}")
            except Exception:
                # The record now holds what the hospital never saw; the observer face's
                # divergence shows it, and this says how it came about.
                logger.exception("an untaken write to %s/%s could not be undone", kind, resource_id)

    async def _changes(
        self, method: str, path: str, response: httpx.Response
    ) -> list[dict[str, Any]]:
        payload: Any = None
        if response.content:
            try:
                payload = response.json()
            except ValueError:
                payload = None
        if isinstance(payload, dict) and payload.get("resourceType") == "Bundle":
            changes = []
            for entry in payload.get("entry", []):
                location = LOCATION.search(str(entry.get("response", {}).get("location", "")))
                if location:
                    after = entry.get("resource")
                    status = str(entry.get("response", {}).get("status", ""))
                    deleted = (
                        after is None
                        and status.startswith(("204", "200"))
                        and "Outcome" not in str(after)
                    )
                    changes.append(
                        await self._change(
                            location["type"],
                            location["id"],
                            int(location["v"]),
                            after,
                            deleted=deleted,
                        )
                    )
            return changes
        if method == "DELETE":
            match = RESOURCE_PATH.match(path)
            if match is None or match.group(2) is None:
                return []
            before = await self._latest_before_delete(match.group(1), match.group(2))
            return [
                {
                    "type": match.group(1),
                    "id": match.group(2),
                    "version": None,
                    "before": before,
                    "after": None,
                }
            ]
        location = LOCATION.search(
            response.headers.get("content-location", "") or response.headers.get("location", "")
        )
        resource = payload if isinstance(payload, dict) and "id" in payload else None
        if location is None and resource is not None and "meta" in resource:
            version = resource["meta"].get("versionId")
            if version:
                location = LOCATION.search(
                    f"{resource['resourceType']}/{resource['id']}/_history/{version}"
                )
        if location is None:
            return []
        return [await self._change(location["type"], location["id"], int(location["v"]), resource)]

    async def _change(
        self, kind: str, resource_id: str, version: int, after: Any, *, deleted: bool = False
    ) -> dict[str, Any]:
        before = await self._version(kind, resource_id, version - 1)
        if after is None and not deleted:
            # The answer did not carry the resource (a no-op in a bundle): read what is stored.
            after = await self._version(kind, resource_id, version)
        return {
            "type": kind,
            "id": resource_id,
            "version": version,
            "before": before,
            "after": after,
        }

    async def _version(self, kind: str, resource_id: str, version: int) -> dict[str, Any] | None:
        if version < 1:
            return None
        response = await self._http.get(f"/{kind}/{resource_id}/_history/{version}")
        if response.status_code == 200:
            body: dict[str, Any] = response.json()
            return body
        return None  # that version is a deletion marker

    async def _latest_before_delete(self, kind: str, resource_id: str) -> dict[str, Any] | None:
        response = await self._http.get(f"/{kind}/{resource_id}/_history", params={"_count": "2"})
        if response.status_code != 200:
            return None
        for entry in response.json().get("entry", []):
            if "resource" in entry:
                found: dict[str, Any] = entry["resource"]
                return found
        return None

    # ------------------------------------------------------ capability statement

    async def capability_statement(self) -> Result:
        """What the gateway supports and what it refuses, built on the server's own statement."""
        response = await self._http.get("/metadata")
        try:
            statement = response.json()
        except ValueError:
            return self._result(response, response.content)
        if not isinstance(statement, dict) or response.status_code != 200:
            return self._result(response, response.content)
        statement["software"] = {"name": "WardSim FHIR gateway"}
        refusals = "; ".join(text for _, text in REFUSALS.values() if "identity" not in text)
        for rest in statement.get("rest", []):
            rest["documentation"] = (
                "Reads pass straight through to the FHIR server. Writes are forwarded and reported "
                "to the simulator, which reacts before the response is returned. Valid FHIR is "
                "always stored; nothing is refused for its meaning. Refused, by form: " + refusals
            )
            rest["resource"] = [
                r for r in rest.get("resource", []) if r.get("type") != "Subscription"
            ]
            # The refusals FHIR's own elements can say, said there too (H39).
            for resource in rest["resource"]:
                resource["conditionalDelete"] = "not-supported"
            rest["security"] = {
                **(rest.get("security") or {}),
                "description": REFUSALS["forbidden"][1],
            }
            rest["operation"] = [
                o for o in rest.get("operation", []) if f"${o.get('name')}" in ALLOWED_OPERATIONS
            ]
        return Result(200, json.dumps(statement).encode(), {"content-type": FHIR_JSON})

    # ---------------------------------------------------------------- internals

    @staticmethod
    def _url(path: str, query: str) -> str:
        return f"/{path}" + (f"?{query}" if query else "")

    @staticmethod
    def _forward_headers(headers: dict[str, str]) -> dict[str, str]:
        # The caller's credentials are for the gateway, not for the FHIR server behind it.
        skip = HOP_HEADERS | {"authorization"}
        return {k.lower(): v for k, v in headers.items() if k.lower() not in skip}

    @staticmethod
    def _result(response: httpx.Response, content: bytes) -> Result:
        headers = {k: v for k, v in response.headers.items() if k.lower() not in HOP_HEADERS}
        return Result(response.status_code, content, headers)
