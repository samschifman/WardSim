# SPDX-License-Identifier: Apache-2.0
"""One test run, from making it to closing it (part 4, H80; plan §4.2, §4.8).

1. The runner makes the run on the stack from its run set and seed. The clock is not running.
2. ``reset`` (if the arm starts fresh that way), then ``prepare`` with the run card.
3. ``ready``; if it does not come in time, the run is dropped: ``not-ready``.
4. The runner starts the clock and watches the run's state, ``alive`` and the wall-clock limit.
5. The run reaches its end, or the runner stops it.
6. ``stop``, with the reason (``ended``, ``abandoned``) and ``grace`` seconds to flush and write a
   return card. Not answering in time is recorded, and does not spoil a finished run.
7. The runner closes the run, takes the bundle's identity and writes the outcome.

Nothing secret is written down (rule 4): the run card on disk leaves out every run-time field;
an environment variable is passed by name and its value never recorded; a launched system's
output goes to a folder outside the record unless the specification asks to keep it.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import httpx
from wardsim_contracts.attachment import (
    AttachmentDeclaration,
    CardState,
    Hook,
    PairedBaseline,
    RunCard,
    kept_return_card,
    kept_run_card,
)
from wardsim_contracts.bundle import BundleIdentity
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.trial import OutcomeKind, TrialOutcome

from .outside import end_group
from .spec import declaration_digest, digest

#: Environment every launched command gets, whatever the declaration says.
BASE_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SYSTEMROOT")


class StackFace(Protocol):
    """What the lifecycle needs of a stack: the operator's face (``stack.StackClient``)."""

    api: str

    def state(self) -> dict[str, Any]: ...
    def create_run(
        self,
        run_set: dict[str, Any],
        seed: int,
        *,
        attempt: str,
        clock: dict[str, Any] | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]: ...
    def wait_made(self, run_id: str, timeout: float) -> dict[str, Any]: ...
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def reset(self) -> None: ...
    def clock(self) -> dict[str, Any]: ...
    def note(self, note: str, **detail: Any) -> None: ...
    def drain(self, timeout: float = 60.0) -> bool: ...
    def hand_in_keys(self, label: str, keys: dict[str, Any]) -> None: ...


@dataclass
class Where:
    """How the attached system reaches the stack, and where bundles are found."""

    api: str
    runs_dir: Path | None
    fetch: Callable[[str, Path], Path] | None = None


@dataclass
class RunPlan:
    """One execution to drive."""

    trial: str
    arm: str
    seed: int
    repeat: int
    attempt: int
    attempt_id: str
    ordinal: int
    run_set: RunSet
    declaration: AttachmentDeclaration
    clock: dict[str, Any] | None
    run_wall_seconds: float
    hold_limit: str = "drop"
    #: Carried state: the folder to read from (the last run's output) and to write to.
    state_in: Path | None = None
    state_out: Path | None = None
    #: The measured part, in simulated seconds as the bundle's identity counts them, as the
    #: trial knows it from its baseline (0.10.2); the run's own identity is read first.
    measured_from: float | None = None
    measured_to: float | None = None
    #: For an arm told its baseline (0.12.1): the digest of the baseline run of this seed.
    baseline: str | None = None
    #: A file whose appearance ends the run in hand as ``interrupted`` (the trial's ``STOP``).
    stop_file: Path | None = None


@dataclass
class Folders:
    """Where one execution writes: ``record`` is kept; ``scratch`` is not."""

    record: Path
    scratch: Path
    kept: Path | None = None
    #: Where a bundle fetched from a stack whose runs folder is elsewhere is put. It must outlive
    #: the run (it is judged later), so never under ``scratch`` (code review, finding 1).
    fetched: Path | None = None


def attachment_descriptor(declaration: AttachmentDeclaration) -> dict[str, Any]:
    """What the simulator is told about what is attached (plan §4.5): its issuer and keys, the
    digests of its declaration and options, what it follows. Nothing else."""
    found: dict[str, Any] = {
        "label": declaration.label,
        "declaration": declaration_digest(declaration),
        "options": digest(declaration.options),
        "follows": list(declaration.follows.subjects),
    }
    if declaration.identity is not None:
        identity = declaration.identity
        found.update(
            issuer=identity.issuer,
            keys=identity.keys if "://" in identity.keys else "file",
            audience=identity.audience,
            agentClaim=identity.agent_claim,
        )
    return found


