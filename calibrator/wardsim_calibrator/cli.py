# SPDX-License-Identifier: Apache-2.0
"""``wardsim-calibrate``: the two stages, and what comes after.

wardsim-calibrate population <specification>
wardsim-calibrate hospital   <specification>
wardsim-calibrate resume     <name> [--add-budget <runs>]
wardsim-calibrate check      <name>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


class CalibrationError(Exception):
    """A specification or a step the calibrator refuses, with the reason."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wardsim-calibrate", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")
    for name in ("population", "hospital"):
        stage = sub.add_parser(name, help=f"Calibrate the {name}")
        stage.add_argument("specification", type=Path)
        stage.add_argument("--root", type=Path, default=Path("."))
        stage.add_argument("--preflight-only", action="store_true")
    resume = sub.add_parser("resume", help="Continue a stopped or interrupted calibration")
    resume.add_argument("name")
    resume.add_argument("--add-budget", type=int, default=0)
    resume.add_argument("--root", type=Path, default=Path("."))
    check = sub.add_parser("check", help="Regenerate a calibration's packages and compare")
    check.add_argument("name")
    check.add_argument("--root", type=Path, default=Path("."))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command is None:
        build_parser().print_help()
        return 2
    try:
        from . import commands

        return commands.run(args)
    except (CalibrationError, ValueError, FileNotFoundError) as exc:
        print(f"wardsim-calibrate: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
