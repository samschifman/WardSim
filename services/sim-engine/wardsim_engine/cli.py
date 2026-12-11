# SPDX-License-Identifier: Apache-2.0
"""``wardsim run`` — list, inspect and compare run bundles.

A run bundle is a folder (``wardsim_kernel.bundle``). These commands read bundles directly, so
they work on a bundle copied from another machine with no engine or database running.
"""

from __future__ import annotations

import argparse
import json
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
            print(json.dumps(RunBundle(args.bundle).summary(), indent=2))
            return 0
        if args.command == "diff":
            result = diff_logs(RunBundle(args.a), RunBundle(args.b))
            print(json.dumps(result, indent=2))
            return 0 if result["identical"] else 1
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
    print("usage: wardsim run {list,inspect,diff,replay,warmup,index}")
    return 2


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
    add_content_commands(sub)
    args = parser.parse_args(argv)
    if args.group == "run":
        return run_command(args)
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
