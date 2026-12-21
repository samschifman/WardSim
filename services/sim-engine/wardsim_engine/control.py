# SPDX-License-Identifier: Apache-2.0
"""The control face (ARCHITECTURE §10.3): simulator plumbing, not FHIR.

Five kinds of call, in two groups:

* **Any caller with an identity:** start work, finish work, set a timer, read the clock.
* **The operator only:** create, start, pause, resume, stop and reset a run, and change settings.

Agents get no way to move the clock. Every call is recorded with the identity that made it.

The face is a plain function from ``(action, body)`` to a reply, so it is tested without a
message bus; :func:`start_control_subscriber` binds it to the ``wardsim.ctrl.*`` subjects the API
service already uses.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from wardsim_content.cli import default_content_dir
from wardsim_content.offsets import parse_duration
from wardsim_content.schema import PackageSelection, WarmUp
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_plugins.interfaces import CallerView, RequestView

from wardsim_content import ContentError, ContentLibrary, PackageKind, RunManifest, check_run
from wardsim_kernel import ClockSettings, PackageRef, Randomness

from .host import EngineHost, LifecycleError, RunSettings, new_run_id, wall_now
from .snapshots import SnapshotStore, calendar_end, compare
from .warmup import UNATTENDED

logger = logging.getLogger(__name__)

SUBJECT_CTRL_PREFIX = "wardsim.ctrl."
SUBJECT_QUERY_PREFIX = "wardsim.query."

OPERATOR = "operator"
OPERATOR_ONLY = frozenset(
    {
        "run_create",
        "start",
        "pause",
        "resume",
        "stop",
        "reset",
        "set_factor",
        "settings",
        "attachment_keys",
        "note",
    }
)
ANY_IDENTITY = frozenset(
    {"work_start", "work_finish", "timer_set", "clock_read", "follow", "unfollow"}
)
#: Where the run stands — run, simulated time, last sequence number — for response headers (H37).
STAMP = "stamp"
#: Calls the v0.5 engine answered that this engine does not have.
RETIRED = {
    "select_scenario": "scenarios are replaced by run manifests; create a run instead",
    "step": "the clock cannot be stepped; it jumps when nothing is in flight",
}


@dataclass(frozen=True)
class Caller:
    """Who is calling, as established by the API service from a bearer token."""

    id: str
    role: str
    #: The attachment whose signed token the caller presented (part 4), or None.
    attachment: str | None = None
    #: The run the caller's request named and the API checked (``X-WardSim-Run``), or None.
    #: The call is applied only in that run (second review, finding 6).
    run: str | None = None

    @classmethod
    def from_body(cls, body: dict[str, Any]) -> Caller | None:
        raw = body.get("caller")
        if not isinstance(raw, dict) or not raw.get("id"):
            return None
        attachment, run = raw.get("attachment"), raw.get("run")
        return cls(
            id=str(raw["id"]),
            role=str(raw.get("role", "")),
            attachment=None if attachment is None else str(attachment),
            run=None if run is None else str(run),
        )


def recorded_body(action: str, body: dict[str, Any]) -> dict[str, Any]:
    """What of a call's body goes into the run log. A key set is never written down, sent by
    mistake with a private member or not: its label, how many members and their ``kid``s only
    (second review, finding 1)."""
    kept = {k: v for k, v in body.items() if k != "caller"}
    if action == "attachment_keys":
        keys = kept.pop("keys", None)
        members = keys.get("keys", [keys]) if isinstance(keys, dict) else []
        members = members if isinstance(members, list) else []
        kept["keys"] = {
            "members": len(members),
            "kids": [str(m.get("kid")) for m in members if isinstance(m, dict) and m.get("kid")],
        }
    return kept


class ControlFace:
    """Dispatches control calls to the engine host, checks who may make them, and records them."""

    def __init__(
        self,
        host: EngineHost,
        *,
        content_dir: Path | None = None,
        snapshots_dir: Path | None = None,
    ) -> None:
        #: Where named snapshots are kept; ``None`` uses the default directory.
        self.snapshots_dir = snapshots_dir
        self.host = host
        #: Where content packages and run manifests are read from.
        self.content_dir = content_dir or default_content_dir()
        #: Every call, in order. The kernel recorder takes this over in phase H6.
        self.calls: list[dict[str, Any]] = []
        self._sinks: list[Callable[[dict[str, Any]], None]] = []
        #: The run made, or being made, for the last attempt id given (part 4, H75): a create
        #: with the same attempt id answers with this run and makes no other.
        self._made: dict[str, Any] | None = None
        self._making = threading.Lock()
        #: The manifest list as last worked out, and the state of the content it came from
        #: (0.10.1, CHANGES_NEEDED 30.13): every package was parsed afresh for each manifest and
        #: configuration on every query, past the API's time to wait.
        self._manifests: tuple[tuple[int, int], dict[str, Any]] | None = None

    def _list_manifests(self) -> dict[str, Any]:
        """Every run manifest that loads, with its description and the configurations it can
        run on."""
        library = ContentLibrary(self.content_dir)
        found: list[dict[str, Any]] = []
        for run in sorted(p.stem for p in (self.content_dir / "runs").glob("*.yaml")):
            try:
                found.append({"run": run, "description": library.run_manifest(run).description})
            except (ContentError, ValueError):
                continue  # a manifest that does not load is not offered
        for item in found:
            item["configurations"] = configurations_for(self.content_dir, item["run"])
        return {"manifests": found}

    def add_sink(self, sink: Callable[[dict[str, Any]], None]) -> None:
        self._sinks.append(sink)

    def handle(self, action: str, body: dict[str, Any]) -> dict[str, Any]:
        if action == STAMP:
            # Where the run stands, for the headers on every answer (H37). Changes nothing, needs
            # no identity, and is not itself recorded.
            return _ok(**self.host.stamp())
        with self.host.handling_call():
            return self._handle(action, body)

    def _handle(self, action: str, body: dict[str, Any]) -> dict[str, Any]:
        caller = Caller.from_body(body)
        reply = self._dispatch(action, body, caller)
        entry = {
            "action": action,
            "caller": caller.id if caller else None,
            "role": caller.role if caller else None,
            "status": reply["status"],
            "reason": reply.get("reason"),
            "body": recorded_body(action, body),
            "runId": self.host.run_id,
            "simSeconds": self.host.clock.now if self.host.clock else None,
            "wallTime": wall_now(),
        }
        self.calls.append(entry)
        self.host.record_control(entry)
        for sink in self._sinks:
            sink(entry)
        return reply

    def _dispatch(self, action: str, body: dict[str, Any], caller: Caller | None) -> dict[str, Any]:
        if action in RETIRED:
            return _error(RETIRED[action], code="not_supported")
        if action not in OPERATOR_ONLY and action not in ANY_IDENTITY:
            return _error(f"unknown control action: {action}", code="unknown_action")
        # Access is a plug-in. Its default asks only that the caller has an identity.
        view = CallerView(id=caller.id, role=caller.role) if caller else None
        if not self.host.plugins.access.allowed(view, RequestView(kind="control", target=action)):
            code = "identity_required" if caller is None else "forbidden"
            return _error("an identity with access is required", code=code)
        assert caller is not None
        if action in OPERATOR_ONLY and caller.role != OPERATOR:
            return _error(f"'{action}' is for the operator only", code="forbidden")
        if caller.run is not None and caller.run != self.host.run_id:
            # The run the request named is the run it is applied in, or it is not applied.
            return _error(
                f"the request names the run {caller.run}; the run in hand is {self.host.run_id}",
                code="stale",
            )
        try:
            return _ok(**self._run(action, body, caller))
        except LifecycleError as exc:
            return _error(str(exc), code="lifecycle")
        except (KeyError, TypeError, ValueError) as exc:
            return _error(f"bad request: {exc}", code="bad_request")

    def _run(self, action: str, body: dict[str, Any], caller: Caller) -> dict[str, Any]:
        host = self.host
        if action == "work_start":
            ttl = body.get("ttlSeconds")
            after = body.get("after")
            if caller.attachment is not None and after is None:
                # Part 4, H79 (T7): every lease from an attachment says which event it answers.
                raise ValueError("a lease from an attachment must say which event it answers")
            host.start_work(
                str(body["id"]),
                None if ttl is None else float(ttl),
                after=None if after is None else int(after),
                actor=caller.id,
            )
            return {}
        if action in ("follow", "unfollow"):
            # The stream subjects a follower wakes on (part 4, H79): the clock waits a tail
            # only after what is followed. The engine learns patterns and nothing else.
            following = host.following
            if following is None:
                return {"following": False}
            follower = f"stream:{body['follower']}"
            if action == "follow":
                subjects = [str(s) for s in body.get("subjects") or ()]
                if not all(s.startswith("wardsim.event.") for s in subjects):
                    raise ValueError("a follower follows subjects under wardsim.event.")
                following.follow(follower, subjects)
            else:
                following.unfollow(follower)
            return {"following": True, "patterns": following.patterns}
        if action == "work_finish":
            return {"known": host.finish_work(str(body["id"]))}
        if action == "timer_set":
            at = body["at"]
            when: float | datetime = (
                datetime.fromisoformat(at) if isinstance(at, str) else float(at)
            )
            return host.set_timer(when, str(body["topic"]), caller.id)
        if action == "clock_read":
            return host.read_clock()
        if action == "run_create":
            if "runSet" in body:
                return self._create_from_run_set(body)
            self._not_while_making()
            if "manifest" in body:
                # A seed given with the request is used in place of the manifest's.
                seed = None if body.get("seed") is None else int(body["seed"])
                chosen = {
                    k: str(body[k])
                    for k in ("configuration", "hospital", "population", "behaviour")
                    if body.get(k)
                }
                settings = self._from_manifest(str(body["manifest"]), seed, chosen)
                return {"runId": host.create_run(settings)}
            return {"runId": host.create_run(_run_settings(body))}
        if action == "note":
            # The operator's note in the run log (part 4, H78): the trial runner says when the
            # system was prepared, ready, stopped or lost. A run-lifecycle entry: an execution
            # detail, outside the simulation digest.
            detail = {k: v for k, v in body.items() if k not in ("caller", "note")}
            return host.note(str(body["note"]), detail)
        if action == "attachment_keys":
            return host.hand_in_keys(str(body["label"]), dict(body["keys"]))
        if action in ("start", "reset"):
            self._not_while_making()
        if action == "start":
            return {"runId": host.start()}
        if action == "pause":
            host.pause()
        elif action == "resume":
            host.resume()
        elif action == "stop":
            host.stop()
        elif action == "reset":
            host.reset()
        elif action == "set_factor":
            # The v0.5 UI's speed control. Here it sets the quiet speed; zero means "jump".
            host.set_quiet_speed(float(body["factor"]))
        elif action == "settings":
            if "quietSpeed" in body:
                speed = body["quietSpeed"]
                host.set_quiet_speed(None if speed is None else float(speed))
        return {}

    def _not_while_making(self) -> None:
        if self.host.making_run is not None:
            raise LifecycleError(f"the run {self.host.making_run} is being made")

    def _create_from_run_set(self, body: dict[str, Any]) -> dict[str, Any]:
        """Make a run from a run set and a seed (part 4, H75), the same way ``wardsim run set``
        makes one. Answers at once with the run's id; the warm-up and the opening record are
        made behind the answer, and the state says when the run is made. Asked again with the
        same ``attempt``, it answers with the same run and makes no other (plan §4.12)."""
        attempt = body.get("attempt")
        with self._making:
            made = self._made
            if attempt and made is not None and made["attempt"] == attempt:
                return {**self._made_view(), "again": True}
            self._not_while_making()
            if self.host.state is not RunState.IDLE:
                raise LifecycleError(
                    f"a run is {self.host.state.value}: reset it before making another"
                )
            run_set = RunSet.model_validate(body["runSet"])
            seed = int(body["seed"])
            attachments = tuple(dict(a) for a in body.get("attachments") or ())
            labels = sorted(str(a.get("label", "")) for a in attachments)
            if attachments and labels != sorted(run_set.attached):
                raise ValueError(
                    f"attachments {labels} are not what the run set attaches "
                    f"{sorted(run_set.attached)}"
                )
            options = {
                str(a["label"]): {
                    "declaration": str(a.get("declaration", "")),
                    "options": str(a.get("options", "")),
                }
                for a in attachments
            }
            # Given, even empty, the clock is the simulator's own but for what is given, and part
            # of the run's identity; not given, the manifest's (decision 407).
            given = body.get("clock")
            clock = _clock_settings(given) if given is not None else None
            run_id = new_run_id()
            self._made = {"runId": run_id, "attempt": attempt, "made": False, "error": None}
            self.host.making_run = run_id
        content_dir = self.content_dir

        def make() -> None:
            try:
                settings = settings_for_run_set(
                    content_dir,
                    run_set,
                    seed,
                    attach_options=options or None,
                    clock=clock,
                    attachments=attachments,
                )
                manifest = {**(settings.manifest or {}), "attempt": attempt}
                self.host.create_run(replace(settings, run_id=run_id, manifest=manifest))
                made_now = True
                error = None
            except Exception as exc:  # reported by the state, never lost
                logger.exception("the run %s was not made", run_id)
                made_now, error = False, str(exc)
            finally:
                self.host.making_run = None
            with self._making:
                if self._made is not None and self._made["runId"] == run_id:
                    self._made = {**self._made, "made": made_now, "error": error}

        self.host.start_thread(make, f"make-{run_id}")
        return {"runId": run_id, "attempt": attempt, "made": False}

    def _made_view(self) -> dict[str, Any]:
        made = self._made or {}
        return {k: made.get(k) for k in ("runId", "attempt", "made", "error")}

    def state(self) -> dict[str, Any]:
        """Where the run stands: its state, its id, whether it is made, and the attempt id it
        was made for, if any (plan §4.12)."""
        host = self.host
        made = self._made
        if host.making_run is not None:
            return {"state": RunState.SEEDING.value, **self._made_view()}
        reply: dict[str, Any] = {"state": host.state.value, "runId": host.run_id}
        if made is not None and made["runId"] == host.run_id:
            reply.update(attempt=made["attempt"], made=True)
        elif made is not None and made.get("error") and host.run_id is None:
            reply.update(attempt=made["attempt"], made=False, error=made["error"])
        return reply

    def _from_manifest(
        self, name: str, seed: int | None = None, chosen: dict[str, str] | None = None
    ) -> RunSettings:
        """Turn a run manifest into what a run is created with — or refuse it. ``chosen`` puts
        a configuration, or single packages, in place of the manifest's (part 3, H64)."""
        try:
            manifest = ContentLibrary(self.content_dir).run_manifest(name)
            if chosen:
                manifest = with_configuration(self.content_dir, manifest, **chosen)
        except ContentError as exc:
            raise ValueError(str(exc)) from exc
        return settings_from_manifest(
            self.content_dir, manifest, seed=seed, snapshots=SnapshotStore(self.snapshots_dir)
        )

    # ------------------------------------------------------------------ queries

    def query(self, name: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Read-only answers for the API's existing read endpoints. Open to any caller."""
        body = body or {}
        host = self.host
        if name == "state":
            return self.state()
        if name == "attachments":
            # Who issues each attachment's tokens and where its public keys are (part 4, H77):
            # what the API checks an agent's token against. Nothing secret: public keys only.
            return {
                "runId": host.run_id,
                "state": host.state.value,
                "attachments": host.attachments_view(),
            }
        if name == "clock":
            reading = host.read_clock()
            speed = host.clock.settings.quiet_speed if host.clock else None
            return {**reading, "factor": speed or 0.0, "running": reading["runState"] == "RUNNING"}
        if name == "manifests":
            seen = _content_state(self.content_dir)
            if self._manifests is not None and self._manifests[0] == seen:
                return self._manifests[1]
            answer = self._list_manifests()
            self._manifests = (seen, answer)
            return answer
        if name == "events":
            since, limit = int(body.get("since", 0)), int(body.get("limit", 5000))
            # Open to any caller, so only what is observable: the truth stays behind the wall.
            # The whole log is on the observer face, which is closed to agents.
            observable = [e for e in host.log_tail(since, limit) if e["visibility"] == "observable"]
            return {"events": observable}
        if name == "runs":
            return {"runs": host.run_list.all() if host.run_list else []}
        return _error(f"unknown query: {name}", code="unknown_query")


def with_configuration(
    content_dir: Path,
    manifest: RunManifest,
    *,
    configuration: str | None = None,
    hospital: str | None = None,
    population: str | None = None,
    behaviour: str | None = None,
) -> RunManifest:
    """``manifest`` with packages put in place of its own: all three from a configuration under
    ``content/configurations/``, or one by one (part 3, H64). A package may stand in only for
    one it extends, directly or through others; anything else is refused."""
    from wardsim_content.configurations import load_configuration, stands_in_for
    from wardsim_content.schema import PackageSelection

    library = ContentLibrary(content_dir)
    wanted: dict[str, PackageSelection] = {}
    if configuration:
        found = load_configuration(content_dir, configuration)
        wanted.update(
            {
                "hospital": found.hospital,
                "population": found.population,
                "behaviour": found.behaviour,
            }
        )
    for kind, one in (("hospital", hospital), ("population", population), ("behaviour", behaviour)):
        if one:
            wanted[kind] = PackageSelection(id=one)
    for kind, selection in wanted.items():
        base = getattr(manifest, kind).id
        if selection.id != base and not stands_in_for(
            library, PackageKind(kind), selection.id, base
        ):
            raise ContentError(
                f"{kind} package '{selection.id}' cannot stand in for '{base}': "
                "it does not extend it"
            )
    return manifest.model_copy(update=wanted)


def _content_state(content_dir: Path) -> tuple[int, int]:
    """How many content files there are and when the newest changed: a manifest list worked out
    for one state of the content holds until either moves."""
    count, newest = 0, 0
    for path in content_dir.rglob("*"):
        if path.is_file():
            count += 1
            newest = max(newest, path.stat().st_mtime_ns)
    return count, newest


def configurations_for(content_dir: Path, manifest_name: str) -> list[str]:
    """The configurations a manifest can run on: those whose packages each stand in for its own."""
    from wardsim_content.configurations import configuration_names

    library = ContentLibrary(content_dir)
    try:
        manifest = library.run_manifest(manifest_name)
    except (ContentError, ValueError):
        return []
    found = []
    for name in configuration_names(content_dir):
        try:
            with_configuration(content_dir, manifest, configuration=name)
        except (ContentError, ValueError):
            continue
        found.append(name)
    return found


def settings_from_manifest(
    content_dir: Path,
    manifest: RunManifest,
    *,
    seed: int | None = None,
    snapshots: SnapshotStore | None = None,
    snapshot: dict[str, Any] | None = None,
) -> RunSettings:
    """What a run is created with, from a run manifest — or a refusal.

    Everything is checked before anything is created: the packages exist, their hashes match if
    the manifest states them, the three fit together, and a snapshot the manifest names may be
    loaded for them. ``seed`` overrides the manifest's: a replay uses the seed the original run
    recorded, and gives the ``snapshot`` its bundle kept.
    """
    library = ContentLibrary(content_dir)
    try:
        problems = check_run(library, manifest)
    except ContentError as exc:
        raise ValueError(str(exc)) from exc
    if problems:
        raise ValueError("; ".join(str(p) for p in problems))
    packages = [
        library.package(kind, selection.id)
        for kind, selection in (
            (PackageKind.HOSPITAL, manifest.hospital),
            (PackageKind.POPULATION, manifest.population),
            (PackageKind.BEHAVIOUR, manifest.behaviour),
        )
    ]
    clock = manifest.clock
    refs = tuple(PackageRef(p.kind.value, p.id, p.manifest.version, p.hash) for p in packages)
    vocabularies = {k.value: v.version for k, v in library.vocabularies().items()}
    seed = manifest.seed if seed is None else seed
    start, name = manifest.start, manifest.snapshot
    opening_points: list[dict[str, Any]] = []
    if manifest.warm_up is not None and snapshot is None:
        # Start empty and run this long first: the same thing as a separate warm-up, done here.
        from .warmup import warm_up_for

        if seed is None:
            seed = Randomness.fresh_seed()
        (snapshot, opening_points), name = warm_up_for(content_dir, manifest, seed), "warm-up"
    elif name is not None and snapshot is None:
        snapshot = (snapshots or SnapshotStore()).load(name)
    if snapshot is not None:
        compare(snapshot, refs, vocabularies)  # refused here, before anything is created
        begins = calendar_end(snapshot)
        if begins != manifest.start:
            raise ValueError(
                f"the snapshot '{name}' was taken at {begins.isoformat()}; a run from it starts "
                f"then, and this manifest says {manifest.start.isoformat()}"
            )
        start = datetime.fromisoformat(snapshot["calendar"]["start"])
    return RunSettings(
        snapshot=snapshot,
        snapshot_name=name if snapshot is not None else None,
        length_seconds=parse_duration(manifest.length),
        start=start,
        clock=ClockSettings(
            tail_seconds=clock.tail_seconds,
            max_hold_seconds=clock.max_hold_seconds,
            tail_after_publish=clock.tail_after_publish,
            quiet_speed=clock.quiet_speed,
        ),
        seed=seed,
        manifest=manifest.model_dump(mode="json", by_alias=True),
        packages=refs,
        vocabularies=vocabularies,
        content_dir=content_dir,
        selection=(manifest.hospital.id, manifest.population.id, manifest.behaviour.id),
        disruptions=manifest.disruptions,
        extra_measures=manifest.measures,
        overrides=dict(manifest.overrides),
        answered_kept_seconds=parse_duration(manifest.memory.answered_messages_kept),
        warm_up=manifest.warm_up.length if manifest.warm_up is not None else None,
        opening_points=tuple(opening_points),
    )


def manifest_for(content_dir: Path, run_set: RunSet) -> RunManifest:
    """The run manifest a run set describes: the named manifest with the run set's choices."""
    library = ContentLibrary(content_dir)
    manifest = library.run_manifest(run_set.manifest)
    update: dict[str, Any] = {"seed": None}
    if run_set.length is not None:
        update["length"] = run_set.length
    if run_set.start is not None:
        update["start"] = datetime.fromisoformat(run_set.start)
    if run_set.warm_up is not None:
        update["warm_up"] = None if run_set.warm_up == "none" else WarmUp(length=run_set.warm_up)
        if run_set.warm_up != "none":
            update["snapshot"] = None
    if run_set.disruptions is not None:
        update["disruptions"] = tuple(run_set.disruptions)
    chosen = choose_configuration(content_dir, run_set, manifest)
    update.update(chosen)
    if run_set.overrides:
        selected = manifest.model_copy(update=chosen)
        packages = tuple(
            library.package(kind, getattr(selected, kind.value).id)
            for kind in (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR)
        )
        from wardsim_content.tunable import overrides_from

        found, _moved = overrides_from(packages, run_set.overrides)
        update["overrides"] = {**manifest.overrides, **found}
    return manifest.model_copy(update=update)


def choose_configuration(
    content_dir: Path, run_set: RunSet, manifest: RunManifest
) -> dict[str, PackageSelection]:
    """The packages a run set puts in place of the manifest's."""
    c = run_set.configuration
    chosen = with_configuration(
        content_dir,
        manifest,
        configuration=c.file,
        hospital=c.hospital,
        population=c.population,
        behaviour=c.behaviour,
    )
    return {
        kind: getattr(chosen, kind)
        for kind in ("hospital", "population", "behaviour")
        if getattr(chosen, kind) != getattr(manifest, kind)
    }


def settings_for_run_set(
    content_dir: Path,
    run_set: RunSet,
    seed: int,
    *,
    attach_options: dict[str, Any] | None = None,
    clock: ClockSettings | None = None,
    attachments: tuple[dict[str, Any], ...] = (),
) -> RunSettings:
    """What a run of a run set is made with: the one way a run set becomes a run, used by
    ``wardsim run set`` and by the control face (part 4, H75).

    With nothing attached the clock waits for nobody (``UNATTENDED``), so a run is the same
    however it is made. With something attached the clock is the manifest's, or ``clock`` if
    given, and then it is part of the run's identity (assumption n). The trial runner always
    gives one (decision 407): a manifest's clock is written for runs with nobody to wait for."""
    manifest = manifest_for(content_dir, run_set)
    settings = settings_from_manifest(content_dir, manifest, seed=seed)
    attached = tuple(sorted(run_set.attached))
    return replace(
        settings,
        clock=(clock or settings.clock) if attached else UNATTENDED,
        clock_in_spec=bool(attached) and clock is not None,
        attached=attached,
        attach_options=dict(attach_options or {}) if attached else {},
        attachments=attachments if attached else (),
        manifest={**(settings.manifest or {}), "runSet": run_set.name or None},
    )


def _clock_settings(clock: dict[str, Any]) -> ClockSettings:
    """Clock settings from a request: anything not given is the simulator's default."""
    base = ClockSettings()
    return ClockSettings(
        tail_seconds=float(clock.get("tailSeconds", base.tail_seconds)),
        max_hold_seconds=float(clock.get("maxHoldSeconds", base.max_hold_seconds)),
        default_lease_ttl_seconds=float(
            clock.get("defaultLeaseTtlSeconds", base.default_lease_ttl_seconds)
        ),
        tail_after_publish=bool(clock.get("tailAfterPublish", base.tail_after_publish)),
        quiet_speed=clock.get("quietSpeed", base.quiet_speed),
    )


def _run_settings(body: dict[str, Any]) -> RunSettings:
    defaults = RunSettings()
    clock = body.get("clock") or {}
    base = defaults.clock
    start = body.get("start")
    length = body.get("lengthSeconds")
    return RunSettings(
        length_seconds=None if length is None else float(length),
        start=datetime.fromisoformat(start) if start else defaults.start,
        seed=None if body.get("seed") is None else int(body["seed"]),
        manifest={k: v for k, v in body.items() if k != "caller"},
        clock=ClockSettings(
            tail_seconds=float(clock.get("tailSeconds", base.tail_seconds)),
            max_hold_seconds=float(clock.get("maxHoldSeconds", base.max_hold_seconds)),
            default_lease_ttl_seconds=float(
                clock.get("defaultLeaseTtlSeconds", base.default_lease_ttl_seconds)
            ),
            tail_after_publish=bool(clock.get("tailAfterPublish", base.tail_after_publish)),
            quiet_speed=clock.get("quietSpeed", base.quiet_speed),
        ),
    )


def _ok(**extra: Any) -> dict[str, Any]:
    return {"status": "ok", **extra}


def _error(reason: str, *, code: str) -> dict[str, Any]:
    return {"status": "error", "reason": reason, "code": code}


def start_control_subscriber(bridge: Any, face: ControlFace) -> None:
    """Answer ``wardsim.ctrl.*`` and ``wardsim.query.*`` requests."""

    def control(subject: str, data: bytes, _reply: str | None) -> bytes | None:
        action = subject.removeprefix(SUBJECT_CTRL_PREFIX)
        try:
            body = json.loads(data) if data else {}
        except ValueError:
            return json.dumps(_error("invalid JSON body", code="bad_request")).encode()
        if not isinstance(body, dict):
            return json.dumps(_error("the body must be an object", code="bad_request")).encode()
        try:
            return json.dumps(face.handle(action, body)).encode()
        except Exception as exc:  # the bus must always get an answer
            logger.exception("control call %s failed", action)
            return json.dumps(_error(str(exc), code="internal")).encode()

    def query(subject: str, data: bytes, _reply: str | None) -> bytes | None:
        try:
            body = json.loads(data) if data else {}
        except ValueError:
            body = {}
        name = subject.removeprefix(SUBJECT_QUERY_PREFIX)
        return json.dumps(face.query(name, body if isinstance(body, dict) else {})).encode()

    bridge.subscribe(f"{SUBJECT_CTRL_PREFIX}*", control)
    bridge.subscribe(f"{SUBJECT_QUERY_PREFIX}*", query)
