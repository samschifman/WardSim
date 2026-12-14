# SPDX-License-Identifier: Apache-2.0
"""The calibrator's commands: ``population``, ``hospital``, ``resume``, ``check``."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .cli import CalibrationError
from .spec import HospitalSpec, PopulationSpec, load_spec

RECORDS = Path("calibrator") / "calibrations"
WORK = Path("working") / "calibrations"


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.command in ("population", "hospital"):
        spec_path = Path(args.specification)
        spec = load_spec(spec_path)
        if spec.stage != args.command:
            raise CalibrationError(f"{spec_path} is a {spec.stage} specification")
        return calibrate(spec, spec_path, root, preflight_only=args.preflight_only)
    if args.command == "resume":
        record = root / RECORDS / args.name
        spec_path = record / "specification.yaml"
        if not spec_path.exists():
            raise CalibrationError(f"no calibration named '{args.name}' to resume")
        (record / "STOP").unlink(missing_ok=True)
        if args.add_budget:
            from .hospital import Ledger

            ledger = Ledger.open(record / "ledger.json")
            ledger.added_budget += int(args.add_budget)
            ledger.events.append(f"budget added: {args.add_budget} runs")
            ledger.save()
        return calibrate(load_spec(spec_path), spec_path, root, preflight_only=False)
    if args.command == "check":
        return check(root, args.name)
    raise CalibrationError(f"unknown command {args.command}")


def calibrate(
    spec: HospitalSpec | PopulationSpec, spec_path: Path, root: Path, *, preflight_only: bool
) -> int:
    record = root / RECORDS / spec.name
    work = root / WORK / spec.name
    record.mkdir(parents=True, exist_ok=True)
    if spec_path.resolve() != (record / "specification.yaml").resolve():
        shutil.copyfile(spec_path, record / "specification.yaml")
    if isinstance(spec, PopulationSpec):
        from .population import PopulationStage

        stage = PopulationStage(spec, root, record, work)
        if preflight_only:
            print(json.dumps(stage.preflight(), indent=2))
            return 0
        result = stage.run()
        print(json.dumps({"ending": result["ending"]}, indent=2))
        return 0
    from .finish import finish_hospital
    from .hospital import HospitalStage

    hospital = HospitalStage(spec, root, record, work)
    if preflight_only:
        print(json.dumps(hospital.preflight(), indent=2))
        return 0
    outcome = hospital.run()
    finish_hospital(hospital, outcome, record / "specification.yaml")
    print(
        json.dumps(
            {"ending": outcome["ending"].get("ending"), "why": outcome["ending"].get("why")},
            indent=2,
        )
    )
    return 0 if outcome["ending"].get("ending") != "interrupted" else 3


def check(root: Path, name: str) -> int:
    """Regenerate the calibration's packages from its provenance and compare them with the
    committed ones; and say whether the simulator build or the base has changed since."""
    from .outside import Simulator

    record = root / RECORDS / name
    provenance: dict[str, Any] = json.loads((record / "provenance.json").read_text())
    simulator = Simulator(list(provenance["simulator"]), root / "content", root / WORK / name, root)
    findings: dict[str, Any] = {"calibration": name, "match": True, "stale": []}
    if simulator.build() != provenance["identity"]["build"]:
        findings["stale"].append("the simulator build has changed")
    for kind, (package, digest) in sorted(provenance["identity"]["base"].items()):
        if simulator.package_hash(kind, package) != digest:
            findings["stale"].append(f"the base {kind} package '{package}' has changed")
    folders = {"hospital": "hospitals", "population": "populations", "behaviour": "behaviours"}
    for kind, package in sorted(provenance.get("written", {}).get("packages", {}).items()):
        moves = provenance["moves"][kind]
        base = provenance["writtenFrom"][kind]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / package
            simulator.extend(kind, base, package, moves, provenance["calibrated"], out)
            committed = root / "content" / folders[kind] / package
            for file in ("package.yaml", "parameters.yaml"):
                if (out / file).read_bytes() != (committed / file).read_bytes():
                    findings["match"] = False
                    findings.setdefault("differ", []).append(f"{folders[kind]}/{package}/{file}")
    print(json.dumps(findings, indent=2))
    return 0 if findings["match"] and not findings["stale"] else 1
