# SPDX-License-Identifier: Apache-2.0
"""The first real content: an emergency department, as packages (phase H18).

These tests are about the content, not the engine: that it is well-formed, that every number is
traced, that it runs, and that the same population runs unchanged against a hospital that divides
the work differently.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.codes import OURS, codes_of_content
from wardsim_engine.control import ControlFace, settings_from_manifest
from wardsim_kernel.testing import ListSink
from wardsim_testing import wait_until
from wardsim_world.testing import make_world

from wardsim_content import ContentLibrary, PackageKind
from wardsim_kernel import RunBundle
from wardsim_world import Case, Patient, World

CONTENT = Path(__file__).resolve().parents[1]
RESEARCH = CONTENT.parent / "docs" / "research"
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
OPERATOR = {"id": "sam", "role": "operator"}
DAY = 86400.0
# Percent of arrivals in each clock hour: register row arrivals_by_hour (research table B1).
BY_HOUR = [2.26, 2.0, 1.84, 1.7, 1.95, 1.72, 2.0, 2.84, 4.25, 5.53, 6.74, 6.3]
BY_HOUR += [6.31, 6.58, 5.86, 5.2, 5.6, 5.62, 5.48, 4.95, 4.64, 3.89, 3.9, 2.85]


@pytest.fixture(scope="module")
def library() -> ContentLibrary:
    return ContentLibrary(CONTENT)


def run_days(hospital: str, days: int, seed: int = 7) -> tuple[World, dict[str, Any]]:
    sink = ListSink()
    world = make_world(CONTENT, hospital, "community-adults", "plain", seed=seed, sink=sink)
    world.clock.set_horizon(days * DAY)
    world.kernel.run_to_end()
    return world, world.measures([e.to_dict() for e in sink.entries])


@pytest.fixture(scope="module")
def base() -> tuple[World, dict[str, Any]]:
    """Two weeks: enough patients for the department's shape (the slow tier's)."""
    return run_days("community-200", 14)


@pytest.fixture(scope="module")
def base_days() -> tuple[World, dict[str, Any]]:
    """Two days: enough to compare one population under two hospitals."""
    return run_days("community-200", 2)


@pytest.fixture(scope="module")
def fast_track_days() -> tuple[World, dict[str, Any]]:
    return run_days("community-200-fast-track", 2)


# ================================================================ well-formed


def test_the_services_still_behind_stand_ins_are_the_ones_not_yet_modelled(
    library: ContentLibrary,
) -> None:
    hospital = library.package(H, "community-200")
    assert {u.definition for u in hospital.hospital.units} >= {  # type: ignore[union-attr]
        "emergency-department",
        "imaging",
        "laboratory",
        "transport",
        "medical-ward",
        "surgical-ward",
        "critical-care",
        "patient-placement",
        "environmental-services",
    }
    stand_ins = {s.service for s in hospital.hospital.stand_ins}  # type: ignore[union-attr]
    # Since H42 nothing is a stand-in; the variant community-200-stand-ins keeps the old ones.
    assert stand_ins == set()
    assert hospital.requires() <= hospital.offers()


def test_the_fast_track_hospital_states_only_what_differs(library: ContentLibrary) -> None:
    folder = CONTENT / "hospitals" / "community-200-fast-track"
    units = {p.name for p in (folder / "units").iterdir()}
    # The emergency department is one patch of the base's, not a copy of it (H39).
    assert "emergency-department.patch.yaml" in units and "emergency-department.yaml" not in units
    assert "fast-track.yaml" in units
    extension, original = (
        library.package(H, "community-200-fast-track"),
        library.package(H, "community-200"),
    )
    assert extension.manifest.extends == "community-200"
    added = set(extension.parameters) - set(original.parameters)
    assert added == {"quick-look-duration"}  # one parameter of its own; the rest are inherited
    mine, theirs = (
        extension.units["emergency-department"].model_dump(),
        original.units["emergency-department"].model_dump(),
    )
    assert mine["demand"][0]["only_if"] == {"triage-level": ("1", "2", "3")}
    assert {k: v for k, v in mine.items() if k not in ("demand", "description")} == {
        k: v for k, v in theirs.items() if k not in ("demand", "description")
    }


# ================================================================ every number


def register() -> tuple[set[str], dict[str, str]]:
    with (RESEARCH / "parameter-register.csv").open(newline="") as fh:
        rows = {row["Parameter"] for row in csv.DictReader(fh)}
    with (RESEARCH / "register-roles.csv").open(newline="") as fh:
        roles = {row["parameter"]: row["role"] for row in csv.DictReader(fh)}
    return rows, roles


def test_every_number_traces_to_a_register_row(library: ContentLibrary) -> None:
    rows, _ = register()
    for kind, name in (
        (H, "community-200"),
        (H, "community-200-fast-track"),
        (P, "community-adults"),
        (B, "plain"),
        (B, "human-limits"),
        (B, "stale-record"),
    ):
        for parameter in library.package(kind, name).parameters.values():
            assert parameter.traces_to, f"{name}: {parameter.name} traces to nothing"
            for row in parameter.traces_to:
                assert row in rows, (
                    f"{name}: {parameter.name} traces to '{row}', which is not in the register"
                )


def test_no_comparison_figure_is_loaded_by_any_package(library: ContentLibrary) -> None:
    _, roles = register()
    for kind, name in (
        (H, "community-200"),
        (H, "community-200-fast-track"),
        (P, "community-adults"),
    ):
        for parameter in library.package(kind, name).parameters.values():
            for row in parameter.traces_to:
                assert roles[row] in ("input", "stand-in input"), (
                    f"{name}: {parameter.name} loads '{row}', which is a {roles[row]}"
                )
    # The emergency department's own outcomes are in the register for the judge, and nowhere here.
    text = "".join(p.read_text() for p in CONTENT.rglob("*.yaml"))
    for outcome in (
        "ed_los_discharged",
        "ed_los_admitted",
        "lwbs_rate",
        "boarding_vs_occupancy",
        "bed_occupancy_rate",
    ):
        assert outcome not in text
    assert roles["boarding_time"] == "comparison figure"  # the wards behind it are built (H41)


def test_the_register_has_one_role_for_every_row() -> None:
    rows, roles = register()
    assert rows == set(roles)


def test_the_only_standard_codes_used_are_ones_that_were_verified() -> None:
    used = codes_of_content(CONTENT)
    standard = {pair for pair in used if not pair[0].startswith(OURS)}
    # Verified on tx.fhir.org (R4) on 9 December 2026 with `wardsim content verify-codes`.
    assert standard == {
        ("http://terminology.hl7.org/CodeSystem/v3-ActCode", "EMER"),
        ("http://snomed.info/sct", "32485007"),
        # H29 and H30, verified on tx.fhir.org (R4) on 10 December 2026.
        ("http://terminology.hl7.org/CodeSystem/v2-0203", "MR"),
        ("http://terminology.hl7.org/CodeSystem/v3-ActCode", "IMP"),  # H41
        ("http://terminology.hl7.org/CodeSystem/v3-ActCode", "AMB"),  # H43
        ("http://snomed.info/sct", "387713003"),  # H43, Surgical procedure
        ("http://terminology.hl7.org/CodeSystem/condition-clinical", "active"),
        ("http://terminology.hl7.org/CodeSystem/condition-category", "encounter-diagnosis"),
        # R1, the device library (Q5b): verified on tx.fhir.org (R4) on 11 December 2026.
        *(
            ("http://snomed.info/sct", code)
            for code in (
                "5159002", "430033006", "705983006", "706172005", "700886002", "54953005",
                "470382006", "464719004",
            )
        ),
        *(
            ("http://snomed.info/sct", code)
            for code in (
                "5913000", "394659003", "91302008", "84114007", "195951007", "233604007",
                "74400008",
            )
        ),
        # Part 5 (H90, H93, H95): the clinical packages' codes, from L6, verified on
        # tx.fhir.org (R4) on 18 December 2026 with `wardsim content verify-codes`.
        *(
            ("http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category", code)
            for code in (
                "clinical-note",
            )
        ),
        *(
            ("http://loinc.org", code)
            for code in (
                "115635-5", "2708-6", "3151-8", "34746-8", "41653-7", "59408-5", "8310-5", "8462-4",
                "8480-6", "85353-1", "85354-9", "8867-4", "9279-1"
            )
        ),
        *(
            ("http://snomed.info/sct", code)
            for code in (
                "1104061000000103", "1104441000000107", "130987000", "13645005", "248234008",
                "300202002", "414545008", "414916001", "422768004", "44054006", "445416009",
                "450847001", "49436004", "52448006", "59621000", "709044004", "713400007"
            )
        ),
        *(
            ("http://terminology.hl7.org/CodeSystem/condition-category", code)
            for code in (
                "problem-list-item",
            )
        ),
        *(
            ("http://terminology.hl7.org/CodeSystem/condition-ver-status", code)
            for code in (
                "confirmed",
            )
        ),
        *(
            ("http://terminology.hl7.org/CodeSystem/observation-category", code)
            for code in (
                "exam", "laboratory", "survey", "vital-signs"
            )
        ),
        *(
            ("http://unitsofmeasure.org", code)
            for code in (
                "%", "/min", "Cel", "L/min", "mg/dL", "mm[Hg]"
            )
        ),
        # Part 6 (H107, H111): from M6, verified on tx.fhir.org (R4) on 29 December 2026.
        *(
            ("http://snomed.info/sct", code)
            for code in (
                "306359005", "11429006", "25675004", "373784005", "710351004", "58000006",
                "406210007", "428483004", "57485005",
            )
        ),
        *(("http://loinc.org", code) for code in ("11502-2", "100822-6", "LA33471-6")),
        ("http://hl7.org/fhir/us/core/CodeSystem/us-core-category", "PMO"),
        # Part 6 (H122): verified on tx.fhir.org (R4) on 30 December 2026.
        ("http://loinc.org", "94664-0"),
        # Part 6 (H135): verified on tx.fhir.org (R4) on 30 December 2026.
        *(
            ("http://loinc.org", code)
            for code in (
                "718-7", "6690-2", "2823-3", "2951-2", "2160-0", "2524-7", "58410-2", "24321-2",
                "11506-3",
            )
        ),
        ("http://snomed.info/sct", "363109007"),
        ("http://terminology.hl7.org/CodeSystem/v2-0074", "LAB"),
        ("http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation", "N"),
        *(("http://unitsofmeasure.org", code) for code in ("g/dL", "10*3/uL", "mmol/L")),
    }  # fmt: skip


# ======================================================================= it runs


@pytest.mark.slow
def test_the_shipped_manifest_runs_to_its_end_with_no_agents(
    tmp_path: Path, make_host: Any, library: ContentLibrary
) -> None:
    """The shipped manifest through the host, cut to its first two days: what is asserted is what
    the bundle says the run was made from and measured, which no further day changes. Two weeks
    of the department's shape are the two tests below, headless."""
    host = make_host(runs_dir=tmp_path / "runs")
    face = ControlFace(host, content_dir=CONTENT)
    short = library.run_manifest("ed-two-weeks").model_copy(update={"length": "2d"})
    host.create_run(settings_from_manifest(CONTENT, short))
    bundle_path = host.bundle.path
    face.handle("start", {"caller": OPERATOR})
    wait_until(lambda: host.state.value == "COMPLETED" and host.bundle is None, timeout=300)
    bundle = RunBundle(bundle_path)
    assert {p.id for p in bundle.provenance.packages} == {
        "community-200",
        "community-adults",
        "plain",
    }
    assert (
        bundle.provenance.seed_drawn is True
    )  # the manifest gives no seed: one was drawn and recorded
    measures = bundle.measures["ed-1"]
    named = {
        m.name for m in library.package(H, "community-200").units["emergency-department"].measures
    }
    assert set(measures) == named  # a measure for every quantity the unit names
    assert measures["arrivals"]["count"] > 0
    assert bundle.parameters["parameters"]["triage-duration"]["from"] == "hospital:community-200"


