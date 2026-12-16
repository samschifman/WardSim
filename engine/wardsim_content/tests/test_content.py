# SPDX-License-Identifier: Apache-2.0
"""Content packages, the shared vocabularies and the run manifest (phase H8)."""

from __future__ import annotations

import json
import re
import shutil
import tokenize
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from wardsim_content.export_schema import export
from wardsim_content.offsets import parse_duration, parse_time_of_day, resolve_offset
from wardsim_content.schema import SCHEMA_MODELS, Chain, Measure, RunManifest, Value

from wardsim_content import (
    ContentError,
    ContentLibrary,
    PackageKind,
    check_package,
    check_run,
    check_together,
)

FIXTURES = Path(__file__).parent / "fixtures" / "content"
ENGINE = Path(__file__).resolve().parents[2]
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR


@pytest.fixture()
def content(tmp_path: Path) -> Path:
    """A private copy of the fixture content, so a test may damage it."""
    target = tmp_path / "content"
    shutil.copytree(FIXTURES, target)
    return target


def edit(path: Path, change) -> None:  # type: ignore[no-untyped-def]
    data = yaml.safe_load(path.read_text())
    change(data)
    path.write_text("# SPDX-License-Identifier: Apache-2.0\n" + yaml.safe_dump(data))


def together(root: Path, hospital: str = "fixture-a") -> list[str]:
    lib = ContentLibrary(root)
    problems = check_together(
        lib.package(H, hospital),
        lib.package(P, "fixture-pop"),
        lib.package(B, "fixture-plain"),
        lib.vocabularies(),
    )
    return [str(p) for p in problems]


# ------------------------------------------------------------ separable packages


def test_each_fixture_package_loads_and_validates_on_its_own() -> None:
    lib = ContentLibrary(FIXTURES)
    vocab = lib.vocabularies()
    assert lib.listing() == {
        "vocabularies": ["needs", "points", "roles", "services"],
        "hospitals": ["fixture-a", "fixture-a-tuned", "fixture-b"],
        "populations": ["fixture-pop"],
        "behaviours": ["fixture-late", "fixture-plain", "fixture-slow"],
    }
    for kind, name in (
        (H, "fixture-a"),
        (H, "fixture-b"),
        (P, "fixture-pop"),
        (B, "fixture-plain"),
    ):
        assert check_package(lib.package(kind, name), vocab) == []


def test_the_three_fit_together() -> None:
    assert together(FIXTURES) == []


def test_the_same_population_validates_against_a_differently_shaped_hospital() -> None:
    # fixture-b divides the same work differently: one unit both receives and mends, resting is a
    # real unit instead of a stand-in, and nobody is a greeter. The population is unchanged.
    lib = ContentLibrary(FIXTURES)
    a, b = lib.package(H, "fixture-a"), lib.package(H, "fixture-b")
    assert {u.definition for u in a.hospital.units} == {"front", "back"}  # type: ignore[union-attr]
    assert {u.definition for u in b.hospital.units} == {"hall", "nook"}  # type: ignore[union-attr]
    assert a.hospital.stand_ins and not b.hospital.stand_ins  # type: ignore[union-attr]
    assert together(FIXTURES, "fixture-b") == []
    assert lib.package(P, "fixture-pop").requires() <= b.offers()


def test_what_a_package_offers_requires_draws_reads_and_keys_by() -> None:
    lib = ContentLibrary(FIXTURES)
    hospital = lib.package(H, "fixture-a").describe()
    assert hospital["offers"] == ["svc-haul", "svc-intake", "svc-rest", "svc-treat"]
    assert hospital["reads"] == ["outcome", "treat-time"]
    assert hospital["staffs"] == ["fixer", "greeter", "mover"]
    population = lib.package(P, "fixture-pop").describe()
    assert population["requires"] == ["svc-intake", "svc-rest", "svc-treat"]
    assert population["draws"] == ["outcome", "treat-time", "urgency"]
    assert lib.package(B, "fixture-plain").describe()["keysBy"] == ["fixer"]


# ------------------------------------------------------------------ gaps are refused


