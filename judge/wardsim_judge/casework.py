# SPDX-License-Identifier: Apache-2.0
"""Who asked for what, who took it, and what they were doing meanwhile (part 6, H100).

Read from a run's log alone, and naming no service or unit: a scenario says which services are
its acts. One :class:`Casework` sees every entry, the opening state's first, then answers.

**Who asked.** What an attached system writes is logged with the writer as ``actor`` and the
resources written; a request that write caused names the resource as its ``origin`` and the
write's ``seq`` as its entry's ``cause``. Either recovers the identity. Work done later by staff
carries no ``cause``: it is attributed through its case's request. What staff then ask for of
their own accord (a call after a score a look found) is the hospital's, whoever asked for the
look. The nurse, the porter and the cleaner of a move are part of the move (``part_of``), so theirs
who asked for it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from wardsim_contracts.scenario_judgement import AskedBy, CaseAct, CaseWork

HOSPITAL = AskedBy()
DONE = frozenset({"done", "cancelled"})


@dataclass
class _Request:
    id: str
    service: str
    subject: str
    opened: float
    asked_by: AskedBy
    case: str | None = None
    closed: float | None = None
    outcome: str = ""


@dataclass
class _Step:
    case: str
    name: str
    ready: float | None = None
    began: float | None = None
    ended: float | None = None
    workers: tuple[str, ...] = ()


@dataclass
class _Case:
    subject: str
    request: str | None
    steps: list[str] = field(default_factory=list)


class Casework:
    """The run's requests, cases and steps, kept as they pass."""

    def __init__(self) -> None:
        self.requests: dict[str, _Request] = {}
        self._written: dict[str, str] = {}  # resource -> the identity that first wrote it
        self._writes: dict[int, str] = {}  # seq of a write -> identity
        self._cases: dict[str, _Case] = {}
        self._steps: dict[str, _Step] = {}
        # Built when first asked for, once the whole log has been seen.
        self._by_worker: dict[str, list[str]] | None = None
        self._by_subject: dict[str, list[_Request]] | None = None

    # ------------------------------------------------------------------ seeing the log

    def see(self, entry: Mapping[str, Any]) -> None:
        p = entry.get("payload") or {}
        if entry.get("kind") == "agent_request":
            if p.get("kind") == "write":
                self._write(entry, p)
            return
        kind, after = p.get("entityKind"), p.get("after")
        if kind not in ("request", "case", "step") or not after:
            return
        eid, t = str(p.get("entityId")), float(entry.get("simTime", 0.0))
        if kind == "request":
            self._request(eid, after, entry, t)
        elif kind == "case":
            request = str(after.get("request") or "") or None
            self._cases.setdefault(eid, _Case(str(after.get("subject") or ""), request))
            if request in self.requests:
                self.requests[request].case = eid
        else:
            self._step(eid, after, t)

    def _write(self, entry: Mapping[str, Any], p: Mapping[str, Any]) -> None:
        who = str(entry.get("actor") or "")
        if entry.get("seq") is not None:
            self._writes[int(entry["seq"])] = who
        for change in p.get("changes") or ():
            if change.get("before") is None:
                self._written.setdefault(f"{change.get('type')}/{change.get('id')}", who)

    def _request(
        self, eid: str, after: Mapping[str, Any], entry: Mapping[str, Any], t: float
    ) -> None:
        request = self.requests.get(eid)
        if request is None:
            opened = after.get("opened")
            request = self.requests[eid] = _Request(
                eid,
                str(after.get("service") or ""),
                str(after.get("subject") or ""),
                float(opened) if opened is not None else t,
                self._asker(after.get("origin"), entry.get("cause"), after.get("part_of")),
            )
        request.case = str(after.get("case") or "") or request.case
        if after.get("closed") is not None:
            request.closed = float(after["closed"])
        request.outcome = str(after.get("outcome") or "")

    def _asker(self, origin: Any, cause: Any, part_of: Any = None) -> AskedBy:
        """The hospital, unless a resource an attached identity wrote, or the write itself, is
        behind the request; or it is part of the work of a case they asked for (a move)."""
        if part_of and (case := self._cases.get(str(part_of))) is not None and case.request:
            if (request := self.requests.get(case.request)) is not None:
                return request.asked_by
        who = self._written.get(str(origin)) if origin else None
        if who is None and cause is not None:
            who = self._writes.get(int(cause))
        return AskedBy(kind="attached", identity=who) if who else HOSPITAL

    def _step(self, eid: str, after: Mapping[str, Any], t: float) -> None:
        step = self._steps.get(eid)
        if step is None:
            step = self._steps[eid] = _Step(str(after.get("case") or ""), str(after.get("name")))
            if step.case in self._cases:
                self._cases[step.case].steps.append(eid)
        if step.began is None:
            # The last time it became ready before it began: an interrupted step is ready again.
            ready = after.get("ready_since")
            step.ready = float(ready) if ready is not None else step.ready
        status = after.get("status")
        if status == "in_progress" and step.began is None:
            began = after.get("started")
            step.began = float(began) if began is not None else t
            step.workers = tuple(str(w) for w in after.get("workers") or ())
        elif status in DONE and step.ended is None:
            finished = after.get("finished")
            step.ended = float(finished) if finished is not None else t

    # ----------------------------------------------------------------------- answering

    def asked_by(self, case: str) -> AskedBy:
        """Who asked for a case: through its request, or the hospital's own work."""
        found = self._cases.get(case)
        request = self.requests.get(found.request) if found and found.request else None
        return request.asked_by if request is not None else HOSPITAL

    def act(self, request: _Request, what: str = "", outcome: str = "") -> CaseAct:
        """A request as an act of a case."""
        case = self._cases.get(request.case) if request.case else None
        steps = [self._steps[s] for s in case.steps] if case else []
        begun = sorted((s for s in steps if s.began is not None), key=lambda s: s.began or 0.0)
        first = begun[0] if begun else None
        ready = min((s.ready for s in steps if s.ready is not None), default=None)
        if first is not None and first.ready is not None:
            ready = first.ready
        # A case has all its steps from the start. One cancelled before it began has ended too, so
        # it holds nothing open; one still waiting or ready does.
        over = all(s.ended is not None for s in steps)
        return CaseAct(
            at=request.opened,
            kind=request.service,
            what=what,
            asked_by=request.asked_by,
            request=request.id,
            ready=ready,
            started=first.began if first else None,
            finished=max(s.ended or 0.0 for s in begun) if begun and over else None,
            takers=first.workers if first else (),
            meanwhile=self._meanwhile(first, request.case) if first else (),
            outcome=outcome or request.outcome,
        )

    def _meanwhile(self, step: _Step, case: str | None) -> tuple[CaseWork, ...]:
        """What the step's takers worked on between it being ready and being begun."""
        if step.ready is None or step.began is None or step.began <= step.ready:
            return ()
        if self._by_worker is None:
            self._by_worker = {}
            for eid, other in self._steps.items():
                for worker in other.workers:
                    self._by_worker.setdefault(worker, []).append(eid)
        found = {
            eid
            for worker in step.workers
            for eid in self._by_worker.get(worker, ())
            if (other := self._steps[eid]) is not step
            and other.began is not None
            and other.began < step.began
            and (other.ended is None or other.ended > step.ready)
        }
        work = sorted((self._steps[eid] for eid in found), key=lambda s: (s.began or 0.0, s.name))
        return tuple(
            CaseWork(
                what=s.name,
                subject=self._cases[s.case].subject if s.case in self._cases else "",
                started=s.began or 0.0,
                finished=s.ended,
                asked_by=self.asked_by(s.case),
            )
            for s in work
        )

    def staff_time(
        self, request: _Request, start: float, close: float, roles: Iterable[str] | None = None
    ) -> float:
        """Seconds of staff time a request's work took within a period: each person's, summed, of
        the roles named or of any. A person's id is ``unit/role/…``."""
        case = self._cases.get(request.case) if request.case else None
        wanted = set(roles) if roles is not None else None
        total = 0.0
        for step in (self._steps[s] for s in case.steps) if case else ():
            if step.began is None:
                continue
            spent = min(close, step.ended if step.ended is not None else close) - max(
                start, step.began
            )
            people = [
                w for w in step.workers if wanted is None or (w.split("/") + [""])[1] in wanted
            ]
            total += max(0.0, spent) * len(people)
        return total

    def requests_for(self, subject: str, services: Iterable[str]) -> list[_Request]:
        """The requests of these services for a subject, oldest first."""
        wanted = set(services)
        if self._by_subject is None:
            self._by_subject = {}
            for r in self.requests.values():
                self._by_subject.setdefault(r.subject, []).append(r)
        return sorted(
            (r for r in self._by_subject.get(subject, ()) if r.service in wanted),
            key=lambda r: (r.opened, r.id),
        )
