# SPDX-License-Identifier: Apache-2.0
"""Loading and checking a trial specification (part 4, H74).

A specification lives wherever its author keeps it (rule 10): every path in it is relative to
its own folder, and its record is written beside it, under ``trials/<name>/``.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from wardsim_contracts.attachment import AttachmentDeclaration
from wardsim_contracts.run_set import told_words
from wardsim_contracts.trial import TrialSpec


class SpecError(ValueError):
    """A specification that cannot be run, with the reasons."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


@dataclass
class Loaded:
    """A specification, the folder its paths are relative to, and what ``check`` found."""

    spec: TrialSpec
    root: Path
    path: Path
    notes: list[str] = field(default_factory=list)

    def resolve(self, relative: str) -> Path:
        return (self.root / relative).resolve()

    @property
    def record(self) -> Path:
        """The trial's record: beside the specification."""
        return self.root / "trials" / self.spec.name


def reasons_of(error: ValidationError) -> list[str]:
    found = []
    for e in error.errors():
        where = ".".join(str(p) for p in e["loc"])
        message = str(e["msg"]).removeprefix("Value error, ")
        found.append(f"{where}: {message}" if where else message)
    return found


def load(path: Path) -> Loaded:
    """Read a specification and check it, or raise :class:`SpecError` with every reason."""
    path = Path(path).resolve()
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SpecError([f"cannot read {path}: {exc}"]) from exc
    if not isinstance(raw, dict):
        raise SpecError([f"{path}: a trial specification is a mapping"])
    try:
        spec = TrialSpec.model_validate(raw)
    except ValidationError as exc:
        raise SpecError(reasons_of(exc)) from exc
    loaded = Loaded(spec=spec, root=path.parent, path=path)
    problems = check_paths(loaded)
    if problems:
        raise SpecError(problems)
    return loaded


def check_paths(loaded: Loaded) -> list[str]:
    """What the model cannot see: the files a specification names exist, where they must."""
    spec, problems = loaded.spec, []
    content = loaded.resolve(spec.simulator.content)
    if not (content / "runs").is_dir():
        problems.append(f"simulator.content: {content} holds no runs/ folder")
    elif not (content / "runs" / f"{spec.run.manifest}.yaml").is_file():
        problems.append(f"run.manifest: no manifest '{spec.run.manifest}' in {content}/runs")
    if spec.standard is not None:
        # Accepted and never judged would be a trial that says less than it seems to: refused
        # until judging an arm against a standard is built (second review, finding 10;
        # decision 390).
        problems.append(
            "standard: judging an arm against a standard is not yet supported by the trial "
            "runner; judge the arms' bundles with `wardsim-judge standard` after the trial"
        )
    for arm in spec.arms:
        declaration = arm.attached
        if declaration is None:
            continue
        for hook_name, hook in hooks_of(declaration):
            if hook.command is not None and hook.command.cwd is not None:
                if not loaded.resolve(hook.command.cwd).is_dir():
                    problems.append(f"arms.{arm.name}.{hook_name}: no folder {hook.command.cwd}")
        for source in declaration.provenance.sources:
            if not loaded.resolve(source).is_file():
                problems.append(f"arms.{arm.name}.provenance.sources: no file {source}")
        if declaration.identity is None:
            loaded.notes.append(
                f"arm {arm.name}: no identity declared; its requests must use a token from "
                "the stack's table"
            )
    # The run's wall-clock limit against the hold limit (decision 456).
    from .limits import wall_problems

    refused, notes = wall_problems(loaded)
    problems.extend(refused)
    problems.extend(lane_problems(loaded))
    loaded.notes.extend(notes)
    return problems


def lanes_of(spec: TrialSpec) -> int:
    """How many test runs are made at once: a given stack is one stack, so one."""
    return spec.stack.managed.lanes if spec.stack.managed is not None else 1


