# SPDX-License-Identifier: Apache-2.0
"""Randomness: one seed, keyed streams, named draws (phase H5)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from wardsim_kernel.randomness import Randomness

ENGINE = Path(__file__).resolve().parents[2]


def test_the_same_seed_and_name_give_the_same_draw() -> None:
    a, b = Randomness(42), Randomness(42)
    key = ("patient", "pop-a/walk-in/41", "duration", "triage")
    assert a.uniform(*key) == b.uniform(*key)
    assert list(a.named(*key).random(5)) == list(b.named(*key).random(5))
    assert a.uniform(*key) == a.uniform(*key)  # asking twice does not move anything


def test_a_different_seed_or_a_different_name_gives_a_different_draw() -> None:
    a = Randomness(42)
    base = a.uniform("patient", "p1", "course")
    assert Randomness(43).uniform("patient", "p1", "course") != base
    assert a.uniform("patient", "p2", "course") != base
    assert a.uniform("patient", "p1", "duration") != base
    assert a.uniform("patient", "p1", "course", 1) != base
    assert a.uniform("patient", 1) != a.uniform("patient", "1")  # 1 and "1" are different keys


def test_creating_an_extra_patient_does_not_alter_any_other_patients_draws() -> None:
    def run(patients: list[str]) -> dict[str, float]:
        rng = Randomness(7)
        return {p: rng.uniform("patient", p, "course") for p in patients}

    before = run(["p1", "p2", "p3"])
    after = run(["p0", "p1", "extra", "p2", "p3"])
    assert all(after[p] == before[p] for p in before)


def test_reordering_one_patients_steps_does_not_alter_that_patients_draws() -> None:
    def journey(order: list[str]) -> dict[str, float]:
        rng = Randomness(7)
        return {step: rng.uniform("patient", "p1", "duration", step) for step in order}

    planned = journey(["triage", "assessment", "tests", "decision"])
    reordered = journey(["tests", "triage", "decision", "assessment"])
    assert reordered == planned


def test_there_is_no_way_to_ask_for_the_next_number() -> None:
    public = {name for name in dir(Randomness) if not name.startswith("_")}
    assert public == {"choice", "fresh_seed", "named", "uniform"}  # every one takes a name
    with pytest.raises(ValueError):
        Randomness(1).named()
    with pytest.raises(TypeError):
        Randomness(1).named("patient", 1.5)  # type: ignore[arg-type]


def test_draws_are_spread_evenly() -> None:
    rng = Randomness(3)
    draws = [rng.uniform("check", i) for i in range(4000)]
    assert 0.47 < sum(draws) / len(draws) < 0.53
    assert min(draws) >= 0.0 and max(draws) < 1.0


def test_choice_follows_its_weights_and_is_a_named_draw() -> None:
    rng = Randomness(5)
    picks = [rng.choice(["a", "b", "c"], [0.7, 0.2, 0.1], "pick", i) for i in range(3000)]
    assert 0.66 < picks.count("a") / 3000 < 0.74
    assert rng.choice(["a", "b"], [1, 1], "x") == rng.choice(["a", "b"], [1, 1], "x")
    with pytest.raises(ValueError):
        rng.choice([], [], "x")
    with pytest.raises(ValueError):
        rng.choice(["a"], [0.0], "x")


def test_a_run_with_no_seed_draws_one() -> None:
    seed = Randomness.fresh_seed()
    assert seed >= 0 and seed != Randomness.fresh_seed()
    assert Randomness(seed).seed == seed
    with pytest.raises(ValueError):
        Randomness(-1)


def test_no_engine_code_makes_its_own_randomness() -> None:
    """Fails on ``import random``, numpy's module-level functions, or a generator made
    anywhere but the kernel's randomness module."""
    allowed = ENGINE / "wardsim_kernel" / "wardsim_kernel" / "randomness.py"
    offenders: list[str] = []
    for path in sorted(ENGINE.rglob("*.py")):
        if path == allowed or "/tests/" in path.as_posix():
            continue
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            where = f"{path.relative_to(ENGINE)}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.Import):
                if any(a.name == "random" or a.name.startswith("numpy.random") for a in node.names):
                    offenders.append(where)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module == "random" or module.startswith("numpy.random"):
                    offenders.append(where)
                if module == "numpy" and any(a.name == "random" for a in node.names):
                    offenders.append(where)
            elif isinstance(node, ast.Attribute) and node.attr == "random":
                if isinstance(node.value, ast.Name) and node.value.id in {"np", "numpy"}:
                    offenders.append(where)
    assert not offenders, f"randomness outside the kernel: {offenders}"


def test_u21_a_drawn_seed_is_exact_in_a_browser() -> None:
    assert all(Randomness.fresh_seed() < 2**53 for _ in range(200))
