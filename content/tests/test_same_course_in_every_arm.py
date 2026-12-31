# SPDX-License-Identifier: Apache-2.0
"""What two arms of a trial are compared by, on the clinical content (part 6, H103; the guide's
"What is the same for a patient in every arm"): an episode a patient brings with them begins at the
same moment whatever is attached. ``services/sim-engine/tests/
test_same_patients_whatever_an_agent_does.py`` holds the same for arrivals and drawn courses.
Slow tier: two runs of two simulated days of the whole hospital, side by side.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.run_set import RunSet
from wardsim_engine.runner import run_set

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"
pytestmark = pytest.mark.slow
LOOKS_ONLY = {
    "script": str(ROOT / "scripts" / "levers" / "s1_look_at_everyone.py"),
    "call_service": "rapid-response",
    "look_service": "assessment",
    "ward_encounter_prefix": "ward-",
    "every_minutes": 15,
    "look_every_hours": 1,
    "at_least": 99,  # never reached: it asks for looks and calls nobody
}


REVIEWS = {
    "script": str(ROOT / "scripts" / "levers" / "s4_unacknowledged.py"),
    "rule": "review",
    "service": "ward-review",
    "acknowledgement_ids": "ack-",
    "after_minutes": 60,
    "every_minutes": 10,
}


def on_arrival() -> set[str]:
    """The kinds of episode a patient brings with them; the others wait for an exposure, whose
    pace an agent's work changes."""
    population = CONTENT / "populations" / "community-adults-clinical" / "population.yaml"
    episodes = yaml.safe_load(population.read_text())["clinical"]["episodes"]
    return {e["episode"] for e in episodes if e["begins"] == "arrival"}


def read(bundle: Path) -> dict[str, Any]:
    """When each arrival-begun episode was to begin and began, when each patient left, and the
    looks asked for."""
    due: dict[tuple[str, str], float] = {}
    kinds = on_arrival()
    began: dict[tuple[str, str], float] = {}
    left: dict[str, float] = {}
    asked = 0
    with (bundle / "log.ndjson").open() as lines:
        for line in lines:
            entry = json.loads(line)
            p = entry.get("payload") or {}
            if p.get("event") == "episode_began" and p["begins"] == "arrival":
                began[(p["subject"], p["episode"])] = entry["simTime"]
            elif p.get("event") == "departed":
                left[p["patient"]] = entry["simTime"]
            elif p.get("event") == "measured":
                asked += p.get("why") == "asked"
            elif p.get("entityKind") == "patient" and p.get("after"):
                clinical = p["after"].get("clinical") or {}
                for kind, at in (clinical.get("pending") or {}).items():
                    if kind in kinds:
                        due.setdefault((p["entityId"], kind), at)
    return {"due": due, "began": began, "left": left, "asked": asked}


@pytest.fixture(scope="module")
def arms(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Any], dict[str, Any]]:
    """One seed of two days from empty, with nothing attached and with every ward patient looked
    at every hour because an attached script asks."""
    runs = tmp_path_factory.mktemp("arms")
    shared: dict[str, Any] = {
        "manifest": "hospital-week-clinical-demonstration",
        "seeds": [1],
        "length": "2d",
        "warmUp": "none",
        "disruptions": [],
    }
    sets = [
        RunSet.model_validate({**shared, **more})
        for more in ({}, {"attached": ["script"], "attachOptions": LOOKS_ONLY})
    ]
    with ThreadPoolExecutor(2) as pool:
        plain, looked = pool.map(lambda s: run_set(CONTENT, s, runs).runs[0], sets)
    assert plain.bundle is not None, plain.error
    assert looked.bundle is not None, looked.error
    return read(Path(plain.bundle)), read(Path(looked.bundle))


def test_an_episode_brought_on_arrival_begins_at_the_same_moment_in_both_arms(arms: Any) -> None:
    plain, looked = arms
    assert plain["asked"] == 0 and looked["asked"] > 100  # the script really worked the wards
    # Every episode a patient arrived with, begun yet or not: who, what and the moment it is due.
    assert len(plain["due"]) > 10
    assert plain["due"] == looked["due"]
    in_both = plain["began"].keys() & looked["began"].keys()
    assert in_both
    assert {k: plain["began"][k] for k in in_both} == {k: looked["began"][k] for k in in_both}
    # One seen in one arm only is a patient who had left the hospital by then in the other.
    for one, other in ((plain, looked), (looked, plain)):
        for key in one["began"].keys() - in_both:
            assert other["left"].get(key[0], float("inf")) <= one["began"][key], key


def results_of(bundle: Path) -> tuple[dict[tuple[str, str, int], dict[str, Any]], int]:
    """Every blood test taken, by patient, occasion and which it is of that occasion; and how many
    asks an attached script wrote."""
    found: dict[tuple[str, str, int], dict[str, Any]] = {}
    asks = 0
    with (bundle / "log.ndjson").open() as lines:
        for line in lines:
            if '"entityKind":"result"' in line:
                after = json.loads(line)["payload"].get("after")
                if after and after.get("values"):
                    found[after["subject"], after["occasion"], after["which"]] = after
            asks += '"kind":"agent_request"' in line and '"kind":"write"' in line
    return found, asks


def test_a_ward_blood_test_reads_the_same_in_both_arms(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Part 6, stage D: its luck is the patient's and the occasion's, not that of who asked or how
    busy anyone was. The ordinary tests, those every ward patient has, in a hospital left to itself
    and in one whose doctors are asked for a review of every result an hour old."""
    runs = tmp_path_factory.mktemp("results")
    shared: dict[str, Any] = {
        "manifest": "hospital-week-results-demonstration",
        "seeds": [1],
        "length": "2d",
        "warmUp": "none",
        "disruptions": [],
    }
    sets = [
        RunSet.model_validate({**shared, **more})
        for more in ({}, {"attached": ["script"], "attachOptions": REVIEWS})
    ]
    with ThreadPoolExecutor(2) as pool:
        plain, asked = pool.map(lambda s: run_set(CONTENT, s, runs).runs[0], sets)
    assert plain.bundle is not None, plain.error
    assert asked.bundle is not None, asked.error
    (one, none), (other, asks) = results_of(Path(plain.bundle)), results_of(Path(asked.bundle))
    assert none == 0 and asks > 10  # the script really gave the doctors work
    both = [k for k in one.keys() & other.keys() if k[1] in ("admission", "daily")]
    assert len(both) > 20
    # A patient in whom nothing is under way reads the same whenever the blood is taken; one in
    # whom something is, the same if it is taken at the same moment.
    for key in both:
        if one[key]["values"] != other[key]["values"]:
            assert one[key]["taken"] != other[key]["taken"], key
    assert sum(one[k]["values"] == other[k]["values"] for k in both) > 0.8 * len(both)
