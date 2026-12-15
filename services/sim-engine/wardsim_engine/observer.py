# SPDX-License-Identifier: Apache-2.0
"""The observer face: for the judge, the operator and the UI (ARCHITECTURE §10.4).

Everything here is read-only, and **agents have no access to any of it**: this is where the truth
can be seen, and the wall between truth and record would mean nothing if an agent could look.
Only the operator and observers may ask.

What it offers: the list of runs and each run's bundle; the run log; live read-only queries
against the truth store and the record view; neutral measures; and the simulator's own health.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from wardsim_kernel import BundleError, RunBundle

from .host import EngineHost

SUBJECT_OBSERVER_PREFIX = "wardsim.observer."
MAY_OBSERVE = frozenset({"operator", "observer"})


class ObserverFace:
    def __init__(self, host: EngineHost, live: Any | None = None) -> None:
        self.host = host
        #: The live view of the run in progress (H47), if the engine keeps one.
        self.live = live

    def handle(self, name: str, body: dict[str, Any]) -> dict[str, Any]:
        caller = body.get("caller")
        role = caller.get("role") if isinstance(caller, dict) else None
        if role not in MAY_OBSERVE:
            return _error("the observer face is closed to this caller", "forbidden")
        try:
            handler = getattr(self, f"_{name}", None)
            if handler is None:
                return _error(f"unknown observer query: {name}", "unknown")
            return {"status": "ok", **handler(body)}
        except BundleError as exc:
            return _error(str(exc), "not_found")
        except (KeyError, ValueError) as exc:
            return _error(f"bad request: {exc}", "bad_request")

    # ------------------------------------------------------------------- runs

    def _bundle_paths(self) -> dict[str, Path]:
        runs_dir = self.host.runs_dir
        if runs_dir is None or not runs_dir.is_dir():
            return {}
        return {p.parent.name: p.parent for p in sorted(runs_dir.glob("*/manifest.json"))}

    def _runs(self, body: dict[str, Any]) -> dict[str, Any]:
        listed = self.host.run_list.all() if self.host.run_list else []
        known = {row["runId"] for row in listed}
        for run_id, path in self._bundle_paths().items():
            if run_id not in known:
                listed.append({"runId": run_id, "bundlePath": str(path)})
        return {"runs": listed, "current": self.host.run_id}

    def _run(self, body: dict[str, Any]) -> dict[str, Any]:
        bundle = self._bundle(body.get("runId"))
        return {"run": bundle.summary(), "measures": bundle.measures}

    def _bundle(self, run_id: Any) -> RunBundle:
        if run_id in (None, "", self.host.run_id) and self.host.bundle is not None:
            self.host.bundle.flush()
            return RunBundle(self.host.bundle.path)
        path = self._bundle_paths().get(str(run_id))
        if path is None:
            raise BundleError(f"there is no run bundle '{run_id}'")
        return RunBundle(path)

    # -------------------------------------------------------------------- log

    def entries(self, run_id: Any = None) -> Iterator[dict[str, Any]]:
        """Every entry of a run's log, as plain data, one at a time — a four-week log is never
        held whole to answer for a page of it (A22). From the bundle if there is one."""
        current = run_id in (None, "", self.host.run_id)
        if current and self.host.bundle is None and self.host.kernel is not None:
            if self._bundle_paths().get(str(self.host.run_id)) is None:
                return (e.to_dict() for e in self.host.kernel.recorder.tail(limit=10**9))
        bundle = self._bundle(run_id)
        return (e.to_dict() for e in bundle.log())

    def _log(self, body: dict[str, Any]) -> dict[str, Any]:
        since, limit = int(body.get("since", 0)), int(body.get("limit", 1000))
        kinds = set(body.get("kinds") or [])
        actor = body.get("actor")
        out = []
        for entry in self.entries(body.get("runId")):
            if entry["seq"] <= since or (kinds and entry["kind"] not in kinds):
                continue
            if actor and entry["actor"] != actor:
                continue
            out.append(entry)
            if len(out) >= limit:
                break
        return {"entries": out}

    # ------------------------------------------------------- truth and record

    def _truth(self, body: dict[str, Any]) -> dict[str, Any]:
        """What is true, which may not be what the record says."""
        kernel = self.host.kernel
        if kernel is None:
            return {"entities": []}
        kind, where = body.get("kind"), dict(body.get("where") or {})
        out = []
        for entity in kernel.truth:
            if kind and entity.kind != kind:
                continue
            data = entity.to_dict()
            if all(data.get(k) == v for k, v in where.items()):
                out.append({"kind": entity.kind, **data})
        return {"simSeconds": kernel.clock.now, "entities": out}

    def _record(self, body: dict[str, Any]) -> dict[str, Any]:
        """What the record says, as the engine holds it."""
        record = self.host.record
        if record is None:
            return {"resources": []}
        if body.get("id") and body.get("type"):
            found = record.get(str(body["type"]), str(body["id"]))
            return {"resources": [found] if found else []}
        return {"resources": record.all(body.get("type"))}

    def _divergence(self, body: dict[str, Any]) -> dict[str, Any]:
        """Where the record says something other than what is true: the board says clean and
        the bed is not. Closed to agents, like the rest of this face."""
        documenter, kernel = self.host.documenter, self.host.kernel
        if documenter is None or kernel is None:
            return {"differences": [], "writesToCome": 0}
        return {
            "simSeconds": kernel.clock.now,
            "differences": documenter.divergence(),
            "writesToCome": documenter.pending,
        }

    # ------------------------------------------------------ measures, health

    def _measures(self, body: dict[str, Any]) -> dict[str, Any]:
        return {"measures": self.host.measures()}

    def _live(self, body: dict[str, Any]) -> dict[str, Any]:
        """Where the run in progress is (H47; A1): its id, the hour still open, its last entry
        and that entry's time. Small, however big the hospital: a watcher reads the rest from
        the run's files and the observer stream."""
        if self.live is None:
            raise BundleError("this engine keeps no live view")
        answer: dict[str, Any] = self.live.now()
        if answer.get("status") != "ok":
            raise BundleError(str(answer.get("reason")))
        return {"runId": answer["runId"], **answer["key"]}

    def _health(self, body: dict[str, Any]) -> dict[str, Any]:
        """The simulator's own state: nothing about how well the hospital is doing."""
        kernel, writer = self.host.kernel, self.host.record_writer
        from .build import build_identity

        return {
            # The simulator build, so a trial runner can refuse a stack that is not the build
            # its baselines were made on (part 4, H75).
            "build": build_identity(),
            "clock": self.host.read_clock(),
            "logEntries": kernel.recorder.last_seq if kernel else 0,
            "truthEntities": len(kernel.truth) if kernel else 0,
            "scheduledEvents": len(kernel.clock.pending_events()) if kernel else 0,
            "recordResources": len(self.host.record) if self.host.record is not None else 0,
            "recordBatchesSent": writer.batches_sent if writer else 0,
            "recordResourcesSent": writer.resources_sent if writer else 0,
            "recordPending": self.host.record.pending() if self.host.record is not None else 0,
        }


def _error(reason: str, code: str) -> dict[str, Any]:
    return {"status": "error", "reason": reason, "code": code}


def start_observer_subscriber(bridge: Any, face: ObserverFace) -> None:
    import json

    def handler(subject: str, data: bytes, _reply: str | None) -> bytes | None:
        try:
            body = json.loads(data) if data else {}
            reply = face.handle(subject.removeprefix(SUBJECT_OBSERVER_PREFIX), body)
        except Exception as exc:
            reply = _error(str(exc), "internal")
        return json.dumps(reply).encode()

    bridge.subscribe(f"{SUBJECT_OBSERVER_PREFIX}*", handler)