def test_a_service_the_hospital_neither_offers_nor_stands_in_for_is_refused(content: Path) -> None:
    edit(content / "hospitals/fixture-a/hospital.yaml", lambda d: d.update(stand_ins=[]))
    problems = together(content)
    assert any(
        "requires service 'svc-rest', which the hospital neither offers nor declares a stand-in"
        in p
        for p in problems
    )
    # ...and nothing was invented to fill the gap.
    assert "svc-rest" not in ContentLibrary(content).package(H, "fixture-a").offers()


def test_a_chain_reading_a_need_the_population_does_not_draw_is_refused(content: Path) -> None:
    def add_branch(d: dict) -> None:  # type: ignore[type-arg]
        d["chains"][0]["steps"][2]["branches_on"]["colour"] = {"red": "to-rest"}

    edit(content / "hospitals/fixture-a/units/back.yaml", add_branch)
    assert any(
        "reads need 'colour', which the population does not draw" in p for p in together(content)
    )


def test_c7_a_role_keyed_parameter_with_no_default_must_give_every_staffed_role(
    content: Path,
) -> None:
    def no_default(d: dict) -> None:  # type: ignore[type-arg]
        d["parameters"][0]["by_key"].pop("default")

    edit(content / "behaviours/fixture-plain/parameters.yaml", no_default)
    # fixture-b staffs fixers and movers; the parameter gives fixers only, and no default.
    assert any(
        "parameter 'reply-delay' gives no figure for role 'mover'" in p
        for p in together(content, "fixture-b")
    )


def test_a_parameter_of_a_kind_its_package_may_not_carry_is_refused(content: Path) -> None:
    def misplace(d: dict) -> None:  # type: ignore[type-arg]
        d["parameters"][0]["kind"] = "volume"

    edit(content / "hospitals/fixture-a/parameters.yaml", misplace)
    assert any(
        "'greet-time' is of kind 'volume', which only a population package may carry" in p
        for p in together(content)
    )


def test_content_needing_a_parameter_nobody_sets_is_refused(content: Path) -> None:
    edit(
        content / "populations/fixture-pop/parameters.yaml",
        lambda d: d["parameters"].pop(0),
    )
    assert any(
        "needs parameter 'walk-in-per-day', which nobody sets" in p for p in together(content)
    )


def test_a_code_that_is_not_in_a_vocabulary_is_refused(content: Path) -> None:
    edit(content / "vocabulary/services.yaml", lambda d: d["entries"].pop(2))
    problems = together(content)
    assert any("'svc-rest' is not in the services vocabulary" in p for p in problems)


def test_a_package_written_against_another_vocabulary_version_is_refused(content: Path) -> None:
    edit(content / "vocabulary/needs.yaml", lambda d: d.update(version="2"))
    assert any(
        "written against 'needs' version 1; version 2 is present" in p for p in together(content)
    )


def test_a_unit_with_nobody_to_do_its_work_is_refused(content: Path) -> None:
    def unstaff(d: dict) -> None:  # type: ignore[type-arg]
        d["units"][1]["staff"].pop("mover")

    edit(content / "hospitals/fixture-a/hospital.yaml", unstaff)
    assert any("has nobody in role 'mover', which its work needs" in p for p in together(content))


def test_a_hospital_package_may_not_bind_a_plug_in(content: Path) -> None:
    edit(
        content / "hospitals/fixture-a/package.yaml",
        lambda d: d.update(plugins={"binds": {"staff_rules": "mine"}}),
    )
    assert any(
        "hospital package may not bind the 'staff_rules' plug-in" in p for p in together(content)
    )
    # A behaviour package may bind it, and a population package may bind arrivals.
    edit(
        content / "behaviours/fixture-plain/package.yaml",
        lambda d: d.update(plugins={"binds": {"staff_rules": "mine"}}),
    )
    assert not any("behaviour package may not" in p for p in together(content))


def test_unknown_keys_and_malformed_files_are_errors_not_ignored(content: Path) -> None:
    edit(content / "populations/fixture-pop/population.yaml", lambda d: d.update(catchmant="typo"))
    with pytest.raises(ContentError, match="catchmant"):
        ContentLibrary(content).package(P, "fixture-pop")
    (content / "hospitals/fixture-a/hospital.yaml").write_text("units: [unclosed")
    with pytest.raises(ContentError, match="not valid YAML"):
        ContentLibrary(content).package(H, "fixture-a")
    with pytest.raises(ContentError, match="no hospital package 'nowhere'"):
        ContentLibrary(content).package(H, "nowhere")


