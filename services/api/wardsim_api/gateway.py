# SPDX-License-Identifier: Apache-2.0
"""The FHIR gateway: the world face (ARCHITECTURE §10.1).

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
from urllib.parse import urlsplit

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
    "stale": (
        409,
        "The run this write was made in has ended, so the simulated hospital did not take it, "
        "and the record it was written to is gone. Read the record of the run now going before "
        "acting again.",
    ),
    "not_started": (
        409,
        "A run has been made and its clock has not started: a write now would be stored in the "
        "record and never seen by the simulated hospital. Wait until the run has started.",
    ),
    "page_gone": (
        410,
        "This page belongs to a search the record no longer holds: the run it was begun in has "
        "ended, and the record was emptied for the next, or the search has expired. Search again.",
    ),
    "uncertain": (
        500,
        "The simulated hospital did not take this write, and it could not be taken back out of "
        "the record: the record may hold it although the hospital never saw it. Read the "
        "resource before sending anything again.",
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
        code = {
            "forbidden": "forbidden",
            "unavailable": "transient",
            "uncertain": "exception",
            "stale": "conflict",
            "not_started": "conflict",
            "page_gone": "not-found",
        }.get(reason, "not-supported")
        headers = {"content-type": FHIR_JSON}
        if reason == "unavailable":
            headers["retry-after"] = "1"
        return cls(status, json.dumps(outcome(code, text)).encode(), headers)


class EngineLink(Protocol):
    """How the gateway tells the engine things: the internal contract."""

    async def started(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]: ...

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        """Did the engine apply this write? Asked when the answer to ``changed`` was lost (Q15).
        Answers ``{"status": "ok", "outcome": "applied" | "refused"}``, ``{"code": "stale"}`` for
        a write made in a run that has ended (R2-3), or no answer at all."""
        ...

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


@dataclass(frozen=True)
class _Targets:
    """What a write names: resources by id (``Type/id``), and conditional writes by type and
    query, which the server resolves to a resource (R1-3)."""

    ids: frozenset[str]
    conditional: tuple[tuple[str, str], ...]


def _condition(kind: str, if_none_exist: str) -> str:
    """A conditional create's condition as a search query: ``Type?a=b`` and ``a=b`` alike."""
    head, mark, rest = if_none_exist.partition("?")
    return rest if mark and head in ("", kind) else if_none_exist


def _targets(method: str, path: str, query: str, headers: dict[str, str], body: bytes) -> _Targets:
    """The resources a write may change, to be written one at a time (A14, R1-3). A plain create
    gets a new id from the server, so nothing else can be writing to it; a conditional create may
    name one that exists, so it is locked like any conditional write (R2-1)."""
    ids: set[str] = set()
    conditional: list[tuple[str, str]] = []

    def take(method: str, url: str, query: str, if_none_exist: str = "") -> None:
        match = RESOURCE_PATH.match(url.strip("/"))
        if match is None:
            return
        if method == "POST" and match.group(2) is None and if_none_exist:
            conditional.append((match.group(1), _condition(match.group(1), if_none_exist)))
            return
        if method not in ("PUT", "PATCH", "DELETE"):
            return
        if match.group(2):
            ids.add(f"{match.group(1)}/{match.group(2)}")
        elif query:
            conditional.append((match.group(1), query))

    if method == "POST" and not path:
        try:
            bundle = json.loads(body)
        except ValueError:
            bundle = None
        for entry in (bundle.get("entry") or []) if isinstance(bundle, dict) else []:
            request = entry.get("request", {}) if isinstance(entry, dict) else {}
            url, _, entry_query = str(request.get("url", "")).partition("?")
            condition = str(request.get("ifNoneExist") or "")
            take(str(request.get("method", "")), url, entry_query, condition)
    else:
        lower = {k.lower(): v for k, v in headers.items()}
        take(method, path, query, lower.get("if-none-exist", ""))
    return _Targets(frozenset(ids), tuple(conditional))


def _entry_methods(body: bytes) -> list[str]:
    """The method of each entry of a bundle as sent, in order."""
    try:
        bundle = json.loads(body)
    except ValueError:
        return []
    entries = bundle.get("entry") if isinstance(bundle, dict) else None
    return [
        str((e.get("request") or {}).get("method", "")).upper() if isinstance(e, dict) else ""
        for e in entries or []
    ]


#: Nothing was stored there before the write.
_ABSENT: dict[str, Any] = {}


class _Unknown(Exception):
    """The server could not say what it holds, so what a write would change cannot be known and
    the write is not made (R2-1)."""