# --------------------------------------------------------------------------- hooks


@dataclass
class Running:
    """A launched process the runner holds, with its output in the scratch folder."""

    process: subprocess.Popen[bytes]
    stdout: Path
    stderr: Path

    def alive(self) -> bool:
        return self.process.poll() is None

    def output(self) -> str:
        try:
            return self.stdout.read_text(errors="replace")
        except OSError:
            return ""

    def end(self) -> None:
        if self.alive():
            end_group(self.process)  # type: ignore[arg-type]


class HookError(RuntimeError):
    pass


@dataclass
class Hooks:
    """Runs the declaration's hooks, each in one of its two forms."""

    declaration: AttachmentDeclaration
    root: Path
    scratch: Path
    environ: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    held: list[Running] = field(default_factory=list)

    def env(self, card: Path | None) -> dict[str, str]:
        env = {k: self.environ[k] for k in BASE_ENV if k in self.environ}
        for name in self.declaration.env:
            if name in self.environ:
                env[name] = self.environ[name]
        if card is not None:
            env["WARDSIM_RUN_CARD"] = str(card)
        return env

    def headers(self, names: dict[str, str]) -> dict[str, str]:
        return {h: self.environ.get(env, "") for h, env in names.items()}

    def call(
        self, name: str, hook: Hook, card: Path | None, body: dict[str, Any] | None
    ) -> tuple[Running | None, dict[str, Any] | None]:
        """Run a hook. A command that stays is returned running; one that returns must exit
        zero. An http hook's 2xx answer body, if JSON, is returned."""
        if hook.command is not None:
            command = hook.command
            cwd = (self.root / command.cwd).resolve() if command.cwd else self.root
            out = self.scratch / f"{name}.out"
            err = self.scratch / f"{name}.err"
            with out.open("ab") as o, err.open("ab") as e:
                process = subprocess.Popen(
                    list(command.argv),
                    cwd=cwd,
                    env=self.env(card),
                    stdout=o,
                    stderr=e,
                    start_new_session=True,
                )
            running = Running(process, out, err)
            if command.stays:
                self.held.append(running)
                return running, None
            try:
                code = process.wait(timeout=command.timeout_seconds)
            except subprocess.TimeoutExpired:
                running.end()
                raise HookError(
                    f"{name}: did not return within {command.timeout_seconds:.0f} s"
                ) from None
            except BaseException:
                running.end()
                raise
            if code != 0:
                raise HookError(f"{name}: exited {code}")
            return None, None
        assert hook.http is not None
        try:
            response = httpx.post(
                hook.http.url,
                json=body,
                headers=self.headers(hook.http.headers),
                timeout=hook.http.timeout_seconds,
            )
        except httpx.HTTPError as exc:
            raise HookError(f"{name}: {type(exc).__name__}") from None
        if not 200 <= response.status_code < 300:
            raise HookError(f"{name}: answered {response.status_code}")
        try:
            answer = response.json()
        except ValueError:
            answer = None
        return None, answer if isinstance(answer, dict) else None

    def end_all(self) -> None:
        for running in self.held:
            running.end()
        self.held.clear()


# ---------------------------------------------------------------------------- watching


def wait_ready(
    declaration: AttachmentDeclaration, root: Path, running: Running | None, returned: bool
) -> bool:
    ready = declaration.ready
    deadline = time.monotonic() + ready.timeout_seconds
    pattern = re.compile(ready.match) if ready.match else None
    while True:
        if ready.kind == "returned" and returned:
            return True
        if ready.kind == "file" and ready.file and (root / ready.file).exists():
            return True
        if ready.kind == "line" and running is not None and pattern is not None:
            if any(pattern.search(line) for line in running.output().splitlines()):
                return True
        if ready.kind == "url" and ready.url:
            try:
                if 200 <= httpx.get(ready.url, timeout=5).status_code < 300:
                    return True
            except httpx.HTTPError:
                pass
        if running is not None and not running.alive():
            return False
        if time.monotonic() > deadline:
            return False
        time.sleep(0.2)


class Aliveness:
    """``alive``: the staying process, or a URL polled at an interval."""

    def __init__(self, declaration: AttachmentDeclaration, running: Running | None) -> None:
        self.alive_spec = declaration.alive
        self.running = running
        self.misses = 0
        self._next = 0.0

    def ok(self) -> bool:
        spec = self.alive_spec
        if spec is None or spec.kind == "process":
            return self.running is None or self.running.alive()
        now = time.monotonic()
        if now < self._next:
            return self.misses < spec.misses
        self._next = now + spec.interval_seconds
        try:
            good = spec.url is not None and 200 <= httpx.get(spec.url, timeout=5).status_code < 300
        except httpx.HTTPError:
            good = False
        self.misses = 0 if good else self.misses + 1
        return self.misses < spec.misses


