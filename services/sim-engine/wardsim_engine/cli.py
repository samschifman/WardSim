# SPDX-License-Identifier: Apache-2.0
"""``wardsim run`` — list, inspect and compare run bundles.

A run bundle is a folder (``wardsim_kernel.bundle``). These commands read bundles directly, so
they work on a bundle copied from another machine with no engine or database running.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from wardsim_kernel import BundleError, RunBundle, diff_logs

DEFAULT_RUNS_DIR = Path("working") / "runs"


def add_run_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the ``run`` group to a ``wardsim`` command line."""
    run = sub.add_parser("run", help="Run bundle tools").add_subparsers(dest="command")
    listing = run.add_parser("list", help="List the run bundles in a directory")
    listing.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    inspect = run.add_parser("inspect", help="Summarise one run bundle")
    inspect.add_argument("bundle", type=Path)
    diff = run.add_parser("diff", help="Compare two runs' logs entry for entry")
    diff.add_argument("a", type=Path)
    diff.add_argument("b", type=Path)
    again = run.add_parser("replay", help="Run a bundle's run again with no agents attached")
    again.add_argument("bundle", type=Path)
    again.add_argument("--content-dir", type=Path, default=Path("content"))
    again.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    start = run.add_parser(
        "start", help="Run a manifest with no services and nothing attached (part 3, H62)"
    )
    start.add_argument("manifest", help="The run manifest, by name")
    start.add_argument("--seed", type=int, required=True)
    start.add_argument("--out", type=Path, default=DEFAULT_RUNS_DIR)
    start.add_argument("--configuration", help="A configuration under content/configurations/")
    start.add_argument("--hospital", help="A hospital package to use in place of the manifest's")
    start.add_argument("--population", help="A population package in place of the manifest's")
    start.add_argument("--behaviour", help="A behaviour package in place of the manifest's")
    start.add_argument("--overrides", type=Path, help="A YAML file: parameter or address -> value")
    start.add_argument("--warm-up", help="Run this long from empty first (e.g. 14d), or 'none'")
    start.add_argument("--length", help="How long the measured period lasts (e.g. 14d)")
    start.add_argument("--start", help="The calendar moment the measured period starts")
    start.add_argument("--attach", action="append", default=[], help="scripted-client")
    start.add_argument("--content-dir", type=Path, default=Path("content"))
    runset = run.add_parser("set", help="Run every seed of a run set file, in parallel (H62)")
    runset.add_argument("file", type=Path)
    runset.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR / "sets")
    runset.add_argument("--index", type=Path, help="Where to write the run-set index")
    runset.add_argument("--parallel", type=int, default=None)
    runset.add_argument("--content-dir", type=Path, default=Path("content"))
    convert = run.add_parser(
        "convert", help="Bring a bundle written before part 3 to the bundle contract's form"
    )
    convert.add_argument("bundle", type=Path)
    index = run.add_parser("index", help="Build a bundle's view index again, from its log")
    index.add_argument("bundle", type=Path)
    warm = run.add_parser(
        "warmup",
        help="Run a manifest from empty with no agents and keep a snapshot of how it ends",
    )
    warm.add_argument("manifest", help="The run manifest to warm up from, by name")
    warm.add_argument("--name", help="What to call the snapshot (default: the manifest's name)")
    warm.add_argument("--seed", type=int, help="Use this seed instead of the manifest's")
    warm.add_argument("--content-dir", type=Path, default=Path("content"))
    warm.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    warm.add_argument("--snapshots-dir", type=Path, default=None)