class Gateway:
    """Forwards FHIR to the server and reports changes to the engine."""

    def __init__(self, http: httpx.AsyncClient, engine: EngineLink) -> None:
        self._http = http
        self._engine = engine
        #: One write at a time to a resource, from the server's commit to the engine's taking
        #: it in, so the engine sees each resource's versions in the order they were made (A14).
        #: The API keeps one gateway for its life, so this holds across requests (R1-3).
        self._locks: dict[str, asyncio.Lock] = {}
        #: Writes whose outcome nobody could say, delivered again until the engine answers (Q15).
        self._redelivering: set[asyncio.Task[None]] = set()
        #: How long to wait between deliveries of a write whose outcome is unknown.
        self.redeliver_every = 2.0
        #: Writes in hand: from the engine's "started" to the outcome (part 4, H78). A run is
        #: drained when there are none, and none being delivered again.
        self._in_flight = 0
        self._idle = asyncio.Event()
        self._idle.set()

    @property
    def in_flight(self) -> int:
        return self._in_flight + len(self._redelivering)

    async def drain(self, timeout: float = 60.0) -> bool:
        """Wait until no write is in hand, finished or undone (part 4, H78): a write in flight
        when a run ends must never land in the next run's record. True when drained."""
        deadline = asyncio.get_running_loop().time() + timeout
        while self.in_flight:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                return False
            self._idle.clear()
            try:
                await asyncio.wait_for(self._idle.wait(), timeout=min(remaining, 0.5))
            except TimeoutError:
                continue
        return True

    async def handle(
        self,
        method: str,
        path: str,
        query: str,
        headers: dict[str, str],
        body: bytes,
        caller: Caller,
        base: str | None = None,
    ) -> Result:
        """Answer one FHIR request. ``base`` is the gateway's own address as the caller used it
        (``https://host/fhir``): every address the record server writes into the answer is
        rewritten to it (WardLab request 1, 0.10.1), so a ``next`` link, an entry's ``fullUrl``
        and a write's ``Location`` name the gateway, never the server behind it."""
        result = await self._handle(method, path, query, headers, body, caller)
        return rebase(result, self._server_path(), base) if base else result

    async def _handle(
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
        self._in_flight += 1
        try:
            return await self._write(method, path, query, headers, body, caller)
        finally:
            self._in_flight -= 1
            if not self.in_flight:
                self._idle.set()

    def _server_path(self) -> str:
        """The path of the record server's base (``/fhir``), as its own addresses begin."""
        return "/" + self._http.base_url.path.strip("/")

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
        if response.status_code in (404, 410) and not path and "_getpages=" in query:
            # A page of a search the server no longer holds: the record was emptied for a new
            # run (expunging every search with it), or the search expired. Said plainly, so a
            # page is never taken to belong to the run now going (0.10.1).
            return Result.refused("page_gone")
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
            code = started.get("code")
            if code in ("forbidden", "not_started", "stale"):
                return Result.refused(code)
            return Result.refused("unavailable")
        if "runId" in started:
            # The run this write is made in: the engine will not apply it in another (R2-3).
            about["runId"] = started["runId"]
        targets = _targets(method, path, query, headers, body)
        locks: list[asyncio.Lock] = []
        try:
            # Conditions first, each locked as itself, so two identical conditional writes are one
            # after the other; then each is resolved as the server will resolve it — under its
            # lock, so the answer holds — and what it matches is locked with the named resources.
            # Every write takes its locks in this order, so none waits on another in a circle.
            for key in sorted({f"{kind}?{condition}" for kind, condition in targets.conditional}):
                locks.append(self._lock(key))
                await locks[-1].acquire()
            keys = set(targets.ids)
            for kind, condition in targets.conditional:
                keys.update(await self._matches(kind, condition))
            for key in sorted(keys):
                locks.append(self._lock(key))
                await locks[-1].acquire()
            # What each named resource holds before this write, read under its lock (R1-1): what
            # an undo puts back, and how a write that changed nothing is known. If the server
            # cannot say, the write is not made (R2-1).
            before = {key: await self._current(key) for key in sorted(keys)}
            wants_minimal = "return=minimal" in headers.get("prefer", "")
            forward = self._forward_headers(headers)
            forward["prefer"] = "return=representation"
            # The gateway's id for this write, so the FHIR server's own log can be joined to the
            # run log (part 4, H77; whether HAPI 7.4.0 logs it is checked on the stack).
            forward["x-request-id"] = request_id
            response = await self._http.request(
                method, self._url(path, query), content=body, headers=forward
            )
            if response.status_code < 300:
                # 2. Resource changed: from this, to that, by this caller. The engine reacts —
                #    and settles — before this returns (A15, Q15).
                changes = await self._changes(method, path, body, response, before)
                if changes:
                    refused = await self._tell_engine({**about, "changes": changes}, before)
                    if refused is not None:
                        return refused
                else:
                    # It changed nothing, so there is nothing to undo whatever the engine says;
                    # it is still told, so every write is in the run's log (R1-1).
                    await self._engine.changed({**about, "changes": []})
            content = b"" if (wants_minimal and response.status_code < 300) else response.content
            result = self._result(response, content)
            # The id the events this write causes will carry in `causedby` (H37).
            result.headers["x-wardsim-request"] = request_id
            return result
        except _Unknown:
            return Result.refused("unavailable")
        finally:
            for lock in reversed(locks):
                if lock.locked():
                    lock.release()
            # 3. Request finished.
            await self._engine.finished(about)

    async def _tell_engine(
        self, message: dict[str, Any], before: dict[str, dict[str, Any]]
    ) -> Result | None:
        """Tell the engine what changed. ``None`` if it took it in; otherwise what to answer.

        The engine said no: the write is undone, and the agent told to send it again. Nobody
        answered: the engine is asked whether it applied the write (Q15) — yes, it stands; no,
        it is undone. If even that goes unanswered, the write is kept, the agent is told the
        outcome is to follow (202), and it is delivered again until the engine answers; the
        engine applies each request once."""
        taken = await self._engine.changed(message)
        if taken.get("status") == "ok":
            return None
        if taken.get("code") == "stale":
            # The run it was made in has ended and its record is gone: there is nothing to undo,
            # and undoing would write into the next run's record (R2-3).
            return Result.refused("stale")
        if taken.get("code") == "unavailable":  # no answer, not a refusal
            asked = await self._engine.outcome(
                {"requestId": message["requestId"], "runId": message.get("runId")}
            )
            if asked.get("code") == "stale":
                return Result.refused("stale")
            if asked.get("status") == "ok" and asked.get("outcome") == "applied":
                return None
            if asked.get("status") != "ok":
                task = asyncio.create_task(self._redeliver(message, before))
                self._redelivering.add(task)
                task.add_done_callback(self._redelivering.discard)
                return self._pending(str(message["requestId"]))
        undone = await self._undo(message["changes"], before)
        return Result.refused("unavailable" if undone else "uncertain")

    async def _redeliver(self, message: dict[str, Any], before: dict[str, dict[str, Any]]) -> None:
        """Deliver a write again until the engine answers yes or no (Q15)."""
        while True:
            await asyncio.sleep(self.redeliver_every)
            taken = await self._engine.changed(message)
            if taken.get("status") == "ok":
                return
            if taken.get("code") == "stale":
                logger.info("write %s: its run has ended; given up", message["requestId"])
                return
            if taken.get("code") != "unavailable":
                keys = sorted({f"{c['type']}/{c['id']}" for c in message["changes"]})
                locks = [self._lock(key) for key in keys]
                for lock in locks:
                    await lock.acquire()
                try:
                    if not await self._undo(message["changes"], before):
                        logger.error(
                            "write %s: refused, and not wholly undone", message["requestId"]
                        )
                finally:
                    for lock in reversed(locks):
                        lock.release()
                return

    @staticmethod
    def _pending(request_id: str) -> Result:
        text = (
            "The record holds this write, and the simulated hospital is being told of it; the "
            "outcome is to follow. Do not send it again: read the resource, or watch the event "
            f"stream for events caused by request {request_id}."
        )
        body = {
            "resourceType": "OperationOutcome",
            "issue": [{"severity": "information", "code": "incomplete", "diagnostics": text}],
        }
        return Result(
            202,
            json.dumps(body).encode(),
            {"content-type": FHIR_JSON, "x-wardsim-request": request_id},
        )

    async def _matches(self, kind: str, condition: str) -> set[str]:
        response = await self._http.get(
            f"/{kind}?{condition}", headers={"accept": FHIR_JSON, "cache-control": "no-cache"}
        )
        if response.status_code >= 500:
            raise _Unknown(f"{kind}?{condition}: {response.status_code}")
        if response.status_code != 200:
            return set()  # a search the server will not run: it will refuse the write too
        try:
            entries = response.json().get("entry") or []
        except ValueError as exc:
            raise _Unknown(f"{kind}?{condition}: not JSON") from exc
        return {
            f"{kind}/{e['resource']['id']}"
            for e in entries
            if isinstance(e, dict)
            and isinstance(e.get("resource"), dict)
            and e["resource"].get("id")
        }

    async def _current(self, key: str) -> dict[str, Any]:
        """What the server holds for ``Type/id`` now: the resource, or ``_ABSENT`` if it says
        there is none. Anything else is not an answer, and raises ``_Unknown`` (R2-1)."""
        response = await self._http.get(
            f"/{key}", headers={"accept": FHIR_JSON, "cache-control": "no-cache"}
        )
        if response.status_code in (404, 410):
            return _ABSENT
        if response.status_code != 200:
            raise _Unknown(f"{key}: {response.status_code}")
        try:
            found: dict[str, Any] = response.json()
        except ValueError as exc:
            raise _Unknown(f"{key}: not JSON") from exc
        return found

    def _lock(self, key: str) -> asyncio.Lock:
        lock = self._locks.get(key)
        if lock is None:
            lock = self._locks[key] = asyncio.Lock()
        if len(self._locks) > 4096:  # let go of those nobody holds
            self._locks = {k: v for k, v in self._locks.items() if v.locked() or k == key}
        return lock

    async def _undo(self, changes: list[dict[str, Any]], before: dict[str, dict[str, Any]]) -> bool:
        """Put the server back as it was before a write the engine did not take in (A15): each
        resource once, as it was read before the write (R1-1), and only if it still holds what
        this write left. A later write may have been made on top of it — after a 202, say — and
        an undo would wipe that out; it is left, and the undo is not whole (R2-2). False if any
        resource could not be put back."""
        order: list[str] = []
        was: dict[str, dict[str, Any]] = {}
        left: dict[str, dict[str, Any]] = {}
        for change in changes:
            key = f"{change['type']}/{change['id']}"
            if key not in left:
                order.append(key)
                was[key] = before.get(key, change.get("before") or _ABSENT)
            left[key] = change
        whole = True
        for key in reversed(order):
            try:
                now = await self._current(key)
                if not self._still_left(now, left[key]):
                    logger.error("an untaken write to %s was not undone: written since", key)
                    whole = False
                    continue
                if not was[key]:
                    response = await self._http.delete(f"/{key}")
                else:
                    restored = {k: v for k, v in was[key].items() if k != "meta"}
                    headers = {"content-type": FHIR_JSON}
                    if now:
                        # Only over the version just looked at, should anything slip in between.
                        headers["if-match"] = f'W/"{now.get("meta", {}).get("versionId")}"'
                    response = await self._http.put(
                        f"/{key}", content=json.dumps(restored).encode(), headers=headers
                    )
                if response.status_code >= 300:
                    raise RuntimeError(f"{response.status_code} {response.text[:200]}")
            except Exception:
                # The record now holds what the hospital never saw; the agent is told so.
                logger.exception("an untaken write to %s could not be undone", key)
                whole = False
        return whole

    @staticmethod
    def _still_left(now: dict[str, Any], change: dict[str, Any]) -> bool:
        """Does the server still hold what this change left: nothing, for a delete; otherwise
        the very version it made (R2-2)?"""
        if change.get("after") is None:
            return not now
        version = now.get("meta", {}).get("versionId") if now else None
        return version is not None and str(version) == str(change.get("version"))

    async def _changes(
        self,
        method: str,
        path: str,
        body: bytes,
        response: httpx.Response,
        before: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """What the write changed, each from what it was to what it is. A resource whose version
        the write left as it was changed nothing, and is left out (R1-1)."""
        found = await self._all_changes(method, path, body, response, before)
        return [c for c in found if c is not None]

    async def _all_changes(
        self,
        method: str,
        path: str,
        body: bytes,
        response: httpx.Response,
        before: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any] | None]:
        payload: Any = None
        if response.content:
            try:
                payload = response.json()
            except ValueError:
                payload = None
        if isinstance(payload, dict) and payload.get("resourceType") == "Bundle":
            # Entries are applied in order: each one's before is what the last left (R1-1).
            before = dict(before)
            changes: list[dict[str, Any] | None] = []
            methods = _entry_methods(body)
            for n, entry in enumerate(payload.get("entry", [])):
                location = LOCATION.search(str(entry.get("response", {}).get("location", "")))
                if location:
                    after = entry.get("resource")
                    status = str(entry.get("response", {}).get("status", ""))
                    deleted = (
                        after is None
                        and status.startswith(("204", "200"))
                        and "Outcome" not in str(after)
                    )
                    change = await self._change(
                        location["type"],
                        location["id"],
                        int(location["v"]),
                        after,
                        before,
                        deleted=deleted,
                        found=methods[n] == "POST" and not status.startswith("201")
                        if n < len(methods)
                        else False,
                    )
                    changes.append(change)
                    if change is not None:
                        key = f"{location['type']}/{location['id']}"
                        before[key] = change["after"] or _ABSENT
            return changes
        if method == "DELETE":
            match = RESOURCE_PATH.match(path)
            if match is None or match.group(2) is None:
                return []
            key = f"{match.group(1)}/{match.group(2)}"
            was = before.get(key)
            if was is None:
                was = await self._latest_before_delete(match.group(1), match.group(2)) or _ABSENT
            if not was:
                return []  # nothing was there: deleting it changed nothing
            return [
                {
                    "type": match.group(1),
                    "id": match.group(2),
                    "version": None,
                    "before": was,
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
        return [
            await self._change(
                location["type"],
                location["id"],
                int(location["v"]),
                resource,
                before,
                found=method == "POST" and response.status_code != 201,
            )
        ]

    async def _change(
        self,
        kind: str,
        resource_id: str,
        version: int,
        after: Any,
        held: dict[str, dict[str, Any]],
        *,
        deleted: bool = False,
        found: bool = False,
    ) -> dict[str, Any] | None:
        """One resource's change, or ``None`` if the write left it as it was. ``found``: a create
        answered with a resource that was already there — a conditional create that matched —
        which changed nothing (R2-1)."""
        key = f"{kind}/{resource_id}"
        if found and key not in held:
            return None
        if key in held:
            # Read before the write, under its lock: the true before (R1-1).
            was = held[key]
            same = bool(was) and str(was.get("meta", {}).get("versionId")) == str(version)
            if (same and not deleted) or (deleted and not was):
                return None  # the write left it as it was
            before = was or None
        else:
            # A new resource (a create, or a conditional write that matched nothing).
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


# ------------------------------------------------------------- the gateway's own addresses

#: The headers whose value is an address the record server wrote.
_ADDRESS_HEADERS = ("location", "content-location")


def _rebased(url: Any, server_path: str, base: str) -> Any:
    """``url`` with the record server's base replaced by the gateway's, when it is an absolute
    address on the server's base path; anything else (a relative reference, another system's
    URL) is left as it is."""
    if not isinstance(url, str) or "://" not in url:
        return url
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return url
    path = parts.path
    if path != server_path and not path.startswith(server_path + "/"):
        return url
    rest = path[len(server_path) :]
    return base + rest + (f"?{parts.query}" if parts.query else "")


def rebase(result: Result, server_path: str, base: str) -> Result:
    """Rewrite the record server's addresses in an answer to the gateway's own ``base``: a
    bundle's links, each entry's ``fullUrl`` and response ``location``, a capability statement's
    ``implementation.url``, and the ``Location`` and ``Content-Location`` headers. Done on the
    known fields of the parsed answer, never by replacing text in the body (0.10.1)."""
    base = base.rstrip("/")
    headers = dict(result.headers)
    for name in list(headers):
        if name.lower() in _ADDRESS_HEADERS:
            headers[name] = _rebased(headers[name], server_path, base)
    content = result.content
    kind = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    if content and "json" in kind:
        try:
            body = json.loads(content)
        except ValueError:
            body = None
        if isinstance(body, dict) and _rebase_body(body, server_path, base):
            content = json.dumps(body).encode()
    return Result(result.status, content, headers)


def _rebase_body(body: dict[str, Any], server_path: str, base: str) -> bool:
    """Rewrite the known address fields of one answer in place; True if any changed."""
    changed = False

    def put(holder: dict[str, Any], key: str) -> None:
        nonlocal changed
        if key in holder:
            new = _rebased(holder[key], server_path, base)
            if new != holder[key]:
                holder[key] = new
                changed = True

    if body.get("resourceType") == "Bundle":
        for link in body.get("link") or []:
            if isinstance(link, dict):
                put(link, "url")
        for entry in body.get("entry") or []:
            if not isinstance(entry, dict):
                continue
            put(entry, "fullUrl")
            if isinstance(entry.get("response"), dict):
                put(entry["response"], "location")
            if isinstance(entry.get("resource"), dict):
                changed = _rebase_body(entry["resource"], server_path, base) or changed
    elif body.get("resourceType") == "CapabilityStatement" and isinstance(
        body.get("implementation"), dict
    ):
        put(body["implementation"], "url")
    return changed
