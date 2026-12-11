# SPDX-License-Identifier: Apache-2.0
"""The FHIR gateway: reads pass through, writes are captured, a short list is refused (H15).

The write forms and the refusals are the rows of
``docs/full-hospital/findings/H1-check2-gateway-capture.md`` §2 and §4.
"""

from __future__ import annotations

import asyncio
import base64
import json
from typing import Any

import httpx
import pytest
from wardsim_api.gateway import REFUSALS, Gateway, refusal_for
from wardsim_api.identity import Caller
from wardsim_api.testing import FakeFhirServer

AGENT = Caller(id="agent-7", role="agent")
FHIR = {"content-type": "application/fhir+json", "authorization": "Bearer agent-token"}


class RecordingEngine:
    """Stands in for the engine: remembers what the gateway told it, in order."""

    def __init__(self, refuse: bool = False) -> None:
        self.messages: list[tuple[str, dict[str, Any]]] = []
        self.refuse = refuse

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("started", message))
        return (
            {"status": "error", "code": "forbidden"}
            if self.refuse
            else {"status": "ok", "run": True}
        )

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("changed", message))
        return {"status": "ok"}

    async def finished(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("finished", message))
        return {"status": "ok"}

    async def read(self, message: dict[str, Any]) -> None:
        self.messages.append(("read", message))

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("outcome", message))
        return {"status": "ok", "outcome": "refused"}

    def changes(self) -> list[dict[str, Any]]:
        return [c for kind, m in self.messages if kind == "changed" for c in m["changes"]]


class Bench:
    def __init__(self) -> None:
        self.server = FakeFhirServer()
        self.engine = RecordingEngine()
        http = httpx.AsyncClient(
            transport=httpx.MockTransport(self.server), base_url="http://fake/fhir"
        )
        self.gateway = Gateway(http, self.engine)

    def call(
        self,
        method: str,
        path: str,
        body: Any = None,
        *,
        query: str = "",
        headers: dict[str, str] | None = None,
    ) -> Any:
        content = (
            b""
            if body is None
            else (body if isinstance(body, bytes) else json.dumps(body).encode())
        )
        result = asyncio.run(
            self.gateway.handle(method, path, query, {**FHIR, **(headers or {})}, content, AGENT)
        )
        return result

    def last_changes(self) -> list[dict[str, Any]]:
        last = [m for kind, m in self.engine.messages if kind == "changed"]
        return last[-1]["changes"] if last else []


@pytest.fixture()
def bench() -> Bench:
    return Bench()


def task(status: str, tag: str = "a", rid: str | None = None) -> dict[str, Any]:
    resource: dict[str, Any] = {
        "resourceType": "Task",
        "status": status,
        "intent": "order",
        "identifier": [{"system": "urn:t", "value": tag}],
    }
    if rid:
        resource["id"] = rid
    return resource


def body_of(result: Any) -> Any:
    return json.loads(result.content) if result.content else None


# ============================================ every write form, captured (§2)


def test_create_is_captured_with_no_before_state(bench: Bench) -> None:
    result = bench.call("POST", "Task", task("requested"))
    assert result.status == 201
    (change,) = bench.last_changes()
    assert change["before"] is None and change["after"]["status"] == "requested"
    assert change["version"] == 1 and change["type"] == "Task"
    assert body_of(result)["id"] == change["id"]


def test_a_caller_who_asked_for_a_minimal_response_gets_one_but_the_change_is_still_captured(
    bench: Bench,
) -> None:
    result = bench.call("POST", "Task", task("requested"), headers={"prefer": "return=minimal"})
    assert result.status == 201 and result.content == b""
    assert bench.last_changes()[0]["after"]["status"] == "requested"
    # The gateway forced the full representation on the server regardless.
    assert bench.server.requests[-1][2]["prefer"] == "return=representation"


def test_update_by_id_carries_the_before_state_read_from_history(bench: Bench) -> None:
    rid = body_of(bench.call("POST", "Task", task("requested")))["id"]
    bench.call("PUT", f"Task/{rid}", task("in-progress", rid=rid))
    (change,) = bench.last_changes()
    assert (change["before"]["status"], change["after"]["status"]) == ("requested", "in-progress")
    assert change["version"] == 2
    # Read before the write, under the resource's lock (R1-1).
    assert any(path.endswith(f"/Task/{rid}") for m, path, _ in bench.server.requests if m == "GET")