@pytest.mark.slow
def test_arrivals_follow_the_registers_curve(base: Any) -> None:
    world, measures = base
    by_hour = measures["ed-1"]["arrivals-by-hour"]["by_hour"]
    total = sum(by_hour)
    assert 14 * 95 < total < 14 * 125  # about 110 a day
    for hour, expected in enumerate(BY_HOUR):
        assert abs(100 * by_hour[hour] / total - expected) < 1.6, hour
    assert by_hour.index(max(by_hour)) in range(9, 15)  # the late-morning peak
    weekdays = [0] * 7
    for patient in world.truth.all(Patient):
        weekdays[int(patient.arrived // DAY) % 7] += 1
    assert weekdays[0] == max(weekdays)  # the run starts on a Monday, the busiest day


@pytest.mark.slow
def test_the_department_behaves_like_one(base: Any) -> None:
    world, measures = base
    ed = measures["ed-1"]
    # Emergency patients only: since H41 some come straight to a ward.
    patients = [p for p in world.truth.all(Patient) if p.source == "emergency-arrivals"]
    admitted = sum(p.needs["disposition"] in ("admit", "critical-care") for p in patients) / len(
        patients
    )
    assert 0.10 < admitted < 0.18  # what the population drew; the register's figure is 13.4%
    # Neutral facts only. Whether these are good is not this repository's business.
    seen = ed["arrival-to-first-seen"]["seconds"]
    home = ed["arrival-to-departure-discharged"]["seconds"]
    in_hospital = ed["arrival-to-departure-admitted"]["seconds"]
    assert 0 < seen["median"] < home["median"] < in_hospital["median"]
    assert ed["spaces-in-use"]["places"] == 24 and 0 < ed["spaces-in-use"]["in_use"]["mean"] < 24
    assert ed["left-before-being-seen"]["count"] >= 0
    # The sickest are seen first: level 1 waits less for a clinician than level 4.
    waits: dict[str, list[float]] = {}
    for case in world.truth.all(Case):
        steps = {s.name: s for s in world.steps_of(case.id)}
        patient = world.truth.get(Patient, case.subject)
        if patient and "assessment" in steps and steps["assessment"].started is not None:
            waits.setdefault(patient.acuity, []).append(
                steps["assessment"].started - patient.arrived
            )
    mean = {level: sum(v) / len(v) for level, v in waits.items()}
    assert mean["1"] < mean["3"] < mean["4"]


# ============================================ one population, two hospitals


def test_the_same_population_runs_unchanged_against_a_hospital_that_divides_the_work_differently(
    base_days: Any, fast_track_days: Any
) -> None:
    one, _ = base_days
    two, measures = fast_track_days

    def course(p: Patient) -> tuple[Any, ...]:
        return (
            p.id,
            p.arrived,
            p.journey,
            p.acuity,
            tuple(sorted(p.needs.items())),
            tuple(sorted(p.durations.items())),
        )

    assert [course(p) for p in one.truth.all(Patient)] == [
        course(p) for p in two.truth.all(Patient)
    ]
    # The work really is divided differently: a second unit, another role, another chain.
    emergency = {"ed-1", "fast-track-1"}
    assert {c.unit for c in one.truth.all(Case)} & emergency == {"ed-1"}
    assert {c.unit for c in two.truth.all(Case)} & emergency == emergency
    by_unit: dict[str, set[str]] = {}
    for case in two.truth.all(Case):
        patient = two.truth.get(Patient, case.subject)
        if patient and case.unit in emergency:
            by_unit.setdefault(case.unit, set()).add(patient.acuity)
    assert by_unit == {"ed-1": {"1", "2", "3"}, "fast-track-1": {"4", "5"}}
    assert set(measures) >= emergency  # and the wards behind them (H41)


def test_a_shared_measure_reads_the_same_in_both_hospitals(
    base_days: Any, fast_track_days: Any
) -> None:
    _, one = base_days
    _, two = fast_track_days
    names = set(one["ed-1"])
    assert (
        names == set(two["ed-1"]) == set(two["fast-track-1"])
    )  # the same measures, by the same names
    # Every patient who arrives is counted once, in whichever unit sees them.
    assert (
        one["ed-1"]["arrivals"]["count"]
        == two["ed-1"]["arrivals"]["count"] + two["fast-track-1"]["arrivals"]["count"]
    )
    for unit in (one["ed-1"], two["ed-1"], two["fast-track-1"]):
        assert (
            unit["arrival-to-first-seen"]["seconds"]["n"] > 0
        )  # defined between the same shared points


def test_the_catalogue_page_in_the_package_is_the_generated_one(library: ContentLibrary) -> None:
    from wardsim_world.catalogue import catalogue_markdown, conversation_catalogue

    for name in ("community-200", "community-200-fast-track"):
        page = catalogue_markdown(conversation_catalogue(library.package(H, name)))
        written = (CONTENT / "hospitals" / name / "CATALOGUE.md").read_text()
        assert written == page, f"regenerate with: wardsim content catalogue {name}"