def lane_problems(loaded: Loaded) -> list[str]:
    """What cannot be done with more than one lane (0.11.0; decision 467), each naming its field:
    runs that depend on the run before, and whatever two runs at once would share by being one
    fixed path or address."""
    spec = loaded.spec
    lanes = lanes_of(spec)
    if lanes == 1:
        return []
    managed = spec.stack.managed
    assert managed is not None
    problems = []
    if managed.api_from_system is not None:
        problems.append(
            f"stack.managed.apiFromSystem: one address cannot be {lanes} lanes' stacks; leave it "
            "out, and each run card names its own lane's API"
        )
    for arm in spec.arms:
        d = arm.attached
        if d is None:
            continue
        where = f"arms.{arm.name}.attached"
        why = f"with stack.managed.lanes {lanes}, two runs are in hand at once and would share it"
        if d.state.mode == "within-trial":
            problems.append(
                f"{where}.state.mode: 'within-trial' hands each run what the one before wrote, so "
                f"it needs one lane (stack.managed.lanes is {lanes})"
            )
        if not d.stays:
            problems.append(
                f"{where}.prepare: more than one lane needs a system started for each run "
                "(a command with 'stays: true'); a service that stays up is one address"
            )
        if d.ready.kind in ("file", "url"):
            problems.append(f"{where}.ready.{d.ready.kind}: {why}; use 'kind: line'")
        if d.alive is not None and d.alive.kind == "url":
            problems.append(f"{where}.alive.url: {why}; use 'kind: process'")
        if d.stop.hook is not None and d.stop.hook.http is not None:
            problems.append(f"{where}.stop.hook.http.url: {why}")
        if d.state.reset is not None and d.state.reset.http is not None:
            problems.append(f"{where}.state.reset.http.url: {why}")
        if d.identity is not None and d.up is None:
            # Made once a trial by ``up`` and only read by each run, one key set serves every
            # lane; with no ``up`` each run would make its own in the same place.
            problems.append(
                f"{where}.identity.keys: {why}; make the keys once a trial, in an 'up' hook"
            )
        if "parallel" in d.model_fields_set and d.parallel < lanes:
            problems.append(
                f"{where}.parallel: the system says it can run {d.parallel} at once, and "
                f"stack.managed.lanes is {lanes}"
            )
    return problems


def scenarios_refused(loaded: Loaded, judged: Any) -> list[str]:
    """The scenarios a specification names that the judge does not list (0.10.1). ``judged`` is
    the judge's description, or a reason it could not be had."""
    spec = loaded.spec
    if not spec.scenarios:
        return []
    if isinstance(judged, str):
        return [f"scenarios: the judge could not say what it supplies ({judged})"]
    known = {s.name for s in judged.scenarios}
    if "scenario" not in judged.commands:
        return ["scenarios: the judge has no 'scenario' command"]
    has = ", ".join(sorted(known)) or "none"
    return [
        f"scenarios: the judge has no scenario '{name}' (it has: {has})"
        for name in spec.scenarios
        if name not in known
    ]


def hooks_of(declaration: AttachmentDeclaration) -> list[tuple[str, Any]]:
    found = [("prepare", declaration.prepare)]
    for name in ("up", "down"):
        hook = getattr(declaration, name)
        if hook is not None:
            found.append((name, hook))
    if declaration.stop.hook is not None:
        found.append(("stop", declaration.stop.hook))
    if declaration.state.reset is not None:
        found.append(("reset", declaration.state.reset))
    return found


def digest(value: Any) -> str:
    """A short digest of a JSON value, keys sorted."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def declaration_digest(declaration: AttachmentDeclaration) -> str:
    """The digest of a declaration: what the trial claims was attached (plan §4.9)."""
    return digest(declaration.model_dump(mode="json", by_alias=True))


def describe(loaded: Loaded) -> str:
    spec = loaded.spec
    lines = [
        f"trial {spec.name}: {len(spec.seeds)} seeds, {len(spec.arms)} arms, "
        f"{len(spec.comparisons)} comparisons",
        f"  run: {spec.run.manifest}"
        + (f", warm-up {spec.run.warm_up}" if spec.run.warm_up else "")
        + (f", length {spec.run.length}" if spec.run.length else ""),
    ]
    for arm in spec.arms:
        what = "nothing attached"
        if arm.attached is not None:
            d = arm.attached
            form = "a launched command" if d.stays else "a service"
            what = f"{d.label} ({form}, state {d.state.mode}, options {digest(d.options)})"
        lines.append(
            f"  arm {arm.name}: {what}"
            + (f", {arm.repeats} repeats" if arm.repeats > 1 else "")
            + (f"; {told_words(arm.tell)}" if arm.tell else "")
        )
    for comparison in spec.comparisons:
        lines.append(f"  compare {comparison.baseline} against {comparison.test}")
    if spec.scenarios:
        lines.append(f"  judged on the scenarios too: {', '.join(spec.scenarios)}")
    from .limits import limits_summary, wall

    limits = limits_summary(loaded)
    lines.append(
        f"  each test run's wall-clock limit: {limits['runWallSeconds']:.0f} s "
        f"({wall(limits['runWallSeconds'])}; {limits['runWallSecondsFrom']}); the hold limit "
        f"{limits['holdLimitSeconds']:.0f} s; the trial's limit {limits['trialWallSeconds']:.0f} s"
    )
    if lanes_of(spec) > 1:
        lines.append(f"  {lanes_of(spec)} lanes: that many test runs at once, a stack each")
    if spec.baselines.store is not None:
        lines.append(f"  baselines kept in the store {loaded.resolve(spec.baselines.store)}")
    lines.extend(f"  note: {n}" for n in loaded.notes)
    return "\n".join(lines)