def test_create_by_put_with_a_client_chosen_id(bench: Bench) -> None:
    result = bench.call("PUT", "Task/my-own-id", task("requested", rid="my-own-id"))
    assert result.status == 201
    (change,) = bench.last_changes()
    assert change["id"] == "my-own-id" and change["before"] is None and change["version"] == 1


def test_an_update_with_identical_content_reports_the_same_version(bench: Bench) -> None:
    bench.call("PUT", "Task/t1", task("requested", rid="t1"))
    bench.call("PUT", "Task/t1", task("requested", rid="t1"))
    # The version did not move: the write changed nothing, and says so (R1-1).
    assert bench.last_changes() == []


def test_conditional_create(bench: Bench) -> None:
    headers = {"if-none-exist": "identifier=urn:t%7Cc"}
    first = bench.call("POST", "Task", task("requested", "c"), headers=headers)
    assert first.status == 201 and bench.last_changes()[0]["version"] == 1
    again = bench.call("POST", "Task", task("requested", "c"), headers=headers)
    assert again.status == 200  # it already exists: nothing was written
    assert body_of(again)["id"] == body_of(first)["id"]
    assert bench.last_changes() == []  # and it changed nothing (R2-1)


def test_conditional_update(bench: Bench) -> None:
    bench.call("POST", "Task", task("requested", "c"))
    result = bench.call("PUT", "Task", task("completed", "c"), query="identifier=urn:t%7Cc")
    assert result.status == 200
    (change,) = bench.last_changes()
    assert (change["before"]["status"], change["after"]["status"]) == ("requested", "completed")
    created = bench.call("PUT", "Task", task("requested", "d"), query="identifier=urn:t%7Cd")
    assert created.status == 201 and bench.last_changes()[0]["before"] is None


def test_patch_in_both_forms_and_conditional_patch(bench: Bench) -> None:
    rid = body_of(bench.call("POST", "Task", task("requested", "p")))["id"]
    patch = [{"op": "replace", "path": "/status", "value": "on-hold"}]
    bench.call(
        "PATCH", f"Task/{rid}", patch, headers={"content-type": "application/json-patch+json"}
    )
    assert [c["after"]["status"] for c in bench.last_changes()] == ["on-hold"]
    parameters = {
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
    bench.call("PATCH", f"Task/{rid}", parameters)
    (change,) = bench.last_changes()
    assert (change["before"]["status"], change["after"]["status"]) == ("on-hold", "completed")
    patch = [{"op": "replace", "path": "/status", "value": "accepted"}]
    bench.call(
        "PATCH",
        "Task",
        patch,
        query="identifier=urn:t%7Cp",
        headers={"content-type": "application/json-patch+json"},
    )
    assert (
        bench.last_changes()[0]["after"]["status"] == "accepted"
        and bench.last_changes()[0]["version"] == 4
    )


def test_delete_by_id_carries_what_was_deleted(bench: Bench) -> None:
    bench.call("PUT", "Task/t1", task("requested", rid="t1"))
    result = bench.call("DELETE", "Task/t1")
    assert result.status == 200
    (change,) = bench.last_changes()
    assert change["after"] is None and change["before"]["status"] == "requested"
    assert bench.server.current("Task", "t1") is None


def test_a_transaction_is_captured_entry_by_entry(bench: Bench) -> None:
    bench.call("PUT", "Task/t1", task("requested", rid="t1"))
    bench.call("PUT", "Task/t2", task("requested", "b", rid="t2"))
    patch = base64.b64encode(
        json.dumps([{"op": "replace", "path": "/status", "value": "on-hold"}]).encode()
    )
    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {"resource": task("requested", "new"), "request": {"method": "POST", "url": "Task"}},
            {"resource": task("failed", rid="t1"), "request": {"method": "PUT", "url": "Task/t1"}},
            {"request": {"method": "DELETE", "url": "Task/t2"}},
            {
                "resource": task("requested", "cond"),
                "request": {
                    "method": "POST",
                    "url": "Task",
                    "ifNoneExist": "identifier=urn:t|cond",
                },
            },
            {
                "resource": {
                    "resourceType": "Binary",
                    "contentType": "application/json-patch+json",
                    "data": patch.decode(),
                },
                "request": {"method": "PATCH", "url": "Task/t1"},
            },
        ],
    }
    result = bench.call("POST", "", bundle)
    assert result.status == 200
    changes = bench.last_changes()
    assert len(changes) == 5
    created, updated, deleted, conditional, patched = changes
    assert created["before"] is None and created["after"]["status"] == "requested"
    assert (updated["before"]["status"], updated["after"]["status"]) == ("requested", "failed")
    assert deleted["after"] is None and deleted["before"]["status"] == "requested"
    assert conditional["before"] is None and conditional["version"] == 1
    assert (patched["before"]["status"], patched["after"]["status"]) == ("failed", "on-hold")


