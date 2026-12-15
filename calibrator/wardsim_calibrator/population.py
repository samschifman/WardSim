# SPDX-License-Identifier: Apache-2.0
"""Stage one — the population, with no simulation (part 3, §4.6; H69).

For most who-arrives figures the published number **is** the setting, so this stage is first a
check and only sometimes a fit:

1. *Preflight.* The judge supplies the who-arrives measures; every "what sets what" conversion is
   between units that agree; every value to fit has a range.
2. *Generate and judge* samples on the generating seeds.
3. *Set what is given*: where one setting determines a figure, the setting becomes the figure
   (times its conversion), inside its range, and the source is recorded.
4. *Fit what is not*: a pattern search over the fit values, each candidate the population with
   overrides by address, sampled and judged again; a group that keeps its sum moves together.
5. *Check* on seeds not used so far.

Outputs: a population package extending the base, named ``<population>-<standard>-arrivals``,
holding only what changed (or none, if nothing needed changing); the population result, always;
a report.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from wardsim_contracts.judgement import Judgement
from wardsim_contracts.population import PopulationResult

from .cli import CalibrationError
from .hospital import Ledger, Value, digest, folder_digest, move, tunable_listing, values_for
from .objective import Evaluation, evaluate
from .outside import Judge, Simulator
from .spec import PopulationSpec, draw_seeds, spec_digest

#: Conversions preflight accepts between a figure's unit and a setting's.
UNITS_AGREE = {
    ("share", "share"),
    ("per_day", "per_day"),
    ("per_year", "per_day"),
    ("percent", "share"),
    ("minutes", "minutes"),
    ("hours", "hours"),
    ("days", "days"),
    # A month's share of a year to its rate factor against the monthly mean: share x 365/days.
    ("share", "factor"),
}


class PopulationStage:
    def __init__(self, spec: PopulationSpec, root: Path, record: Path, work: Path) -> None:
        self.spec = spec
        self.root = Path(root)
        self.record = Path(record)
        self.work = Path(work)
        self.simulator = Simulator(
            list(spec.simulator), self.root / "content", self.work / "runs", self.root
        )
        self.judge = Judge(list(spec.judge), self.root)
        self.standard = (self.root / spec.standard).resolve()
        self.ledger = Ledger.open(self.record / "ledger.json")
        self.seeds = draw_seeds(
            spec.seed, {"generating": spec.generating, "checking": spec.checking}
        )

    def preflight(self) -> dict[str, Any]:
        spec = self.spec
        description = self.judge.describe()
        problems: list[str] = []
        for item in spec.sets_what:
            if (item.figure_unit, item.setting_unit) not in UNITS_AGREE:
                problems.append(
                    f"{item.figure} -> {item.address}: a {item.figure_unit} figure does not "
                    f"convert to a {item.setting_unit} setting"
                )
            if not item.address.startswith("population/"):
                problems.append(f"{item.address} is not a population setting")
        listing = tunable_listing(self._population_listing())
        for item in spec.sets_what:
            if item.address not in listing:
                problems.append(f"{item.address}: no such number is a parameter")
        fit, refused = values_for(list(spec.fit), listing, set())
        problems.extend(refused)
        if problems:
            raise CalibrationError("preflight refused:\n- " + "\n- ".join(problems))
        self.listing = listing
        self.fit = fit
        return {
            "seeds": {k: list(v) for k, v in self.seeds.items()},
            "setsWhat": [i.address for i in spec.sets_what],
            "fit": [v.address for v in fit],
            "judge": {"name": description.name, "version": description.version},
        }

    def _population_listing(self) -> list[dict[str, Any]]:
        """The population's own tunable numbers, as the simulator lists them."""
        return self.simulator.tunable(f"population:{self.spec.population}")

    # ------------------------------------------------------------- evaluating

    def judge_values(self, values: dict[str, float], seed_set: str) -> tuple[Evaluation, Judgement]:
        spec = self.spec
        seeds = self.seeds[seed_set]
        key = digest(
            {"values": {a: round(v, 9) for a, v in sorted(values.items())}, "set": seed_set}
        )
        paths = []
        for seed in seeds:
            out = self.work / "samples" / key[:12] / f"seed-{seed}.json"
            if not out.exists():
                self.simulator.sample(
                    spec.population, spec.start, spec.days, seed, spec.bookings, dict(values), out
                )
            paths.append(str(out))
        judgement = self.judge.population(
            self.standard, paths, self.work / "judgements" / f"{key[:12]}.json"
        )
        result = evaluate(judgement, spec.required, ())
        self.ledger.evaluations[key] = {
            **result.to_dict(),
            "values": values,
            "seedSet": seed_set,
            "judgement": judgement.identity,
        }
        self.ledger.save()
        return result, judgement

    # ----------------------------------------------------------------- the run

    def run(self) -> dict[str, Any]:
        plan = self.preflight()
        spec = self.spec
        before, judged_before = self.judge_values({}, "generating")
        figures = {m.figure_id: m for m in judged_before.measures if m.figure_id}
        given: dict[str, float] = {}
        notes: list[str] = []
        for item in spec.sets_what:
            m = figures.get(item.figure)
            row = self.listing[item.address]
            if m is None or m.figure is None:
                notes.append(f"{item.figure}: not in the standard; {item.address} left alone")
                continue
            target = m.figure * item.factor
            low, high = row["range"] if row.get("range") else (row["value"], row["value"])
            if not row.get("movable"):
                notes.append(
                    f"{item.address} may not move ({row.get('whyNot')}); the figure says {target:g}"
                )
                continue
            clipped = min(max(target, low), high)
            if clipped != target:
                notes.append(
                    f"{item.address}: the figure asks {target:g}, outside its range "
                    f"[{low:g}, {high:g}]; set to {clipped:g} — a gap, not a fit"
                )
            if abs(clipped - float(row["value"])) > 1e-9:
                given[item.address] = clipped
        values = dict(given)
        current, _ = self.judge_values(values, "generating")
        every = {v.address: v for v in self.fit}
        groups: dict[str, list[str]] = {}
        for v in self.fit:
            if v.group:
                groups.setdefault(v.group, []).append(v.address)
        full = {**{v.address: v.start for v in self.fit}, **values}
        steps = {v.address: 0.25 * (v.high - v.low) for v in self.fit}
        quiet = 0
        while self.fit and not current.all_inside and quiet < spec.stopping.rounds:
            improved = False
            for value in self.fit:
                for sign in (1.0, -1.0):
                    moved = move(
                        full,
                        value,
                        full[value.address] + sign * steps[value.address],
                        every,
                        groups,
                    )
                    if moved is None or moved == full:
                        continue
                    result, _ = self.judge_values(_changed(moved, self.fit, given), "generating")
                    if result.out is None and result.distance < current.distance - 1e-12:
                        improved = improved or (
                            current.distance - result.distance > spec.stopping.improvement
                        )
                        full, current = moved, result
                        break
            if not improved:
                quiet += 1
                steps = {a: s / 2 for a, s in steps.items()}
                if all(
                    s < spec.stopping.smallest_step * (v.high - v.low)
                    for v, s in zip(self.fit, steps.values(), strict=True)
                ):
                    break
            else:
                quiet = 0
        values = _changed(full, self.fit, given)
        check, judged = self.judge_values(values, "checking")
        if not values:
            ending = "unchanged"
        elif check.all_inside:
            ending = "fitted"
        elif check.out is None:
            ending = "partly-fitted"
        else:
            ending = "not-fitted"
        written = None
        standard_name = self.standard.name
        name = spec.writes or f"{spec.population}-{standard_name}-arrivals"
        movable = {a for a, r in self.listing.items() if r.get("movable")}
        frozen = tuple(sorted(movable - set(spec.held_back)))
        identity = digest(
            {
                "spec": spec_digest(spec),
                "standard": folder_digest(self.standard),
                "build": self.simulator.build(),
            }
        )
        if values and ending != "not-fitted":
            out = self.simulator.content_dir / "populations" / name
            calibrated = {"standard": standard_name, "calibration": spec.name, "digest": identity}
            if out.exists():
                marker = (out / "package.yaml").read_text()
                if "GENERATED by a calibration" not in marker:
                    raise CalibrationError(f"{out} was not written by a calibration")
                import shutil

                shutil.rmtree(out)
            self.simulator.extend("population", spec.population, name, values, calibrated, out)
            written = name
        population = written or spec.population
        handed = PopulationResult(
            population=population,
            package_hash=self.simulator.package_hash("population", population),
            overrides={},
            digest=identity,
            frozen=frozen,
            held_back=tuple(sorted(spec.held_back)),
            ending="unchanged" if not values else ending,
            written=written,
            standard=standard_name,
            calibration=spec.name,
        )
        (self.record / "population-result.json").write_text(
            handed.model_dump_json(by_alias=True, indent=2) + "\n"
        )
        (self.record / "report.md").write_text(
            population_report(spec, judged_before, judged, values, notes, handed)
        )
        (self.record / "provenance.json").write_text(
            json.dumps(
                {
                    "calibration": spec.name,
                    "identity": identity,
                    "plan": plan,
                    "given": given,
                    "values": values,
                    "notes": notes,
                    "ending": handed.ending,
                    "before": before.to_dict(),
                    "check": check.to_dict(),
                    "evaluations": self.ledger.evaluations,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        return {"ending": handed.ending, "written": written, "values": values, "notes": notes}


def _changed(full: dict[str, float], fit: list[Value], given: dict[str, float]) -> dict[str, float]:
    found = dict(given)
    for v in fit:
        if abs(full[v.address] - v.start) > 1e-12:
            found[v.address] = full[v.address]
    return {a: found[a] for a in sorted(found)}


def _num(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"{value:.4g}"


def population_report(
    spec: PopulationSpec,
    before: Judgement,
    after: Judgement,
    values: dict[str, float],
    notes: list[str],
    result: PopulationResult,
) -> str:
    after_by = {m.name: m for m in after.measures}
    lines = [
        f"# Population calibration `{spec.name}`",
        "",
        f"Ending: **{result.ending}**. Population to run on: `{result.population}`.",
        "",
        "| Figure | Generated before | After (checking seeds) | Figure | Band | Status |",
        "|---|---|---|---|---|---|",
    ]
    for m in before.measures:
        if m.figure_id is None:
            continue
        a = after_by.get(m.name)
        band = f"{m.band[0]:.4g}–{m.band[1]:.4g}" if m.band else "—"
        lines.append(
            f"| {m.description or m.name} | {_num(m.mean)} | "
            f"{_num(a.mean if a else None)} | {_num(m.figure)} | {band} | "
            f"{a.status if a else m.status} |"
        )
    lines += ["", "## Settings changed", ""]
    lines += [f"- `{a}` → {v:g}" for a, v in values.items()] or ["- none"]
    lines += ["", "## Notes", ""] + ([f"- {n}" for n in notes] or ["- none"])
    lines += [
        "",
        f"Frozen for the hospital stage: {len(result.frozen)} addresses; held back: "
        + (", ".join(f"`{a}`" for a in result.held_back) or "none")
        + ".",
    ]
    return "\n".join(lines) + "\n"
