# SPDX-License-Identifier: Apache-2.0
"""Who is calling: identities from bearer tokens.

Every caller of the control face presents an identity, and it is recorded against the call
(``docs/full-hospital/DECISIONS.md`` §2, §14.4). How much an identity is *allowed* to see is
deferred; what is fixed is that operator calls are for the operator.

Configuration, from the environment:

* ``WARDSIM_IDENTITIES`` — a JSON object mapping a bearer token to ``{"id": ..., "role": ...}``.
  Roles are ``operator``, ``agent`` and ``observer``.
* ``WARDSIM_API_TOKEN`` — the single token the service already supported. If set, it is an
  operator identity named ``operator``.

With neither set the service is **open**: every caller is the operator, named ``anonymous``. That
is the development default, and what keeps the existing UI working without a token.

* **Signed tokens per agent** (part 4, H77): a bearer token that is a JWT from the issuer of
  one of the run's attachments is an ``agent`` named ``<label>:<agent id>``. See ``tokens.py``.
* ``WARDSIM_REQUIRE_IDENTITY`` — ``1`` on a stack a trial runs on (part 4, rule 4a): an empty
  table refuses every caller instead of opening, and a caller with no credential is refused.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from .tokens import Attachment, TokenRefused, Verifier, looks_like_a_jwt

OPERATOR = "operator"
ROLES = frozenset({OPERATOR, "agent", "observer"})


@dataclass(frozen=True)
class Caller:
    id: str
    role: str
    #: The attachment whose signed token this caller presented (part 4): such a caller must say
    #: which run it means (H78) and which event its work answers (H79).
    attachment: str | None = None
    #: The run the request named and that was checked here (``X-WardSim-Run``): carried to the
    #: engine, which applies the request only in that run (second review, finding 6).
    run: str | None = None

    def as_body(self) -> dict[str, str]:
        body = {"id": self.id, "role": self.role}
        if self.attachment is not None:
            body["attachment"] = self.attachment
        if self.run is not None:
            body["run"] = self.run
        return body


ANONYMOUS_OPERATOR = Caller(id="anonymous", role=OPERATOR)


def load_identities() -> dict[str, Caller]:
    """Read the token table from the environment. Empty means the service is open."""
    table: dict[str, Caller] = {}
    raw = os.environ.get("WARDSIM_IDENTITIES", "").strip()
    if raw:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("WARDSIM_IDENTITIES must be a JSON object of token to identity")
        for token, entry in parsed.items():
            role = str(entry.get("role", ""))
            if role not in ROLES:
                raise ValueError(f"unknown role '{role}' in WARDSIM_IDENTITIES")
            table[str(token)] = Caller(id=str(entry["id"]), role=role)
    single = os.environ.get("WARDSIM_API_TOKEN", "")
    if single:
        table.setdefault(single, Caller(id=OPERATOR, role=OPERATOR))
    return table


def identity_required() -> bool:
    """A trial stack: nobody is an operator without a credential (part 4, rule 4a)."""
    return os.environ.get("WARDSIM_REQUIRE_IDENTITY", "").strip() in ("1", "true", "yes")


def resolve(authorization: str, table: dict[str, Caller], *, required: bool = False) -> Caller:
    """The caller behind an ``Authorization`` header, or a 401."""
    if not table and not required:
        return ANONYMOUS_OPERATOR
    scheme, _, token = authorization.partition(" ")
    caller = table.get(token.strip()) if scheme.lower() == "bearer" else None
    if caller is None:
        raise HTTPException(status_code=401, detail="a valid bearer token is required")
    return caller


async def _caller(request: Request) -> Caller:
    authorization = request.headers.get("authorization", "")
    table = load_identities()
    scheme, _, token = authorization.partition(" ")
    token = token.strip()
    if scheme.lower() == "bearer" and token not in table and looks_like_a_jwt(token):
        found = await _attachment_caller(request, token)
        if found is not None:
            return found
    return resolve(authorization, table, required=identity_required())


async def _attachment_caller(request: Request, token: str) -> Caller | None:
    """The agent behind a signed token, or None when the run has no attachments (then the
    token is treated as any other)."""
    run, attachments, state = await _attachments(request)
    if not attachments:
        return None
    verifier: Verifier = getattr(request.app.state, "verifier", None) or Verifier()
    request.app.state.verifier = verifier
    verifier.forget(run)
    try:
        attachment, agent = await verifier.verify(token, run, attachments)
    except TokenRefused as exc:
        raise HTTPException(status_code=401, detail=f"token refused: {exc}") from None
    # Part 4, H78 (assumption p): an attachment's request names its run, so a process left
    # over from one run can never act in the next; and none is taken once the run has ended.
    named = request.headers.get("x-wardsim-run", "").strip()
    if not named:
        raise HTTPException(
            status_code=409, detail="a request from an attachment must name its run (X-WardSim-Run)"
        )
    if named != run:
        raise HTTPException(
            status_code=409,
            detail=f"this request names the run {named}; the run in hand is {run}",
        )
    if state in ("COMPLETED", "STOPPED", "FAILED"):
        raise HTTPException(status_code=409, detail=f"the run {run} has ended ({state})")
    return Caller(
        id=f"{attachment.label}:{agent}", role="agent", attachment=attachment.label, run=named
    )


#: How long the run's attachments are taken as known before the engine is asked again.
_ATTACHMENTS_SECONDS = 2.0


async def _attachments(
    request: Request,
) -> tuple[str | None, list[Attachment], str | None]:
    """The run in hand, its attachments and its state, as the engine says; kept a moment."""
    state = request.app.state
    cached = getattr(state, "attachments_cache", None)
    now = time.monotonic()
    if cached is not None and now - cached[0] < _ATTACHMENTS_SECONDS:
        return cached[1], cached[2], cached[3]
    nc = getattr(state, "nc", None)
    if nc is None:
        return None, [], None
    try:
        msg = await nc.request("wardsim.query.attachments", b"{}", timeout=5.0)
        reply = json.loads(msg.data)
    except Exception:
        return None, [], None
    run, run_state = reply.get("runId"), reply.get("state")
    found = [Attachment.from_engine(a) for a in reply.get("attachments") or []]
    state.attachments_cache = (now, run, found, run_state)
    return run, found, run_state


def forget_attachments(request: Request) -> None:
    """After keys are handed in: read the run's attachments afresh."""
    request.app.state.attachments_cache = None


async def _operator(request: Request) -> Caller:
    caller = await _caller(request)
    if caller.role != OPERATOR:
        raise HTTPException(status_code=403, detail="this call is for the operator only")
    return caller


async def _observer(request: Request) -> Caller:
    caller = await _caller(request)
    if caller.role not in (OPERATOR, "observer"):
        raise HTTPException(status_code=403, detail="the observer face is closed to this caller")
    return caller


#: The operator or an observer: never an agent.
ObserverDep = Annotated[Caller, Depends(_observer)]
#: Any caller with an identity.
CallerDep = Annotated[Caller, Depends(_caller)]
#: The operator only.
OperatorDep = Annotated[Caller, Depends(_operator)]