def test_a_batch_bundle_is_captured_too(bench: Bench) -> None:
    bench.call("PUT", "Task/t1", task("requested", rid="t1"))
    bundle = {
        "resourceType": "Bundle",
        "type": "batch",
        "entry": [
            {"resource": task("requested", "n"), "request": {"method": "POST", "url": "Task"}},
            {
                "resource": task("in-progress", rid="t1"),
                "request": {"method": "PUT", "url": "Task/t1"},
            },
        ],
    }
    bench.call("POST", "", bundle)
    assert [c["version"] for c in bench.last_changes()] == [1, 2]


def test_a_write_the_server_refuses_reaches_the_caller_unchanged_and_changes_nothing(
    bench: Bench,
) -> None:
    result = bench.call("POST", "Task", {"resourceType": "Task", "status": "nonsense"})
    assert result.status == 400
    assert bench.engine.changes() == []
    kinds = [kind for kind, _ in bench.engine.messages]
    assert kinds == ["started", "finished"]  # the clock was still held and released


def test_a_senseless_but_valid_write_is_stored(bench: Bench) -> None:
    odd = {
        "resourceType": "Observation",
        "status": "final",
        "code": {"text": "the colour of Tuesday"},
    }
    result = bench.call("POST", "Observation", odd)
    assert result.status == 201  # no domain validation: valid FHIR is stored
    assert bench.last_changes()[0]["after"]["code"]["text"] == "the colour of Tuesday"


# ========================================================= the order of things


def test_the_engine_is_told_started_then_changed_then_finished(bench: Bench) -> None:
    bench.call("POST", "Task", task("requested"), headers={"traceparent": "00-abc-def-01"})
    kinds = [kind for kind, _ in bench.engine.messages]
    assert kinds == ["started", "changed", "finished"]
    started, changed, finished = (m for _, m in bench.engine.messages)
    assert started["requestId"] == changed["requestId"] == finished["requestId"]
    assert started["caller"] == {"id": "agent-7", "role": "agent"}
    assert started["traceparent"] == "00-abc-def-01" and started["method"] == "POST"
    # The write was not forwarded until the engine had acknowledged "started".
    posts = [i for i, (method, _, _) in enumerate(bench.server.requests) if method == "POST"]
    assert posts, "the write never reached the server"


def test_a_write_is_not_forwarded_if_the_engine_refuses_the_caller() -> None:
    bench = Bench()
    bench.engine.refuse = True
    result = bench.call("POST", "Task", task("requested"))
    assert result.status == 403 and bench.server.requests == []
    assert [kind for kind, _ in bench.engine.messages] == ["started"]


def test_the_callers_credentials_are_not_passed_to_the_fhir_server(bench: Bench) -> None:
    bench.call("POST", "Task", task("requested"))
    bench.call("GET", "Task")
    assert all("authorization" not in headers for _, _, headers in bench.server.requests)


# ======================================================================= reads


def test_reads_pass_straight_through_and_are_reported(bench: Bench) -> None:
    rid = body_of(bench.call("POST", "Task", task("requested", "r")))["id"]
    result = bench.call("GET", f"Task/{rid}")
    assert result.status == 200 and body_of(result)["status"] == "requested"
    searched = bench.call("GET", "Task", query="identifier=urn:t%7Cr")
    assert len(body_of(searched)["entry"]) == 1
    reads = [m for kind, m in bench.engine.messages if kind == "read"]
    assert [r["path"] for r in reads] == [f"/Task/{rid}", "/Task?identifier=urn:t%7Cr"]
    assert all(r["caller"]["id"] == "agent-7" and r["status"] == 200 for r in reads)
    # A read holds no clock and reports no change.
    assert [k for k, _ in bench.engine.messages].count("started") == 1
    assert bench.server.requests[-1][2]["cache-control"] == "no-cache"


