# SPDX-License-Identifier: Apache-2.0
"""The judge's commands."""

from __future__ import annotations

import argparse
import json

from .judging import MEASURES, describe, judge_against_standard, write_judgement
from .measures import load_definitions
from .report import standard_report


def run(args: argparse.Namespace) -> int:
    from .cli import JudgeError

    definitions = load_definitions(args.measures or MEASURES)
    if args.command == "describe":
        print(json.dumps(describe(definitions).model_dump(mode="json", by_alias=True), indent=2))
        return 0
    if args.command == "standard":
        judgement = judge_against_standard(args.standard, args.bundles, definitions)
        write_judgement(judgement, args.out)
        report = args.report or args.out.with_suffix(".md")
        report.write_text(standard_report(judgement))
        return 0
    if args.command == "population":
        from .population import judge_population

        judgement = judge_population(args.standard, args.samples, definitions)
        write_judgement(judgement, args.out)
        if args.report:
            from .report import population_report

            args.report.write_text(population_report(judgement))
        return 0
    if args.command == "baseline":
        from .pairs import judge_pair

        thresholds = {}
        if args.thresholds is not None:
            import yaml

            thresholds = {
                str(k): float(v) for k, v in yaml.safe_load(args.thresholds.read_text()).items()
            }
        judgement, markers = judge_pair(args.baseline, args.run, definitions, thresholds)
        write_judgement(judgement, args.out)
        report = args.report or args.out.with_suffix(".md")
        from .report import baseline_report

        report.write_text(baseline_report(judgement))
        if args.markers is not None:
            # One file per test run, in the form the viewer reads (EMBEDDING.md).
            args.markers.mkdir(parents=True, exist_ok=True)
            for run_id, found in markers.items():
                (args.markers / f"{run_id}.json").write_text(
                    json.dumps({"markers": found["markers"]}, indent=2, sort_keys=True) + "\n"
                )
        return 0
    if args.command == "scenario-1":
        from .scenario1 import scenario_report

        found, text = scenario_report(args.baseline, args.run)
        args.out.write_text(json.dumps(found, indent=2, sort_keys=True) + "\n")
        (args.report or args.out.with_suffix(".md")).write_text(text)
        return 0
    raise JudgeError(f"'{args.command}' is not supported by this judge")
