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
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request

OPERATOR = "operator"
ROLES = frozenset({OPERATOR, "agent", "observer"})


@dataclass(frozen=True)
class Caller:
    id: str
    role: str

    def as_body(self) -> dict[str, str]:
        return {"id": self.id, "role": self.role}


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


def resolve(authorization: str, table: dict[str, Caller]) -> Caller:
    """The caller behind an ``Authorization`` header, or a 401."""
    if not table:
        return ANONYMOUS_OPERATOR
    scheme, _, token = authorization.partition(" ")
    caller = table.get(token.strip()) if scheme.lower() == "bearer" else None
    if caller is None:
        raise HTTPException(status_code=401, detail="a valid bearer token is required")
    return caller


def _caller(request: Request) -> Caller:
    return resolve(request.headers.get("authorization", ""), load_identities())


def _operator(request: Request) -> Caller:
    caller = _caller(request)
    if caller.role != OPERATOR:
        raise HTTPException(status_code=403, detail="this call is for the operator only")
    return caller


def _observer(request: Request) -> Caller:
    caller = _caller(request)
    if caller.role not in (OPERATOR, "observer"):
        raise HTTPException(status_code=403, detail="the observer face is closed to this caller")
    return caller


#: The operator or an observer: never an agent.
ObserverDep = Annotated[Caller, Depends(_observer)]
#: Any caller with an identity.
CallerDep = Annotated[Caller, Depends(_caller)]
#: The operator only.
OperatorDep = Annotated[Caller, Depends(_operator)]
