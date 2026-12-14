# SPDX-License-Identifier: Apache-2.0
"""A second judge (part 3, H70): a small program written against the contracts only, sharing no
code with ``wardsim_judge``. It supports ``describe`` and ``standard``, and reads the stand-in
simulator's runs (``fake.json``), with measures of its own. ``SECOND_JUDGE_EXTRA=1`` makes it
report one more measure, for which the standard has no figure.
"""

from __future__ import annotations

import hashlib
import json
import os
import statistics
import sys
from pathlib import Path

from wardsim_contracts.judgement import (
    DescribedMeasure,
    Judged,
    JudgeDescription,
    JudgeIdentity,
    Judgement,
    MeasureJudgement,
    Reference,
)
from wardsim_contracts.standard import MeasureSpec, differing_fields, load_standard

SPECS = {
    "m1": {"form": "rate", "start": "event:one", "statistic": "rate", "unit": "per_day"},
    "m2": {"form": "rate", "start": "event:two", "statistic": "rate", "unit": "per_day"},
    "g": {"form": "rate", "start": "event:guard", "statistic": "rate", "unit": "per_day"},
    "s": {"form": "rate", "start": "event:share", "statistic": "rate", "unit": "per_day"},
}
if os.environ.get("SECOND_JUDGE_EXTRA"):
    SPECS["extra"] = {
        "form": "rate",
        "start": "event:extra",
        "statistic": "rate",
        "unit": "per_day",
    }
ROLES = {"g": "guard"}


def describe() -> JudgeDescription:
    return JudgeDescription(
        name="second-judge",
        version="1",
        measures_digest=hashlib.sha256(json.dumps(SPECS, sort_keys=True).encode()).hexdigest(),
        commands=("describe", "standard"),
        measures=tuple(
            DescribedMeasure(
                name=n,
                description=n,
                spec=MeasureSpec.model_validate(s),
                role=ROLES.get(n, "outcome"),
            )
            for n, s in SPECS.items()
        ),
    )


def standard(folder: Path, out: Path, bundles: list[str]) -> int:
    std = load_standard(folder)
    runs = [json.loads((Path(b) / "fake.json").read_text()) for b in bundles]
    figures = {f.id: f for _, f in std.figures()}
    entries = []
    used = set()
    for fid, figure in figures.items():
        name = next(
            (
                n
                for n, s in SPECS.items()
                if not differing_fields(MeasureSpec.model_validate(s), figure.measure)
            ),
            None,
        )
        if name is None:
            entries.append(
                MeasureJudgement(
                    name=fid, status="not_comparable", figure_id=fid, reason="no measure matches"
                )
            )
            continue
        used.add(name)
        values = {str(r["seed"]): r["measures"].get(name, 0.0) for r in runs}
        cases = {str(r["seed"]): int(r["measures"]["cases"]) for r in runs}
        mean = statistics.fmean(values.values())
        low, high = figure.band
        outside = max(low - mean, 0.0, mean - high) / (high - low)
        status = "too_few" if min(cases.values()) < figure.fewest_cases else "compared"
        entries.append(
            MeasureJudgement(
                name=name,
                role=figure.role,
                status=status,
                by_seed=values,
                cases=cases,
                mean=mean,
                figure_id=fid,
                figure=figure.figure,
                band=figure.band,
                difference=mean - figure.figure,
                outside_band=outside if status == "compared" else None,
            )
        )
    for name in SPECS:
        if name not in used:
            values = {str(r["seed"]): r["measures"].get(name, 0.0) for r in runs}
            entries.append(
                MeasureJudgement(
                    name=name,
                    role=ROLES.get(name, "outcome"),
                    status="no_figure",
                    by_seed=values,
                    mean=statistics.fmean(values.values()),
                )
            )
    judged = tuple(Judged(role="run", seed=r["seed"], digest=f"{r['seed']}") for r in runs)
    d = describe()
    identity = JudgeIdentity(name=d.name, version=d.version, measures_digest=d.measures_digest)
    judgement = Judgement(
        judge=identity,
        reference=Reference(kind="standard", standard=std.standard),
        judged=judged,
        identity="x",
        coverage={"measures": len(SPECS), "measuresWithFigure": len(used), "figures": len(figures)},
        measures=tuple(entries),
    )
    out.write_text(judgement.model_dump_json(by_alias=True))
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["describe"]:
        print(describe().model_dump_json(by_alias=True))
        return 0
    if argv[:1] == ["standard"]:
        folder = Path(argv[argv.index("--standard") + 1])
        out = Path(argv[argv.index("--out") + 1])
        rest = [
            a
            for i, a in enumerate(argv[1:], 1)
            if argv[i - 1] not in ("--standard", "--out") and not a.startswith("--")
        ]
        return standard(folder, out, rest)
    print(f"second judge: '{argv[:1]}' is not supported", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
