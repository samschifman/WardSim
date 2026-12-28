# SPDX-License-Identifier: Apache-2.0
"""Reaching the simulator and a judge by command (rule 1).

Each command is a list of words from the specification, so another simulator build or another
judge is a change of data. A command is started in a session of its own and, on a time limit or
**on any exception** (an interrupt, say), ended with everything it started: part 3's calibrator
left its run sets going when stopped (``REVIEW_PART3.md`` §6), and the runner must not.
"""

from __future__ import annotations

import os
import signal
import subprocess
from pathlib import Path

from wardsim_contracts.judgement import JudgeDescription, Judgement
from wardsim_contracts.run_set import RunSet, RunSetIndex
from wardsim_contracts.scenario_judgement import ScenarioJudgement


class OutsideError(RuntimeError):
    """A command failed or went past its limit."""


class TimedOut(OutsideError):
    pass


def end_group(process: subprocess.Popen[str]) -> None:
    """End a process and every process in its session: TERM, then KILL."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except (ProcessLookupError, PermissionError):
            break
        try:
            process.communicate(timeout=10)
            break
        except subprocess.TimeoutExpired:
            continue


def run(
    command: list[str],
    *,
    cwd: Path | None = None,
    timeout: float | None = None,
    env: dict[str, str] | None = None,
) -> str:
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=cwd,
        env=env,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        end_group(process)
        raise TimedOut(f"`{' '.join(command[:4])} …` went past {timeout:.0f} s") from None
    except BaseException:
        end_group(process)
        raise
    if process.returncode != 0:
        lines = (stderr or stdout).strip().splitlines()
        raise OutsideError(
            f"`{' '.join(command[:4])} …` failed: {lines[-1] if lines else process.returncode}"
        )
    return stdout


class Simulator:
    """The simulator, by its command."""

    def __init__(self, argv: list[str], content: Path, runs_dir: Path, root: Path) -> None:
        self.argv = list(argv)
        self.content = content
        self.runs_dir = runs_dir
        self.root = root

    def build(self) -> str:
        return run([*self.argv, "build"], cwd=self.root).strip()

    def run_set(
        self,
        spec: RunSet,
        where: Path,
        *,
        limit: float | None = None,
        env: dict[str, str] | None = None,
        parallel: int | None = None,
    ) -> RunSetIndex:
        """Run a run set with nothing attached, headless; reuse what the simulator's cache
        holds (a baseline is reused by identity: plan §4.9). ``parallel`` is how many seeds at
        once, given to the command and never written into the run set, which is compared."""
        where.mkdir(parents=True, exist_ok=True)
        name = spec.name or "runs"
        file, index = where / f"{name}.json", where / f"{name}.index.json"
        file.write_text(spec.model_dump_json(by_alias=True, indent=2))
        # An index left by an earlier call must never pass for this one's (second review,
        # finding 9): it is removed first, so one that exists afterwards was written now.
        index.unlink(missing_ok=True)
        try:
            run(
                [
                    *self.argv,
                    "run",
                    "set",
                    str(file),
                    "--runs-dir",
                    str(self.runs_dir),
                    "--index",
                    str(index),
                    "--parallel",
                    str(parallel or spec.parallel),
                    "--content-dir",
                    str(self.content),
                ],
                cwd=self.root,
                timeout=limit,
                env={**os.environ, **(env or {})},
            )
        except TimedOut:
            raise
        except OutsideError:
            if not index.exists():
                raise
        return RunSetIndex.model_validate_json(index.read_text())


class Judge:
    """A judge, by its command."""

    def __init__(self, argv: list[str], root: Path) -> None:
        self.argv = list(argv)
        self.root = root

    def pair(
        self,
        baseline: Path,
        test: Path,
        out: Path,
        *,
        report: Path | None = None,
        markers: Path | None = None,
        thresholds: Path | None = None,
    ) -> Judgement:
        """Judge a pair of run-set indexes: ``wardsim-judge baseline``."""
        command = [
            *self.argv,
            "baseline",
            "--baseline",
            str(baseline),
            "--run",
            str(test),
            "--out",
            str(out),
        ]
        for flag, value in (
            ("--report", report),
            ("--markers", markers),
            ("--thresholds", thresholds),
        ):
            if value is not None:
                command += [flag, str(value)]
        run(command, cwd=self.root)
        return Judgement.model_validate_json(out.read_text())

    def describe(self) -> JudgeDescription:
        """What the judge supplies: ``<judge> describe``."""
        return JudgeDescription.model_validate_json(run([*self.argv, "describe"], cwd=self.root))

    def scenario(
        self, name: str, baseline: Path, test: Path, out: Path, *, report: Path | None = None
    ) -> ScenarioJudgement:
        """Judge a pair of run-set indexes on a scenario: ``wardsim-judge scenario`` (0.10.1)."""
        command = [
            *self.argv,
            "scenario",
            "--name",
            name,
            "--baseline",
            str(baseline),
            "--run",
            str(test),
            "--out",
            str(out),
        ]
        if report is not None:
            command += ["--report", str(report)]
        run(command, cwd=self.root)
        return ScenarioJudgement.model_validate_json(out.read_text())

    def standard(
        self, standard: Path, bundles: list[str], out: Path, *, report: Path | None = None
    ) -> Judgement:
        command = [*self.argv, "standard", "--standard", str(standard), "--out", str(out)]
        if report is not None:
            command += ["--report", str(report)]
        run([*command, *bundles], cwd=self.root)
        return Judgement.model_validate_json(out.read_text())
