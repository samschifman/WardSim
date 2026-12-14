# SPDX-License-Identifier: Apache-2.0
"""Reaching the simulator and a judge, by command only (part 3, rule 2).

The calibrator imports no part of the simulator and no judge. It writes run sets and reads
run-set indexes, judgements and judge descriptions: the contracts. Each command is a list of words
from the specification, so another simulator build or another judge is a change of data.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from wardsim_contracts.judgement import JudgeDescription, Judgement
from wardsim_contracts.population import PopulationSample
from wardsim_contracts.run_set import RunSet, RunSetIndex

from .cli import CalibrationError


def _run(command: list[str], *, cwd: Path | None = None) -> str:
    done = subprocess.run(command, capture_output=True, text=True, cwd=cwd, check=False)
    if done.returncode != 0:
        reason = (done.stderr or done.stdout).strip().splitlines()
        raise CalibrationError(
            f"`{' '.join(command[:4])} …` failed: {reason[-1] if reason else done.returncode}"
        )
    return done.stdout


class Simulator:
    """The simulator's commands: run sets, tunable values, samples, packages."""

    def __init__(self, command: list[str], content_dir: Path, runs_dir: Path, root: Path) -> None:
        self.command = list(command)
        self.content_dir = Path(content_dir)
        self.runs_dir = Path(runs_dir)
        self.root = Path(root)

    def run_set(self, spec: RunSet, where: Path, parallel: int) -> RunSetIndex:
        where.mkdir(parents=True, exist_ok=True)
        file = where / f"{spec.name or 'runs'}.json"
        file.write_text(spec.model_dump_json(by_alias=True, indent=2))
        index = where / f"{spec.name or 'runs'}.index.json"
        try:
            _run(
                [
                    *self.command,
                    "run",
                    "set",
                    str(file),
                    "--runs-dir",
                    str(self.runs_dir),
                    "--index",
                    str(index),
                    "--parallel",
                    str(parallel),
                    "--content-dir",
                    str(self.content_dir),
                ],
                cwd=self.root,
            )
        except CalibrationError:
            if not index.exists():
                raise
        return RunSetIndex.model_validate_json(index.read_text())

    def tunable(self, configuration: str) -> list[dict[str, Any]]:
        out = _run(
            [
                *self.command,
                "content",
                "--content-dir",
                str(self.content_dir),
                "tunable",
                configuration,
                "--json",
            ],
            cwd=self.root,
        )
        found: list[dict[str, Any]] = json.loads(out)
        return found

    def sample(
        self,
        population: str,
        start: str,
        days: float,
        seed: int,
        bookings: dict[str, int],
        overrides: dict[str, Any],
        out: Path,
    ) -> PopulationSample:
        out.parent.mkdir(parents=True, exist_ok=True)
        command = [
            *self.command,
            "population",
            "sample",
            population,
            "--start",
            start,
            "--days",
            str(days),
            "--seed",
            str(seed),
            "--out",
            str(out),
            "--content-dir",
            str(self.content_dir),
        ]
        for source, count in sorted(bookings.items()):
            command += ["--bookings", f"{source}={count}"]
        if overrides:
            file = out.with_suffix(".overrides.json")
            file.write_text(json.dumps(overrides, sort_keys=True))
            command += ["--overrides", str(file)]
        _run(command, cwd=self.root)
        return PopulationSample.model_validate_json(out.read_text())

    def extend(
        self,
        kind: str,
        base: str,
        new: str,
        moves: dict[str, float],
        calibrated: dict[str, str],
        out: Path,
    ) -> dict[str, Any]:
        moves_file = out.parent / f".{new}.moves.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        moves_file.write_text(json.dumps(moves, sort_keys=True))
        try:
            text = _run(
                [
                    *self.command,
                    "content",
                    "--content-dir",
                    str(self.content_dir),
                    "extend",
                    kind,
                    base,
                    new,
                    "--moves",
                    str(moves_file),
                    "--standard",
                    calibrated["standard"],
                    "--calibration",
                    calibrated["calibration"],
                    "--digest",
                    calibrated["digest"],
                    "--out",
                    str(out),
                ],
                cwd=self.root,
            )
        finally:
            moves_file.unlink(missing_ok=True)
        found: dict[str, Any] = json.loads(text)
        return found

    def package_hash(self, kind: str, package: str) -> str:
        text = _run(
            [
                *self.command,
                "content",
                "--content-dir",
                str(self.content_dir),
                "describe",
                kind,
                package,
            ],
            cwd=self.root,
        )
        data: dict[str, Any] = json.loads(text)
        return str(data.get("hash", ""))

    def build(self) -> str:
        return _run([*self.command, "build"], cwd=self.root).strip()


class Judge:
    """A judge, by its command."""

    def __init__(self, command: list[str], root: Path) -> None:
        self.command = list(command)
        self.root = Path(root)

    def describe(self) -> JudgeDescription:
        return JudgeDescription.model_validate_json(
            _run([*self.command, "describe"], cwd=self.root)
        )

    def standard(self, standard: Path, bundles: list[str], out: Path) -> Judgement:
        out.parent.mkdir(parents=True, exist_ok=True)
        _run(
            [*self.command, "standard", "--standard", str(standard), "--out", str(out), *bundles],
            cwd=self.root,
        )
        return Judgement.model_validate_json(out.read_text())

    def population(self, standard: Path, samples: list[str], out: Path) -> Judgement:
        out.parent.mkdir(parents=True, exist_ok=True)
        _run(
            [*self.command, "population", "--standard", str(standard), "--out", str(out), *samples],
            cwd=self.root,
        )
        return Judgement.model_validate_json(out.read_text())