# ---------------------------------------------------------------------- hashing


def test_the_content_hash_is_the_packages_identity(content: Path) -> None:
    lib = ContentLibrary(content)
    before = lib.package(H, "fixture-a").hash
    assert before == ContentLibrary(FIXTURES).package(H, "fixture-a").hash  # same bytes, same hash
    assert len(before) == 64
    path = content / "hospitals/fixture-a/parameters.yaml"
    path.write_text(path.read_text().replace("value: 4, unit: minutes", "value: 5, unit: minutes"))
    assert lib.package(H, "fixture-a").hash != before
    assert lib.package(H, "fixture-b").hash != before


def test_documentation_and_yaml_comments_are_not_part_of_a_packages_identity(
    content: Path,
) -> None:
    """A README, a comment or a YAML file's layout cannot change a run, so they do not change
    the hash (decision 395); a value, a file's name or a file that is not documentation does."""
    lib = ContentLibrary(content)
    before = lib.package(H, "fixture-a").hash
    folder = content / "hospitals/fixture-a"
    (folder / "README.md").write_text("# Notes\n\nA path that moved: `docs/elsewhere.md`.\n")
    (folder / "units").mkdir(exist_ok=True)
    (folder / "units/notes.markdown").write_text("more notes\n")
    params = folder / "parameters.yaml"
    params.write_text("# A comment, added\n" + params.read_text() + "\n# and another\n")
    assert lib.package(H, "fixture-a").hash == before
    extended = lib.package(H, "fixture-a-tuned").hash
    (folder / "parameters.yaml").write_text(
        params.read_text().replace("value: 4, unit: minutes", "value: 5, unit: minutes")
    )
    assert lib.package(H, "fixture-a").hash != before
    assert lib.package(H, "fixture-a-tuned").hash != extended  # it reaches what extends it
    (folder / "parameters.yaml").write_text(
        params.read_text().replace("value: 5, unit: minutes", "value: 4, unit: minutes")
    )
    assert lib.package(H, "fixture-a").hash == before
    (folder / "template.txt").write_text("a file the simulator might read\n")
    assert lib.package(H, "fixture-a").hash != before


def test_the_order_of_branching_rules_is_part_of_a_packages_identity(content: Path) -> None:
    """A step takes the first ``branches_on`` rule that matches, so reordering two rules can
    change a patient's path: it must change the hash, or a kept warm-up made before the change
    would be reused (review of PR #4; decision 395)."""
    unit = content / "hospitals/fixture-a/units/back.yaml"
    one = "outcome: {stay: to-rest}"
    assert one in unit.read_text()
    two = "acuity: {'1': gave-up}"
    lib = ContentLibrary(content)
    unit.write_text(unit.read_text().replace(one, f"{one}\n          {two}"))
    first = lib.package(H, "fixture-a").hash
    unit.write_text(unit.read_text().replace(f"{one}\n          {two}", f"{two}\n          {one}"))
    assert lib.package(H, "fixture-a").hash != first
    unit.write_text(unit.read_text().replace(f"{two}\n          {one}", f"{one}\n          {two}"))
    assert lib.package(H, "fixture-a").hash == first


# ---------------------------------------------------------------- the run manifest


def test_a_run_manifest_that_can_be_honoured_passes() -> None:
    lib = ContentLibrary(FIXTURES)
    manifest = lib.run_manifest("fixture")
    assert check_run(lib, manifest) == []
    assert manifest.seed is None and manifest.start == datetime(2027, 3, 1, tzinfo=UTC)
    assert parse_duration(manifest.length) == 7 * 86400


def test_a_run_naming_a_package_that_is_not_present_fails_before_anything_is_seeded(
    content: Path,
) -> None:
    edit(content / "runs/fixture.yaml", lambda d: d["hospital"].update(id="fixture-z"))
    lib = ContentLibrary(content)
    problems = [str(p) for p in check_run(lib, lib.run_manifest("fixture"))]
    assert any("there is no hospital package 'fixture-z'" in p for p in problems)