# ---------------------------------------------------------------------------- one run


def read_log_health(bundle: Path, label: str) -> tuple[dict[str, int], bool]:
    """Counts from a run's log that make it degraded, and whether the attachment called at all."""
    from wardsim_contracts.bundle import read_entries

    health = {
        "lateLeases": 0,
        "leasesExpired": 0,
        "holdLimits": 0,
        "eventsNotPublished": 0,
        "requests": 0,
    }
    prefix = f"{label}:"
    path = bundle / "log.ndjson"
    if not path.exists() and (bundle / "log.ndjson.gz").exists():
        path = bundle / "log.ndjson.gz"
    for entry in read_entries(path):
        kind, payload = entry.get("kind"), entry.get("payload") or {}
        event = payload.get("event")
        if kind == "clock":
            if event == "lease_answers" and payload.get("late"):
                health["lateLeases"] += 1
            elif event == "lease_expired" and not str(payload.get("work_id", "")).startswith(
                "gateway:"
            ):
                health["leasesExpired"] += 1
            elif event == "max_hold_reached":
                health["holdLimits"] += 1
        elif kind == "run" and event == "events_not_published":
            health["eventsNotPublished"] += 1
        if str(entry.get("actor", "")).startswith(prefix):
            health["requests"] += 1
    return health, health["requests"] > 0


def sealed(bundle: Path, timeout: float) -> BundleIdentity | None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        path = bundle / "identity.json"
        if path.is_file():
            try:
                identity = BundleIdentity.model_validate_json(path.read_text())
            except ValueError:
                identity = None
            if identity is not None and identity.simulation_digest is not None:
                return identity
        time.sleep(0.5)
    return None


@dataclass
class Reach:
    """How far a run got, in simulated seconds as its bundle's identity counts them."""

    start: float | None = None
    end: float | None = None
    got: float | None = None

    def from_identity(self, identity: dict[str, Any] | None) -> None:
        if not identity:
            return
        start, end = identity.get("measuredFrom"), identity.get("measuredTo")
        if isinstance(start, (int, float)):
            self.start = float(start)
            self.end = float(end) if isinstance(end, (int, float)) else None

    def saw(self, seconds: float) -> None:
        self.got = seconds if self.got is None else max(self.got, seconds)

    def done(self) -> float | None:
        """Simulated seconds of the measured part passed, if known."""
        if self.start is None or self.got is None:
            return None
        return max(0.0, self.got - self.start)

    def words(self) -> str:
        from .limits import span

        done = self.done()
        if done is None:
            return ""
        whole = ""
        if self.end is not None and self.start is not None:
            whole = f" of {span(self.end - self.start)}"
        return f"{span(done)}{whole}"


