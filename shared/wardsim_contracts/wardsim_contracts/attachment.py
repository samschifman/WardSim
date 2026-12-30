# SPDX-License-Identifier: Apache-2.0
"""What any agent system must do to be attached to a run (part 4, H74; plan §4.2).

Three contracts:

* ``wardsim.attachment/1`` — the **declaration**, written in a trial specification: how the
  runner starts, checks, stops and identifies a system. WardSim knows nothing else about it
  (decision T2): not what it is made of, not how many agents it has, not whether it has a model.
* ``wardsim.run-card/1`` — what the system is **given** at ``prepare``. Not the seed, the
  manifest, the configuration, the length or the calendar start (T10): it finds the hospital by
  reading the record.
* ``wardsim.return-card/1`` — what the system may **give back** at ``stop``.

**What may be kept.** Every field is marked in :data:`KEPT`: ``always`` (kept in the trial
record), ``run-time`` (used while the run is in hand, never written down), or the name of the
``keep:`` entry under which it is kept (``claims``, ``return-card``). Nothing secret is ever a
field: a credential is always the **name** of an environment variable (rule 4).
"""

from __future__ import annotations

import re
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .run_set import not_told

#: A name for an environment variable: the value is never written down.
ENV_NAME = r"^[A-Za-z_][A-Za-z0-9_]*$"
#: A label: the first part of every agent's name in the log, ``<label>:<agent id>``.
LABEL = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"
#: A commit as git names one.
COMMIT = re.compile(r"^[0-9a-f]{7,64}$")
#: A container image digest.
IMAGE_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