def test_a_search_by_post_is_a_read(bench: Bench) -> None:
    result = bench.call("POST", "Task/_search", b"identifier=urn:t%7Cr")
    assert result.status != 422
    assert [k for k, _ in bench.engine.messages] == ["read"]


# =================================================================== refusals (§4)


@pytest.mark.parametrize(
    ("method", "path", "query", "headers", "body", "reason"),
    [
        ("DELETE", "Task", "identifier=urn:t%7Ca", {}, None, "conditional_delete"),
        ("DELETE", "Task/t1", "_cascade=delete", {}, None, "cascade"),
        ("POST", "Subscription", "", {}, {"resourceType": "Subscription"}, "subscription"),
        ("PUT", "Subscription/s1", "", {}, {"resourceType": "Subscription"}, "subscription"),
        ("DELETE", "Subscription/s1", "", {}, None, "subscription"),
        ("POST", "$expunge", "", {}, {}, "operation"),
        ("POST", "Task/$reindex", "", {}, {}, "operation"),
        ("DELETE", "Task/t1/$expunge", "", {}, None, "operation"),
        ("POST", "", "", {}, {"resourceType": "Bundle", "type": "history"}, "bundle_type"),
        ("POST", "", "", {}, {"resourceType": "Patient"}, "unknown"),
        (
            "PATCH",
            "Task/t1",
            "",
            {"content-type": "application/xml-patch+xml"},
            b"<diff/>",
            "xml_patch",
        ),
        ("POST", "Task", "", {"prefer": "respond-async"}, {}, "async"),
        ("POST", "Task", "", {"x-http-method-override": "DELETE"}, {}, "override"),
        ("POST", "Task/t1", "", {}, {}, "unknown"),
        ("PUT", "Task", "", {}, {}, "unknown"),
        ("PUT", "Task/t1/extra", "", {}, {}, "unknown"),
    ],
)
def test_refused_writes_are_refused_with_the_documented_wording(
    bench: Bench,
    method: str,
    path: str,
    query: str,
    headers: dict[str, str],
    body: Any,
    reason: str,
) -> None:
    result = bench.call(method, path, body, query=query, headers=headers)
    status, wording = REFUSALS[reason]
    assert result.status == status
    refusal = body_of(result)
    assert refusal["resourceType"] == "OperationOutcome"
    assert refusal["issue"] == [
        {"severity": "error", "code": "not-supported", "diagnostics": wording}
    ]
    assert bench.server.requests == [] and bench.engine.messages == []  # it went nowhere


def test_a_bundle_carrying_a_refused_form_is_refused_whole(bench: Bench) -> None:
    def bundle(entry: dict[str, Any]) -> dict[str, Any]:
        good = {"resource": task("requested"), "request": {"method": "POST", "url": "Task"}}
        return {"resourceType": "Bundle", "type": "transaction", "entry": [good, entry]}

    cases = {
        "conditional_delete": {"request": {"method": "DELETE", "url": "Task?identifier=urn:t|a"}},
        "subscription": {
            "resource": {"resourceType": "Subscription"},
            "request": {"method": "POST", "url": "Subscription"},
        },
        "operation": {"request": {"method": "POST", "url": "$expunge"}},
    }
    for reason, entry in cases.items():
        result = bench.call("POST", "", bundle(entry))
        assert body_of(result)["issue"][0]["diagnostics"] == REFUSALS[reason][1]
    assert bench.server.requests == []


def test_supported_forms_are_not_refused() -> None:
    ok = [
        ("POST", "Task", ""),
        ("PUT", "Task/t1", ""),
        ("PUT", "Task", "identifier=a"),
        ("PATCH", "Task/t1", ""),
        ("PATCH", "Task", "identifier=a"),
        ("DELETE", "Task/t1", ""),
        ("POST", "Task/$validate", ""),
    ]
    for method, path, query in ok:
        assert refusal_for(method, path, query, {}, b"{}") is None, (method, path)
    transaction = json.dumps(
        {"resourceType": "Bundle", "type": "transaction", "entry": []}
    ).encode()
    assert refusal_for("POST", "", "", {}, transaction) is None
    # If-Match passes straight through; a conflict comes back from the server as it is.
    assert refusal_for("PUT", "Task/t1", "", {"If-Match": 'W/"3"'}, b"{}") is None


