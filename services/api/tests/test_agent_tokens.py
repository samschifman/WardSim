# SPDX-License-Identifier: Apache-2.0
"""Part 4, H77: one identity per agent, by a signed token, without WardSim knowing what an agent
is. The fakes here make their own keys: nothing outside tests makes a key or signs a token."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from fastapi.testclient import TestClient
from jwt.algorithms import ECAlgorithm, RSAAlgorithm

ISSUER = "https://issuer.example"


class FakeMsg:
    def __init__(self, data: bytes) -> None:
        self.data = data


class FakeNats:
    """The engine's answers, as the API reads them over the bus."""

    is_connected = True

    def __init__(self, attachments: list[dict[str, Any]], run: str = "run-1") -> None:
        self.attachments = attachments
        self.run = run
        self.state = "RUNNING"
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def request(self, subject: str, data: bytes, timeout: float = 0) -> FakeMsg:
        body = json.loads(data) if data else {}
        self.calls.append((subject, body))
        if subject == "wardsim.query.attachments":
            return FakeMsg(
                json.dumps(
                    {"runId": self.run, "state": self.state, "attachments": self.attachments}
                ).encode()
            )
        if subject == "wardsim.ctrl.attachment_keys":
            for a in self.attachments:
                if a["label"] == body["label"]:
                    a["handedInKeys"] = body["keys"]
            return FakeMsg(json.dumps({"status": "ok"}).encode())
        if subject.startswith("wardsim.ctrl."):
            return FakeMsg(json.dumps({"status": "ok"}).encode())
        return FakeMsg(json.dumps({"state": "RUNNING", "runId": self.run}).encode())

    async def subscribe(self, *_: Any, **__: Any) -> Any:
        raise AssertionError("not used")

    async def close(self) -> None:
        return None

    async def drain(self) -> None:
        return None


@contextmanager
def api(nats: FakeNats) -> Iterator[TestClient]:
    with patch("wardsim_api.main.nats") as mock_nats:
        mock_nats.connect = AsyncMock(return_value=nats)
        from wardsim_api.main import app

        with TestClient(app) as client:
            app.state.nc = nats
            app.state.attachments_cache = None
            app.state.verifier = None
            yield client


class Issuer:
    """A system's own issuer: a key pair it made itself."""

    def __init__(self, kind: str = "rsa", kid: str = "k1", issuer: str = ISSUER) -> None:
        self.kid, self.issuer, self.kind = kid, issuer, kind
        if kind == "rsa":
            self.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            self.alg = "RS256"
            public = json.loads(RSAAlgorithm.to_jwk(self.private.public_key()))
        else:
            self.private = ec.generate_private_key(ec.SECP256R1())
            self.alg = "ES256"
            public = json.loads(ECAlgorithm.to_jwk(self.private.public_key()))
        self.jwk = {**public, "kid": kid, "alg": self.alg, "use": "sig"}

    def jwks(self) -> dict[str, Any]:
        return {"keys": [self.jwk]}

    def token(self, sub: str, *, exp: float | None = None, **claims: Any) -> str:
        payload = {"iss": self.issuer, "sub": sub, "exp": exp or time.time() + 600, **claims}
        return jwt.encode(payload, self.private, algorithm=self.alg, headers={"kid": self.kid})


@pytest.fixture
def system(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, FakeNats, Issuer]]:
    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps({"op": {"id": "op", "role": "operator"}}))
    issuer = Issuer()
    nats = FakeNats([{"label": "sys", "issuer": ISSUER, "keys": "keys/jwks.json"}])
    with api(nats) as client:
        client.post(
            "/api/sim/attachments/sys/keys",
            json=issuer.jwks(),
            headers={"Authorization": "Bearer op"},
        )
        yield client, nats, issuer


def clock_read(client: TestClient, token: str, run: str | None = "run-1") -> Any:
    headers = {"Authorization": f"Bearer {token}"}
    if run is not None:
        headers["X-WardSim-Run"] = run
    return client.get("/api/sim/clock/reading", headers=headers)


