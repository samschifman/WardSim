# SPDX-License-Identifier: Apache-2.0
"""Ending a hospital calibration: the identity, the configuration if there is one, the record."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_contracts.judgement import Judgement

from .hospital import HospitalStage, calibration_identity, folder_digest
from .writing import write_configuration, write_record


def finish_hospital(stage: HospitalStage, outcome: dict[str, Any], spec_path: Path) -> None:
    spec = stage.spec
    build = stage.simulator.build()
    base = {
        "hospital": (spec.hospital, stage.simulator.package_hash("hospital", spec.hospital)),
        "population": (stage.population.population, stage.population.package_hash),
        "behaviour": (spec.behaviour, stage.simulator.package_hash("behaviour", spec.behaviour)),
    }
    judge: dict[str, Any] = stage.plan["judge"]  # type: ignore[assignment]
    standard_digest = folder_digest(stage.standard)
    identity = calibration_identity(
        spec, build, {k: v[1] for k, v in base.items()}, judge, standard_digest
    )
    ending = outcome["ending"]
    standard_name = stage.standard.name
    calibrated = {"standard": standard_name, "calibration": spec.name, "digest": identity}
    written: dict[str, Any] = {}
    start = stage.start_values()
    if ending.get("ending") in ("fitted", "partly-fitted"):
        written = write_configuration(
            spec,
            stage.simulator,
            stage.population.population,
            ending["values"],
            start,
            calibrated,
            standard_name,
        )
    from .writing import moves_by_kind

    moves = moves_by_kind(ending.get("values", {}), start)
    provenance = {
        "calibration": spec.name,
        "identity": {
            "digest": identity,
            "build": build,
            "base": base,
            "judge": judge,
            "standard": {"name": standard_name, "digest": standard_digest},
            "calibrator": __import__("wardsim_calibrator").__version__,
        },
        "simulator": list(spec.simulator),
        "ending": ending,
        "plan": outcome["plan"],
        "screening": outcome["screening"],
        "tuned": outcome["tuned"],
        "outOfReach": outcome.get("outOfReach", []),
        "history": outcome["history"],
        "cost": {
            "runs": outcome["runsUsed"],
            "searchRuns": outcome["searchRuns"],
            "evaluations": len(stage.ledger.evaluations),
            "budgetAdded": stage.ledger.added_budget,
        },
        "candidates": stage.ledger.evaluations,
        "written": written,
        "writtenFrom": {
            "hospital": spec.hospital,
            "behaviour": spec.behaviour,
            "population": stage.population.population,
        },
        "moves": moves,
        "calibrated": calibrated,
    }
    final = _final_judgement(stage, ending)
    write_record(
        stage.record,
        spec_path,
        provenance,
        report(stage, outcome, final, identity),
        unreached(stage, ending, final),
    )


def _final_judgement(stage: HospitalStage, ending: dict[str, Any]) -> Judgement | None:
    short = ending.get("candidate")
    if not short:
        return None
    path = stage.work / "judgements" / f"{short}-final.json"
    return Judgement.model_validate_json(path.read_text()) if path.exists() else None


def _line(name: str, e: dict[str, Any] | None) -> str:
    if not e:
        return f"| {name} | — | — |"
    return f"| {name} | {e['distance']:.4g} | {'out: ' + e['out'] if e['out'] else 'in'} |"


def report(
    stage: HospitalStage, outcome: dict[str, Any], final: Judgement | None, identity: str
) -> str:
    spec = stage.spec
    ending = outcome["ending"]
    required = [t.figure for t in spec.required]
    met = 0
    if final is not None:
        by_figure = {m.figure_id: m for m in final.measures if m.figure_id}
        met = sum(
            1
            for f in required
            if (m := by_figure.get(f)) is not None
            and m.status == "compared"
            and m.outside_band == 0
        )
    coverage = final.coverage if final is not None else {}
    lines = [
        f"# Calibration `{spec.name}`",
        "",
        f"**{met} of {len(required)} required targets met** on the final seeds; the standard "
        f"has figures for {coverage.get('measuresWithFigure', '—')} of the "
        f"{coverage.get('measures', '—')} measures reported.",
        "",
        f"Ending: **{ending.get('ending')}**"
        + (f" — {ending['why']}." if ending.get("why") else "."),
        f"Identity `{identity[:16]}`. Seeds: tuning {list(stage.seeds['tuning'])}, validation "
        f"{list(stage.seeds['validation'])}, final {list(stage.seeds['final'])}.",
        "",
        "| Seeds | Distance | Candidate |",
        "|---|---|---|",
        _line("tuning", ending.get("tuning")),
        _line("validation", ending.get("validation")),
        _line("final", ending.get("final")),
        *(
            [
                "",
                "The tuning and validation distances leave out the figures out of reach; the "
                "final one counts every required figure.",
            ]
            if outcome.get("outOfReach")
            else []
        ),
        "",
        "## Tuned",
        "",
        "| Address | From | To | Screening |",
        "|---|---|---|---|",
    ]
    start = stage.start_values()
    values = ending.get("values", {})
    for address in outcome["tuned"]:
        found = outcome["screening"].get(address, {})
        lines.append(
            f"| `{address}` | {start[address]:g} | {values.get(address, start[address]):g}"
            f" | {found.get('class')} ({found.get('effect')}) |"
        )
    left = [a for a in outcome["screening"] if a not in outcome["tuned"] and not a.startswith("(")]
    if left:
        lines += [
            "",
            "Screened and left alone: "
            + ", ".join(f"`{a}` ({outcome['screening'][a]['class']})" for a in left)
            + ".",
        ]
    noise = outcome["screening"].get("(noise)")
    if noise:
        lines += [
            "",
            "An effect is a move past the seeds' own spread (decision 346): "
            + ", ".join(f"{f} {t:.4g}" for f, t in sorted(noise["threshold"].items()))
            + ".",
        ]
    if outcome.get("outOfReach"):
        lines += [
            "",
            "Out of reach (decision 347): no screened setting moved "
            + ", ".join(f"`{f}`" for f in outcome["outOfReach"])
            + " toward its band, so the search left it out of its distance; the ending is"
            " judged on every required figure.",
        ]
    lines += [
        "",
        f"Tuned {len(outcome['tuned'])} values against {len(required)} required targets.",
        "",
        "## Cost",
        "",
        f"{outcome['runsUsed']} runs ({outcome['searchRuns']} in the search), "
        f"{len(stage.ledger.evaluations)} evaluations; the most it could cost was "
        f"{outcome['plan']['most']} runs.",
        "",
    ]
    if final is not None:
        lines += ["## Final seeds, every outcome and guard", ""]
        lines += ["| Measure | Role | Status | Mean | Figure | Band |", "|---|---|---|---|---|---|"]
        for m in final.measures:
            band = f"{m.band[0]:g}–{m.band[1]:g}" if m.band else "—"
            mean = f"{m.mean:.4g}" if m.mean is not None else "—"
            figure = f"{m.figure:g}" if m.figure is not None else "—"
            lines.append(
                f"| {m.description or m.name} | {m.role} | {m.status} | {mean} | "
                f"{figure} | {band} |"
            )
    return "\n".join(lines) + "\n"


def unreached(stage: HospitalStage, ending: dict[str, Any], final: Judgement | None) -> str:
    lines = [f"# What `{stage.spec.name}` did not reach", ""]
    if final is None:
        lines.append(f"No final judgement: the calibration ended {ending.get('ending')}.")
        return "\n".join(lines) + "\n"
    values = ending.get("values", {})
    at_bound = [
        v.address
        for v in stage.values
        if v.address in values
        and (abs(values[v.address] - v.low) < 1e-9 or abs(values[v.address] - v.high) < 1e-9)
    ]
    outside = [m for m in final.measures if m.status == "compared" and (m.outside_band or 0) > 0]
    not_compared = [m for m in final.measures if m.status not in ("compared", "no_figure")]
    lines += [
        "## Outside their band on the final seeds",
        "",
        "| Measure | Mean | Band |",
        "|---|---|---|",
    ]
    for m in outside:
        lines.append(
            f"| {m.description or m.name} | {m.mean:.4g} | {m.band[0]:g}–{m.band[1]:g} |"
            if m.band and m.mean is not None
            else f"| {m.name} | — | — |"
        )
    lines += ["", "## Settings at a bound", ""]
    lines += [f"- `{a}`" for a in at_bound] or ["- none"]
    lines += ["", "## Not compared, and why", "", "| Measure | Status | Why |", "|---|---|---|"]
    lines += [f"| {m.description or m.name} | {m.status} | {m.reason} |" for m in not_compared]
    return "\n".join(lines) + "\n"
