# SPDX-License-Identifier: Apache-2.0
"""Part 5's clinical content: NEWS2 as the RCP publishes it, long-term conditions drawn together as
L5 found them, and what is written to the record (H90, H91). Not clinically reviewed."""

from __future__ import annotations

import collections
from pathlib import Path
from typing import Any

import pytest
from wardsim_plugins.defaults import DrawnBackground
from wardsim_plugins.interfaces import BackgroundRequest
from wardsim_world.readings import add_up

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Randomness

CONTENT = Path(__file__).resolve().parents[1]


def news2():  # type: ignore[no-untyped-def]
    hospital = ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200-clinical")
    assert hospital.hospital is not None
    return next(s for s in hospital.hospital.scores if s.score == "news2")


AT_REST = {
    "respiratory-rate": 16,
    "oxygen-saturation": 97,
    "oxygen": "air",
    "systolic": 120,
    "pulse": 70,
    "consciousness": "A",
    "temperature": 37.0,
}

# RCP NEWS2 Chart 1 (2017), each parameter at the edges of its bands: (reading, value, points).
CHART_1 = [
    ("respiratory-rate", 8, 3),
    ("respiratory-rate", 9, 1),
    ("respiratory-rate", 11, 1),
    ("respiratory-rate", 12, 0),
    ("respiratory-rate", 20, 0),
    ("respiratory-rate", 21, 2),
    ("respiratory-rate", 24, 2),
    ("respiratory-rate", 25, 3),
    ("oxygen-saturation", 91, 3),
    ("oxygen-saturation", 92, 2),
    ("oxygen-saturation", 93, 2),
    ("oxygen-saturation", 94, 1),
    ("oxygen-saturation", 95, 1),
    ("oxygen-saturation", 96, 0),
    ("oxygen", "oxygen", 2),
    ("oxygen", "air", 0),
    ("systolic", 90, 3),
    ("systolic", 91, 2),
    ("systolic", 100, 2),
    ("systolic", 101, 1),
    ("systolic", 110, 1),
    ("systolic", 111, 0),
    ("systolic", 219, 0),
    ("systolic", 220, 3),
    ("pulse", 40, 3),
    ("pulse", 41, 1),
    ("pulse", 50, 1),
    ("pulse", 51, 0),
    ("pulse", 90, 0),
    ("pulse", 91, 1),
    ("pulse", 110, 1),
    ("pulse", 111, 2),
    ("pulse", 130, 2),
    ("pulse", 131, 3),
    ("consciousness", "A", 0),
    ("consciousness", "C", 3),
    ("consciousness", "V", 3),
    ("consciousness", "P", 3),
    ("consciousness", "U", 3),
    ("temperature", 35.0, 3),
    ("temperature", 35.1, 1),
    ("temperature", 36.0, 1),
    ("temperature", 36.1, 0),
    ("temperature", 38.0, 0),
    ("temperature", 38.1, 1),
    ("temperature", 39.0, 1),
    ("temperature", 39.1, 2),
]
# Scale 2, for a patient who retains carbon dioxide: (saturation, on oxygen, points).
SCALE_2 = [
    (83, "air", 3),
    (84, "air", 2),
    (85, "air", 2),
    (86, "air", 1),
    (87, "air", 1),
    (88, "air", 0),
    (92, "air", 0),
    (93, "air", 0),
    (97, "air", 0),
    (93, "oxygen", 1),
    (94, "oxygen", 1),
    (95, "oxygen", 2),
    (96, "oxygen", 2),
    (97, "oxygen", 3),
]


@pytest.mark.parametrize(("reading", "value", "points"), CHART_1)
def test_news2_gives_each_band_the_points_chart_1_gives_it(
    reading: str, value: float | str, points: int
) -> None:
    scored = add_up(news2(), {**AT_REST, reading: value}, ())
    assert scored.parts[reading] == points
    others = sum(v for k, v in scored.parts.items() if k != reading)
    assert scored.total == points + others