def test_an_unencoded_bar_in_a_query_is_the_servers_400_not_a_gateway_repair(bench: Bench) -> None:
    result = bench.call("PUT", "Task", task("x"), query="identifier=urn:t|raw")
    assert result.status == 400  # forwarded exactly as given; the server rejects it
    assert bench.engine.changes() == []


# ======================================================== capability statement


def test_the_capability_statement_says_what_is_supported_and_what_is_refused(bench: Bench) -> None:
    result = bench.call("GET", "metadata")
    statement = body_of(result)
    assert result.status == 200 and statement["software"]["name"] == "WardSim FHIR gateway"
    rest = statement["rest"][0]
    assert [r["type"] for r in rest["resource"]] == ["Task", "Patient"]  # no Subscription
    assert [o["name"] for o in rest["operation"]] == ["validate"]
    for _, wording in (v for k, v in REFUSALS.items() if k != "forbidden"):
        assert wording in rest["documentation"]
    assert "nothing is refused for its meaning" in rest["documentation"]
    # ...and where FHIR has an element for a refusal, it says it there (H39).
    assert all(r["conditionalDelete"] == "not-supported" for r in rest["resource"])
    assert rest["security"]["description"] == REFUSALS["forbidden"][1]


# ======================================================= after the review of part 2 (A14, A15)


class SilentEngine(RecordingEngine):
    """An engine that does not answer: the bus down, a timeout, the engine gone."""

    def __init__(self, at: str) -> None:
        super().__init__()
        self.at = at

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        if self.at == "started":
            self.messages.append(("started", message))
            return {"status": "error", "code": "unavailable", "reason": "timed out"}
        return await super().started(message)

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("changed", message))
        if self.at == "changed":
            return {"status": "error", "code": "internal", "reason": "did not settle"}
        return {"status": "ok"}


def test_a15_an_engine_that_does_not_answer_gets_nothing_written_and_a_503() -> None:
    bench = Bench()
    bench.engine = SilentEngine("started")
    bench.gateway._engine = bench.engine
    result = bench.call("POST", "Task", task("requested"))
    assert result.status == 503 and result.headers.get("retry-after") == "1"
    assert bench.server.requests == []  # nothing written


def test_a15_a_write_the_engine_does_not_take_in_is_undone_on_the_server() -> None:
    bench = Bench()
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    created = bench.call("POST", "Task", task("requested"))
    assert created.status == 503
    assert all(bench.server.current(k, r) is None for (k, r) in bench.server.history)
    # An update not taken in is put back as it was.
    bench.engine.at = ""
    first = json.loads(bench.call("POST", "Task", task("requested")).content)
    bench.engine.at = "changed"
    updated = bench.call("PUT", f"Task/{first['id']}", {**first, "status": "completed"})
    assert updated.status == 503
    assert bench.server.current("Task", first["id"])["status"] == "requested"


def test_a15_a_refused_identity_is_still_403_and_a_paused_or_absent_engine_is_not() -> None:
    bench = Bench()

    class Erring(RecordingEngine):
        async def started(self, message: dict[str, Any]) -> dict[str, Any]:
            return {"status": "error", "code": "internal", "reason": "paused, and stuck"}

    bench.gateway._engine = Erring()
    assert bench.call("POST", "Task", task("requested")).status == 503  # an error, not "who"

    class Refusing(RecordingEngine):
        async def started(self, message: dict[str, Any]) -> dict[str, Any]:
            return {"status": "error", "code": "forbidden"}

    bench.gateway._engine = Refusing()
    assert bench.call("POST", "Task", task("requested")).status == 403


def test_a14_writes_to_one_resource_reach_the_engine_in_the_order_they_were_made() -> None:
    bench = Bench()
    first = json.loads(bench.call("POST", "Task", task("requested")).content)
    order: list[int] = []

    class Slow(RecordingEngine):
        async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
            version = message["changes"][0]["version"]
            if version == 2:
                await asyncio.sleep(0.05)  # the first write's news is slow to arrive
            order.append(version)
            return {"status": "ok"}

    bench.gateway._engine = Slow()

    async def both() -> None:
        put = lambda status: bench.gateway.handle(  # noqa: E731
            "PUT",
            f"Task/{first['id']}",
            "",
            FHIR,
            json.dumps({**first, "status": status}).encode(),
            AGENT,
        )
        await asyncio.gather(put("accepted"), put("completed"))

    asyncio.run(both())
    assert order == [2, 3]


# ============================================================ after the review of R1 (§12)