def test_a_run_naming_a_hash_refuses_a_changed_package(content: Path) -> None:
    lib = ContentLibrary(content)
    real = lib.package(H, "fixture-a").hash
    edit(content / "runs/fixture.yaml", lambda d: d["hospital"].update(hash=real))
    assert check_run(lib, lib.run_manifest("fixture")) == []
    edit(content / "runs/fixture.yaml", lambda d: d["hospital"].update(hash="0" * 64))
    assert any(
        "but the package present has hash" in str(p)
        for p in check_run(lib, lib.run_manifest("fixture"))
    )


def test_a_run_manifest_is_refused_when_it_contradicts_itself() -> None:
    base = {
        "run": "r",
        "hospital": {"id": "a"},
        "population": {"id": "b"},
        "behaviour": {"id": "c"},
        "length": "7d",
        "start": "2027-03-01T00:00:00+00:00",
    }
    RunManifest.model_validate(base)
    with pytest.raises(ValidationError, match="not both"):
        RunManifest.model_validate({**base, "snapshot": "busy", "warm_up": {"length": "14d"}})
    with pytest.raises(ValidationError, match="time zone"):
        RunManifest.model_validate({**base, "start": "2027-03-01T00:00:00"})
    with pytest.raises(ValidationError):
        RunManifest.model_validate({**base, "seed": -1})


# --------------------------------------------------------------- chains and values


def test_a_chain_must_be_a_sound_graph() -> None:
    Chain.model_validate({"chain": "c", "steps": [{"step": "a"}, {"step": "b", "after": ["a"]}]})
    with pytest.raises(ValidationError, match="unknown step"):
        Chain.model_validate({"chain": "c", "steps": [{"step": "a", "after": ["z"]}]})
    with pytest.raises(ValidationError, match="cycle"):
        Chain.model_validate(
            {"chain": "c", "steps": [{"step": "a", "after": ["b"]}, {"step": "b", "after": ["a"]}]}
        )
    with pytest.raises(ValidationError, match="same name"):
        Chain.model_validate({"chain": "c", "steps": [{"step": "a"}, {"step": "a"}]})
    with pytest.raises(ValidationError, match="unknown path"):
        Chain.model_validate(
            {"chain": "c", "steps": [{"step": "a", "branches_on": {"n": {"v": "nowhere"}}}]}
        )


def test_a_step_has_nowhere_to_name_a_unit_or_draw_a_clinical_fact() -> None:
    from wardsim_content.schema import Step

    fields = set(Step.model_fields)
    assert not fields & {"unit", "unit_id", "probability", "share", "draw"}
    with pytest.raises(ValidationError):
        Step.model_validate({"step": "a", "unit": "front-1"})
    with pytest.raises(ValidationError):  # a duration is a reference, never a bare number
        Step.model_validate({"step": "a", "how_long": 30})
    with pytest.raises(ValidationError, match="place:x"):
        Step.model_validate({"step": "a", "holds": {"acquire": ["room"]}})


def test_values_and_measures_must_carry_what_their_form_needs() -> None:
    Value.model_validate({"dist": "lognormal", "median": 5, "sigma": 0.5})
    with pytest.raises(ValidationError, match="needs sigma"):
        Value.model_validate({"dist": "lognormal", "median": 5})
    Measure.model_validate({"name": "m", "form": "duration", "from": "a", "to": "b"})
    with pytest.raises(ValidationError):
        Measure.model_validate({"name": "m", "form": "duration", "from": "a"})
    with pytest.raises(ValidationError):
        Measure.model_validate({"name": "m", "form": "gap_between_uses", "place": "room"})


# ----------------------------------------------------------------------- offsets


