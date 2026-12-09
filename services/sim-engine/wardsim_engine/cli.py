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
    except BundleError as exc:
        print(f"error: {exc}")
        return 2
    print("usage: wardsim run {list,inspect,diff}")
    return 2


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