@pytest.mark.parametrize(("saturation", "oxygen", "points"), SCALE_2)
def test_scale_2_scores_saturation_as_chart_1_does_for_those_who_retain_carbon_dioxide(
    saturation: int, oxygen: str, points: int
) -> None:
    panel = {**AT_REST, "oxygen-saturation": saturation, "oxygen": oxygen}
    assert add_up(news2(), panel, ("copd", "copd-retains-co2")).parts["oxygen-saturation"] == points


def test_two_patients_with_the_same_readings_score_differently_where_news2_says_they_should() -> (
    None
):
    panel = {**AT_REST, "oxygen-saturation": 89}
    assert add_up(news2(), panel, ("copd", "copd-retains-co2")).total == 0  # scale 2: target
    assert add_up(news2(), panel, ("copd",)).total == 3  # scale 1: three points
    worst = {
        "respiratory-rate": 30,
        "oxygen-saturation": 85,
        "oxygen": "oxygen",
        "systolic": 85,
        "pulse": 140,
        "consciousness": "U",
        "temperature": 34.0,
    }
    assert add_up(news2(), worst, ()).total == 20  # every part at its highest


def test_the_score_names_its_source_and_the_terms_it_is_reproduced_on() -> None:
    source = news2().source
    assert "Royal College of Physicians" in source and "unchanged" in source


# ---------------------------------------------------------------------------- backgrounds


def _request(subject: str, journey: str) -> BackgroundRequest:
    library = ContentLibrary(CONTENT)
    packages = tuple(
        library.package(kind, name)
        for kind, name in (
            (PackageKind.HOSPITAL, "community-200-clinical"),
            (PackageKind.POPULATION, "community-adults-clinical"),
            (PackageKind.BEHAVIOUR, "clinical"),
        )
    )
    params, _ = resolve_parameters(packages)
    population = packages[1].population
    assert population is not None and population.clinical is not None
    spec = population.clinical.backgrounds
    assert spec is not None

    def table(ref: str | None, key: str) -> dict[str, float]:
        if ref is None:
            return {}
        p = params[ref[6:]]
        value = (p.by_key or {}).get(key) or (p.by_key or {}).get("default") or p.value
        return dict(value.table or {}) if value is not None else {}

    mix = table(spec.age_mix, journey)
    classes = sorted({c for b in mix for c in table(spec.class_shares, b)})
    return BackgroundRequest(
        subject=subject,
        journey=journey,
        age_mix=mix,
        class_shares={b: table(spec.class_shares, b) for b in mix},
        tilts=table(spec.tilts, journey),
        within={c: table(spec.within, c) for c in classes},
        odds=table(spec.odds, journey),
        forced=tuple(spec.forced.get(journey, ())),
        details={d.condition: table(d.details, d.condition) for d in spec.then},
    )


def shares(journey: str, n: int = 3000) -> dict[str, float]:
    source, rng = DrawnBackground(), Randomness(7)
    template = _request("x", journey)
    counts: collections.Counter[str] = collections.Counter()
    for i in range(n):
        request = BackgroundRequest(**{**template.__dict__, "subject": f"p/{journey}/{i}"})
        counts.update(source.background(request, rng).conditions)
    return {k: v / n for k, v in counts.items()}


@pytest.mark.parametrize(
    ("journey", "condition", "target"),
    [  # L5 Q1b, sourced shares by reason for admission
        ("heart-failure", "diabetes", 0.48),
        ("heart-failure", "af", 0.42),
        ("sepsis", "diabetes", 0.36),
        ("hip-fracture", "dementia", 0.25),
        ("pneumonia", "diabetes", 0.26),
        ("copd", "heart-failure", 0.24),
    ],
)
def test_the_default_source_draws_conditions_near_l5s_shares(
    journey: str, condition: str, target: float
) -> None:
    assert abs(shares(journey).get(condition, 0.0) - target) < 0.08


