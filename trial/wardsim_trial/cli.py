# SPDX-License-Identifier: Apache-2.0
"""``wardsim-trial``: check | plan | run | resume | add-seeds | judge | report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .spec import SpecError, describe, load


class TrialError(RuntimeError):
    """A trial that cannot go on, with the reason."""


def _check(args: argparse.Namespace) -> int:
    try:
        loaded = load(Path(args.spec))
    except SpecError as exc:
        print("refused:", file=sys.stderr)
        for reason in exc.reasons:
            print(f"  - {reason}", file=sys.stderr)
        return 2
    print(describe(loaded))
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wardsim-trial", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="load and check a specification; run nothing")
    check.add_argument("spec")
    check.set_defaults(func=_check)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        code: int = args.func(args)
    except TrialError as exc:
        print(f"wardsim-trial: {exc}", file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