class Progress:
    """The lines a person watching a long run reads (0.10.2): one each simulated day of the
    measured part passed, and once a run a warning when the pace would pass the wall limit."""

    def __init__(
        self, plan: RunPlan, began: float, started: float, log: Callable[[str], None]
    ) -> None:
        self.plan = plan
        self.began = began
        self.started = started
        self.log = log
        self.days = 0
        self.warned = False

    def look(self, reach: Reach, now: float) -> None:
        from .limits import DAY, wall

        done = reach.done()
        if done is None or reach.end is None or reach.start is None:
            return
        whole = reach.end - reach.start
        if whole <= 0:
            return
        plan, share = self.plan, min(1.0, done / whole)
        projected = None
        # A slow start does not cry wolf: no projection before a simulated day, or a tenth of
        # the run if that is sooner.
        if share > 0 and done >= min(DAY, whole / 10):
            projected = (self.started - self.began) + (now - self.started) / share
        days = int(done // DAY)
        if days > self.days:
            self.days = days
            self.log(
                f"{plan.arm} seed {plan.seed}: day {days} of {whole / DAY:g} reached; "
                f"{wall(now - self.began)} so far"
                + (f", about {wall(projected)} for the whole run" if projected else "")
                + f"; the limit is {wall(plan.run_wall_seconds)}"
            )
        if projected is not None and projected > plan.run_wall_seconds and not self.warned:
            self.warned = True
            where = f" ({plan.stop_file})" if plan.stop_file is not None else ""
            self.log(
                f"warning: {plan.arm} seed {plan.seed} is on course to pass its wall-clock limit "
                f"({wall(plan.run_wall_seconds)}): about {wall(projected)} at this pace. A STOP "
                f"file in the trial's record{where} ends the trial cleanly; raise "
                "limits.runWallSeconds to let such a run finish"
            )


class Driver:
    """Drives one execution through the lifecycle and gives its outcome."""

    def __init__(
        self,
        stack: StackFace,
        where: Where,
        root: Path,
        *,
        on_step: Callable[[str], None] | None = None,
        environ: dict[str, str] | None = None,
        watch_seconds: float | None = None,
        log: Callable[[str], None] | None = None,
        now: Callable[[], float] = time.monotonic,
        stop: threading.Event | None = None,
    ) -> None:
        self.stack = stack
        #: The trial's log, for the lines a person watching reads (0.10.2).
        self.log = log or (lambda _line: None)
        #: The wall clock the run's limit and its progress are measured by (tests give their own).
        self.now = now
        #: How often a running run is looked at: its state, the system's aliveness, the keys.
        self.watch_seconds = WATCH_SECONDS if watch_seconds is None else watch_seconds
        self.where = where
        self.root = root
        #: Why the stack is not fit for the next run (it did not drain), or None.
        self.unclean: str | None = None
        self.drain_seconds = DRAIN_SECONDS
        self.on_step = on_step or (lambda _step: None)
        self.environ = dict(os.environ if environ is None else environ)
        #: Set to end the run in hand; the lanes of a trial share one.
        self.stop_requested = stop if stop is not None else threading.Event()

    def _note(self, note: str, plan: RunPlan) -> None:
        try:
            instrument = plan.declaration.options.get("instrument")
            detail: dict[str, Any] = {
                "label": plan.declaration.label,
                "trial": plan.trial,
                "arm": plan.arm,
                "ordinal": plan.ordinal,
                "attempt": plan.attempt,
            }
            if isinstance(instrument, str):
                detail["instrument"] = instrument
            if plan.baseline is not None:
                # So a bundle read alone shows it, with no trial's record beside it.
                detail["told"] = ["baseline"]
            self.stack.note(note, **detail)
        except Exception:  # a note is never worth losing a run for
            pass

    def run(self, plan: RunPlan, folders: Folders) -> TrialOutcome:
        declaration = plan.declaration
        folders.record.mkdir(parents=True, exist_ok=True)
        folders.scratch.mkdir(parents=True, exist_ok=True)
        hooks = Hooks(declaration, self.root, folders.scratch, self.environ)
        times: dict[str, float] = {}
        began = self.now()
        self.reach = Reach(plan.measured_from, plan.measured_to)
        reasons: list[str] = []
        run_id: str | None = None
        outcome: OutcomeKind = "failed"
        return_card: dict[str, Any] | None = None
        running: Running | None = None
        prepared: dict[str, Any] | None = None  # (card path, body) once prepare has been called
        keys_seen: str | None = None
        keys_refused: str | None = None

        def mark(step: str) -> None:
            times[step] = round(self.now() - began, 2)
            self.on_step(step)

        def hand_in_keys() -> None:
            nonlocal keys_seen, keys_refused
            identity = declaration.identity
            if identity is None or "://" in identity.keys:
                return
            path = self.root / identity.keys
            try:
                text = path.read_text()
            except OSError:
                return
            if text != keys_seen and text != keys_refused:
                try:
                    self.stack.hand_in_keys(declaration.label, json.loads(text))
                    keys_seen = text
                except Exception as exc:
                    # Once per text: the file is read again only when it changes (finding 9).
                    keys_refused = text
                    reasons.append(f"keys from {identity.keys} not taken: {exc}")

        try:
            # 1. Made, the clock not running.
            made = self.stack.create_run(
                plan.run_set.model_dump(mode="json", by_alias=True),
                plan.seed,
                attempt=plan.attempt_id,
                clock=plan.clock,
                attachments=[attachment_descriptor(declaration)],
            )
            run_id = str(made["runId"])
            self.stack.wait_made(run_id, timeout=plan.run_wall_seconds)
            mark("made")
            self.reach.from_identity(self._identity_when_made(run_id))
            self._note("attached", plan)
            # 2. Prepare, with the run card.
            card = RunCard(
                trial=plan.trial,
                arm=plan.arm,
                ordinal=plan.ordinal,
                attempt=plan.attempt,
                run=run_id,
                api=self.where.api,
                fhir=f"{self.where.api.rstrip('/')}/fhir",
                stream=f"{self.where.api.rstrip('/')}/api/stream",
                label=declaration.label,
                state=(
                    CardState(
                        read=str(plan.state_in) if plan.state_in else None,
                        write=str(plan.state_out),
                    )
                    if plan.state_out is not None
                    else None
                ),
                options=declaration.options,
                grace_seconds=declaration.stop.grace_seconds,
                baseline=PairedBaseline(digest=plan.baseline) if plan.baseline else None,
            )
            card_path = folders.scratch / "run-card.json"
            card_path.write_text(card.model_dump_json(by_alias=True, indent=2))
            (folders.record / "run-card.json").write_text(json.dumps(kept_run_card(card), indent=2))
            card_body = card.model_dump(mode="json", by_alias=True)
            hand_in_keys()
            if declaration.ready.kind == "file" and declaration.ready.file:
                # A file the last run left would make this one ready at once (finding 7).
                (self.root / declaration.ready.file).unlink(missing_ok=True)
            if declaration.state.fresh == "reset" and declaration.state.reset is not None:
                hooks.call("reset", declaration.state.reset, card_path, card_body)
            prepared = {"path": card_path, "body": card_body}
            running, _ = hooks.call("prepare", declaration.prepare, card_path, card_body)
            self._note("prepared", plan)
            # 3. Ready.
            ready = wait_ready(declaration, self.root, running, returned=running is None)
            hand_in_keys()
            if not ready:
                outcome = "not-ready"
                reasons.append(
                    "the system exited before it was ready"
                    if running is not None and not running.alive()
                    else f"ready did not come within {declaration.ready.timeout_seconds:.0f} s"
                )
                self._abandon(declaration, hooks, running, prepared, folders, reasons)
                return self._close(
                    plan, folders, run_id, outcome, reasons, times, None, {}, hooks, drop=True
                )
            mark("ready")
            self._note("ready", plan)
            # 4. Start, and watch.
            self.stack.start()
            mark("started")
            alive = Aliveness(declaration, running)
            deadline = began + plan.run_wall_seconds
            progress = Progress(plan, began, self.now(), self.log)
            state = "RUNNING"
            while True:
                state = str(self.stack.state().get("state"))
                if state in ("COMPLETED", "FAILED", "STOPPED"):
                    break
                self._look_at_clock()
                progress.look(self.reach, self.now())
                if not alive.ok():
                    outcome = "lost"
                    reasons.append("the system stopped answering alive, or its process exited")
                    self._note("lost", plan)
                    self.stack.stop()
                    break
                if self.now() > deadline:
                    outcome = "wall-limit"
                    self._look_at_clock()
                    got = self.reach.words()
                    reasons.append(
                        f"past the run's wall-clock limit ({plan.run_wall_seconds:.0f} s)"
                        + (f" at {got}" if got else "")
                    )
                    self.stack.stop()
                    break
                if plan.stop_file is not None and plan.stop_file.exists():
                    self.stop_requested.set()
                if self.stop_requested.is_set():
                    outcome = "interrupted"
                    reasons.append("the trial was stopped while this run was in hand")
                    self.stack.stop()
                    break
                hand_in_keys()
                time.sleep(self.watch_seconds)
            self._look_at_clock()
            mark("ended")
            ended = state == "COMPLETED" and outcome == "failed"
            if state == "FAILED":
                reasons.append("the simulator failed")
            # 6. Stop, with grace.
            reason = "ended" if ended else "abandoned"
            self._note("stop-asked", plan)
            stop_answered, return_card = self._stop(
                declaration, hooks, running, card_path, {**card_body, "reason": reason}, folders
            )
            prepared = None  # stop has been asked: nothing left to abandon
            mark("stopped")
            self._note("stopped", plan)
            if ended:
                outcome = "ran"
            if not stop_answered:
                reasons.append(f"stop not answered within {declaration.stop.grace_seconds} s")
            # 7. Close.
            return self._close(
                plan, folders, run_id, outcome, reasons, times, return_card, {}, hooks
            )
        except Exception as exc:
            reasons.append(f"{type(exc).__name__}: {exc}")
            if run_id is not None:
                try:
                    if str(self.stack.state().get("state")) in ("RUNNING", "PAUSED"):
                        self.stack.stop()
                except Exception:
                    pass
            self._abandon(declaration, hooks, running, prepared, folders, reasons)
            return self._close(
                plan, folders, run_id, "failed", reasons, times, return_card, {}, hooks
            )
        finally:
            hooks.end_all()

    def _identity_when_made(self, run_id: str) -> dict[str, Any] | None:
        """The run's identity, written when it is made, if its bundle is on this machine."""
        if self.where.runs_dir is None:
            return None
        try:
            found: dict[str, Any] = json.loads(
                (self.where.runs_dir / run_id / "identity.json").read_text()
            )
            return found
        except (OSError, ValueError):
            return None

    def _look_at_clock(self) -> None:
        """Where the run's clock stands now, if the stack will say."""
        try:
            seconds = self.stack.clock().get("simSeconds")
        except Exception:
            return
        if isinstance(seconds, (int, float)):
            self.reach.saw(float(seconds))

    def _reached(self, identity: BundleIdentity | None) -> dict[str, Any]:
        """The outcome's reach: the sealed bundle's identity when there is one, else what the
        runner saw of the clock."""
        if identity is not None:
            self.reach.from_identity(identity.model_dump(by_alias=True))
            if identity.completed and identity.measured_to is not None:
                self.reach.saw(identity.measured_to)
        return {
            "measured_from": self.reach.start,
            "measured_to": self.reach.end,
            "reached": self.reach.got,
        }

    def _abandon(
        self,
        declaration: AttachmentDeclaration,
        hooks: Hooks,
        running: Running | None,
        prepared: dict[str, Any] | None,
        folders: Folders,
        reasons: list[str],
    ) -> None:
        """``stop`` comes once a run, ended or abandoned: a service told of a run must be told it
        is over, even when the run never started (code review, finding 5). Best effort."""
        if prepared is None:
            return
        try:
            answered, _ = self._stop(
                declaration,
                hooks,
                running,
                prepared["path"],
                {**prepared["body"], "reason": "abandoned"},
                folders,
            )
            if not answered:
                reasons.append("stop on the abandoned run was not answered")
        except Exception as exc:
            reasons.append(f"stop on the abandoned run failed: {exc}")

    def _stop(
        self,
        declaration: AttachmentDeclaration,
        hooks: Hooks,
        running: Running | None,
        card_path: Path,
        body: dict[str, Any],
        folders: Folders,
    ) -> tuple[bool, dict[str, Any] | None]:
        """Ask the system to stop, give it ``grace`` seconds, then end what the runner holds."""
        grace = declaration.stop.grace_seconds
        answered = True
        answer: dict[str, Any] | None = None
        card_path.write_text(json.dumps(body))
        if declaration.stop.hook is not None:
            try:
                _, answer = hooks.call("stop", declaration.stop.hook, card_path, body)
            except HookError:
                answered = False
        elif running is not None and running.alive():
            running.process.terminate()
        if running is not None:
            try:
                running.process.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                answered = False
                running.end()
        card: dict[str, Any] | None = answer
        if card is None and body.get("state"):
            written = Path(str(body["state"]["write"])) / "return-card.json"
            if written.is_file():
                try:
                    card = json.loads(written.read_text())
                except ValueError:
                    card = {"status": "failed", "notes": "the return card was not JSON"}
                # The state folder is in the record: the card as written never stays there, so
                # only the filtered copy (and the whole one under ``keep``) is kept (second
                # review, finding 3).
                written.unlink(missing_ok=True)
        if card is None:
            # A launched system writes its return card beside its run card.
            written = folders.scratch / "return-card.json"
            if written.is_file():
                try:
                    card = json.loads(written.read_text())
                except ValueError:
                    card = None
        return answered, card

    def _bundle(self, run_id: str, folders: Folders) -> Path | None:
        if self.where.runs_dir is not None:
            return self.where.runs_dir / run_id
        if self.where.fetch is not None:
            return self.where.fetch(run_id, folders.fetched or folders.record / "bundle")
        return None

    def _close(
        self,
        plan: RunPlan,
        folders: Folders,
        run_id: str | None,
        outcome: OutcomeKind,
        reasons: list[str],
        times: dict[str, float],
        return_card: dict[str, Any] | None,
        health: dict[str, int],
        hooks: Hooks,
        *,
        drop: bool = False,
    ) -> TrialOutcome:
        hooks.end_all()
        identity = None
        bundle = None
        if run_id is not None:
            try:
                state = str(self.stack.state().get("state"))
                if state in ("RUNNING", "PAUSED", "SEEDING"):
                    self.stack.stop()
            except Exception:
                pass
            if not drop:
                try:
                    bundle = self._bundle(run_id, folders)
                    identity = sealed(bundle, timeout=600) if bundle is not None else None
                except Exception as exc:  # a failed fetch is a reason, never a lost outcome
                    bundle, identity = None, None
                    reasons.append(f"the bundle could not be fetched: {exc}")
            try:
                self.stack.reset()
            except Exception:
                pass
            # A write still in flight would land in the next run's record (H78). Not drained is a
            # state of the stack, not of this run: this run keeps its outcome, and the trial
            # makes no next run while it lasts (second review, finding 5).
            self.unclean = drained_or_why(self.stack, self.drain_seconds)
            if self.unclean is not None:
                reasons.append(self.unclean)
        if bundle is not None and identity is not None:
            health, called = read_log_health(bundle, plan.declaration.label)
            if outcome in ("ran",):
                if health["holdLimits"]:
                    outcome = "ran-degraded" if plan.hold_limit == "count" else "hold-limit"
                    reasons.append(f"the clock's longest hold fired {health['holdLimits']} times")
                elif not called:
                    outcome = "silent"
                    reasons.append("the log holds no request from the attachment")
                else:
                    degraded = [
                        k
                        for k in ("lateLeases", "leasesExpired", "eventsNotPublished")
                        if health[k]
                    ]
                    if (
                        degraded
                        or (return_card or {}).get("status") == "degraded"
                        or any(r.startswith("stop not answered") for r in reasons)
                    ):
                        outcome = "ran-degraded"
                        reasons.extend(f"{k}: {health[k]}" for k in degraded)
            if outcome == "ran" and identity.completed is False:
                outcome = "failed"
                reasons.append("the bundle says the run did not complete")
        elif outcome == "ran":
            outcome = "failed"
            reasons.append("no sealed bundle")
        if return_card is not None:
            keep = tuple(plan.declaration.keep)
            kept, dropped = kept_return_card(return_card, keep)
            (folders.record / "return-card.json").write_text(json.dumps(kept, indent=2))
            reasons.extend(f"return card: {d}" for d in dropped if "kept only under" not in d)
            if folders.kept is not None and "return-card" in keep:
                folders.kept.mkdir(parents=True, exist_ok=True)
                (folders.kept / "return-card.json").write_text(json.dumps(return_card))
        if folders.kept is not None and "output" in plan.declaration.keep:
            folders.kept.mkdir(parents=True, exist_ok=True)
            for name in folders.scratch.glob("*.out"):
                shutil.copy(name, folders.kept / name.name)
            for name in folders.scratch.glob("*.err"):
                shutil.copy(name, folders.kept / name.name)
        result = TrialOutcome(
            attempt_id=plan.attempt_id,
            arm=plan.arm,
            seed=plan.seed,
            repeat=plan.repeat,
            attempt=plan.attempt,
            outcome=outcome,
            reasons=tuple(reasons),
            run_id=run_id,
            bundle=str(bundle) if bundle is not None and identity is not None else None,
            run_spec_digest=identity.run_spec_digest if identity else None,
            simulation_digest=identity.simulation_digest if identity else None,
            times=times,
            health=health,
            **self._reached(identity),
        )
        (folders.record / "outcome.json").write_text(
            result.model_dump_json(by_alias=True, indent=2)
        )
        return result


#: How long the gateway is given to finish the writes in flight when a run ends, each try.
DRAIN_SECONDS = 60.0
#: How often the runner looks at a running run (the test clean-up made it a parameter).
WATCH_SECONDS = 0.5


def drained_or_why(stack: StackFace, seconds: float = DRAIN_SECONDS) -> str | None:
    """None once the gateway has drained; else why not. Two tries; an error is a no."""
    why = "unknown"
    for _ in range(2):
        try:
            if stack.drain(timeout=seconds):
                return None
            why = f"the gateway did not drain within {seconds:.0f} s"
        except Exception as exc:
            why = f"the gateway's drain failed: {exc}"
    return why


def scratch_folder(prefix: str) -> Path:
    """A folder outside the record, for what is never kept."""
    return Path(tempfile.mkdtemp(prefix=prefix))