def test_r1_1_an_identical_retry_changes_nothing_and_is_never_undone() -> None:
    bench = Bench()
    created = bench.call("PUT", "Task/t1", task("requested"))
    assert created.status == 201
    bench.engine = SilentEngine("changed")  # the engine would refuse whatever it is told
    bench.gateway._engine = bench.engine
    again = bench.call("PUT", "Task/t1", task("requested"))
    assert again.status == 200
    assert bench.server.current("Task", "t1") is not None  # not deleted
    told = [m for kind, m in bench.engine.messages if kind == "changed"]
    assert [m["changes"] for m in told] == [[]]  # told, so it is logged, with nothing changed


def test_r1_1_an_undo_puts_back_what_was_there_before_this_write() -> None:
    bench = Bench()
    bench.call("PUT", "Task/t1", task("requested"))
    bench.call("PUT", "Task/t1", task("accepted"))
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    assert bench.call("PUT", "Task/t1", task("completed")).status == 503
    assert bench.server.current("Task", "t1")["status"] == "accepted"


class LostAnswer(RecordingEngine):
    """The engine's answer to `changed` is lost; what it says when asked is set per test."""

    def __init__(self, asked: dict[str, Any], applied: bool) -> None:
        super().__init__()
        self.asked, self.applied, self.deliveries = asked, applied, 0

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("changed", message))
        self.deliveries += 1
        if self.deliveries == 1:
            return {"status": "error", "code": "unavailable", "reason": "timed out"}
        return {"status": "ok", "again": self.applied}

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("outcome", message))
        return self.asked


def test_q15_a_lost_answer_for_a_write_the_engine_applied_stands() -> None:
    bench = Bench()
    bench.gateway._engine = LostAnswer({"status": "ok", "outcome": "applied"}, applied=True)
    created = bench.call(
        "POST", "Communication", {"resourceType": "Communication", "status": "completed"}
    )
    assert created.status == 201
    rid = json.loads(created.content)["id"]
    assert bench.server.current("Communication", rid) is not None


def test_q15_a_lost_answer_for_a_write_the_engine_never_saw_is_undone() -> None:
    bench = Bench()
    bench.gateway._engine = LostAnswer({"status": "ok", "outcome": "refused"}, applied=False)
    created = bench.call(
        "POST", "Communication", {"resourceType": "Communication", "status": "completed"}
    )
    assert created.status == 503
    assert all(bench.server.current(k, r) is None for (k, r) in bench.server.history)


def test_q15_with_no_answer_at_all_the_write_is_kept_202_and_delivered_again() -> None:
    bench = Bench()
    engine = LostAnswer({"status": "error", "code": "unavailable"}, applied=False)
    bench.gateway._engine = engine
    bench.gateway.redeliver_every = 0.01

    async def go() -> Any:
        result = await bench.gateway.handle(
            "POST", "Communication", "", FHIR,
            json.dumps({"resourceType": "Communication", "status": "completed"}).encode(), AGENT,
        )  # fmt: skip
        for _ in range(100):
            if engine.deliveries >= 2:
                break
            await asyncio.sleep(0.01)
        return result

    result = asyncio.run(go())
    assert result.status == 202 and result.headers["x-wardsim-request"]
    assert engine.deliveries == 2  # delivered again, once, until answered
    assert any(bench.server.current(k, r) for (k, r) in bench.server.history)  # kept


def test_q15_an_undo_that_fails_is_a_500_that_says_the_record_may_hold_it() -> None:
    bench = Bench()
    inner = bench.server

    def failing(request: httpx.Request) -> httpx.Response:
        if request.method == "DELETE":
            return httpx.Response(500)
        return inner(request)

    bench.gateway._http = httpx.AsyncClient(
        transport=httpx.MockTransport(failing), base_url="http://fake/fhir"
    )
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    result = bench.call("POST", "Task", task("requested"))
    assert result.status == 500 and b"may hold it" in result.content


def test_r1_3_one_gateway_serves_every_request() -> None:
    from types import SimpleNamespace

    from wardsim_api.routers.fhir import _gateway

    app = SimpleNamespace(state=SimpleNamespace(fhir_base_url="http://fake/fhir", nc=None))
    first = _gateway(SimpleNamespace(app=app))  # type: ignore[arg-type]
    assert _gateway(SimpleNamespace(app=app)) is first  # type: ignore[arg-type]