def add_population_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The ``population`` group (part 3, H69)."""
    group = sub.add_parser("population", help="Population tools").add_subparsers(dest="command")
    one = group.add_parser("sample", help="Patients a population would bring, with no hospital")
    one.add_argument("population")
    one.add_argument("--start", required=True, help="The calendar start, with a time zone")
    one.add_argument("--days", type=float, required=True)
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--bookings", action="append", default=[], help="<source>=<count>")
    one.add_argument("--overrides", type=Path, help="YAML: parameter or address -> value")
    one.add_argument("--out", type=Path, required=True)
    one.add_argument("--content-dir", type=Path, default=Path("content"))


def population_command(args: argparse.Namespace) -> int:
    import yaml

    from .population import sample, write_sample

    if args.command != "sample":
        print("usage: wardsim population sample …")
        return 2
    try:
        bookings = {}
        for item in args.bookings:
            source, _, count = item.partition("=")
            bookings[source] = int(count)
        overrides = yaml.safe_load(args.overrides.read_text()) if args.overrides else {}
        found = sample(
            args.content_dir,
            args.population,
            start=datetime.fromisoformat(args.start),
            days=args.days,
            seed=args.seed,
            bookings=bookings,
            overrides=overrides or {},
        )
    except (ValueError, KeyError) as exc:
        print(f"error: {exc}")
        return 2
    write_sample(found, args.out)
    print(json.dumps(found.identity.model_dump(by_alias=True), indent=2))
    return 0


def main_run(argv: list[str]) -> int:
    """The ``run`` group on its own: ``main_run(["warmup", "my-manifest"])``."""
    parser = argparse.ArgumentParser(prog="wardsim")
    add_run_commands(parser.add_subparsers(dest="group"))
    return run_command(parser.parse_args(["run", *argv]))


def run_command(args: argparse.Namespace) -> int:
    try:
        if args.command == "list":
            return _list(args.runs_dir)
        if args.command == "inspect":
            summary = RunBundle(args.bundle).summary()
            identity = args.bundle / "identity.json"
            if identity.exists():
                summary["identity"] = json.loads(identity.read_text())
            print(json.dumps(summary, indent=2))
            return 0
        if args.command == "diff":
            from .identity import same_run

            logs = diff_logs(RunBundle(args.a), RunBundle(args.b))
            result = {**same_run(args.a, args.b), "logs": logs}
            print(json.dumps(result, indent=2))
            return 0 if result["sameRun"] else 1
        if args.command == "start":
            return _start(args)
        if args.command == "set":
            return _set(args)
        if args.command == "convert":
            from .identity import convert

            print(json.dumps(convert(args.bundle), indent=2))
            return 0
        if args.command == "replay":
            from .replay import replay

            outcome = replay(args.bundle, args.content_dir, args.runs_dir)
            print(json.dumps(outcome.to_dict(), indent=2))
            return 0 if outcome.identical else 1
        if args.command == "warmup":
            return _warm_up(args)
        if args.command == "index":
            from wardsim_kernel.view import build as build_view

            print(json.dumps(build_view(args.bundle), indent=2))
            return 0
    except (BundleError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}")
        return 2
    print("usage: wardsim run {list,inspect,diff,replay,warmup,index,start,set,convert}")
    return 2


def _start(args: argparse.Namespace) -> int:
    import yaml
    from wardsim_contracts.run_set import Configuration, RunSet

    from .runner import run_one

    overrides = yaml.safe_load(args.overrides.read_text()) if args.overrides else {}
    spec = RunSet(
        manifest=args.manifest,
        seeds=(args.seed,),
        configuration=Configuration(
            file=args.configuration,
            hospital=args.hospital,
            population=args.population,
            behaviour=args.behaviour,
        ),
        overrides=overrides or {},
        warm_up=args.warm_up,
        length=args.length,
        start=args.start,
        attached=tuple(args.attach),
    )
    outcome = run_one(args.content_dir, spec, args.seed, args.out)
    print(outcome.model_dump_json(by_alias=True, indent=2))
    return 0


def _set(args: argparse.Namespace) -> int:
    from .runner import load_run_set, run_set

    spec = load_run_set(args.file)
    index_path = args.index or args.file.with_suffix(".index.json")
    index = run_set(
        args.content_dir, spec, args.runs_dir, index_path=index_path, parallel=args.parallel
    )
    print(index.model_dump_json(by_alias=True, indent=2))
    print(f"index: {index_path}")
    return 1 if any(r.status == "failed" for r in index.runs) else 0


def _warm_up(args: argparse.Namespace) -> int:
    from wardsim_content import ContentLibrary

    from .control import settings_from_manifest
    from .snapshots import SnapshotStore, calendar_end, snapshot_hash
    from .warmup import run_warm_up

    manifest = ContentLibrary(args.content_dir).run_manifest(args.manifest)
    settings = settings_from_manifest(args.content_dir, manifest, seed=args.seed)
    snapshot, bundle = run_warm_up(settings, runs_dir=args.runs_dir)
    store = SnapshotStore(args.snapshots_dir)
    name = args.name or manifest.run
    path = store.save(name, snapshot)
    print(
        json.dumps(
            {
                "snapshot": name,
                "path": str(path),
                "hash": snapshot_hash(snapshot),
                "seed": snapshot["seed"],
                "takenAt": calendar_end(snapshot).isoformat(),
                "bundle": str(bundle) if bundle else None,
            },
            indent=2,
        )
    )
    return 0


def _list(runs_dir: Path) -> int:
    if not runs_dir.is_dir():
        print(f"no runs directory at {runs_dir}")
        return 0
    found = sorted(p.parent for p in runs_dir.glob("*/manifest.json"))
    if not found:
        print(f"no run bundles in {runs_dir}")
    for path in found:
        prov = RunBundle(path).provenance
        print(f"{prov.run_id}  seed={prov.seed}  {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """The ``wardsim`` command: run bundles and content packages."""
    from wardsim_content.cli import add_content_commands, content_command, default_content_dir

    parser = argparse.ArgumentParser(prog="wardsim", description="WardSim command line")
    sub = parser.add_subparsers(dest="group")
    add_run_commands(sub)
    add_population_commands(sub)
    add_content_commands(sub)
    sub.add_parser("build", help="The simulator's build identity (part 3)")
    args = parser.parse_args(argv)
    if args.group == "build":
        from .build import build_identity

        print(build_identity())
        return 0
    if args.group == "run":
        return run_command(args)
    if args.group == "population":
        return population_command(args)
    if args.group == "content" and args.command == "verify-codes":
        from .codes import verify

        lines, missing = verify(args.content_dir or default_content_dir())
        print("\n".join(lines))
        print("ok" if not missing else f"{len(missing)} code(s) not found")
        return 0 if not missing else 1
    if args.group == "content" and args.command == "catalogue":
        from wardsim_world.catalogue import catalogue_markdown, conversation_catalogue

        from wardsim_content import ContentLibrary, PackageKind

        library = ContentLibrary(args.content_dir or default_content_dir())
        found = conversation_catalogue(library.package(PackageKind.HOSPITAL, args.hospital))
        print(json.dumps(found, indent=2) if args.json else catalogue_markdown(found), end="")
        return 0
    if args.group == "content":
        return content_command(args)
    parser.print_help()
    return 2
