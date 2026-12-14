# SPDX-License-Identifier: Apache-2.0
"""Stage two — the hospital (part 3, §4.6; H70).

With the population fixed by stage one: preflight, starting point, screening, search,
validation, final check, and the ending. The run sets go to the simulator and the judgements come
from the judge named in the specification, both by command.

**Deterministic and resumable.** The calibration is a fixed procedure given its specification and
seed. Every evaluation — a candidate on a set of seeds — is kept in a ledger by the candidate's
digest; running again replays the procedure and takes what the ledger has, so nothing is run
twice, and a calibration stopped (by the operator, or because the search's share of the budget ran
out) and resumed reaches the same result as one run straight through.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from wardsim_contracts.judgement import Judgement
from wardsim_contracts.population import PopulationResult
from wardsim_contracts.run_set import Configuration, RunSet

from . import __version__
from .cli import CalibrationError
from .objective import Evaluation, evaluate, rank_key
from .outside import Judge, Simulator
from .spec import HospitalSpec, draw_seeds, spec_digest


class Interrupted(Exception):
    """The calibration stopped before an ending: by the operator, or out of budget."""

    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def digest(data: Any) -> str:
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def folder_digest(folder: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file():
            h.update(path.relative_to(folder).as_posix().encode())
            h.update(path.read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------ the values


@dataclass(frozen=True)
class Value:
    """A number the search may move: from the simulator's own listing of tunable values."""

    address: str
    start: float
    low: float
    high: float
    count: bool
    #: A constraint group this value is in (a share table that keeps its sum), if any.
    group: str | None


def tunable_listing(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(r["address"]): r for r in rows}


def values_for(
    spec_rows: list[Any], listing: dict[str, dict[str, Any]], frozen: set[str]
) -> tuple[list[Value], list[str]]:
    """The shortlist as values the search may move, and the reasons any is refused."""
    found: list[Value] = []
    refused: list[str] = []
    for item in spec_rows:
        row = listing.get(item.address)
        if row is None:
            refused.append(f"{item.address}: no such number is a parameter of the configuration")
            continue
        if item.address in frozen:
            refused.append(f"{item.address}: the population stage settled it (frozen)")
            continue
        if not row.get("movable"):
            refused.append(f"{item.address}: may not move ({row.get('whyNot')})")
            continue
        low, high = row["range"]
        if item.low is not None:
            low = max(low, item.low)
        if item.high is not None:
            high = min(high, item.high)
        groups = [c for c in row.get("constraints", []) if c.startswith("sum:")]
        found.append(
            Value(
                address=item.address,
                start=float(row["value"]),
                low=float(low),
                high=float(high),
                count=row.get("type") == "count",
                group=groups[0] if groups else None,
            )
        )
    return found, refused


def move(
    values: dict[str, float],
    what: Value,
    to: float,
    every: dict[str, Value],
    group_members: dict[str, list[str]],
) -> dict[str, float] | None:
    """``values`` with ``what`` moved to ``to``; if it is in a group that keeps its sum, the
    group's other movable members are rebalanced in proportion, inside their own bounds. ``None``
    if no such move is feasible."""
    to = min(max(to, what.low), what.high)
    if what.count:
        to = float(round(to))
    new = dict(values)
    delta = to - values[what.address]
    new[what.address] = to
    if what.group is None or delta == 0.0:
        return new
    others = [a for a in group_members.get(what.group, []) if a != what.address]
    if not others:
        return None
    weights = {a: values[a] for a in others}
    total = sum(weights.values())
    if total <= 0:
        return None
    for a in others:
        new[a] = values[a] - delta * weights[a] / total
        if not every[a].low - 1e-12 <= new[a] <= every[a].high + 1e-12:
            return None
    return new


# ------------------------------------------------------------------- the ledger


@dataclass
class Ledger:
    path: Path
    evaluations: dict[str, dict[str, Any]] = field(default_factory=dict)
    added_budget: int = 0
    events: list[str] = field(default_factory=list)

    @classmethod
    def open(cls, path: Path) -> Ledger:
        if path.exists():
            data = json.loads(path.read_text())
            return cls(
                path,
                data.get("evaluations", {}),
                int(data.get("addedBudget", 0)),
                list(data.get("events", [])),
            )
        return cls(path)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(
                {
                    "evaluations": self.evaluations,
                    "addedBudget": self.added_budget,
                    "events": self.events,
                },
                indent=1,
                sort_keys=True,
            )
        )


# ----------------------------------------------------------------- the stage


@dataclass
class Candidate:
    values: dict[str, float]
    key: str

    @property
    def short(self) -> str:
        return self.key[:12]