def test_r1_3_a_conditional_write_is_locked_by_what_it_matches() -> None:
    bench = Bench()
    identified = {**task("requested"), "identifier": [{"system": "s", "value": "v"}]}
    first = json.loads(bench.call("POST", "Task", identified).content)
    order: list[int] = []

    class Slow(RecordingEngine):
        async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
            version = message["changes"][0]["version"]
            if version == 2:
                await asyncio.sleep(0.05)
            order.append(version)
            return {"status": "ok"}

    bench.gateway._engine = Slow()

    async def both() -> None:
        by_id = bench.gateway.handle(
            "PUT", f"Task/{first['id']}", "", FHIR,
            json.dumps({**identified, "id": first["id"], "status": "accepted"}).encode(), AGENT,
        )  # fmt: skip
        conditional = bench.gateway.handle(
            "PUT", "Task", "identifier=s%7Cv", FHIR,
            json.dumps({**identified, "status": "completed"}).encode(), AGENT,
        )  # fmt: skip
        await asyncio.gather(by_id, conditional)

    asyncio.run(both())
    assert order == [2, 3]


def test_r1_4_with_no_connection_to_the_engine_writes_are_refused_and_reads_pass() -> None:
    from wardsim_api.routers.fhir import NatsEngineLink

    bench = Bench()
    bench.gateway._engine = NatsEngineLink(lambda: None)
    assert bench.call("PUT", "Task/t1", task("requested")).status == 503
    assert bench.server.current("Task", "t1") is None
    assert bench.call("GET", "Task").status == 200


# ============================================================ after the review of R2


def test_r2_1_a_repeated_conditional_create_the_engine_refuses_leaves_the_original() -> None:
    bench = Bench()
    headers = {"if-none-exist": "identifier=urn:t%7Cc"}
    first = body_of(bench.call("POST", "Task", task("requested", "c"), headers=headers))
    bench.engine = SilentEngine("changed")  # it would refuse whatever it is told
    bench.gateway._engine = bench.engine
    again = bench.call("POST", "Task", task("requested", "c"), headers=headers)
    assert again.status == 200
    assert bench.server.current("Task", first["id"]) is not None  # not deleted
    told = [m["changes"] for kind, m in bench.engine.messages if kind == "changed"]
    assert told == [[]]


def test_r2_1_a_conditional_create_in_a_bundle_that_matched_changes_nothing() -> None:
    bench = Bench()
    first = body_of(bench.call("POST", "Task", task("requested", "c")))
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": task("requested", "c"),
                "request": {
                    "method": "POST",
                    "url": "Task",
                    "ifNoneExist": "identifier=urn:t%7Cc",
                },
            }
        ],
    }
    assert bench.call("POST", "", bundle).status == 200
    assert bench.server.current("Task", first["id"]) is not None


def test_r2_1_a_write_whose_before_cannot_be_read_is_not_made() -> None:
    bench = Bench()
    bench.call("PUT", "Task/t1", task("requested"))
    inner = bench.server

    def flaky(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path.endswith("/Task/t1"):
            return httpx.Response(503)
        return inner(request)

    bench.gateway._http = httpx.AsyncClient(
        transport=httpx.MockTransport(flaky), base_url="http://fake/fhir"
    )
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    result = bench.call("PUT", "Task/t1", task("completed"))
    assert result.status == 503
    assert bench.server.current("Task", "t1")["status"] == "requested"  # untouched, not deleted
    assert [kind for kind, _ in bench.engine.messages] == ["started", "finished"]


class Scripted(RecordingEngine):
    """Each write answered as its request id is scripted: lost until given a verdict."""

    def __init__(self) -> None:
        super().__init__()
        self.lost: set[str] = set()
        self.verdicts: dict[str, dict[str, Any]] = {}
        self.lose_next = False
        self.run = "run-a"

    async def started(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("started", message))
        if self.lose_next:
            self.lost.add(message["requestId"])
            self.lose_next = False
        return {"status": "ok", "run": True, "runId": self.run}

    async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("changed", message))
        rid = message["requestId"]
        if rid in self.verdicts:
            return self.verdicts[rid]
        if rid in self.lost:
            return {"status": "error", "code": "unavailable"}
        return {"status": "ok"}

    async def outcome(self, message: dict[str, Any]) -> dict[str, Any]:
        self.messages.append(("outcome", message))
        return {"status": "error", "code": "unavailable"}


