# SPDX-License-Identifier: Apache-2.0
"""The engine's side of the FHIR gateway: the internal contract (ARCHITECTURE §10.1).

The engine does not know there is a gateway. It receives two kinds of input — "a request started
or finished" and "this resource changed, from this to that, by this caller" — and a HAPI
interceptor could supply the same two.

The order matters, and is what makes an agent's write safe:

1. **Started.** The clock holds. The engine finishes the instant it is working on and sends its
   own batch before it answers, so the agent's write and the engine's never race.
2. **Changed.** Handled on the engine thread at the current simulated time: the record view takes
   the write in, triggers fire, the world reacts, the resulting batch is written and events are
   published — all before the engine answers, and so before the agent gets its response.
3. **Finished.** The lease ends; the tail starts if nothing else is in flight.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Any

from wardsim_contracts.run_state import RunState
from wardsim_plugins.interfaces import CallerView, RequestView

from wardsim_kernel import EntryKind, Visibility

from .host import EngineHost, LifecycleError, SettleTimeout

#: The role that watches: it reads and never writes.
OBSERVER = "observer"

SUBJECT_GATEWAY_PREFIX = "wardsim.gateway."
LEASE_TTL = 60.0
#: How many writes' outcomes are remembered, so a gateway whose answer was lost can ask (Q15).
OUTCOMES_KEPT = 10_000


class GatewayFace:
    def __init__(self, host: EngineHost) -> None:
        self.host = host
        #: Each write's outcome by the gateway's request id: "applied" or "refused" (Q15). A
        #: write is applied once, however often it is delivered; once asked about and not seen,
        #: it is refused for good, so a late delivery cannot apply it after the gateway undid it.
        self._outcomes: OrderedDict[str, str] = OrderedDict()
        self._outcomes_lock = threading.Lock()
        #: How long a write may take to settle before the gateway is told there is no answer
        #: yet — not a refusal: it asks for the outcome (R2-4).
        self.settle_timeout = 30.0

    def _remember(self, request_id: str, outcome: str) -> None:
        with self._outcomes_lock:
            self._outcomes[request_id] = outcome
            while len(self._outcomes) > OUTCOMES_KEPT:
                self._outcomes.popitem(last=False)

    def handle(self, action: str, body: dict[str, Any]) -> dict[str, Any]:
        try:
            if action == "started":
                return self.started(body)
            if action == "changed":
                return self.changed(body)
            if action == "finished":
                return self.finished(body)
            if action == "outcome":
                return self.outcome(body)
            if action == "read":
                return self.read(body)
        except SettleTimeout as exc:
            # Not a refusal: the work is still queued and may yet be done. The gateway answers
            # this as it would no answer at all, and asks for the outcome (R2-4).
            return {"status": "error", "reason": str(exc), "code": "unavailable"}
        except LifecycleError as exc:
            return {"status": "error", "reason": str(exc), "code": "lifecycle"}
        return {
            "status": "error",
            "reason": f"unknown gateway message: {action}",
            "code": "unknown",
        }

    def _caller(self, body: dict[str, Any]) -> CallerView | None:
        raw = body.get("caller")
        if not isinstance(raw, dict) or not raw.get("id"):
            return None
        return CallerView(id=str(raw["id"]), role=str(raw.get("role", "")))

    def _named_run(self, body: dict[str, Any]) -> str | None:
        raw = body.get("caller")
        run = raw.get("run") if isinstance(raw, dict) else None
        return None if run is None else str(run)

    def started(self, body: dict[str, Any]) -> dict[str, Any]:
        """A write is about to be forwarded. Hold the clock and finish the instant in hand."""
        caller = self._caller(body)
        request = RequestView(kind="write", target=str(body.get("path", "")))
        if not self.host.plugins.access.allowed(caller, request) or (
            caller is not None and caller.role == OBSERVER
        ):
            # An observer watches and never writes, whatever the access plug-in allows (second
            # review, finding 4b: the viewer's proxy carries an observer's token).
            return {
                "status": "error",
                "reason": "an identity with access is required",
                "code": "forbidden",
            }
        named = self._named_run(body)
        if named is not None and named != self.host.run_id:
            # The run the request named, checked by the API, is the run it is applied in, or it
            # is not applied (second review, finding 6).
            return {
                "status": "error",
                "reason": f"the request names the run {named}; the run in hand is "
                f"{self.host.run_id}",
                "code": "stale",
            }
        if self.host.making_run is not None or self.host.state is RunState.SEEDING:
            # A run is made and its clock has not started: a write now would be stored in the
            # record and never seen by the hospital (part 4, assumption k).
            return {
                "status": "error",
                "reason": "the run has been made and its clock has not started",
                "code": "not_started",
            }
        if not self.host.is_live():
            # No run: the write is simply stored. Its run is none, so no run applies it (R2-3).
            return {"status": "ok", "run": False, "runId": self.host.run_id}
        lease = f"gateway:{body['requestId']}"
        self.host.start_work(lease, LEASE_TTL)
        try:
            self.host.run_on_engine(lambda: None, timeout=self.settle_timeout)
        except SettleTimeout:
            self.host.finish_work(lease)  # the write is not made, so it holds nothing
            raise
        # The run this write is made in, which the gateway sends back with it (R2-3).
        return {"status": "ok", "run": True, "runId": self.host.run_id}

    def _stale(self, body: dict[str, Any]) -> dict[str, Any] | None:
        """A write made in a run that has ended — the record reset since, perhaps, and another
        run started — is not applied in this one (R2-3). A gateway that did not say its run is
        taken at its word."""
        if "runId" not in body or body["runId"] == self.host.run_id:
            return None
        return {
            "status": "error",
            "code": "stale",
            "reason": "this write was made in a run that has ended; it was not applied",
        }

    def changed(self, body: dict[str, Any]) -> dict[str, Any]:
        """The write has been stored. Take it in, let the world react, and settle. Applied once
        per request id: a second delivery is answered as the first was (Q15)."""
        stale = self._stale(body)
        if stale is not None:
            return stale
        if not self.host.is_live():
            return {"status": "ok", "run": False, "effects": []}
        caller = self._caller(body)
        who = caller.id if caller else ""
        request_id = str(body.get("requestId") or "")
        effects: list[str] = []
        seen: list[str] = []

        def work() -> None:
            # On the engine thread, so it is never interleaved with the outcome being asked.
            with self._outcomes_lock:
                known = self._outcomes.get(request_id) if request_id else None
            if known is not None:
                seen.append(known)
                return
            effects.extend(self._apply(body, who))
            if request_id:
                self._remember(request_id, "applied")

        self.host.run_on_engine(work, timeout=self.settle_timeout)
        if seen and seen[0] == "refused":
            return {
                "status": "error",
                "code": "refused",
                "reason": "this write was given up for lost; it was not applied",
            }
        return {"status": "ok", "run": True, "effects": effects, "again": bool(seen)}

    def outcome(self, body: dict[str, Any]) -> dict[str, Any]:
        """Did the engine apply this write? Asked when the answer to ``changed`` was lost (Q15).
        A write not seen yet is refused from now on, so the answer stays true."""
        request_id = str(body.get("requestId") or "")
        stale = self._stale(body)
        if stale is not None:
            return stale
        if not self.host.is_live():
            return {"status": "ok", "outcome": "applied", "run": False}  # stored, nothing to do
        answer: list[str] = []

        def work() -> None:
            with self._outcomes_lock:
                known = self._outcomes.get(request_id)
            if known is None:
                self._remember(request_id, "refused")
                known = "refused"
            answer.append(known)

        self.host.run_on_engine(work)
        return {"status": "ok", "outcome": answer[0] if answer else "refused", "run": True}

    def finished(self, body: dict[str, Any]) -> dict[str, Any]:
        known = self.host.is_live() and self.host.finish_work(f"gateway:{body['requestId']}")
        return {"status": "ok", "known": bool(known)}

    def read(self, body: dict[str, Any]) -> dict[str, Any]:
        """A read passed through. Nothing happens in the world; it is recorded."""
        kernel = self.host.kernel
        caller = self._caller(body)
        if kernel is not None:
            kernel.recorder.record(
                EntryKind.AGENT_REQUEST,
                {
                    "kind": "read",
                    "method": body.get("method"),
                    "path": body.get("path"),
                    "status": body.get("status"),
                    "traceparent": body.get("traceparent"),
                },
                visibility=Visibility.INTERNAL,
                actor=caller.id if caller else "",
            )
        return {"status": "ok"}

    def _apply(self, body: dict[str, Any], who: str) -> list[str]:
        """On the engine thread: fold the changes in, record them, and fire triggers."""
        kernel, record = self.host.kernel, self.host.record
        assert kernel is not None
        effects: list[str] = []
        entry = kernel.recorder.record(
            EntryKind.AGENT_REQUEST,
            {
                "kind": "write",
                "method": body.get("method"),
                "path": body.get("path"),
                "traceparent": body.get("traceparent"),
                # The gateway's id for this write: the events it causes name it (H37).
                "requestId": body.get("requestId"),
                # Kept whole — before and after — so the run can be replayed without the agents.
                "changes": list(body.get("changes", [])),
            },
            visibility=Visibility.INTERNAL,
            actor=who,
        )
        if record is None:
            return effects
        # Everything recorded and written while this write is applied follows from it (H37).
        kernel.recorder.causing, record.cause = entry.seq, entry.seq
        try:
            return self._apply_changes(body, who, entry, effects)
        finally:
            kernel.recorder.causing, record.cause = None, None

    def _apply_changes(
        self, body: dict[str, Any], who: str, entry: Any, effects: list[str]
    ) -> list[str]:
        kernel, record, triggers = self.host.kernel, self.host.record, self.host.triggers
        assert kernel is not None and record is not None
        for change in body.get("changes", []):
            before, after = change.get("before"), change.get("after")
            if after is None:
                # Deleted by an agent: out of the engine's record, and said in the log, so the
                # event stream and every reducer know it is gone (A17).
                kind, rid = str(change["type"]), str(change["id"])
                if record.get(kind, rid) is None:
                    continue
                record.forget(kind, rid)
                kernel.recorder.record(
                    EntryKind.RECORD,
                    {
                        "resourceType": kind,
                        "id": rid,
                        "version": record.server_version(kind, rid),
                        "deleted": True,
                    },
                    visibility=Visibility.OBSERVABLE,
                    actor=who,
                    cause=entry.seq,
                )
                continue
            version = int(change.get("version") or 0)
            if not record.fold_in(after, version):
                continue  # the version is the one already held: the write changed nothing
            resource = {k: v for k, v in after.items() if k != "meta"}
            kernel.recorder.record(
                EntryKind.RECORD,
                {
                    "resourceType": resource["resourceType"],
                    "id": resource["id"],
                    "version": version,
                    "resource": resource,
                },
                visibility=Visibility.OBSERVABLE,
                actor=who,
                cause=entry.seq,
            )
            if triggers is not None:
                effects.extend(triggers.apply(before, resource, who))
        return effects


def start_gateway_subscriber(bridge: Any, face: GatewayFace) -> None:
    """Answer the gateway's messages on ``wardsim.gateway.*``."""
    import json

    def handler(subject: str, data: bytes, _reply: str | None) -> bytes | None:
        try:
            body = json.loads(data) if data else {}
            reply = face.handle(subject.removeprefix(SUBJECT_GATEWAY_PREFIX), body)
        except Exception as exc:  # the gateway must always get an answer
            reply = {"status": "error", "reason": str(exc), "code": "internal"}
        return json.dumps(reply).encode()

    bridge.subscribe(f"{SUBJECT_GATEWAY_PREFIX}*", handler)
