# SPDX-License-Identifier: Apache-2.0
"""One identity per agent: signed tokens checked against an attachment's issuer (part 4, H77).

WardSim only verifies a signed token per agent (decision T6). What the two sides share is three
facts: the token is a JWT (RFC 7519); where the issuer's public keys are (a key set, RFC 7517);
which claims name the issuer and the agent. The system owns its keys and chooses its issuer;
WardSim never makes or holds a secret of the system's, never calls it for identity, and needs no
call to learn of a new agent: a token with a new agent id is a new agent.

What an issuer is trusted for comes with the run (the attachments the run was made with) and is
gone when the run is. A valid token is a caller with the role ``agent`` and the id
``<label>:<agent id>``; it can never be an operator or an observer, whatever it claims.

Keys are read when first needed, and again when a token names a key not yet seen, so a key may be
made at ``up`` or ``prepare`` and may be rotated. A key set given as an address is fetched by the
API; one given as a file is handed in by the trial runner, which can read it
(``POST /api/sim/attachments/{label}/keys``), and is kept with the run in the engine.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
import jwt
from jwt import PyJWK, PyJWKSet

#: Asymmetric algorithms only: a token signed with a shared secret would need WardSim to hold
#: the system's secret (T6).
ALGORITHMS = [
    "RS256",
    "RS384",
    "RS512",
    "PS256",
    "PS384",
    "PS512",
    "ES256",
    "ES384",
    "ES512",
    "EdDSA",
]
#: A key set fetched again at most this often when a token names a key not yet seen.
REFETCH_SECONDS = 5.0
#: Claims that would make a token more than an agent's: refused outright.
ROLE_CLAIMS = ("role", "roles", "wardsimRole")


class TokenRefused(Exception):
    """A token that is not an agent's of this run, with the reason."""


def looks_like_a_jwt(token: str) -> bool:
    parts = token.split(".")
    return len(parts) == 3 and all(parts[:2])


@dataclass
class Attachment:
    """What the run was told about one attachment: who issues its tokens and where its keys
    are."""

    label: str
    issuer: str
    keys: str = ""
    audience: str | None = None
    agent_claim: str = "sub"
    #: A key set handed in by the trial runner (for keys given as a file).
    handed_in: dict[str, Any] | None = None

    @classmethod
    def from_engine(cls, data: dict[str, Any]) -> Attachment:
        return cls(
            label=str(data["label"]),
            issuer=str(data.get("issuer") or ""),
            keys=str(data.get("keys") or ""),
            audience=data.get("audience") or None,
            agent_claim=str(data.get("agentClaim") or "sub"),
            handed_in=data.get("handedInKeys"),
        )


@dataclass
class _KeySet:
    keys: dict[str, PyJWK] = field(default_factory=dict)
    fetched: float = 0.0


class Verifier:
    """Checks a token against the attachments of the run in hand."""

    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self._http = http
        self._sets: dict[tuple[str, str], _KeySet] = {}

    async def _fetch(self, url: str) -> dict[str, Any]:
        client = self._http or httpx.AsyncClient(timeout=10.0)
        try:
            response = await client.get(url)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            return data
        finally:
            if self._http is None:
                await client.aclose()

    async def _keys(self, run: str, attachment: Attachment, kid: str | None) -> dict[str, PyJWK]:
        key = (run, attachment.label)
        held = self._sets.setdefault(key, _KeySet())
        wanted_missing = kid is not None and kid not in held.keys
        if attachment.handed_in is not None:
            try:
                held.keys = _parse(attachment.handed_in)
            except (jwt.PyJWTError, ValueError, TypeError, AttributeError) as exc:
                raise TokenRefused(
                    f"the keys handed in for '{attachment.label}' are not usable: {exc}"
                ) from None
            return held.keys
        if "://" not in attachment.keys:
            raise TokenRefused(f"no keys have been handed in for '{attachment.label}' yet")
        stale = not held.keys or (
            wanted_missing and time.monotonic() - held.fetched > REFETCH_SECONDS
        )
        if stale:
            try:
                held.keys = _parse(await self._fetch(attachment.keys))
            except (httpx.HTTPError, jwt.PyJWTError, ValueError, TypeError, AttributeError) as exc:
                raise TokenRefused(
                    f"the keys of '{attachment.label}' could not be read: {exc}"
                ) from None
            held.fetched = time.monotonic()
        return held.keys

    def forget(self, keep_run: str | None) -> None:
        """Drop what was read for runs other than ``keep_run``: trust goes with the run."""
        for key in [k for k in self._sets if k[0] != keep_run]:
            del self._sets[key]

    async def verify(
        self, token: str, run: str | None, attachments: list[Attachment]
    ) -> tuple[Attachment, str]:
        """The attachment a token is from and its agent's id, or :class:`TokenRefused`."""
        try:
            header = jwt.get_unverified_header(token)
            unverified = jwt.decode(token, options={"verify_signature": False})
        except jwt.PyJWTError as exc:
            raise TokenRefused(f"not a token: {exc}") from None
        algorithm = str(header.get("alg", ""))
        if algorithm.lower() == "none":
            raise TokenRefused("an unsigned token is refused")
        if algorithm not in ALGORITHMS:
            raise TokenRefused(f"tokens signed with {algorithm} are refused: sign with a key pair")
        if run is None:
            raise TokenRefused("no run is in hand, so no attachment's token is accepted")
        issuer = unverified.get("iss")
        matches = [a for a in attachments if a.issuer and a.issuer == issuer]
        if not matches:
            raise TokenRefused(f"the issuer '{issuer}' is not an attachment of this run")
        if any(claim in unverified for claim in ROLE_CLAIMS):
            raise TokenRefused("a token of an attachment cannot claim a role")
        attachment = matches[0]
        kid = header.get("kid")
        keys = await self._keys(run, attachment, kid)
        candidates = [keys[kid]] if kid in keys else list(keys.values())
        if kid is not None and kid not in keys:
            raise TokenRefused(f"no key '{kid}' among the keys of '{attachment.label}'")
        options: Any = {"require": ["exp", "iss"], "verify_aud": attachment.audience is not None}
        last: Exception | None = None
        for candidate in candidates:
            try:
                claims = jwt.decode(
                    token,
                    key=candidate.key,
                    algorithms=ALGORITHMS,
                    issuer=attachment.issuer,
                    audience=attachment.audience,
                    options=options,
                )
                break
            except jwt.ExpiredSignatureError:
                raise TokenRefused("the token has expired") from None
            except jwt.InvalidSignatureError as exc:
                last = exc
            except jwt.PyJWTError as exc:
                raise TokenRefused(f"the token was refused: {exc}") from None
        else:
            raise TokenRefused(
                f"the token was not signed by a key of '{attachment.label}'"
                + (f" ({last})" if last else "")
            )
        agent = claims.get(attachment.agent_claim)
        if not agent or not isinstance(agent, str):
            raise TokenRefused(f"the token has no '{attachment.agent_claim}' naming its agent")
        return attachment, agent


def _parse(data: dict[str, Any] | str) -> dict[str, PyJWK]:
    raw = json.loads(data) if isinstance(data, str) else data
    if "keys" not in raw:
        raw = {"keys": [raw]}
    found: dict[str, PyJWK] = {}
    for number, key in enumerate(PyJWKSet.from_dict(raw).keys):
        found[str(key.key_id or f"#{number}")] = key
    return found
