# SPDX-License-Identifier: Apache-2.0
"""``wardsim-judge``: the judge command (part 3, §4.2).

    wardsim-judge describe
    wardsim-judge population --standard <dir> --out <file> <samples…>
    wardsim-judge standard   --standard <dir> --out <file> <bundles…>
    wardsim-judge baseline   --baseline <run-set index> --run <run-set index> --out <file>
    wardsim-judge scenario   --name <scenario> --baseline <index> [--run <index>] --out <file>
    wardsim-judge scenario-1 --baseline <index> [--run <index>] --out <file>

Each writes a judgement and exits non-zero with a message when it cannot.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from wardsim_contracts.bundle import BundleFormatError


class JudgeError(Exception):
    """Something the judge cannot judge, with the reason."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wardsim-judge", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--measures", type=Path, default=None, help="A folder of measure definitions to use"
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("describe", help="What this judge supplies, machine-readable")
    population = sub.add_parser("population", help="Judge population samples against a standard")
    population.add_argument("--standard", type=Path, required=True)
    population.add_argument("--out", type=Path, required=True)
    population.add_argument("--report", type=Path, default=None)
    population.add_argument("samples", type=Path, nargs="+")
    standard = sub.add_parser("standard", help="Judge run bundles against a standard")
    standard.add_argument("--standard", type=Path, required=True)
    standard.add_argument("--out", type=Path, required=True)
    standard.add_argument("--report", type=Path, default=None)
    standard.add_argument("bundles", type=Path, nargs="+")
    baseline = sub.add_parser("baseline", help="Judge a pair of run sets against each other")
    baseline.add_argument("--baseline", type=Path, required=True)
    baseline.add_argument("--run", type=Path, required=True)
    baseline.add_argument("--out", type=Path, required=True)
    baseline.add_argument("--report", type=Path, default=None)
    baseline.add_argument(
        "--markers", type=Path, default=None, help="A folder: one markers file per test run"
    )
    baseline.add_argument(
        "--thresholds", type=Path, default=None, help="YAML: measure -> a running count to mark"
    )
    general = sub.add_parser(
        "scenario",
        help="A scenario's measures, with their cases: one run set, or a pair (0.10.1)",
    )
    general.add_argument("--name", required=True, help="A scenario 'describe' lists")
    scenario = sub.add_parser(
        "scenario-1", help="The same as 'scenario --name scenario-1' (part 5)"
    )
    for each in (general, scenario):
        each.add_argument("--baseline", type=Path, required=True)
        each.add_argument("--run", type=Path, default=None)
        each.add_argument("--out", type=Path, required=True)
        each.add_argument("--report", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        from . import commands

        if args.command is None:
            build_parser().print_help()
            return 2
        return commands.run(args)
    except (JudgeError, BundleFormatError, ValueError, FileNotFoundError) as exc:
        print(f"wardsim-judge: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