def test_many_agents_each_their_own_actor_none_registered(
    system: tuple[TestClient, FakeNats, Issuer],
) -> None:
    client, nats, issuer = system
    before = [s for s, _ in nats.calls if s == "wardsim.ctrl.attachment_keys"]
    for n in range(50):  # as many as a thousand; fifty prove it as well
        assert clock_read(client, issuer.token(f"case-{n}")).status_code == 200
    callers = {b["caller"]["id"] for s, b in nats.calls if s == "wardsim.ctrl.clock_read"}
    assert len(callers) == 50 and "sys:case-49" in callers
    assert all(
        b["caller"]
        == {"id": b["caller"]["id"], "role": "agent", "attachment": "sys", "run": "run-1"}
        for s, b in nats.calls
        if s == "wardsim.ctrl.clock_read"
    )
    # Nothing was asked of WardSim to make any of them: the only key call was the one hand-in.
    assert [s for s, _ in nats.calls if s == "wardsim.ctrl.attachment_keys"] == before


@pytest.mark.parametrize(
    ("make", "reason"),
    [
        (
            lambda i: jwt.encode(
                {"iss": ISSUER, "sub": "a", "exp": time.time() + 60}, None, algorithm="none"
            ),
            "unsigned",
        ),
        (lambda i: Issuer(kid="k1").token("a"), "not signed by a key"),
        (lambda i: i.token("a", exp=time.time() - 10), "expired"),
        (
            lambda i: Issuer(issuer="https://elsewhere.example").token("a"),
            "not an attachment of this run",
        ),
        (lambda i: i.token("a", role="operator"), "cannot claim a role"),
        (
            lambda i: jwt.encode(
                {"iss": ISSUER, "sub": "a", "exp": time.time() + 60}, "s" * 32, algorithm="HS256"
            ),
            "sign with a key pair",
        ),
    ],
)
def test_tokens_that_are_not_an_agents_are_refused_with_the_reason(
    system: tuple[TestClient, FakeNats, Issuer], make: Any, reason: str
) -> None:
    client, _, issuer = system
    answer = clock_read(client, make(issuer))
    assert answer.status_code == 401
    assert reason in answer.json()["detail"]


def test_an_agents_token_cannot_reach_the_operator_or_the_observer(
    system: tuple[TestClient, FakeNats, Issuer],
) -> None:
    client, _, issuer = system
    headers = {"Authorization": f"Bearer {issuer.token('a')}", "X-WardSim-Run": "run-1"}
    for method, path in (
        ("POST", "/api/sim/start"),
        ("POST", "/api/sim/reset"),
        ("POST", "/api/sim/runs"),
        ("GET", "/api/observer/health"),
        ("GET", "/api/observer/log"),
    ):
        assert client.request(method, path, headers=headers, json={}).status_code == 403, path


def test_a_key_made_later_and_a_key_rotated_mid_run_are_accepted(
    system: tuple[TestClient, FakeNats, Issuer],
) -> None:
    client, nats, issuer = system
    rotated = Issuer(kid="k2")
    assert clock_read(client, rotated.token("a")).status_code == 401  # not yet handed in
    both = {"keys": [issuer.jwk, rotated.jwk]}
    client.post("/api/sim/attachments/sys/keys", json=both, headers={"Authorization": "Bearer op"})
    assert clock_read(client, rotated.token("a")).status_code == 200
    assert clock_read(client, issuer.token("b")).status_code == 200