def test_conditions_are_drawn_together_not_one_by_one() -> None:
    drawn = shares("default")
    source, rng = DrawnBackground(), Randomness(7)
    template = _request("x", "default")
    both = with_d = 0
    for i in range(3000):
        request = BackgroundRequest(**{**template.__dict__, "subject": f"p/default/{i}"})
        have = set(source.background(request, rng).conditions)
        with_d += "diabetes" in have
        both += "diabetes" in have and "hypertension" in have
    # Hypertension is commoner with diabetes than without it (p5_ltc_pairs_with_diabetes).
    assert both / with_d > drawn["hypertension"] + 0.1


def test_sending_a_patient_home_waits_for_nobodys_memory() -> None:
    """Regression (0.12.0; CHANGES_NEEDED.md 37.9): the discharge needed a nurse who knew the
    patient was ready, which could be lost for good at a change of shift, and them with it."""
    hospital = ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200-clinical")
    found = [
        step
        for unit in hospital.units.values()
        for chain in unit.chains
        for step in chain.steps
        if chain.chain == "ward-stay" and step.step == "discharge"
    ]
    assert len(found) == 3, "the three kinds of ward"
    assert not any(step.needs_known for step in found)


# ------------------------------------------------------------------ the calibrated set-up (H95)


def clinical_run(seed: int, days: float) -> Any:
    """The calibrated set-up run headless for ``days``: its log."""
    from datetime import UTC, datetime

    from wardsim_kernel.clock import ClockSettings
    from wardsim_kernel.testing import ListSink

    from wardsim_kernel import Kernel
    from wardsim_plugins import default_registry
    from wardsim_world import RunClock, World

    start = datetime(2027, 3, 1, tzinfo=UTC)
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200-clinical"),
        library.package(PackageKind.POPULATION, "community-adults-clinical"),
        library.package(PackageKind.BEHAVIOUR, "clinical"),
    )
    params, _ = resolve_parameters(packages)
    binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
    sink = ListSink()
    kernel = Kernel(seed, clock_settings=ClockSettings(tail_seconds=0.0), sink=sink)
    world = World(
        kernel,
        default_registry().resolve(dict(binds)),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=start.weekday(), start_ordinal=start.date().toordinal()),
        parameters=params,
    )
    world.build()
    world.clock.set_horizon(days * 86400.0)
    world.kernel.run_to_end()
    return sink


def test_only_observations_are_missed_outright() -> None:
    """Regression (review of part 5): the share of observations missed outright was applied to
    every due, so requests for help were dropped too, past their own wait, lapse and fall."""
    sink = clinical_run(1, 2)
    events = [
        e.payload for e in sink.entries if isinstance(e.payload, dict) and "event" in e.payload
    ]
    missed = {e["due"] for e in events if e["event"] == "due_missed"}
    fell_due = {e["due"] for e in events if e["event"] == "due"}
    assert missed == {"observations"}, missed
    assert fell_due - {"observations"}, "other dues fall due in the run, and are not missed"


def counts(seed: int) -> dict[str, int]:
    """Fourteen days of the calibrated set-up, the first two left out as warm-up: how many were
    admitted to a ward, moved unplanned to intensive care, and had the team called."""
    sink = clinical_run(seed, 14)
    events = [
        e.payload
        for e in sink.entries
        if isinstance(e.payload, dict) and e.sim_time >= 2 * 86400.0 and "event" in e.payload
    ]
    admitted = {
        e["subject"]
        for e in events
        if e["event"] == "point" and e.get("point") == "admitted-to-ward"
    }
    return {
        "admitted": len(admitted),
        "icu": sum(e["event"] == "unplanned_critical_care" for e in events),
        "calls": sum(e["event"] == "call_made" for e in events),
    }