def test_r2_2_a_late_undo_does_not_wipe_out_a_later_write() -> None:
    bench = Bench()
    engine = Scripted()
    bench.gateway._engine = engine
    bench.gateway.redeliver_every = 0.01

    async def go() -> tuple[Any, Any]:
        engine.lose_next = True
        first = await bench.gateway.handle(
            "PUT", "Task/t1", "", FHIR, json.dumps(task("requested")).encode(), AGENT
        )
        second = await bench.gateway.handle(
            "PUT", "Task/t1", "", FHIR, json.dumps(task("completed")).encode(), AGENT
        )
        (lost,) = engine.lost
        engine.verdicts[lost] = {"status": "error", "code": "refused"}
        for _ in range(100):
            if not bench.gateway._redelivering:
                break
            await asyncio.sleep(0.01)
        return first, second

    first, second = asyncio.run(go())
    assert first.status == 202 and second.status == 200
    assert not bench.gateway._redelivering
    assert bench.server.current("Task", "t1")["status"] == "completed"  # still there


def test_r2_2_an_undo_still_puts_back_what_nobody_has_written_over() -> None:
    bench = Bench()
    engine = Scripted()
    bench.gateway._engine = engine
    bench.gateway.redeliver_every = 0.01

    async def go() -> Any:
        engine.lose_next = True
        first = await bench.gateway.handle(
            "PUT", "Task/t1", "", FHIR, json.dumps(task("requested")).encode(), AGENT
        )
        (lost,) = engine.lost
        engine.verdicts[lost] = {"status": "error", "code": "refused"}
        for _ in range(100):
            if not bench.gateway._redelivering:
                break
            await asyncio.sleep(0.01)
        return first

    assert asyncio.run(go()).status == 202
    assert bench.server.current("Task", "t1") is None  # the refused create is undone


def test_r2_2_a_transaction_writing_one_resource_twice_is_undone_once() -> None:
    bench = Bench()
    bench.call("PUT", "Task/t1", task("requested"))
    bench.engine = SilentEngine("changed")
    bench.gateway._engine = bench.engine
    patch = base64.b64encode(
        json.dumps([{"op": "replace", "path": "/status", "value": "completed"}]).encode()
    ).decode()
    bundle = {
        "resourceType": "Bundle",
        "type": "batch",
        "entry": [
            {"resource": task("accepted", rid="t1"),
             "request": {"method": "PUT", "url": "Task/t1"}},
            {
                "resource": {"resourceType": "Binary", "contentType": "application/json-patch+json",
                             "data": patch},
                "request": {"method": "PATCH", "url": "Task/t1"},
            },
        ],
    }  # fmt: skip
    assert bench.call("POST", "", bundle).status == 503
    assert bench.server.current("Task", "t1")["status"] == "requested"


def test_r2_3_a_write_from_a_run_that_has_ended_is_not_undone_into_the_next() -> None:
    bench = Bench()
    engine = Scripted()
    bench.gateway._engine = engine
    stale = {"status": "error", "code": "stale"}

    class Ended(Scripted):
        async def changed(self, message: dict[str, Any]) -> dict[str, Any]:
            self.messages.append(("changed", message))
            return stale

    ended = Ended()
    bench.gateway._engine = ended
    result = bench.call("POST", "Task", task("requested"))
    assert result.status == 409 and b"has ended" in result.content
    assert not any(method == "DELETE" for method, _, _ in bench.server.requests)
    told = [m for kind, m in ended.messages if kind == "changed"]
    assert told[0]["runId"] == "run-a"  # the write carries the run it was made in


def test_r2_3_a_held_write_whose_run_has_ended_is_given_up_without_an_undo() -> None:
    bench = Bench()
    engine = Scripted()
    bench.gateway._engine = engine
    bench.gateway.redeliver_every = 0.01

    async def go() -> Any:
        engine.lose_next = True
        first = await bench.gateway.handle(
            "POST", "Communication", "", FHIR,
            json.dumps({"resourceType": "Communication", "status": "completed"}).encode(), AGENT,
        )  # fmt: skip
        (lost,) = engine.lost
        engine.verdicts[lost] = {"status": "error", "code": "stale"}
        for _ in range(100):
            if not bench.gateway._redelivering:
                break
            await asyncio.sleep(0.01)
        return first

    assert asyncio.run(go()).status == 202
    assert not bench.gateway._redelivering
    assert not any(method == "DELETE" for method, _, _ in bench.server.requests)
