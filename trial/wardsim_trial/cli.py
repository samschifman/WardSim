# SPDX-License-Identifier: Apache-2.0
"""``wardsim-trial``: check | plan | run | resume | add-seeds | judge | report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .spec import SpecError, describe, load


class TrialError(RuntimeError):
    """A trial that cannot go on, with the reason."""


def _check(args: argparse.Namespace) -> int:
    try:
        loaded = load(Path(args.spec))
        if loaded.spec.scenarios:
            # Scenarios are the judge's to name: it is asked which it has (0.10.1).
            from .outside import Judge, OutsideError
            from .spec import scenarios_refused
            from .trial import DEFAULT_JUDGE

            spec = loaded.spec
            judge = Judge(list(spec.judge.argv) if spec.judge else list(DEFAULT_JUDGE), loaded.root)
            try:
                judged: Any = judge.describe()
            except (OutsideError, ValueError) as exc:
                judged = str(exc)
            problems = scenarios_refused(loaded, judged)
            if problems:
                raise SpecError(problems)
    except SpecError as exc:
        print("refused:", file=sys.stderr)
        for reason in exc.reasons:
            print(f"  - {reason}", file=sys.stderr)
        return 2
    print(describe(loaded))
    return 0


def _trial(args: argparse.Namespace) -> Any:
    from .trial import Trial

    try:
        loaded = load(Path(args.spec))
    except SpecError as exc:
        raise TrialError("; ".join(exc.reasons)) from None
    return Trial(loaded, viewer=bool(getattr(args, "viewer", False)))


def _plan(args: argparse.Namespace) -> int:
    trial = _trial(args)
    trial.write_specification()
    trial.baselines()
    plan = trial.plan()
    todo = [r for r in plan["testRuns"] if not r["done"]]
    print(
        f"{len(plan['testRuns'])} test runs ({len(todo)} to do); baselines: "
        f"{', '.join(plan['baselineArms']) or 'none'}"
    )
    limits = plan["limits"]
    print(
        f"each test run's wall-clock limit: {limits['runWallSeconds']:.0f} s "
        f"({limits['runWallSecondsFrom']}); the trial's: {limits['trialWallSeconds']:.0f} s"
    )
    print(json.dumps(plan["estimate"], indent=2))
    return 0


def _said(trial: Any, result: str) -> str:
    """The result, and the report only if there is one (WardLab item 21)."""
    path = trial.record / "report.md"
    return f"{trial.spec.name}: {result}" + (f"; the report is {path}" if path.exists() else "")


def _run(args: argparse.Namespace) -> int:
    from .trial import TrialError as RunError

    trial = _trial(args)
    if not args.yes and sys.stdin.isatty():
        plan = trial.plan()
        todo = sum(1 for r in plan["testRuns"] if not r["done"])
        answer = input(f"{todo} test runs to make on the stack. Go on? [y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            return 1
    try:
        result = trial.run()
    except RunError as exc:
        raise TrialError(str(exc)) from None
    print(_said(trial, result))
    return 0 if result in ("judged", "stopped") else 3


def _add_seeds(args: argparse.Namespace) -> int:
    from .trial import TrialError as RunError

    trial = _trial(args)
    try:
        result = trial.add_seeds(tuple(int(s) for s in args.seeds))
    except RunError as exc:
        raise TrialError(str(exc)) from None
    print(_said(trial, result))
    return 0 if result in ("judged", "stopped") else 3


def _judge(args: argparse.Namespace) -> int:
    trial = _trial(args)
    result = trial.judge_and_report()
    print(_said(trial, result))
    return 0 if result == "judged" else 3


def _report(args: argparse.Namespace) -> int:
    trial = _trial(args)
    path = trial.record / "report.md"
    if not path.exists():
        raise TrialError("no report yet: run or judge the trial first")
    print(path.read_text())
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wardsim-trial", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="load and check a specification; run nothing")
    check.add_argument("spec")
    check.set_defaults(func=_check)
    plan = sub.add_parser("plan", help="run the baselines and say what is left, with a floor")
    plan.add_argument("spec")
    plan.set_defaults(func=_plan)
    for name, text in (
        ("run", "run every test run not yet done, judge, report"),
        ("resume", "continue from the ledger: nothing finished is run again"),
    ):
        command = sub.add_parser(name, help=text)
        command.add_argument("spec")
        command.add_argument("--yes", action="store_true", help="do not ask before running")
        command.add_argument(
            "--viewer", action="store_true", help="start the viewer beside the stack"
        )
        command.set_defaults(func=_run)
    add = sub.add_parser("add-seeds", help="run only the new seeds, on every arm; judge again")
    add.add_argument("spec")
    add.add_argument("seeds", nargs="+")
    add.set_defaults(func=_add_seeds)
    judge = sub.add_parser(
        "judge", help="judge the pairs again from the ledger and write the report"
    )
    judge.add_argument("spec")
    judge.set_defaults(func=_judge)
    report = sub.add_parser("report", help="print the report")
    report.add_argument("spec")
    report.set_defaults(func=_report)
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
