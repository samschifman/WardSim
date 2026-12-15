# SPDX-License-Identifier: Apache-2.0
"""Running runs with no services (part 3, H62): ``wardsim run start`` and ``wardsim run set``.

A run here is the same thing the live stack makes — the same engine host, the same world, the
same record writer — with the record kept in memory, the clock holding for nobody, and nothing
attached unless the run set says so. Each run of a set is its own process. A finished run is
reused only when its identity matches in full: the simulator build, the digest of the effective
run specification, and the seed.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from wardsim_content.offsets import parse_duration
from wardsim_content.schema import PackageSelection, WarmUp
from wardsim_contracts.bundle import IDENTITY, BundleIdentity
from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex
from wardsim_contracts.run_state import RunState
from wardsim_kernel.bundle import content_hash

from wardsim_content import ContentLibrary, PackageKind, RunManifest, resolve_parameters
from wardsim_kernel import PackageRef
from wardsim_plugins import default_registry
from wardsim_record import MemoryBackend

from .build import build_identity
from .control import ControlFace, settings_from_manifest, with_configuration
from .host import EngineHost, effective_run_spec
from .warmup import UNATTENDED

#: The one thing the simulator offers to attach to a run.
SCRIPTED_CLIENT = "scripted-client"
#: A program of the caller's, given by file in ``attachOptions.script`` (the lever audit): the
#: file defines ``attach(host, control, options)`` and returns a function that detaches it.
SCRIPT = "script"
ATTACHABLE = (SCRIPTED_CLIENT, SCRIPT)


class RunSetError(ValueError):
    """A run set that cannot be honoured."""


# --------------------------------------------------------------------- the manifest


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


# ------------------------------------------------------------------ identity, before


def predicted_spec(
    content_dir: Path,
    manifest: RunManifest,
    attached: tuple[str, ...],
    attach_options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The effective run specification a run of ``manifest`` will have, worked out without
    running it (and without its warm-up): what the run cache is keyed by."""
    library = ContentLibrary(content_dir)
    packages = tuple(
        library.package(kind, selection.id)
        for kind, selection in (
            (PackageKind.HOSPITAL, manifest.hospital),
            (PackageKind.POPULATION, manifest.population),
            (PackageKind.BEHAVIOUR, manifest.behaviour),
        )
    )
    _, plain = resolve_parameters(packages, dict(manifest.overrides))
    binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
    registry = default_registry()
    for package in packages:
        for target in package.manifest.plugins.contributes:
            registry.load(target)
    plugins = registry.resolve(binds).bound
    snapshot_hash = None
    if manifest.snapshot is not None and manifest.warm_up is None:
        from .snapshots import SnapshotStore
        from .snapshots import snapshot_hash as hash_of

        snapshot_hash = hash_of(SnapshotStore().load(manifest.snapshot))
    return effective_run_spec(
        packages=[
            PackageRef(p.kind.value, p.id, p.manifest.version, p.hash).to_dict() for p in packages
        ],
        parameters_hash=content_hash(plain),
        plugins=plugins,
        start=manifest.start.isoformat(),
        length=parse_duration(manifest.length),
        warm_up=manifest.warm_up.length if manifest.warm_up is not None else None,
        snapshot_hash=snapshot_hash,
        disruptions={
            name: content_hash(library.disruption(name).model_dump(mode="json"))
            for name in manifest.disruptions
        },
        attached=attached,
        attach_options=attach_options,
    )


def resolved_attach_options(run_set: RunSet) -> dict[str, Any]:
    """What the attached thing is told, as it goes into the run's identity: the run set's
    ``attachOptions`` and, for a script, a digest of its source and of every module beside it
    that it imports, so a changed script is a different run. Empty when nothing is attached."""
    if not run_set.attached:
        return {}
    options = dict(run_set.attach_options)
    if SCRIPT in run_set.attached:
        script = Path(str(options.get("script", "")))
        if not script.is_file():
            raise RunSetError(f"attachOptions.script names no file: '{script}'")
        h = hashlib.sha256()
        for path in _script_sources(script.resolve()):
            h.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
        options["scriptDigest"] = h.hexdigest()[:16]
        options["script"] = script.name
    return options