class _Model(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")


def address_problem(url: str) -> str | None:
    """Why an address may not be written in a specification, or None. An address carries no
    user name, password or query: any of them could be a credential (rule 4)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return f"'{url}' is not an address"
    if parts.scheme not in ("http", "https"):
        return f"'{url}' is not an http(s) address"
    if parts.username or parts.password:
        return "an address may not carry a user name or password: name an environment variable"
    if parts.query or parts.fragment:
        return "an address may not carry a query or fragment: it could hold a credential"
    return None


def _address(value: str) -> str:
    problem = address_problem(value)
    if problem is not None:
        raise ValueError(problem)
    return value


# ------------------------------------------------------------------------------ hooks


class CommandHook(_Model):
    """A command the runner starts: an argument list, a working folder, a time limit. The run
    card is a file whose path is in ``WARDSIM_RUN_CARD``."""

    argv: tuple[str, ...] = Field(min_length=1)
    #: Relative to the trial specification's folder.
    cwd: str | None = None
    timeout_seconds: float = Field(300.0, alias="timeoutSeconds", gt=0)
    #: Only for ``prepare``: the command is the system, and the runner holds it for the run.
    stays: bool = False


class HttpHook(_Model):
    """A URL the runner POSTs the run card to. Any 2xx is success."""

    url: str
    timeout_seconds: float = Field(30.0, alias="timeoutSeconds", gt=0)
    #: Header name → the name of an environment variable holding its value.
    headers: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _safe(self) -> HttpHook:
        _address(self.url)
        for header, env in self.headers.items():
            if not re.match(ENV_NAME, env):
                raise ValueError(
                    f"header '{header}' must name an environment variable, not give a value"
                )
        return self


class Hook(_Model):
    """One of the two forms of a hook."""

    command: CommandHook | None = None
    http: HttpHook | None = None

    @model_validator(mode="after")
    def _one(self) -> Hook:
        if (self.command is None) == (self.http is None):
            raise ValueError("a hook is either a command or an http call, exactly one")
        return self


class Ready(_Model):
    """How the runner learns the system is ready for the clock to start."""

    #: ``returned``: the ``prepare`` command returned zero. ``url``: a URL answers 2xx. ``file``:
    #: a file appears. ``line``: a line matching ``match`` on the staying process's output.
    kind: Literal["returned", "url", "file", "line"] = "returned"
    url: str | None = None
    file: str | None = None
    match: str | None = None
    timeout_seconds: float = Field(300.0, alias="timeoutSeconds", gt=0)

    @model_validator(mode="after")
    def _complete(self) -> Ready:
        needs = {"url": self.url, "file": self.file, "line": self.match}
        if self.kind in needs and not needs[self.kind]:
            field = "match" if self.kind == "line" else self.kind
            raise ValueError(f"ready of kind '{self.kind}' needs '{field}'")
        if self.url is not None:
            _address(self.url)
        if self.match is not None:
            re.compile(self.match)
        return self


class Alive(_Model):
    """How the runner learns the system is still there."""

    kind: Literal["process", "url"] = "process"
    url: str | None = None
    interval_seconds: float = Field(10.0, alias="intervalSeconds", gt=0)
    #: Missed answers in a row before the system is taken as lost.
    misses: int = Field(3, ge=1)

    @model_validator(mode="after")
    def _complete(self) -> Alive:
        if self.kind == "url":
            if not self.url:
                raise ValueError("alive of kind 'url' needs 'url'")
            _address(self.url)
        return self


class Stop(_Model):
    """Once a run: the run has ended or is being abandoned. ``grace`` seconds to flush."""

    hook: Hook | None = None
    grace_seconds: float = Field(30.0, alias="graceSeconds", ge=0)


class Identity(_Model):
    """Whose tokens are this attachment's (decision T6). The system makes and keeps its own
    private key; the runner and WardSim never see one."""

    #: The string in the tokens' ``iss``, as the system already has it.
    issuer: str = Field(min_length=1)
    #: Where the issuer's **public** keys are: an http(s) address of a key set, or a file
    #: (relative to the specification) the system writes at ``up`` or ``prepare``.
    keys: str = Field(min_length=1)
    #: Checked only if given (assumption a).
    audience: str | None = None
    #: The claim holding the agent's id.
    agent_claim: str = Field("sub", alias="agentClaim", min_length=1)

    @model_validator(mode="after")
    def _keys(self) -> Identity:
        if "://" in self.keys:
            _address(self.keys)
        return self


class Follows(_Model):
    """What the system wakes on: stream subjects (NATS patterns), and whether it says "seen"."""

    subjects: tuple[str, ...] = ()
    seen: bool = False


class State(_Model):
    """Carried state (decision T11). ``none``: each run starts with a system that remembers
    nothing of the last, by a fresh process or a declared reset. ``within-trial``: each run is
    handed what the run before wrote."""

    mode: Literal["none", "within-trial"] = "none"
    #: With ``none``: ``process`` (the staying ``prepare`` process, started anew each run) or
    #: ``reset`` (the ``reset`` hook, called before each ``prepare``).
    fresh: Literal["process", "reset"] | None = None
    reset: Hook | None = None


class Provenance(_Model):
    """What the trial says was attached. Claims: WardSim can check none of them."""

    commit: str | None = None
    images: tuple[str, ...] = ()
    #: For a launched command: files (relative to the specification) whose digest the runner
    #: takes itself.
    sources: tuple[str, ...] = ()
    #: Free-form; kept only under ``keep: [claims]`` (assumption s).
    version: str | None = None
    claims: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _forms(self) -> Provenance:
        if self.commit is not None and not COMMIT.match(self.commit):
            raise ValueError("provenance.commit must be a hexadecimal commit id")
        for image in self.images:
            if not IMAGE_DIGEST.match(image):
                raise ValueError(f"provenance.images: '{image}' is not a sha256 digest")
        return self


Keep = Literal["output", "return-card", "claims"]


class AttachmentDeclaration(_Model):
    """``wardsim.attachment/1``: how a system is attached to a run (plan §4.2)."""

    contract: Literal["wardsim.attachment/1"] = "wardsim.attachment/1"
    label: str = Field(pattern=LABEL)
    provenance: Provenance = Field(default_factory=Provenance)
    up: Hook | None = None
    down: Hook | None = None
    prepare: Hook
    ready: Ready = Field(default_factory=Ready)
    alive: Alive | None = None
    stop: Stop = Field(default_factory=Stop)
    #: Passed through unread. Its digest is recorded (rule 3).
    options: dict[str, Any] = Field(default_factory=dict)
    #: Names of environment variables passed to a launched command. Values are never recorded.
    env: tuple[str, ...] = ()
    identity: Identity | None = None
    follows: Follows = Field(default_factory=Follows)
    state: State = Field(default_factory=State)
    keep: tuple[Keep, ...] = ()
    #: How many copies of itself the system can run at once. A trial with more lanes than a
    #: count given here is refused; not given, nothing is assumed (0.11.0).
    parallel: int = Field(1, ge=1)

    @property
    def stays(self) -> bool:
        """The system is the ``prepare`` process, held for the run."""
        return self.prepare.command is not None and self.prepare.command.stays

    @model_validator(mode="after")
    def _coherent(self) -> AttachmentDeclaration:
        for name in self.env:
            if not re.match(ENV_NAME, name):
                raise ValueError(
                    f"env: '{name}' is not the name of an environment variable; "
                    "give names, never values"
                )
        for hook in (self.up, self.down, self.stop.hook, self.state.reset):
            if hook is not None and hook.command is not None and hook.command.stays:
                raise ValueError("only prepare may stay")
        if not self.stays and (self.alive is None or self.alive.kind != "url"):
            raise ValueError(
                "a service (a prepare that does not stay) needs 'alive' with a url: without it "
                "a service that dies cannot be told from one that is thinking"
            )
        if self.alive is not None and self.alive.kind == "process" and not self.stays:
            raise ValueError("alive of kind 'process' needs a prepare command that stays")
        if self.ready.kind == "line" and not self.stays:
            raise ValueError("ready of kind 'line' needs a prepare command that stays")
        if self.ready.kind == "returned" and self.prepare.command is None:
            raise ValueError("ready of kind 'returned' needs a prepare command that returns")
        if self.ready.kind == "returned" and self.stays:
            raise ValueError("a staying prepare never returns: say how it is ready")
        state = self.state
        if state.mode == "none":
            fresh = state.fresh or ("process" if self.stays else None)
            if fresh is None:
                raise ValueError(
                    "state 'none' needs a way to start fresh: a staying prepare process "
                    "(fresh: process) or a reset hook (fresh: reset); an empty folder is not "
                    "enough for a system that stays up (assumption t)"
                )
            if fresh == "process" and not self.stays:
                raise ValueError("fresh: process needs a prepare command that stays")
            if fresh == "reset" and state.reset is None:
                raise ValueError("fresh: reset needs a reset hook")
        elif state.fresh is not None:
            raise ValueError("'fresh' applies only to state 'none'")
        return self


# ------------------------------------------------------------------------------ the cards


class CardState(_Model):
    """With carried state: where to read it from and where to write it."""

    read: str | None = None
    write: str


class PairedBaseline(_Model):
    """The baseline run a test run is paired with (0.12.1): the same seed, nothing attached."""

    #: As a judgement's ``judged[].digest`` gives it for the baseline of the seed.
    digest: str = Field(min_length=1)


class RunCard(_Model):
    """``wardsim.run-card/1``: what the system is given at ``prepare`` (plan §4.2)."""

    contract: Literal["wardsim.run-card/1"] = "wardsim.run-card/1"
    trial: str
    arm: str
    ordinal: int = Field(ge=0)
    attempt: int = Field(ge=1)
    run: str
    api: str
    fhir: str
    stream: str
    label: str
    state: CardState | None = None
    options: dict[str, Any] = Field(default_factory=dict)
    grace_seconds: float = Field(alias="graceSeconds", ge=0)
    #: Only for an arm the trial tells (``arms[].tell: [baseline]``), a declared test instrument;
    #: left out of every other card (0.12.1, decision 492).
    baseline: PairedBaseline | None = Field(None, exclude_if=not_told)


class ReturnCard(_Model):
    """``wardsim.return-card/1``: what the system gives back at ``stop`` (optional)."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    contract: Literal["wardsim.return-card/1"] = "wardsim.return-card/1"
    status: Literal["ok", "degraded", "failed"] = "ok"
    commit: str | None = None
    images: tuple[str, ...] = ()
    version: str | None = None
    claims: dict[str, Any] = Field(default_factory=dict)
    logs: str | None = None
    traces: str | None = None
    notes: str | None = None


#: Which fields of each contract may be written down (rule 4). ``always``: kept. ``run-time``:
#: used, never written. Otherwise the ``keep:`` entry that must be asked for.
KEPT: dict[str, dict[str, str]] = {
    "RunCard": {
        "contract": "always",
        "trial": "always",
        "arm": "always",
        "ordinal": "always",
        "attempt": "always",
        "run": "always",
        "api": "run-time",
        "fhir": "run-time",
        "stream": "run-time",
        "label": "always",
        "state": "run-time",
        "options": "always",
        "graceSeconds": "always",
        "baseline": "always",
    },
    "ReturnCard": {
        "contract": "always",
        "status": "always",
        "commit": "always",
        "images": "always",
        "version": "claims",
        "claims": "claims",
        "logs": "always",
        "traces": "always",
        "notes": "return-card",
    },
}


def kept_run_card(card: RunCard) -> dict[str, Any]:
    """The run card as it may be kept on disk: every run-time field left out."""
    marks = KEPT["RunCard"]
    data = card.model_dump(mode="json", by_alias=True)
    return {k: v for k, v in data.items() if marks.get(k) == "always"}


def strip_address(url: str) -> str | None:
    """An address with any user name, password, query and fragment removed; None if it is not
    an http(s) address."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    name = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname  # IPv6
    host = name + (f":{parts.port}" if parts.port else "")
    return f"{parts.scheme}://{host}{parts.path}"


def without_login(url: str) -> str:
    """``url`` with any user name and password removed, for a log line: an address of any
    scheme (``nats://engine:secret@nats:4222`` → ``nats://nats:4222``). A value that is not an
    address is given back as ``<address>``, never as it was (second review, finding 2)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "<address>"
    if not parts.scheme or not parts.hostname:
        return "<address>" if "@" in url else url
    name = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    host = name + (f":{parts.port}" if parts.port else "")
    return f"{parts.scheme}://{host}{parts.path}"


def kept_return_card(
    data: dict[str, Any], keep: tuple[str, ...] = ()
) -> tuple[dict[str, Any], list[str]]:
    """What is kept of a return card, and what was dropped and why (assumption s).

    ``status`` and the structured provenance, each checked for its form; addresses stripped of
    credentials; a free-form ``version`` and ``claims`` only under ``keep: [claims]``; ``notes``
    only under ``keep: [return-card]``. Anything else the card holds is not kept."""
    marks = KEPT["ReturnCard"]
    kept: dict[str, Any] = {"contract": "wardsim.return-card/1"}
    dropped: list[str] = []
    status = data.get("status", "ok")
    kept["status"] = status if status in ("ok", "degraded", "failed") else "failed"
    if status not in ("ok", "degraded", "failed"):
        dropped.append("status: not one of ok, degraded, failed; taken as failed")
    commit = data.get("commit")
    if commit is not None:
        if isinstance(commit, str) and COMMIT.match(commit):
            kept["commit"] = commit
        else:
            dropped.append("commit: not a hexadecimal commit id")
    images = data.get("images") or []
    good = [i for i in images if isinstance(i, str) and IMAGE_DIGEST.match(i)]
    if good:
        kept["images"] = good
    if len(good) != len(images):
        dropped.append(f"images: {len(images) - len(good)} not a sha256 digest")
    for field in ("logs", "traces"):
        value = data.get(field)
        if value is not None:
            stripped = strip_address(value) if isinstance(value, str) else None
            if stripped is None:
                dropped.append(f"{field}: not an http(s) address")
            else:
                kept[field] = stripped
    for field in ("version", "claims", "notes"):
        if field in data and data[field] not in (None, {}, ""):
            if marks[field] in keep:
                kept[field] = data[field]
            else:
                dropped.append(f"{field}: kept only under keep: [{marks[field]}]")
    unknown = sorted(set(data) - set(marks))
    if unknown and "return-card" not in keep:
        dropped.append(f"fields not in the contract: {', '.join(unknown)}")
    return kept, dropped