def test_durations_and_offsets() -> None:
    start = datetime(2027, 3, 1, tzinfo=UTC)
    assert parse_duration("28d") == 28 * 86400
    assert parse_duration("3d3h") == 3 * 86400 + 3 * 3600
    assert parse_duration("{n}h", {"n": 2}) == 7200
    assert resolve_offset("T+0", start) == 0
    assert resolve_offset("T+3d", start) == 3 * 86400
    assert resolve_offset("T+{day}d", start, {"day": 3}) == 3 * 86400
    assert resolve_offset("2027-03-02T06:00:00Z", start) == 30 * 3600
    assert parse_time_of_day("07:30") == 27000
    for bad in ("", "soon", "3x", "d3"):
        with pytest.raises(ValueError):
            parse_duration(bad)
    with pytest.raises(ValueError, match="missing parameter"):
        parse_duration("{n}h")
    with pytest.raises(ValueError, match="before the start"):
        resolve_offset("2027-02-01T00:00:00Z", start)
    with pytest.raises(ValueError):
        resolve_offset("tomorrow", start)


def test_a_disruption_script_carries_the_offset_grammar() -> None:
    script = ContentLibrary(FIXTURES).disruption("fixture-rush")
    start = datetime(2027, 3, 1, tzinfo=UTC)
    times = [resolve_offset(e.at, start, script.parameters) for e in script.events]
    assert times == [3 * 86400, 3 * 86400 + 6 * 3600]


# ------------------------------------------------------------------------ schema


def test_every_schema_is_exported_as_json_schema(tmp_path: Path) -> None:
    written = export(tmp_path)
    assert {p.name for p in written} == {f"{name}.schema.json" for name in SCHEMA_MODELS}
    for path in written:
        assert json.loads(path.read_text())["type"] == "object"
    assert {"ContentPackageManifest", "ContentRunManifest"} <= set(SCHEMA_MODELS)


# -------------------------------------------------------------------- neutrality

#: Names of kinds of unit and service. None may appear in engine code (design rule 9).
UNIT_AND_SERVICE_WORDS = [
    r"emergency",
    r"operating[ _-]?(room|theatre|theater|suite)",
    r"surg(ery|ical|eon)",
    r"intensive[ _-]care",
    r"\bicu\b",
    r"\bpacu\b",
    r"triage",
    r"radiology",
    r"imaging",
    r"laborator(y|ies)",
    r"pharmac(y|ist)",
    r"\bclinics?\b",
    r"inpatient",
    r"outpatient",
    r"maternity",
    r"anaesth|anesth",
    r"steril",
    r"\bward\b",
]
#: The words of the stories part 2.5 grew from (``DEVELOPMENT_PLAN_PART2_5.md`` §0 rule 1, M1):
#: specialities, professions, medicines, tests, conditions and the hospital names of the
#: mechanisms. The engine builds general capabilities; a reader should be unable to tell from it
#: which stories prompted them. FHIR resource type names (``MedicationRequest``) are not words of
#: a story and are not listed.
SCENARIO_WORDS = [
    r"cardi(ac|o)",
    r"oncolog",
    r"neurolog",
    r"orthop(a)?ed",
    r"geriatr",
    r"psychiatr",
    r"p(a)?ediatr",
    r"obstetr",
    r"nephrolog",
    r"haematolog|hematolog",
    r"gastroenterolog",
    r"\bnurs(e|es|ing)\b",
    r"\bdoctors?\b",
    r"physician",
    r"hospitalist",
    r"paramedic",
    r"ambulance",
    r"insulin",
    r"heparin",
    r"warfarin",
    r"anticoagul",
    r"antibiotic",
    r"opioid",
    r"morphine",
    r"potassium",
    r"troponin",
    r"x[ -]?ray",
    r"\bmri\b",
    r"\bct[ -]scan",
    r"blood[ _-]?culture",
    r"\becg\b|\bekg\b",
    r"lactate",
    r"sepsis|septic",
    r"\bstroke\b",
    r"pneumonia",
    r"delirium",
    r"off[ _-]?service",
    r"telemetry",
    r"early[ _-]?warning",
    r"\bnews2?\b",
    r"rapid[ _-]?response",
    r"code[ _-]?blue",
    r"nil[ _-]?by[ _-]?mouth",
    r"fasting",
    r"pressure[ _-]?(ulcer|injur)",
    r"catheter",
    r"central[ _-]?line",
    r"\bconsent\b",
    r"discharg",
    r"vital[ _-]?signs?",
]
_PATTERN = re.compile("|".join(UNIT_AND_SERVICE_WORDS + SCENARIO_WORDS), re.IGNORECASE)