def test_a_key_set_by_address_is_fetched_and_fetched_again_for_a_new_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import httpx
    from wardsim_api import tokens

    first, second = Issuer(kind="ec", kid="e1"), Issuer(kind="ec", kid="e2")
    served = {"set": first.jwks()}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=served["set"])

    verifier = tokens.Verifier(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(tokens, "REFETCH_SECONDS", 0.0)
    attachment = tokens.Attachment(label="sys", issuer=ISSUER, keys="https://k.example/jwks")
    import asyncio

    found = asyncio.run(verifier.verify(first.token("x"), "run-1", [attachment]))
    assert found[1] == "x"
    served["set"] = {"keys": [first.jwk, second.jwk]}
    assert asyncio.run(verifier.verify(second.token("y"), "run-1", [attachment]))[1] == "y"


def test_a_private_key_is_never_handed_in(system: tuple[TestClient, FakeNats, Issuer]) -> None:
    from wardsim_engine.host import EngineHost

    del system
    host = EngineHost()
    with pytest.raises(ValueError, match="public keys only|no attachment"):
        host.hand_in_keys("sys", {"keys": [{"kty": "RSA", "d": "secret"}]})


def test_the_table_still_works_alone_and_the_development_default_is_open(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WARDSIM_IDENTITIES", raising=False)
    monkeypatch.delenv("WARDSIM_API_TOKEN", raising=False)
    with api(FakeNats([])) as client:
        assert client.get("/api/sim/clock/reading").status_code == 200
        monkeypatch.setenv("WARDSIM_REQUIRE_IDENTITY", "1")
        assert client.get("/api/sim/clock/reading").status_code == 401


def test_h78_an_attachments_request_must_name_the_run_in_hand(
    system: tuple[TestClient, FakeNats, Issuer],
) -> None:
    client, nats, issuer = system
    token = issuer.token("left-over")
    assert clock_read(client, token, run=None).status_code == 409
    assert "must name its run" in clock_read(client, token, run=None).json()["detail"]
    assert clock_read(client, token, run="run-0").status_code == 409
    assert clock_read(client, token).status_code == 200
    nats.state = "COMPLETED"
    client.app.state.attachments_cache = None  # type: ignore[attr-defined]
    assert "has ended" in clock_read(client, token).json()["detail"]


def test_review_9_an_unusable_key_set_is_a_refusal_not_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Finding 9: an empty or half-written key set answers 401 with a reason, never 500."""
    import asyncio

    import httpx
    from wardsim_api import tokens

    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps({"op": {"id": "op", "role": "operator"}}))
    issuer = Issuer()
    nats = FakeNats(
        [{"label": "sys", "issuer": ISSUER, "keys": "keys/jwks.json", "handedInKeys": {"keys": []}}]
    )
    with api(nats) as client:
        answer = clock_read(client, issuer.token("a1"))
        assert answer.status_code == 401
        assert "not usable" in answer.json()["detail"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"keys": [{"kty": "RSA"}]})  # half-written

    verifier = tokens.Verifier(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    attachment = tokens.Attachment(label="sys", issuer=ISSUER, keys="https://k.example/jwks")
    with pytest.raises(tokens.TokenRefused, match="could not be read"):
        asyncio.run(verifier.verify(issuer.token("a1"), "run-1", [attachment]))


def test_review2_6_the_run_a_request_named_travels_with_it_to_the_engine(
    system: tuple[TestClient, FakeNats, Issuer],
) -> None:
    """Second review, finding 6: the engine is told which run was checked, and applies the call
    only in it."""
    client, nats, issuer = system
    assert clock_read(client, issuer.token("a1")).status_code == 200
    bodies = [b for s, b in nats.calls if s == "wardsim.ctrl.clock_read"]
    assert bodies and bodies[-1]["caller"]["run"] == "run-1"


def test_review2_2_an_address_is_logged_without_its_login() -> None:
    from wardsim_contracts.attachment import without_login

    assert without_login("nats://engine:s3cret@nats:4222") == "nats://nats:4222"
    assert without_login("nats://nats:4222") == "nats://nats:4222"
    assert "s3cret" not in without_login("engine:s3cret@nats")


def test_review2_4b_the_viewers_proxy_gives_its_token_to_reads_only() -> None:
    template = (Path(__file__).resolve().parents[3] / "ui" / "nginx.conf.template").read_text()
    template = " ".join(template.split())  # how it is laid out is not the point
    assert 'map "$request_method:$http_authorization" $wardsim_authorization' in template
    assert '"~^(GET|HEAD):$" "${WARDSIM_PROXY_AUTHORIZATION}"' in template
    assert '"~^[A-Z]+:$" "";' in template