def _script_sources(script: Path) -> list[Path]:
    """The script and, transitively, the modules beside it that it imports."""
    import ast

    found: dict[str, Path] = {}
    todo = [script]
    while todo:
        path = todo.pop()
        if path.name in found:
            continue
        found[path.name] = path
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom) and not node.level
                else []
            )
            for name in names:
                beside = path.parent / f"{name.split('.')[0]}.py"
                if beside.is_file():
                    todo.append(beside)
    return [found[name] for name in sorted(found)]


def _load_script(path: Path) -> Any:
    import importlib.util

    folder = str(path.resolve().parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(f"attached_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RunSetError(f"cannot load the script '{path}'")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------- one run


def run_one(
    content_dir: Path,
    run_set: RunSet,
    seed: int,
    out: Path,
    *,
    timeout: float = 6 * 3600.0,
) -> RunOutcome:
    """One seed of a run set, in this process. The bundle is written under ``out``."""
    began = time.monotonic()
    manifest = manifest_for(content_dir, run_set)
    attached = tuple(sorted(run_set.attached))
    unknown = [a for a in attached if a not in ATTACHABLE]
    if unknown:
        raise RunSetError(f"nothing called {unknown} can be attached; only {list(ATTACHABLE)}")
    settings = settings_from_manifest(content_dir, manifest, seed=seed)
    settings = replace(
        settings,
        clock=settings.clock if attached else UNATTENDED,
        attached=attached,
        attach_options=resolved_attach_options(run_set),
        manifest={**(settings.manifest or {}), "runSet": run_set.name or None},
    )
    out.mkdir(parents=True, exist_ok=True)
    host = EngineHost(runs_dir=out, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=content_dir)
    host.create_run(settings)
    assert host.bundle is not None
    bundle = host.bundle.path
    stop_client: Callable[[], None] | None = None
    if SCRIPTED_CLIENT in attached:
        stop_client = _attach_scripted_client(host, control, run_set)
    if SCRIPT in attached:
        script = Path(str(run_set.attach_options["script"]))
        stop_client = _load_script(script).attach(host, control, dict(run_set.attach_options))
    host.start()
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            if host.state is RunState.COMPLETED and host.bundle is None:
                break
            if host.state in (RunState.FAILED, RunState.STOPPED):
                raise RunSetError(f"the run did not finish: {host.failure_reason}")
            time.sleep(0.05)
        else:
            host.stop()
            raise RunSetError(f"the run did not finish within {timeout:.0f} seconds")
    finally:
        if stop_client is not None:
            stop_client()
    identity = BundleIdentity.model_validate_json((bundle / IDENTITY).read_text())
    return RunOutcome(
        seed=seed,
        status="ran",
        bundle=str(bundle),
        run_spec_digest=identity.run_spec_digest,
        simulation_digest=identity.simulation_digest,
        wall_seconds=round(time.monotonic() - began, 1),
    )


def _attach_scripted_client(
    host: EngineHost, control: ControlFace, run_set: RunSet
) -> Callable[[], None]:
    """The scripted client, told by the run set's ``attachOptions`` which role it asks, which
    kind of place it gives and how a waiting patient is recognised: the simulator names none."""
    from .scripted_client import ScriptedClient

    options = scripted_client_options(run_set)
    place_kind = str(options["place_kind"])
    waiting_status = str(options["waiting_status"])

    def is_waiting(encounter: dict[str, Any]) -> bool:
        places = [str(e["location"]["reference"]) for e in encounter.get("location", [])]
        return encounter.get("status") == waiting_status and not any(
            place_kind in p for p in places
        )

    client = ScriptedClient(
        host,
        control,
        role=str(options["role"]),
        place_kind=place_kind,
        is_waiting=is_waiting,
        every_seconds=float(options.get("every_minutes", 30.0)) * 60.0,
    )
    client.start()
    return client.stop


def scripted_client_options(run_set: RunSet) -> dict[str, Any]:
    """What the scripted client is told. A run set names it in ``attached`` as
    ``scripted-client``; its role, place kind and the like come from ``attach_options``."""
    options = dict(run_set.attach_options)
    missing = [k for k in ("role", "place_kind", "waiting_status") if k not in options]
    if missing:
        raise RunSetError(f"the scripted client needs attachOptions {missing}")
    return options


# ------------------------------------------------------------------------ a set


def bundle_dir(runs_dir: Path, spec_digest: str, seed: int) -> Path:
    """Where a run of a set lives: by its identity, so a second asking finds it."""
    build = build_identity().split("+")[-1]
    return runs_dir / f"{spec_digest[:16]}-{build}" / f"seed-{seed}"


def finished(where: Path, spec_digest: str, seed: int) -> Path | None:
    """A finished bundle under ``where`` with exactly this identity, if there is one: sealed,
    and of a run that completed (one stopped at a limit is sealed too, and is never reused)."""
    for candidate in sorted(where.glob(f"*/{IDENTITY}")) if where.is_dir() else []:
        try:
            identity = BundleIdentity.model_validate_json(candidate.read_text())
        except ValueError:
            continue
        if (
            identity.build == build_identity()
            and identity.run_spec_digest == spec_digest
            and identity.seed == seed
            and identity.simulation_digest is not None
            and identity.completed is True
        ):
            return candidate.parent
    return None


def run_set(
    content_dir: Path,
    spec: RunSet,
    runs_dir: Path,
    *,
    index_path: Path | None = None,
    parallel: int | None = None,
    in_process: bool = False,
) -> RunSetIndex:
    """Run every seed of a run set, reusing finished runs of the same identity; write the index.

    Each run is its own process (``in_process`` runs them here, one after another, for tests).
    A failed run is reported in the index, not hidden; the command exits non-zero.
    """
    manifest = manifest_for(content_dir, spec)
    attached = tuple(sorted(spec.attached))
    digest = content_hash(
        predicted_spec(content_dir, manifest, attached, resolved_attach_options(spec))
    )
    outcomes: dict[int, RunOutcome] = {}
    todo: list[tuple[int, Path]] = []
    for seed in spec.seeds:
        where = bundle_dir(runs_dir, digest, seed)
        found = finished(where, digest, seed)
        if found is not None:
            identity = BundleIdentity.model_validate_json((found / IDENTITY).read_text())
            outcomes[seed] = RunOutcome(
                seed=seed,
                status="reused",
                bundle=str(found),
                run_spec_digest=identity.run_spec_digest,
                simulation_digest=identity.simulation_digest,
            )
        else:
            todo.append((seed, where))

    def one(item: tuple[int, Path]) -> RunOutcome:
        seed, where = item
        if in_process:
            try:
                return run_one(content_dir, spec, seed, where)
            except Exception as exc:
                return RunOutcome(seed=seed, status="failed", error=str(exc))
        return _subprocess_run(content_dir, spec, seed, where)

    workers = max(1, parallel or spec.parallel)
    if in_process:
        workers = 1
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for outcome in pool.map(one, todo):
            outcomes[outcome.seed] = outcome
    for outcome in outcomes.values():
        if outcome.status == "ran" and outcome.run_spec_digest != digest:
            raise RunSetError(
                f"seed {outcome.seed}: the run's specification digest "
                f"{outcome.run_spec_digest} is not the one predicted ({digest}); the cache "
                f"would be wrong"
            )
    index = RunSetIndex(
        run_set=spec,
        build=build_identity(),
        runs=tuple(outcomes[s] for s in spec.seeds),
    )
    if index_path is not None:
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(index.model_dump_json(by_alias=True, indent=2))
    return index


def _subprocess_run(content_dir: Path, spec: RunSet, seed: int, where: Path) -> RunOutcome:
    command = [
        sys.executable,
        "-m",
        "wardsim_engine.runner",
        "--content-dir",
        str(content_dir),
        "--seed",
        str(seed),
        "--out",
        str(where),
    ]
    done = subprocess.run(
        command,
        input=spec.model_dump_json(by_alias=True),
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    if done.returncode == 0 and lines:
        return RunOutcome.model_validate_json(lines[-1])
    reason = (done.stderr or done.stdout).strip().splitlines()
    return RunOutcome(
        seed=seed, status="failed", error=reason[-1] if reason else f"exit {done.returncode}"
    )


def main(argv: list[str] | None = None) -> int:
    """One run of a run set read from standard input: the worker ``run set`` starts."""
    import argparse

    parser = argparse.ArgumentParser(prog="wardsim_engine.runner")
    parser.add_argument("--content-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    spec = RunSet.model_validate_json(sys.stdin.read())
    outcome = run_one(args.content_dir, spec, args.seed, args.out)
    print(outcome.model_dump_json(by_alias=True))
    return 0


def load_run_set(path: Path) -> RunSet:
    """A run set from a YAML or JSON file."""
    import yaml

    data = yaml.safe_load(path.read_text())
    return RunSet.model_validate(data)


def describe(index: RunSetIndex) -> str:
    return json.dumps(index.model_dump(mode="json", by_alias=True), indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