#: What the scan reads: names and strings (docstrings among them), not comments. A comment
#: that explains why a mechanism exists may name the story it came from; code may not.
_SCANNED = {tokenize.NAME, tokenize.STRING, tokenize.FSTRING_MIDDLE}


def names_of_units_in(root: Path) -> list[str]:
    hits = []
    for path in sorted(root.rglob("*.py")):
        if "tests" in path.relative_to(root).parts:
            continue  # test fixtures are the one allowed exception
        seen: set[int] = set()
        with path.open("rb") as source:
            for token in tokenize.tokenize(source.readline):
                if token.type not in _SCANNED or token.start[0] in seen:
                    continue
                found = _PATTERN.search(token.string)
                if found:
                    seen.add(token.start[0])
                    hits.append(f"{path.relative_to(root)}:{token.start[0]}: '{found.group(0)}'")
    return hits


def test_no_engine_package_names_a_kind_of_unit_or_service() -> None:
    assert names_of_units_in(ENGINE) == []
    # Since the v0.5 engine was retired (H22) every service and shared package is held to the
    # same rule, with no allow-list beyond test fixtures.
    repo = ENGINE.parent
    for folder in ("services", "shared"):
        assert (repo / folder).is_dir() and names_of_units_in(repo / folder) == []
    assert not (repo / "services" / "sim-engine" / "wardsim_sim").exists()
    assert not (repo / "scenarios").exists()


def test_the_neutrality_test_fails_when_a_unit_is_named_in_an_engine_module(tmp_path: Path) -> None:
    module = tmp_path / "wardsim_world" / "wardsim_world" / "placement.py"
    module.parent.mkdir(parents=True)
    module.write_text("def place(case):\n    return case\n")
    assert names_of_units_in(tmp_path) == []
    module.write_text("def place(case):\n    if case.unit == 'emergency':\n        return 1\n")
    assert names_of_units_in(tmp_path) == [
        "wardsim_world/wardsim_world/placement.py:2: 'emergency'"
    ]
    # A fixture under a tests directory is allowed to name one.
    fixture = tmp_path / "wardsim_world" / "tests" / "test_x.py"
    fixture.parent.mkdir(parents=True)
    fixture.write_text("UNIT = 'emergency department'\n")
    assert len(names_of_units_in(tmp_path)) == 1


def test_the_neutrality_test_fails_when_a_story_is_named_in_an_engine_module(
    tmp_path: Path,
) -> None:
    module = tmp_path / "wardsim_world" / "wardsim_world" / "responsibility.py"
    module.parent.mkdir(parents=True)
    for line, word in (
        ("if patient.off_service:", "off_service"),
        ("CALL = 'rapid response'", "rapid response"),
        ("BUNDLE = 'a sepsis bundle'", "sepsis"),
        ("wait_for_cardiology()", "cardio"),
        ("the discharge order", "discharg"),
    ):
        module.write_text(f"{line}\n")
        assert names_of_units_in(tmp_path) == [
            f"wardsim_world/wardsim_world/responsibility.py:1: '{word}'"
        ], line
    module.write_text(
        "if patient.service not in unit.offers:\n    note('placed_outside_service')\n"
    )
    assert names_of_units_in(tmp_path) == []
    # A comment may say which story a mechanism came from; only code and strings are read.
    module.write_text("# grown from a sepsis bundle that was late\nx = 1\n")
    assert names_of_units_in(tmp_path) == []


def test_a_chain_can_be_exported_as_a_diagram_from_the_command_line(capsys) -> None:  # type: ignore[no-untyped-def]
    import argparse

    from wardsim_content.cli import add_content_commands, content_command

    parser = argparse.ArgumentParser()
    add_content_commands(parser.add_subparsers(dest="group"))
    args = parser.parse_args(
        ["content", "--content-dir", str(FIXTURES), "bpmn", "fixture-a", "back"]
    )
    assert content_command(args) == 0
    printed = capsys.readouterr().out
    assert printed.lstrip().startswith("<") and "definitions" in printed and "prepare" in printed
    missing = parser.parse_args(
        ["content", "--content-dir", str(FIXTURES), "bpmn", "fixture-a", "nowhere"]
    )
    assert content_command(missing) == 2