class HospitalStage:
    def __init__(self, spec: HospitalSpec, root: Path, record: Path, work: Path) -> None:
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
        self.population = PopulationResult.model_validate_json(
            (self.root / spec.population_result).read_text()
        )
        self.seeds = draw_seeds(
            spec.seed, {"tuning": spec.tuning, "validation": spec.validation, "final": spec.final}
        )
        self.runs_used = 0
        self.search_runs = 0
        self.history: list[dict[str, Any]] = []

    # ------------------------------------------------------------- preflight

    def preflight(self) -> dict[str, Any]:
        spec = self.spec
        if spec.population_result is None:
            raise CalibrationError("a hospital calibration needs stage one's population result")
        description = self.judge.describe()
        supplied = {m.name for m in description.measures}
        figures = self._standard_figures()
        problems: list[str] = []
        for term in spec.required:
            if term.figure not in figures:
                problems.append(f"required figure {term.figure} is not in the standard")
        for guard in spec.disqualifiers:
            if guard.measure not in supplied and guard.measure not in figures:
                problems.append(
                    f"disqualifying guard {guard.measure}: the judge does not supply it"
                )
        configuration = f"{spec.hospital},{self.population.population},{spec.behaviour}"
        listing = tunable_listing(self.simulator.tunable(configuration))
        frozen = set(self.population.frozen)
        values, refused = values_for(list(spec.shortlist), listing, frozen)
        problems.extend(refused)
        n_t, n_v, n_f = (len(self.seeds[k]) for k in ("tuning", "validation", "final"))
        reserved = {
            "startingPoint": n_t,
            "screening": 2 * len(values) * min(spec.screening, n_t),
            "validation": spec.budget.validated * n_v * (1 + spec.budget.revisions),
            "final": n_f,
        }
        allowance = spec.budget.runs + self.ledger.added_budget
        search = allowance - sum(reserved.values())
        if search <= 0:
            problems.append(
                f"the budget of {allowance} runs leaves nothing to search with after "
                f"{sum(reserved.values())} set aside ({reserved})"
            )
        plan = {
            "reserved": reserved,
            "search": max(search, 0),
            "most": allowance,
            "values": [v.address for v in values],
            "seeds": {k: list(v) for k, v in self.seeds.items()},
            "judge": description.model_dump(
                mode="json", by_alias=True, include={"name", "version", "measures_digest"}
            ),
        }
        if problems:
            raise CalibrationError(
                "preflight refused:\n- "
                + "\n- ".join(problems)
                + f"\nplan: {json.dumps(plan['reserved'])}, most {allowance}"
            )
        self.values = values
        self.listing = listing
        self.plan = plan
        self.search_share = max(search, 0)
        self.description = description
        return plan

    def _standard_figures(self) -> set[str]:
        import yaml

        found: set[str] = set()
        folder: Path | None = self.standard
        while folder is not None:
            data = yaml.safe_load((folder / "standard.yaml").read_text())
            found |= {
                f["id"]
                for part in ("who_arrives", "what_happens")
                for f in data.get(part, []) or []
            }
            parent = data.get("extends")
            folder = folder.parent / parent if parent else None
        return found

    # ------------------------------------------------------------ evaluating

    def candidate(self, values: dict[str, float]) -> Candidate:
        rounded = {a: round(v, 9) for a, v in sorted(values.items())}
        return Candidate(rounded, digest(rounded))

    def overrides(self, candidate: Candidate) -> dict[str, Any]:
        found: dict[str, Any] = dict(self.population.overrides)
        for address, value in candidate.values.items():
            found[address] = value
        return found

    def evaluate(
        self, candidate: Candidate, seed_set: str, seeds: tuple[int, ...], *, counts_for: str
    ) -> Evaluation:
        key = f"{candidate.key}:{seed_set}:{','.join(map(str, seeds))}"
        cached = self.ledger.evaluations.get(key)
        if cached is not None:
            self._count(cached["runs"], counts_for)
            return Evaluation(
                cached["distance"], cached["out"], cached["terms"], cached["allInside"]
            )
        if (self.record / "STOP").exists():
            raise Interrupted("stopped by the operator")
        if counts_for == "search" and self.search_runs + len(seeds) > self.search_share:
            raise Interrupted("the search's share of the budget ran out")
        spec = self.spec
        run_set = RunSet(
            name=f"{candidate.short}-{seed_set}",
            manifest=spec.manifest,
            configuration=Configuration(
                hospital=spec.hospital,
                population=self.population.population,
                behaviour=spec.behaviour,
            ),
            overrides=self.overrides(candidate),
            seeds=seeds,
            length=spec.length,
            warm_up=spec.warm_up,
            start=spec.start,
            parallel=spec.budget.parallel,
        )
        runs = len(seeds)
        index = self.simulator.run_set(run_set, self.work / "sets", spec.budget.parallel)
        failed = [r.seed for r in index.runs if r.status == "failed"]
        if failed:
            runs += len(failed)  # a failed run is retried once, and counted
            index = self.simulator.run_set(run_set, self.work / "sets", spec.budget.parallel)
            if any(r.status == "failed" for r in index.runs):
                result = Evaluation(math.inf, f"runs failed twice on seeds {failed}")
                self._remember(key, candidate, seed_set, result, runs, None, counts_for)
                return result
        bundles = [str(r.bundle) for r in index.runs if r.bundle]
        out = self.work / "judgements" / f"{candidate.short}-{seed_set}.json"
        judgement = self.judge.standard(self.standard, bundles, out)
        result = evaluate(judgement, spec.required, spec.disqualifiers)
        self._remember(key, candidate, seed_set, result, runs, judgement, counts_for)
        return result

    def _count(self, runs: int, counts_for: str) -> None:
        self.runs_used += runs
        if counts_for == "search":
            self.search_runs += runs

    def _remember(
        self,
        key: str,
        candidate: Candidate,
        seed_set: str,
        result: Evaluation,
        runs: int,
        judgement: Judgement | None,
        counts_for: str,
    ) -> None:
        self._count(runs, counts_for)
        self.ledger.evaluations[key] = {
            **result.to_dict(),
            "values": candidate.values,
            "seedSet": seed_set,
            "runs": runs,
            "judgement": judgement.identity if judgement is not None else None,
        }
        self.ledger.save()

    # -------------------------------------------------------------- the stages

    def start_values(self) -> dict[str, float]:
        return {v.address: v.start for v in self.values}

    def screen(self, base: dict[str, float]) -> dict[str, Any]:
        """Each value probed low and high on the screening seeds. ``has-effect``,
        ``no-observable-effect`` (dropped) or ``no-valid-probe`` (kept, reported)."""
        seeds = self.seeds["tuning"][: self.spec.screening]
        every = {v.address: v for v in self.values}
        groups: dict[str, list[str]] = {}
        for v in self.values:
            if v.group:
                groups.setdefault(v.group, []).append(v.address)
        reference = self.evaluate(self.candidate(base), "screening", seeds, counts_for="screen")
        found: dict[str, Any] = {}
        for value in self.values:
            effects: list[float] = []
            probed = 0
            for to in (
                value.start - 0.5 * (value.start - value.low),
                value.start + 0.5 * (value.high - value.start),
            ):
                moved = move(base, value, to, every, groups)
                if moved is None or moved == base:
                    continue
                probed += 1
                result = self.evaluate(
                    self.candidate(moved), "screening", seeds, counts_for="screen"
                )
                effects.append(_effect(reference, result))
            if probed == 0:
                found[value.address] = {"class": "no-valid-probe", "effect": None}
            elif max(effects) < 0.1:
                found[value.address] = {"class": "no-observable-effect", "effect": max(effects)}
            else:
                found[value.address] = {"class": "has-effect", "effect": max(effects)}
        return found

    def search(
        self, base: dict[str, float], chosen: list[Value]
    ) -> list[tuple[Candidate, Evaluation]]:
        """A pattern (compass) search: deterministic, bounded, no derivatives, the same tuning
        seeds for every candidate; whole steps for counts; a constrained group moved together."""
        spec = self.spec
        seeds = self.seeds["tuning"]
        every = {v.address: v for v in self.values}
        groups: dict[str, list[str]] = {}
        for v in self.values:
            if v.group:
                groups.setdefault(v.group, []).append(v.address)
        current = dict(base)
        best = self.evaluate(self.candidate(current), "tuning", seeds, counts_for="start")
        seen: list[tuple[Candidate, Evaluation]] = [(self.candidate(current), best)]
        steps = {v.address: 0.25 * (v.high - v.low) for v in chosen}
        quiet_rounds = 0
        ranges = {v.address: (v.low, v.high) for v in self.values}
        while True:
            if best.all_inside:
                self.history.append({"stop": "every required measure inside its band"})
                break
            if quiet_rounds >= spec.stopping.rounds:
                self.history.append(
                    {
                        "stop": f"no gain over {spec.stopping.improvement} in "
                        f"{spec.stopping.rounds} rounds"
                    }
                )
                break
            if all(
                steps[v.address] < spec.stopping.smallest_step * (v.high - v.low) for v in chosen
            ):
                self.history.append({"stop": "every step at its smallest"})
                break
            improved = False
            accepted = False
            for value in chosen:
                step = steps[value.address]
                if value.count:
                    step = max(1.0, round(step))
                for sign in (1.0, -1.0):
                    moved = move(
                        current, value, current[value.address] + sign * step, every, groups
                    )
                    if moved is None or moved == current:
                        continue
                    candidate = self.candidate(moved)
                    result = self.evaluate(candidate, "tuning", seeds, counts_for="search")
                    seen.append((candidate, result))
                    if result.out is None and (
                        best.out is not None
                        or rank_key(result, moved, ranges, base)
                        < rank_key(best, current, ranges, base)
                    ):
                        gain = best.distance - result.distance if best.out is None else math.inf
                        current, best = moved, result
                        accepted = True
                        improved = improved or gain > spec.stopping.improvement
                        self.history.append(
                            {"accept": candidate.short, "distance": result.distance}
                        )
                        break
            # A round that moved nothing refines the step; one that moved, but gained less than
            # the stated amount, counts toward stopping.
            if not accepted:
                steps = {a: s / 2 for a, s in steps.items()}
            elif not improved:
                quiet_rounds += 1
            else:
                quiet_rounds = 0
        return seen

    def run(self) -> dict[str, Any]:
        """The whole stage. Returns the ending and what was written."""
        plan = self.preflight()
        spec = self.spec
        base = self.start_values()
        screened: dict[str, Any] = {}
        chosen: list[Value] = []
        ending: dict[str, Any] = {}
        try:
            screened = self.screen(base)
            kept = [
                v for v in self.values if screened[v.address]["class"] != "no-observable-effect"
            ]
            kept.sort(key=lambda v: (-(screened[v.address]["effect"] or 0.0), v.address))
            chosen = kept[: spec.most_tuned]
            ranges = {v.address: (v.low, v.high) for v in self.values}
            revision = 0
            passed: list[tuple[Candidate, Evaluation, Evaluation]] = []
            while True:
                seen = self.search(base, chosen)
                feasible = [(c, e) for c, e in seen if e.out is None]
                if not feasible:
                    ending = {"ending": "not-fitted", "why": "no candidate was feasible"}
                    break
                feasible.sort(key=lambda ce: rank_key(ce[1], ce[0].values, ranges, base))
                distinct: list[tuple[Candidate, Evaluation]] = []
                for c, e in feasible:
                    if all(c.key != d.key for d, _ in distinct):
                        distinct.append((c, e))
                for c, e in distinct[: spec.budget.validated]:
                    v = self.evaluate(
                        c, "validation", self.seeds["validation"], counts_for="validation"
                    )
                    if v.out is None and v.distance <= e.distance + spec.margin:
                        passed.append((c, e, v))
                if passed or revision >= spec.budget.revisions:
                    break
                revision += 1
                self.history.append({"revision": revision})
                chosen = chosen[: max(1, len(chosen) // 2)]
            if not ending and not passed:
                ending = {"ending": "not-fitted", "why": "no candidate passed validation"}
            if not ending:
                passed.sort(key=lambda cev: rank_key(cev[1], cev[0].values, ranges, base))
                chosen_c, tuned, validated = passed[0]
                final = self.evaluate(chosen_c, "final", self.seeds["final"], counts_for="final")
                if final.out is not None or final.distance > tuned.distance + spec.margin:
                    ending = {
                        "ending": "not-fitted",
                        "why": "the final check failed its margin",
                        "candidate": chosen_c.short,
                        "final": final.to_dict(),
                    }
                else:
                    ending = {
                        "ending": "fitted" if final.all_inside else "partly-fitted",
                        "candidate": chosen_c.short,
                        "values": chosen_c.values,
                        "tuning": tuned.to_dict(),
                        "validation": validated.to_dict(),
                        "final": final.to_dict(),
                    }
        except Interrupted as stop:
            ending = {"ending": "interrupted", "why": stop.why}
        result = {
            "ending": ending,
            "plan": plan,
            "screening": screened,
            "tuned": [v.address for v in chosen],
            "history": self.history,
            "runsUsed": self.runs_used,
            "searchRuns": self.search_runs,
        }
        return result


def _effect(reference: Evaluation, probe: Evaluation) -> float:
    """How far a probe moved the required measures, in band-widths: the largest change."""
    biggest = 0.0
    for figure, term in reference.terms.items():
        other = probe.terms.get(figure)
        if other is None or term.get("mean") is None or other.get("mean") is None:
            continue
        band = term.get("band") or [0.0, 0.0]
        width = (band[1] - band[0]) or 1.0
        biggest = max(biggest, abs(other["mean"] - term["mean"]) / width)
    return biggest


def calibration_identity(
    spec: HospitalSpec,
    build: str,
    base: dict[str, str],
    judge: dict[str, Any],
    standard_digest: str,
) -> str:
    """The calibration's identity: its specification (without the budget), the calibrator's
    version, the simulator build, the base configuration, the judge and the standard."""
    return digest(
        {
            "spec": spec_digest(spec),
            "calibrator": __version__,
            "build": build,
            "base": base,
            "judge": judge,
            "standard": standard_digest,
        }
    )