@pytest.mark.slow
def test_the_calibrated_set_up_lands_in_the_sourced_ranges_over_the_seeds() -> None:
    """Six seeds of 14 days, two of warm-up left out, per 1,000 ward admissions: unplanned
    moves to intensive care within p5_unplanned_icu_per_1000_admissions' range (20-49) and team
    calls within p5_rrt_calls_per_1000_admissions' (15-60), on average over the seeds. Each seed
    is a process of its own (this file, run as a script), all at once. Six, not three: one seed's
    calls run from 16 to 121, and of twelve seeds one set of three in six is over the range while
    their mean is 41 (decision 491)."""
    import json
    import subprocess
    import sys

    seeds = (1, 2, 3, 4, 5, 6)
    runs = [
        subprocess.Popen(
            [sys.executable, __file__, str(seed)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for seed in seeds
    ]
    icu, calls = [], []
    try:
        for run in runs:
            out, err = run.communicate()
            assert run.returncode == 0, err
            found = json.loads(out)
            icu.append(1000 * found["icu"] / found["admitted"])
            calls.append(1000 * found["calls"] / found["admitted"])
    finally:
        for run in runs:
            if run.poll() is None:
                run.kill()
                run.wait()
    assert 20 <= sum(icu) / len(seeds) <= 49, icu
    assert 15 <= sum(calls) / len(seeds) <= 60, calls


# ---------------------------------------------------- regressions from the second review of part 5


def test_a_misspelt_clinical_name_is_refused_when_the_packages_are_put_together() -> None:
    """A score a unit names, a parameter a consequence draws, a step's effect, a banded reading
    value a score must take: each misspelt is refused at load, not found days into a run."""
    import dataclasses

    from wardsim_content import check_together

    library = ContentLibrary(CONTENT)
    h = library.package(PackageKind.HOSPITAL, "community-200-clinical")
    p = library.package(PackageKind.POPULATION, "community-adults-clinical")
    b = library.package(PackageKind.BEHAVIOUR, "clinical")
    words = library.vocabularies()
    assert not check_together(h, p, b, words)

    def refused(hospital: Any, population: Any, name: str) -> bool:
        return any(name in str(x) for x in check_together(hospital, population, b, words))

    unit_id, unit = next((k, u) for k, u in sorted(h.units.items()) if u.calls is not None)
    calls = unit.calls.model_copy(update={"score": "news-2"})
    misnamed = dataclasses.replace(
        h, units={**h.units, unit_id: unit.model_copy(update={"calls": calls})}
    )
    assert refused(misnamed, p, "news-2")

    model = p.population.clinical
    first, *rest = model.consequences
    typo = first.model_copy(
        update={"draws": {"critical-care-length": "param:critical-care-lenght"}}
    )
    drawn = model.model_copy(update={"consequences": (typo, *rest)})
    population = dataclasses.replace(
        p, population=p.population.model_copy(update={"clinical": drawn})
    )
    assert refused(h, population, "critical-care-lenght")

    chain = next(c for c in unit.chains if any(s.effects for s in c.steps))
    steps = tuple(
        s.model_copy(update={"effects": ("rescu",)}) if s.effects else s for s in chain.steps
    )
    chains = tuple(c.model_copy(update={"steps": steps}) if c is chain else c for c in unit.chains)
    effect = dataclasses.replace(
        h, units={**h.units, unit_id: unit.model_copy(update={"chains": chains})}
    )
    assert refused(effect, p, "rescu")

    score = h.hospital.scores[0]
    part = next(x for x in score.parts if any(band.value for band in x.bands))
    short = part.model_copy(
        update={"bands": tuple(x for x in part.bands if x.value is None or x is not part.bands[-1])}
    )
    parts = tuple(short if x is part else x for x in score.parts)
    scores = (score.model_copy(update={"parts": parts}), *h.hospital.scores[1:])
    banded = dataclasses.replace(h, hospital=h.hospital.model_copy(update={"scores": scores}))
    assert refused(banded, p, "gives no points")


def test_the_clinical_hospital_colours_patients_by_acuity_and_draws_every_unit() -> None:
    """A layout is not inherited through ``extends``: without its own, the clinical hospital fell
    back to the default layout, which names no acuity, and the viewer drew every patient grey."""
    from wardsim_content.loader import layout_of

    hospital = ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200-clinical")
    layout = layout_of(hospital)
    assert layout.acuity == "triage-level"
    assert hospital.hospital is not None
    assert {u.unit for u in layout.board} == {u.id for u in hospital.hospital.units}


if __name__ == "__main__":  # one seed of the calibrated set-up, for the slow test above
    import json
    import sys

    print(json.dumps(counts(int(sys.argv[1]))))
