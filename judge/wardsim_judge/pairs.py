# SPDX-License-Identifier: Apache-2.0
"""Judging a pair of run sets (part 3, H68): a baseline and a test that differ in one declared way.

The pair is accepted only when the two run sets have the same manifest, configuration,
overrides, calendar start, warm-up, length and seeds, and their bundles differ in exactly the
declared difference and nothing else. Per measure: the paired difference by seed (test minus
baseline), its mean, and a 95% interval from the paired differences (Student's t); "no difference
shown" when the interval spans zero. With five seeds the intervals are wide, and the report says
so.

**Markers** are descriptive, not statistical: one per seed at the first moment the test run's
running value of a measure crosses a threshold the trial names where the baseline's has not (or
the reverse), and one at each disruption or attachment event. A marker says what happened and
when; it claims nothing about when an effect began.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from wardsim_contracts.bundle import spec_difference
from wardsim_contracts.judgement import (
    Interval,
    Judged,
    Judgement,
    Reference,
)
from wardsim_contracts.run_set import RunSetIndex

from .bundles import Bundle, open_bundle
from .judging import (
    JudgingError,
    identity_of,
    judgement_identity,
    measure_bundles,
    mechanism_on,
    summarise,
)
from .measures import Definitions

#: Two-sided 95% critical values of Student's t by degrees of freedom (from 1).
T975 = (
    12.706,
    4.303,
    3.182,
    2.776,
    2.571,
    2.447,
    2.365,
    2.306,
    2.262,
    2.228,
    2.201,
    2.179,
    2.160,
    2.145,
    2.131,
    2.120,
    2.110,
    2.101,
    2.093,
    2.086,
    2.080,
    2.074,
    2.069,
    2.064,
    2.060,
    2.056,
    2.052,
    2.048,
    2.045,
    2.042,
)
METHOD = "paired differences by seed (test minus baseline); 95% interval, Student's t"

#: Which part of a run's specification each kind of declared difference may change.
ALLOWED = {
    "none": (),
    "attached": ("attached", "attachOptions"),
    "disruptions": ("disruptions",),
    "overrides": ("parameters",),
    "configuration": ("packages", "parameters", "plugins"),
}
#: Run-set fields that must be the same in a pair, whatever the declared difference.
COMMON = ("manifest", "seeds", "length", "start", "warm_up")


def t_critical(df: int) -> float:
    if df < 1:
        return math.nan
    return T975[df - 1] if df <= len(T975) else 1.96


def load_index(path: Path) -> RunSetIndex:
    return RunSetIndex.model_validate_json(Path(path).read_text())


def check_pair(baseline: RunSetIndex, test: RunSetIndex) -> tuple[str, list[Bundle], list[Bundle]]:
    """The declared difference, and the bundles paired by seed — or a refusal naming what
    differed."""
    declared = test.run_set.declared_difference
    kind = declared.kind if declared is not None else "none"
    a, b = baseline.run_set, test.run_set
    differ = [f for f in COMMON if getattr(a, f) != getattr(b, f)]
    if kind != "configuration" and a.configuration != b.configuration:
        differ.append("configuration")
    if kind != "overrides" and a.overrides != b.overrides:
        differ.append("overrides")
    if kind != "disruptions" and a.disruptions != b.disruptions:
        differ.append("disruptions")
    if kind != "attached" and tuple(a.attached) != tuple(b.attached):
        differ.append("attached")
    if differ:
        raise JudgingError(
            f"the run sets differ in {', '.join(differ)}, beyond the declared difference ('{kind}')"
        )
    left = {r.seed: r.bundle for r in baseline.runs if r.bundle}
    right = {r.seed: r.bundle for r in test.runs if r.bundle}
    if set(left) != set(right) or not left:
        raise JudgingError(
            f"the pair's seeds differ: baseline {sorted(left)}, test {sorted(right)}"
        )
    base_bundles, test_bundles = [], []
    allowed = ALLOWED[kind]
    shown = False
    for seed in sorted(left):
        x, y = open_bundle(Path(str(left[seed]))), open_bundle(Path(str(right[seed])))
        paths = spec_difference(x.identity.run_spec, y.identity.run_spec)
        if x.identity.build != y.identity.build:
            paths.append("build")
        if x.identity.seed != y.identity.seed:
            paths.append("seed")
        beyond = [p for p in paths if p.split(".")[0] not in allowed]
        if beyond:
            raise JudgingError(
                f"seed {seed}: the bundles differ in {', '.join(sorted(set(beyond)))}, "
                f"beyond the declared difference ('{kind}')"
            )
        shown = shown or bool(paths)
        base_bundles.append(x)
        test_bundles.append(y)
    if kind != "none" and not shown:
        raise JudgingError(
            f"the declared difference ('{kind}') does not show in the bundles: they are alike"
        )
    return kind, base_bundles, test_bundles


def judge_pair(
    baseline_index: Path,
    test_index: Path,
    definitions: Definitions,
    thresholds: dict[str, float] | None = None,
) -> tuple[Judgement, dict[str, Any]]:
    baseline, test = load_index(baseline_index), load_index(test_index)
    kind, base_bundles, test_bundles = check_pair(baseline, test)
    base_results = measure_bundles(base_bundles, definitions)
    test_results = measure_bundles(test_bundles, definitions)
    mech_a = base_bundles[0].identity.mechanisms
    mech_b = test_bundles[0].identity.mechanisms
    entries = []
    for definition in definitions.measures:
        if definition.binding.entity == "sample":
            continue
        a = summarise(definition, base_results, mech_a, 1)
        b = summarise(definition, test_results, mech_b, 1)
        if not mechanism_on(definition.mechanism, mech_a) or not mechanism_on(
            definition.mechanism, mech_b
        ):
            entries.append(
                b.model_copy(update={"status": "inactive", "reason": a.reason or b.reason})
            )
            continue
        differences: dict[str, float] = {}
        for seed in sorted(base_results):
            x = base_results[seed][definition.name].value
            y = test_results[seed][definition.name].value
            if x is not None and y is not None:
                differences[str(seed)] = y - x
        if len(differences) < len(base_results):
            entries.append(
                b.model_copy(
                    update={
                        "status": "unavailable",
                        "reason": "nothing to compute from on one side of a pair",
                    }
                )
            )
            continue
        values = list(differences.values())
        mean = statistics.fmean(values)
        n = len(values)
        sd = statistics.stdev(values) if n > 1 else 0.0
        half = t_critical(n - 1) * sd / math.sqrt(n) if n > 1 else math.inf
        interval = Interval(low=mean - half, high=mean + half, level=0.95, method=METHOD)
        shown = not (interval.low <= 0.0 <= interval.high) if n > 1 else False
        entries.append(
            b.model_copy(
                update={
                    "status": "compared",
                    "reason": "",
                    "paired_differences": differences,
                    "difference": mean,
                    "interval": interval,
                    "shown": shown,
                }
            )
        )
    judged = tuple(
        Judged(
            role=role,
            seed=x.identity.seed,
            digest=str(x.identity.simulation_digest),
            path=str(x.path),
        )
        for role, group in (("baseline", base_bundles), ("test", test_bundles))
        for x in group
    )
    judge = identity_of(definitions)
    declared = test.run_set.declared_difference
    reference = Reference(
        kind="baseline",
        declared_difference=f"{kind}: {declared.description}" if declared else kind,
        method=METHOD,
    )
    judgement = Judgement(
        judge=judge,
        reference=reference,
        judged=judged,
        identity=judgement_identity(judge, reference, judged),
        coverage={
            "measures": len(entries),
            "compared": sum(1 for e in entries if e.status == "compared"),
        },
        measures=tuple(entries),
        notes=(
            f"{len(base_bundles)} seeds: with this few, an interval is wide, and a difference "
            "not shown is not a difference shown to be absent",
            METHOD,
        ),
    )
    markers = make_markers(base_bundles, test_bundles, definitions, thresholds or {})
    return judgement, markers


# ------------------------------------------------------------------- markers


def _running(bundle: Bundle, event: str) -> Iterator[tuple[float, int]]:
    """Each moment the count of ``event`` (``event:<name>`` or a named point) goes up."""
    count = 0
    for entry in bundle.log():
        if entry.get("kind") != "truth":
            continue
        payload = entry["payload"]
        if event.startswith("event:"):
            hit = payload.get("event") == event[6:]
        else:
            hit = payload.get("event") == "point" and payload.get("point") == event
        if hit:
            count += 1
            yield float(entry["simTime"]), count


def _crossing(bundle: Bundle, event: str, threshold: float) -> float | None:
    """When the running count of ``event`` first reached ``threshold``."""
    for at, count in _running(bundle, event):
        if count >= threshold:
            return at
    return None


def make_markers(
    base: list[Bundle],
    test: list[Bundle],
    definitions: Definitions,
    thresholds: dict[str, float],
) -> dict[str, Any]:
    """Markers for each test run, in the form the viewer reads (``EMBEDDING.md``), by run id.

    Thresholds are on running counts of a measure's event (counts and rates only); a marker is
    written where the test run reaches one and its baseline had not by then, or the reverse."""
    by_name = {d.name: d for d in definitions.measures}
    files: dict[str, Any] = {}
    for x, y in zip(base, test, strict=True):
        markers: list[dict[str, Any]] = []
        for name, threshold in sorted(thresholds.items()):
            definition = by_name.get(name)
            if definition is None or definition.spec.form not in ("rate", "count"):
                continue
            event = str(definition.spec.start)
            at_test = _crossing(y, event, threshold)
            at_base = _crossing(x, event, threshold)
            if at_test is not None and (at_base is None or at_base > at_test):
                markers.append(
                    {
                        "id": f"cross-{name}",
                        "simTime": at_test,
                        "kind": "threshold",
                        "label": f"{definition.description}: reached {threshold:g} "
                        f"here, not yet in the baseline",
                    }
                )
            elif at_base is not None and (at_test is None or at_test > at_base):
                markers.append(
                    {
                        "id": f"cross-{name}",
                        "simTime": at_base,
                        "kind": "threshold",
                        "label": f"{definition.description}: reached {threshold:g} "
                        f"in the baseline, not yet here",
                    }
                )
        markers.extend(_happenings(y))
        markers.sort(key=lambda m: (m["simTime"], m["id"]))
        files[y.identity.run_id] = {"seed": y.identity.seed, "markers": markers}
    return files


def _happenings(bundle: Bundle) -> list[dict[str, Any]]:
    """A marker at each disruption, and at the first thing an attached party did."""
    found: list[dict[str, Any]] = []
    first_agent = True
    for entry in bundle.log():
        kind = entry.get("kind")
        if kind == "disruption":
            payload = entry["payload"]
            name = str(payload.get("name") or payload.get("disruption") or "disruption")
            found.append(
                {
                    "id": f"disruption-{entry['seq']}",
                    "simTime": float(entry["simTime"]),
                    "kind": "disruption",
                    "label": name,
                }
            )
        elif kind == "agent_request" and first_agent:
            first_agent = False
            found.append(
                {
                    "id": f"attached-{entry['seq']}",
                    "simTime": float(entry["simTime"]),
                    "kind": "attached",
                    "label": "First request from what is attached",
                }
            )
    return found
