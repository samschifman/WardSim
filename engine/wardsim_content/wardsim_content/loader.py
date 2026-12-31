# SPDX-License-Identifier: Apache-2.0
"""Finding, loading, hashing and checking content packages (ARCHITECTURE §7.2, §15).

A content directory looks like this::

    content/
      vocabulary/   services.yaml  needs.yaml  roles.yaml  points.yaml
      hospitals/<id>/     package.yaml  hospital.yaml  parameters.yaml  units/*.yaml
      populations/<id>/   package.yaml  population.yaml  parameters.yaml
      behaviours/<id>/    package.yaml  parameters.yaml
      disruptions/<id>.yaml
      runs/<name>.yaml

The directory is the package. Its **content hash** — over every file in it — is its identity.

Checking is in two parts. Each package is checked on its own (:func:`check_package`), and then the
three a run names are checked against each other (:func:`check_together`): the hospital's offered
services cover the population's required ones, every need a chain reads is one the population
draws, and every role a behaviour package keys by is one the hospital staffs. A gap is a problem
to be refused. Loading never invents a stand-in.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError

from wardsim_content.schema import (
    MAY_BIND,
    OWNERSHIP,
    ChartSection,
    ClinicalModel,
    DisruptionScript,
    GridAt,
    HospitalDefinition,
    Layout,
    LayoutStrip,
    LayoutUnit,
    LayoutWords,
    PackageKind,
    PackageManifest,
    Parameter,
    ParameterKind,
    ParameterSet,
    PopulationDefinition,
    RunManifest,
    Tests,
    UnitDefinition,
    Vocabulary,
    VocabularyKind,
)

FOLDERS = {
    PackageKind.HOSPITAL: "hospitals",
    PackageKind.POPULATION: "populations",
    PackageKind.BEHAVIOUR: "behaviours",
}


class ContentError(Exception):
    """Content that is missing or cannot be read at all."""


@dataclass(frozen=True)
class Problem:
    """Something wrong with content: where, and what."""

    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.where}: {self.message}"


@dataclass(frozen=True)
class Package:
    """A loaded package: its manifest, its parameters, and what its kind carries."""

    path: Path
    manifest: PackageManifest
    hash: str
    parameters: dict[str, Parameter] = field(default_factory=dict)
    hospital: HospitalDefinition | None = None
    units: dict[str, UnitDefinition] = field(default_factory=dict)
    population: PopulationDefinition | None = None
    #: How the viewer draws the hospital, if the package says (H40). See :func:`layout_of`.
    layout: Layout | None = None

    @property
    def id(self) -> str:
        return self.manifest.id

    @property
    def kind(self) -> PackageKind:
        return self.manifest.kind

    # ------------------------------------------------ what a package offers and asks

    def unit_definitions_in_use(self) -> list[UnitDefinition]:
        if self.hospital is None:
            return []
        used = {u.definition for u in self.hospital.units}
        return [self.units[name] for name in sorted(used) if name in self.units]

    def offers(self) -> set[str]:
        """Services this hospital answers: by a unit, or by a declared stand-in."""
        if self.hospital is None:
            return set()
        offered = {s for unit in self.unit_definitions_in_use() for s in unit.offers}
        return offered | {s.service for s in self.hospital.stand_ins}

    def requires(self) -> set[str]:
        """Services a population's journeys and sources ask for, or a hospital's chains ask for."""
        needed: set[str] = set()
        if self.population is not None:
            for source in self.population.sources:
                needed.add(source.service)
            for journey in self.population.journeys:
                needed.update(journey.services)
                for branch in journey.branches:
                    needed.update(branch.then)
        for unit in self.unit_definitions_in_use():
            for chain in unit.chains:
                for step in chain.steps:
                    needed.update(a.service for a in step.asks_for)
                    if step.waits_for:
                        needed.add(step.waits_for)
                for path in chain.paths.values():
                    needed.update(a.service for a in path.asks_for)
        return needed

    def draws(self) -> set[str]:
        """Patient needs a population draws."""
        if self.population is None:
            return set()
        drawn: set[str] = set()
        for journey in self.population.journeys:
            drawn.update(journey.needs)
            if journey.acuity:
                drawn.add(journey.acuity)
        return drawn

    def reads(self) -> set[str]:
        """Patient needs a hospital's chains read."""
        read: set[str] = set()
        for unit in self.unit_definitions_in_use():
            read.update(e.keyed_by for e in unit.equipment if e.keyed_by)
            for demand in unit.demand:
                read.update(demand.only_if)
                if demand.books and demand.books.duration.startswith("need:"):
                    read.add(demand.books.duration[5:])
            for chain in unit.chains:
                for step in chain.steps:
                    read.update(step.branches_on)
                    read.update(step.only_if)
                    if step.time_limit and step.time_limit.reads_need():
                        read.add(step.time_limit.reads_need() or "")
                    if step.how_long.startswith("need:"):
                        read.add(step.how_long[5:])
            for measure in unit.measures:
                if measure.where and measure.where.startswith("need:"):
                    read.add(measure.where[5:].split("=")[0])
        for parameter in self.parameters.values():
            if self.kind is PackageKind.HOSPITAL and parameter.keyed_by:
                read.add(parameter.keyed_by)
        return read

    def staffs(self) -> set[str]:
        """Roles a hospital actually employs."""
        if self.hospital is None:
            return set()
        return {role for unit in self.hospital.units for role, n in unit.staff.items() if n}

    def keys_by(self) -> set[str]:
        """Roles a behaviour package keys its parameters by."""
        if self.kind is not PackageKind.BEHAVIOUR:
            return set()
        keyed: set[str] = set()
        for parameter in self.parameters.values():
            if parameter.keyed_by == "role" and parameter.by_key:
                keyed.update(k for k in parameter.by_key if k != "default")
        return keyed

    def describe(self) -> dict[str, Any]:
        """What ``wardsim content describe`` shows."""
        return {
            "id": self.id,
            "kind": self.kind.value,
            "version": self.manifest.version,
            "hash": self.hash,
            "vocabularies": {k.value: v for k, v in self.manifest.vocabularies.items()},
            "offers": sorted(self.offers()),
            "requires": sorted(self.requires()),
            "draws": sorted(self.draws()),
            "reads": sorted(self.reads()),
            "staffs": sorted(self.staffs()),
            "keysBy": sorted(self.keys_by()),
            "parameters": len(self.parameters),
            "contributes": list(self.manifest.plugins.contributes),
            "binds": dict(self.manifest.plugins.binds),
        }


# --------------------------------------------------------------------------- reading


def read_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ContentError(f"{path} does not exist") from exc
    except yaml.YAMLError as exc:
        raise ContentError(f"{path} is not valid YAML: {exc}") from exc


def _model[M: BaseModel](model: type[M], path: Path) -> M:
    data = read_yaml(path)
    try:
        return model.model_validate(data or {})
    except ValidationError as exc:
        lines = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['msg']}" for e in exc.errors()
        )
        raise ContentError(f"{path}: {lines}") from exc


#: Files a package carries for people, not for the simulator: they never change a run, so they
#: are not part of a package's identity (decision 395).
DOCUMENTATION_SUFFIXES = frozenset({".md", ".markdown", ".rst"})
YAML_SUFFIXES = frozenset({".yaml", ".yml"})


def _canonical(data: Any) -> Any:
    """Parsed YAML in a form JSON can write: mapping keys as text, dates as ISO text. Mapping order
    is kept, never sorted: the engine reads some mappings in order (a step's ``branches_on`` takes
    the first rule that matches), so an order is behaviour."""
    if isinstance(data, dict):
        return {str(k): _canonical(v) for k, v in data.items()}
    if isinstance(data, list | tuple):
        return [_canonical(v) for v in data]
    if isinstance(data, datetime.date | datetime.datetime):
        return data.isoformat()
    return data


def file_digest_part(file: Path) -> bytes:
    """What of one file is a package's identity: YAML as parsed, in the order it is written
    (comments and layout do not count; order does), any other file's bytes. A YAML file that does
    not parse counts by its bytes."""
    if file.suffix in YAML_SUFFIXES:
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
        except (yaml.YAMLError, UnicodeDecodeError):
            return file.read_bytes()
        text = json.dumps(_canonical(data), separators=(",", ":"))  # order kept
        return b"yaml\0" + text.encode()
    return file.read_bytes()


def content_hash(path: Path) -> str:
    """SHA-256 over what a package directory gives a run: each file's relative path and what of
    it the simulator reads — YAML as parsed, any other file's bytes. Documentation (markdown) is
    left out, so a README or a comment never changes a run's identity (decision 395)."""
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        relative = file.relative_to(path).as_posix()
        if "__pycache__" in relative or relative.endswith(".pyc"):
            continue
        if file.suffix.lower() in DOCUMENTATION_SUFFIXES:
            continue
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(file_digest_part(file))
        digest.update(b"\0")
    return digest.hexdigest()


def load_package(path: Path, base: Package | None = None) -> Package:
    """Load one package directory. Raises :class:`ContentError` if it cannot be read.

    With ``base`` — the package this one extends — the directory need hold only what differs:
    a parameter, a unit definition, the hospital or population definition. Anything it does not
    state comes from the base. Its hash covers both, so a change to either changes its identity.
    """
    manifest = _model(PackageManifest, path / "package.yaml")
    if base is not None:
        return _extend(path, manifest, base)
    parameters: dict[str, Parameter] = {}
    if (path / "parameters.yaml").exists():
        loaded = _model(ParameterSet, path / "parameters.yaml")
        names = [p.name for p in loaded.parameters]
        duplicates = sorted({n for n in names if names.count(n) > 1})
        if duplicates:
            raise ContentError(f"{path}/parameters.yaml: defined twice: {duplicates}")
        parameters = loaded.by_name()
    hospital, units, population, layout = None, {}, None, None
    if manifest.kind is PackageKind.HOSPITAL:
        hospital = _model(HospitalDefinition, path / "hospital.yaml")
        if (path / "layout.yaml").exists():
            layout = _model(Layout, path / "layout.yaml")
        for file in sorted((path / "units").glob("*.yaml")):
            if file.name.endswith(".patch.yaml"):
                raise ContentError(f"{file}: only a package that extends another may patch it")
            unit = _model(UnitDefinition, file)
            if unit.unit_definition in units:
                raise ContentError(f"{file}: unit definition '{unit.unit_definition}' twice")
            units[unit.unit_definition] = unit
    elif manifest.kind is PackageKind.POPULATION:
        population = _model(PopulationDefinition, path / "population.yaml")
    return Package(
        path=path,
        manifest=manifest,
        hash=content_hash(path),
        parameters=parameters,
        hospital=hospital,
        units=units,
        population=population,
        layout=layout,
    )


#: The chart a patient's record falls into when the layout does not say (H40), by FHIR type.
DEFAULT_CHART = (
    ("encounters", "Encounters", ("Encounter",)),
    ("problems", "Problems", ("Condition",)),
    ("orders", "Orders", ("ServiceRequest", "Task")),
    ("results", "Results", ("Observation", "DiagnosticReport")),
    ("medications", "Medications", ("MedicationRequest", "MedicationAdministration")),
    ("appointments", "Appointments", ("Appointment",)),
    ("notes", "Notes and messages", ("Communication",)),
)
#: Units across the default board before it starts a new row.
DEFAULT_COLUMNS = 3


def _words(kind: str) -> LayoutWords:
    """Words for a kind with none given: its code as words."""
    one = kind.replace("-", " ")
    return LayoutWords(kind=kind, label=one[:1].upper() + one[1:] + "s", one=one)


def layout_of(package: Package) -> Layout:
    """How the viewer draws a hospital package: its own ``layout.yaml``, or a usable default —
    one panel a unit, in the order the hospital lists them, each kind of place under its own
    code as words, an occupancy strip a unit, and the usual sections of a chart (H40)."""
    if package.layout is not None:
        return package.layout
    hospital = package.hospital
    if hospital is None:
        return Layout()
    board: list[LayoutUnit] = []
    strips: list[LayoutStrip] = []
    devices: dict[str, LayoutWords] = {}
    for i, instance in enumerate(hospital.units):
        definition = package.units.get(instance.definition)
        kinds = [p.kind for p in definition.places] if definition else []
        board.append(
            LayoutUnit(
                unit=instance.id,
                at=GridAt(col=i % DEFAULT_COLUMNS + 1, row=i // DEFAULT_COLUMNS + 1),
                places=tuple(_words(k) for k in kinds),
            )
        )
        held = [k for k in kinds if instance.places.get(k)]
        if held:
            strips.append(
                LayoutStrip(
                    label=f"{instance.id}: {_words(held[-1]).label.lower()}",
                    unit=instance.id,
                    form="occupancy",
                    place=held[-1],
                )
            )
        for kit in definition.equipment if definition else ():
            devices.setdefault(kit.kind, _words(kit.kind))
    return Layout(
        board=tuple(board),
        strips=tuple(strips),
        chart=tuple(
            ChartSection(section=s, label=label, resources=r) for s, label, r in DEFAULT_CHART
        ),
        devices=tuple(devices[k] for k in sorted(devices)),
    )


def calling_rules_of(package: Package) -> dict[str, list[dict[str, Any]]]:
    """The hospital's own published calling rules, as the viewer reads them (0.10.1, decision
    433): for each unit whose ``calls`` adds up a score, the total at which it asks for a review
    and the total at which it calls the team; and, for each score, the codes its template writes
    the total under, so a reader of the record knows the score's Observation when it sees one.
    Nothing here is a judgement: it restates the rule content already holds."""
    hospital = package.hospital
    if hospital is None:
        return {"scores": [], "calls": []}
    calls: list[dict[str, Any]] = []
    codes: dict[str, dict[str, Any]] = {}
    for instance in hospital.units:
        definition = package.units.get(instance.definition)
        if definition is None:
            continue
        rule = definition.calls
        if rule is not None and rule.score:
            calls.append(
                {
                    "unit": instance.id,
                    "score": rule.score,
                    "review": rule.review.level if rule.review else None,
                    "call": rule.level,
                }
            )
        for due in definition.dues:
            if not due.score or not due.documents_as:
                continue
            written = definition.templates.get(due.documents_as)
            resources = written if isinstance(written, list) else [written] if written else []
            for resource in resources:
                body = resource.get("body", {})
                if "{score}" not in json.dumps(body):
                    continue
                code = body.get("code", {})
                found = codes.setdefault(
                    due.score, {"score": due.score, "label": None, "codes": []}
                )
                found["label"] = found["label"] or code.get("text")
                for coding in code.get("coding", []):
                    pair = {"system": coding.get("system"), "code": coding.get("code")}
                    if pair not in found["codes"]:
                        found["codes"].append(pair)
    return {"scores": [codes[k] for k in sorted(codes)], "calls": calls}


def _check_layout(
    package: Package, vocabularies: dict[VocabularyKind, Vocabulary], bad: Any
) -> None:
    layout, hospital = package.layout, package.hospital
    if layout is None or hospital is None:
        return
    here = "layout"
    instances = {u.id: u for u in hospital.units}
    if layout.codes:
        # A short name is given only for a code the package's own templates write (0.10.1): the
        # code was verified there, and none is written here by hand.
        written = json.dumps([d.templates for d in package.units.values()])
        for named in layout.codes:
            if f'"code": "{named.code}"' not in written:
                bad(f"names code '{named.code}', which no template of this package writes", here)
    seen: set[str] = set()
    for entry in layout.board:
        if entry.unit not in instances:
            bad(f"draws unknown unit '{entry.unit}'", here)
            continue
        if entry.unit in seen:
            bad(f"draws unit '{entry.unit}' twice", here)
        seen.add(entry.unit)
        definition = package.units.get(instances[entry.unit].definition)
        kinds = {p.kind for p in definition.places} if definition else set()
        for words in entry.places:
            if words.kind not in kinds:
                bad(f"names place kind '{words.kind}', which unit {entry.unit} does not have", here)
    for strip in layout.strips:
        if strip.unit not in instances:
            bad(f"has a strip for unknown unit '{strip.unit}'", here)
            continue
        definition = package.units.get(instances[strip.unit].definition)
        if definition and strip.place and strip.place not in {p.kind for p in definition.places}:
            bad(f"strip '{strip.label}' counts unknown place kind '{strip.place}'", here)
        if definition and strip.role and strip.role not in definition.roles:
            bad(f"strip '{strip.label}' counts unknown role '{strip.role}'", here)
    needs = vocabularies.get(VocabularyKind.NEEDS)
    if layout.acuity and needs is not None and layout.acuity not in needs.codes():
        bad(f"colours tokens by '{layout.acuity}', which is not a need", here)
    kits = {k.kind for unit in package.units.values() for k in unit.equipment}
    for words in layout.devices:
        if words.kind not in kits:
            bad(f"names device kind '{words.kind}', which no unit has", here)
    sections = [c.section for c in layout.chart]
    if len(sections) != len(set(sections)):
        bad("names a chart section twice", here)


#: The field that names an item of a list in a unit definition, for a patch's ``[name]``.
_ITEM_KEYS = (
    *("chain", "step", "kind", "role", "service", "name", "ask", "source"),
    *("due", "team", "episode", "reading", "consequence", "journey"),
)


def staff_number(package: Package, given: int | str) -> int:
    """How many people a unit's staffing gives: a number, or a ``staff_count`` parameter's."""
    if isinstance(given, int):
        return given
    parameter = package.parameters.get(given[6:])
    if parameter is None or parameter.value is None or parameter.value.value is None:
        return 0
    return int(float(parameter.value.value))


def _patch_unit(file: Path, units: dict[str, UnitDefinition]) -> tuple[str, UnitDefinition]:
    """Change some lines of a unit definition the base package has (H39).

    A ``units/<name>.patch.yaml`` holds ``patch: <unit definition>`` and ``set:``, a map from a
    path to the value to put there. A path is dotted; ``[3]`` is an index into a list and
    ``[first-look]`` the item whose id (``chain``, ``step``, ``kind``, ``role``, ``service``, …) is
    ``first-look``. ``add:`` maps a path to a list to the items to put at its end (part 6, stage C).
    The result is checked as a whole unit definition, as any other.
    """
    raw = yaml.safe_load(file.read_text()) or {}
    name = raw.get("patch")
    if not isinstance(name, str) or name not in units:
        raise ContentError(f"{file}: patches '{name}', which the base package does not have")
    data = units[name].model_dump(by_alias=True, exclude_unset=False, mode="json")
    _apply_patch(file, raw, data)
    try:
        return name, UnitDefinition.model_validate(data)
    except ValueError as exc:
        raise ContentError(f"{file}: the patched unit definition is not valid: {exc}") from exc


def _patch_whole[M: BaseModel](file: Path, base: M | None) -> M:
    """The same for a package's one ``hospital`` or ``population`` file (part 6, stage D):
    ``hospital.patch.yaml``, ``population.patch.yaml``, with ``set:`` and ``add:``."""
    if base is None:
        raise ContentError(f"{file}: patches what the base package does not have")
    data = base.model_dump(by_alias=True, exclude_unset=False, mode="json")
    _apply_patch(file, yaml.safe_load(file.read_text()) or {}, data)
    try:
        return type(base).model_validate(data)
    except ValueError as exc:
        raise ContentError(f"{file}: what it patches is not valid: {exc}") from exc


def _apply_patch(file: Path, raw: dict[str, Any], data: dict[str, Any]) -> None:
    for dotted, value in (raw.get("set") or {}).items():
        try:
            _set_path(data, str(dotted), value)
        except (KeyError, IndexError, TypeError, StopIteration) as exc:
            raise ContentError(f"{file}: cannot set '{dotted}': nothing there") from exc
    for dotted, items in (raw.get("add") or {}).items():
        try:
            there = _at_path(data, str(dotted))
        except (KeyError, IndexError, TypeError, StopIteration) as exc:
            raise ContentError(f"{file}: cannot add to '{dotted}': nothing there") from exc
        if not isinstance(there, list) or not isinstance(items, list):
            raise ContentError(f"{file}: cannot add to '{dotted}': it is not a list")
        there.extend(items)


def _at_path(data: Any, dotted: str) -> Any:
    """What is at a path, as :func:`_set_path` reads one."""
    import re

    target = data
    for part in (p for p in re.split(r"\.(?![^\[]*\])", dotted) if p):
        match = re.fullmatch(r"([\w\-]+)((?:\[[^\]]+\])*)", part)
        if match is None:
            raise KeyError(part)
        target = target[match.group(1)]
        for selector in re.findall(r"\[([^\]]+)\]", match.group(2)):
            if selector.isdigit():
                target = target[int(selector)]
            else:
                target = next(
                    item
                    for item in target
                    if isinstance(item, dict) and any(item.get(k) == selector for k in _ITEM_KEYS)
                )
    return target


def _set_path(data: Any, dotted: str, value: Any) -> None:
    import re

    parts = [p for p in re.split(r"\.(?![^\[]*\])", dotted) if p]
    target = data
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        match = re.fullmatch(r"([\w\-]+)((?:\[[^\]]+\])*)", part)
        if match is None:
            raise KeyError(part)
        key, selectors = match.group(1), re.findall(r"\[([^\]]+)\]", match.group(2))
        if not selectors:
            if last:
                target[key] = value
                return
            target = target.setdefault(key, {})
            continue
        target = target[key]
        for j, selector in enumerate(selectors):
            if selector.isdigit():
                index = int(selector)
            else:
                index = next(
                    n
                    for n, item in enumerate(target)
                    if isinstance(item, dict) and any(item.get(k) == selector for k in _ITEM_KEYS)
                )
            if last and j == len(selectors) - 1:
                target[index] = value
                return
            target = target[index]


def _extend(path: Path, manifest: PackageManifest, base: Package) -> Package:
    """Lay a package directory over the package it extends."""
    if base.kind is not manifest.kind:
        raise ContentError(
            f"{path} extends a {base.kind.value} package but is a {manifest.kind.value}"
        )
    parameters = dict(base.parameters)
    if (path / "parameters.yaml").exists():
        parameters.update(_model(ParameterSet, path / "parameters.yaml").by_name())
    hospital, units, population = base.hospital, dict(base.units), base.population
    layout = base.layout
    if manifest.kind is PackageKind.HOSPITAL:
        if (path / "hospital.yaml").exists():
            hospital = _model(HospitalDefinition, path / "hospital.yaml")
            layout = None  # a hospital of its own is drawn its own way, or by the default
        elif (path / "hospital.patch.yaml").exists():
            hospital = _patch_whole(path / "hospital.patch.yaml", hospital)
        if (path / "layout.yaml").exists():
            layout = _model(Layout, path / "layout.yaml")
        for file in sorted((path / "units").glob("*.yaml")):
            if file.name.endswith(".patch.yaml"):
                continue
            unit = _model(UnitDefinition, file)
            units[unit.unit_definition] = unit
        for file in sorted((path / "units").glob("*.patch.yaml")):
            name, patched = _patch_unit(file, units)
            units[name] = patched
    elif manifest.kind is PackageKind.POPULATION and (path / "population.yaml").exists():
        population = _model(PopulationDefinition, path / "population.yaml")
    elif manifest.kind is PackageKind.POPULATION and (path / "population.patch.yaml").exists():
        population = _patch_whole(path / "population.patch.yaml", population)
    vocabularies = {**base.manifest.vocabularies, **manifest.vocabularies}
    binds = {**base.manifest.plugins.binds, **manifest.plugins.binds}
    contributes = (*base.manifest.plugins.contributes, *manifest.plugins.contributes)
    merged = manifest.model_copy(
        update={
            "demonstration": manifest.demonstration or base.manifest.demonstration,
            "vocabularies": vocabularies,
            "plugins": manifest.plugins.model_copy(
                update={"binds": binds, "contributes": contributes}
            ),
        }
    )
    digest = hashlib.sha256(f"{content_hash(path)}+{base.hash}".encode()).hexdigest()
    return Package(
        path=path,
        manifest=merged,
        hash=digest,
        parameters=parameters,
        hospital=hospital,
        units=units,
        population=population,
        layout=layout,
    )


class ContentLibrary:
    """A mounted content directory."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def vocabularies(self) -> dict[VocabularyKind, Vocabulary]:
        folder = self.root / "vocabulary"
        found: dict[VocabularyKind, Vocabulary] = {}
        for file in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
            vocabulary = _model(Vocabulary, file)
            if vocabulary.vocabulary in found:
                raise ContentError(f"{file}: a second '{vocabulary.vocabulary.value}' vocabulary")
            found[vocabulary.vocabulary] = vocabulary
        return found

    def package_ids(self, kind: PackageKind) -> list[str]:
        folder = self.root / FOLDERS[kind]
        if not folder.is_dir():
            return []
        return sorted(p.parent.name for p in folder.glob("*/package.yaml"))

    def package(self, kind: PackageKind, package_id: str, _seen: tuple[str, ...] = ()) -> Package:
        path = self.root / FOLDERS[kind] / package_id
        if not (path / "package.yaml").exists():
            known = ", ".join(self.package_ids(kind)) or "none"
            raise ContentError(f"there is no {kind.value} package '{package_id}' (have: {known})")
        if package_id in _seen:
            raise ContentError(f"{kind.value} packages extend each other in a circle: {_seen}")
        manifest = _model(PackageManifest, path / "package.yaml")
        base = None
        if manifest.extends:
            base = self.package(kind, manifest.extends, (*_seen, package_id))
        package = load_package(path, base)
        if package.kind is not kind:
            raise ContentError(f"{path} declares itself a {package.kind.value} package")
        return package

    def run_manifest(self, name: str) -> RunManifest:
        return _model(RunManifest, self.root / "runs" / f"{name}.yaml")

    def disruption(self, name: str) -> DisruptionScript:
        return _model(DisruptionScript, self.root / "disruptions" / f"{name}.yaml")

    def listing(self) -> dict[str, list[str]]:
        return {
            "vocabularies": sorted(k.value for k in self.vocabularies()),
            **{FOLDERS[kind]: self.package_ids(kind) for kind in PackageKind},
        }


# -------------------------------------------------------------------------- checking


def _refs(package: Package) -> list[tuple[str, str]]:
    """Every ``param:`` reference a package's content makes: (where, parameter name)."""
    out: list[tuple[str, str]] = []

    def add(where: str, ref: str | None) -> None:
        if ref and ref.startswith("param:"):
            out.append((where, ref[6:]))

    if package.hospital is not None:
        for stand_in in package.hospital.stand_ins:
            add(f"stand-in {stand_in.service}", stand_in.time)
            add(f"stand-in {stand_in.service}", stand_in.hours)
            add(f"stand-in {stand_in.service}", stand_in.not_yet)
        if package.hospital.travel:
            add("travel", package.hospital.travel.default)
            for pair, ref in package.hospital.travel.between.items():
                add(f"travel {pair}", ref)
    for unit in package.units.values():
        here = f"unit {unit.unit_definition}"
        for load in unit.caseload:
            add(f"{here} caseload {load.role}", load.limit)
        for kit in unit.equipment:
            for kit_ref in (
                kit.cleaned,
                kit.faults,
                kit.repair,
                kit.maintenance_every,
                kit.maintenance_takes,
            ):
                add(f"{here} equipment {kit.kind}", kit_ref)
        for place in unit.places:
            add(f"{here} place {place.kind}", place.staffed_hours)
        # Part 2.5: timetables (M7), dues (M8), calls (M9).
        for table in unit.timetables:
            for moment in table.at:
                add(f"{here} timetable {table.timetable}", moment)
        for due in unit.dues:
            for due_ref in (
                due.how_long,
                due.every,
                due.first,
                due.rate,
                due.lapses_after,
                due.consequence,
                *(band.every for band in due.every_by_score),
            ):
                add(f"{here} due {due.due}", due_ref)
        if unit.foretells is not None:
            told = unit.foretells
            for told_ref in (
                told.at,
                told.share,
                told.exact,
                told.within_a_day,
                told.beyond,
                told.early,
            ):
                add(f"{here} foretells", told_ref)
        if unit.tests is not None:
            add(f"{here} tests", unit.tests.looks)
            for occasion in unit.tests.occasions:
                for test_ref in (occasion.share, occasion.at, occasion.after):
                    add(f"{here} tests {occasion.occasion}", test_ref)
        if unit.calls is not None:
            add(f"{here} calls", unit.calls.day)
            add(f"{here} calls", unit.calls.consequence)
            if unit.calls.concern is not None:
                add(f"{here} calls", unit.calls.concern.share)
                add(f"{here} calls", unit.calls.concern.otherwise)
                add(f"{here} calls", unit.calls.concern.begins_in_shift)
                add(f"{here} calls", unit.calls.concern.written)
                add(f"{here} calls", unit.calls.concern.asks_review)
        for demand in unit.demand:
            if demand.books:
                add(f"{here} booking", demand.books.duration)
                for session in demand.books.sessions:
                    add(f"{here} booking", session)
                add(f"{here} booking", demand.books.arrive_before)
            if demand.gives_up:
                add(f"{here} demand {demand.service}", demand.gives_up.after)
            if demand.slot_ownership:
                add(f"{here} slot ownership", demand.slot_ownership.release_before_start)
        for chain in unit.chains:
            for step in chain.steps:
                at = f"{here} chain {chain.chain} step {step.step}"
                add(at, step.how_long)
                add(at, step.when_fit)
                if step.judged is not None:
                    add(at, step.judged.hours)
                    add(at, step.judged.within)
                    add(at, step.judged.share)
                    add(at, step.judged.share_asked)
                add(at, step.when_allowed)
                for act in step.exposes:
                    add(at, act.lasts)
                if step.reserves is not None:
                    add(at, step.reserves.kept_for)
                if step.placing is not None:
                    add(at, step.placing.longest)
                if step.moves is not None:
                    add(at, step.moves.longest)
                if step.window is not None:
                    for window_ref in (
                        step.window.before,
                        step.window.after,
                        step.window.consequence,
                    ):
                        add(at, window_ref)
                if step.together is not None:
                    add(at, step.together.within)
                if step.time_limit and step.time_limit.deadline:
                    add(at, step.time_limit.deadline.offset)
    if package.population is not None:
        for source in package.population.sources:
            for curve in (
                source.per_day,
                source.by_hour,
                source.by_weekday,
                source.by_month,
                source.punctuality,
                source.no_show,
                source.cancelled,
            ):
                add(f"source {source.source}", curve)
        for journey in package.population.journeys:
            at = f"journey {journey.journey}"
            add(at, journey.share)
            add(at, journey.acuity_shares)
            for ref in journey.needs.values():
                add(at, ref)
            if journey.course is not None:
                for course_ref in (
                    journey.course.worsen,
                    journey.course.onset,
                    journey.course.rate,
                    journey.course.improve_rate,
                ):
                    add(at, course_ref)
        clinical = package.population.clinical
        if clinical is not None:
            for kind in clinical.episodes:
                at = f"episode {kind.episode}"
                for maybe in (kind.pace, kind.chance, kind.onset, kind.hazard):
                    add(at, maybe)
                for each in (*kind.sizes.values(), *kind.more_likely_with.values()):
                    add(at, each)
                for response in kind.responds.values():
                    for maybe in (
                        response.lasts,
                        response.fades,
                        response.chance_at_onset,
                        response.chance_lost,
                        response.otherwise_lasts,
                    ):
                        add(at, maybe)
            for consequence in clinical.consequences:
                add(f"consequence {consequence.consequence}", consequence.after)
                for drawn in (*consequence.draws.values(), *consequence.asked_with.values()):
                    add(f"consequence {consequence.consequence}", drawn)
            if clinical.leaving is not None:
                add("leaving", clinical.leaving.window)
                returns = clinical.leaving.returns
                if returns is not None:
                    for each in (
                        returns.by_signs,
                        returns.after,
                        returns.per_day_of_care_left,
                        returns.after_care_left,
                        *returns.draws.values(),
                    ):
                        add("leaving", each)
            if clinical.backgrounds is not None:
                b = clinical.backgrounds
                for maybe in (b.age_mix, b.class_shares, b.within, b.tilts, b.odds):
                    add("backgrounds", maybe)
                for detail in b.then:
                    add("backgrounds", detail.details)
                for each_mark in b.marks:
                    add("backgrounds", each_mark.share)
            for reading in clinical.readings:
                at = f"reading {reading.reading}"
                for maybe in (reading.resting, reading.noise, reading.artefact):
                    add(at, maybe)
                add(at, reading.artefact_size)
                for each in (*reading.shifts.values(), *reading.per_dimension.values()):
                    add(at, each)
        if package.population.identity is not None:
            add("identity", package.population.identity.age)
            add("identity", package.population.identity.sex)
    return out


def _check_tests(
    unit: UnitDefinition,
    tests: Tests,
    known: Callable[[VocabularyKind, str, str], None],
    bad: Callable[..., None],
    where: str,
) -> None:
    """A unit's tests name services, roles, templates and work that are there."""
    flags = {"taken_by": "collects", "seen_by": "sees_results", "given_by": "treats_result"}
    chains = {c.chain: c for c in unit.chains}
    for part, flag in flags.items():
        service = getattr(tests, part)
        known(VocabularyKind.SERVICES, service, where)
        chain = next((chains.get(d.chain) for d in unit.demand if d.service == service), None)
        if chain is None or not any(getattr(s, flag) for s in chain.steps):
            bad(f"tests: '{service}' is not work here with a step that {flag}", where)
    known(VocabularyKind.SERVICES, tests.examined_by, where)
    for maybe in (tests.tell_service, tests.review_service):
        if maybe:
            known(VocabularyKind.SERVICES, maybe, where)
    known(VocabularyKind.ROLES, tests.told, where)
    known(VocabularyKind.ROLES, tests.acts, where)
    if tests.again and tests.again not in {o.occasion for o in tests.occasions}:
        bad(f"tests: again names unknown occasion '{tests.again}'", where)
    limited = {limit.reading for limit in tests.limits}
    for occasion in tests.occasions:
        if missing := set(occasion.readings) - limited:
            bad(f"tests '{occasion.occasion}': no limits for {sorted(missing)}", where)
    written = [
        *(getattr(tests, f) for f in ("telephoned_as", "to_see_as", "seen_as")),
        *(tests.lapsed_as, tests.signed_out_as),
        *(t for o in tests.occasions for t in (o.asked_as, o.back_as)),
    ]
    for template in written:
        if template and template not in unit.templates:
            bad(f"tests write unknown template '{template}'", where)


def check_package(
    package: Package, vocabularies: dict[VocabularyKind, Vocabulary]
) -> list[Problem]:
    """Is this package well-formed on its own?"""
    problems: list[Problem] = []
    here = f"{package.kind.value} '{package.id}'"

    def bad(message: str, where: str = here) -> None:
        problems.append(Problem(where, message))

    # The vocabularies it is written against exist, at that version.
    for kind, version in package.manifest.vocabularies.items():
        present = vocabularies.get(kind)
        if present is None:
            bad(f"is written against a '{kind.value}' vocabulary that is not present")
        elif present.version != version:
            bad(
                f"is written against '{kind.value}' version {version}; "
                f"version {present.version} is present"
            )

    def known(kind: VocabularyKind, code: str, where: str) -> None:
        vocabulary = vocabularies.get(kind)
        if vocabulary is None:
            return  # already reported, or the package does not use that vocabulary
        if kind not in package.manifest.vocabularies:
            bad(f"uses the '{kind.value}' vocabulary without declaring a version of it")
        if code not in vocabulary.codes():
            bad(f"'{code}' is not in the {kind.value} vocabulary", where)

    # Parameters: of a kind this package may carry, and every one referred to exists.
    allowed = OWNERSHIP[package.kind]
    for parameter in package.parameters.values():
        if parameter.kind not in allowed:
            owner = next(k.value for k, kinds in OWNERSHIP.items() if parameter.kind in kinds)
            bad(
                f"parameter '{parameter.name}' is of kind '{parameter.kind.value}', "
                f"which only a {owner} package may carry"
            )
        if not parameter.traces_to and parameter.confidence != "Assumed":
            bad(f"parameter '{parameter.name}' traces to no register row and is not marked Assumed")
    for where, name in _refs(package):
        if name not in package.parameters:
            bad(f"needs parameter '{name}', which nobody sets", f"{here}, {where}")

    # Plug-in bindings: only the plug-ins this kind of package may bind.
    for plugin in package.manifest.plugins.binds:
        if plugin not in MAY_BIND[package.kind]:
            bad(f"a {package.kind.value} package may not bind the '{plugin}' plug-in")

    _check_layout(package, vocabularies, bad)
    if package.hospital is not None:
        points = set()
        for instance in package.hospital.units:
            definition = package.units.get(instance.definition)
            where = f"{here}, unit {instance.id}"
            if definition is None:
                bad(f"is of unknown unit definition '{instance.definition}'", where)
                continue
            place_kinds = {p.kind for p in definition.places}
            for place in instance.places:
                if place not in place_kinds:
                    bad(f"has places of kind '{place}', which its definition does not have", where)
            for role, shifts in instance.staff.items():
                if role not in definition.roles:
                    bad(f"staffs role '{role}', which its definition does not use", where)
                for shift, given in shifts.items():
                    if shift not in package.hospital.shifts:
                        bad(f"staffs unknown shift '{shift}'", where)
                    if isinstance(given, str):
                        counted = package.parameters.get(given[6:])
                        if counted is None or counted.kind is not ParameterKind.STAFF_COUNT:
                            bad(f"staffs {role} on {shift} by '{given}', no staff_count", where)
            for role in definition.roles:
                if not instance.staff.get(role):
                    bad(f"has nobody in role '{role}', which its work needs", where)
            unit_ids = {u.id for u in package.hospital.units}
            for role, others in instance.may_work_in.items():
                for other in others:
                    if other not in unit_ids:
                        bad(f"lets {role} work in unknown unit '{other}'", where)
            for code, by_role in instance.qualified.items():
                known(VocabularyKind.QUALIFICATIONS, code, where)
                for role, holders in by_role.items():
                    for shift, count in holders.items():
                        staffed = instance.staff.get(role, {}).get(shift, 0)
                        if count > staff_number(package, staffed):
                            bad(f"has more {role} on {shift} holding '{code}' than staff", where)
        travel = package.hospital.travel
        if travel is not None and travel.escort is not None:
            escort_unit = next(
                (u for u in package.hospital.units if u.id == travel.escort.unit), None
            )
            if escort_unit is None or not escort_unit.staff.get(travel.escort.role):
                bad(
                    f"escorts patients with {travel.escort.role} of unit {travel.escort.unit}, "
                    "who are not there"
                )
        if package.hospital.staff_move_service:
            known(
                VocabularyKind.SERVICES, package.hospital.staff_move_service, f"{here}, staff moves"
            )
        for role, codes in package.hospital.role_qualifications.items():
            known(VocabularyKind.ROLES, role, f"{here}, role qualifications")
            for code in codes:
                known(VocabularyKind.QUALIFICATIONS, code, f"{here}, role qualifications")
        for shift_name, shift_spec in package.hospital.shifts.items():
            for day in shift_spec.days:
                if day.lower()[:3] not in ("mon", "tue", "wed", "thu", "fri", "sat", "sun"):
                    bad(f"shift '{shift_name}' runs on unknown day '{day}'")
        ids = [u.id for u in package.hospital.units]
        if len(ids) != len(set(ids)):
            bad("has two units with the same id")
        for stand_in in package.hospital.stand_ins:
            known(VocabularyKind.SERVICES, stand_in.service, f"{here}, stand-in")
            drawn = package.parameters.get(stand_in.time[6:])
            if drawn and drawn.kind is not ParameterKind.STAND_IN_TIME:
                bad(f"stand-in '{stand_in.service}' must use a stand_in_time parameter")
        stand_in_services = {s.service for s in package.hospital.stand_ins}
        # Teams (part 2.5, M3): each a unit of this hospital, with what it says in its unit.
        instances = {u.id: u for u in package.hospital.units}
        team_roles: dict[str, list[str]] = {}
        for team in package.hospital.teams:
            at = f"{here}, team {team.team}"
            known(VocabularyKind.SERVICES, team.service, at)
            if team.until:
                known(VocabularyKind.SERVICES, team.until, at)
            for need in team.only_if:
                known(VocabularyKind.NEEDS, need, at)
            team_unit = instances.get(team.team)
            unit_def = package.units.get(team_unit.definition) if team_unit else None
            if team_unit is None or unit_def is None:
                bad("is not a unit of the hospital", at)
                continue
            for role in team_unit.staff:
                team_roles.setdefault(role, []).append(team.team)
            chains = {c.chain for c in unit_def.chains}
            if team.take_up and team.take_up not in chains:
                bad(f"takes patients up with unknown chain '{team.take_up}'", at)
            for template in (team.documents_as, team.documents_cover_as,
                             team.documents_assigned_as, team.documents_release_as):  # fmt: skip
                if template and template not in unit_def.templates:
                    bad(f"documents an unknown template '{template}'", at)
        for unit in package.units.values():
            where = f"{here}, unit definition {unit.unit_definition}"
            place_kinds = {p.kind for p in unit.places}
            equipment_kinds = {e.kind for e in unit.equipment}
            for service in unit.offers:
                known(VocabularyKind.SERVICES, service, where)
            for role in unit.roles:
                known(VocabularyKind.ROLES, role, where)
            waiting_kinds = {p.kind for p in unit.places if p.waiting}
            for waiting_kind in unit.waiting:
                if waiting_kind not in waiting_kinds:
                    bad(f"waits in '{waiting_kind}', which is not one of its waiting areas", where)
            if unit.calls is not None:
                known(VocabularyKind.SERVICES, unit.calls.service, where)
            for due in unit.dues:
                if due.who not in unit.roles:
                    bad(f"due '{due.due}' is done by role '{due.who}', not one it lists", where)
                if due.documents_as and due.documents_as not in unit.templates:
                    bad(f"due '{due.due}' writes unknown template '{due.documents_as}'", where)
            if unit.foretells is not None and unit.foretells.documents_as not in unit.templates:
                bad(f"foretells with unknown template '{unit.foretells.documents_as}'", where)
            if unit.tests is not None:
                _check_tests(unit, unit.tests, known, bad, where)
            for step in (s for c in unit.chains for s in c.steps):
                occasions = {o.occasion for o in unit.tests.occasions} if unit.tests else set()
                if step.asks_tests and step.asks_tests not in occasions:
                    bad(f"step '{step.step}' asks unknown tests '{step.asks_tests}'", where)
            for chain in unit.chains:
                if chain.documents_on_hold and chain.documents_on_hold not in unit.templates:
                    bad(f"chain {chain.chain} documents an unknown template on hold", where)
            devices = vocabularies.get(VocabularyKind.DEVICES)
            own = {k.code for k in package.hospital.device_kinds}
            for kit in unit.equipment:
                if kit.at is not None and kit.at not in place_kinds:
                    bad(f"equipment '{kit.kind}' stands at unknown place kind '{kit.at}'", where)
                if devices is not None and VocabularyKind.DEVICES in package.manifest.vocabularies:
                    # A kind of device is in the shared library or one the hospital adds (Q5b).
                    if kit.kind not in devices.codes() | own:
                        bad(
                            f"device kind '{kit.kind}' is in neither the device library nor "
                            "the hospital's own device_kinds",
                            where,
                        )
            for load in unit.caseload:
                if load.role not in unit.roles:
                    bad(f"has a caseload for role '{load.role}', which it does not use", where)
                for place_kind in load.places:
                    if place_kind not in place_kinds:
                        bad(f"has a caseload over unknown place kind '{place_kind}'", where)
                if load.cover_service:
                    known(VocabularyKind.SERVICES, load.cover_service, where)
                drawn = package.parameters.get(load.limit[6:])
                if drawn and drawn.kind is not ParameterKind.STAFFING_LIMIT:
                    bad(f"caseload for '{load.role}' must use a staffing_limit parameter", where)
            chains = {c.chain for c in unit.chains}
            for demand in unit.demand:
                known(VocabularyKind.SERVICES, demand.service, where)
                if demand.chain not in chains:
                    bad(
                        f"demand for '{demand.service}' starts unknown chain '{demand.chain}'",
                        where,
                    )
                if demand.placed_by:
                    known(VocabularyKind.SERVICES, demand.placed_by, where)
                if demand.gives_up:
                    if not demand.returns:
                        bad(f"'{demand.service}' gives up a place nobody goes back to", where)
                    move = demand.gives_up.move
                    for wanted in (move.asks_for_place, move.asks_for_patient):
                        if wanted:
                            known(VocabularyKind.SERVICES, wanted, where)
                if demand.service not in unit.offers:
                    bad(f"takes demand for '{demand.service}', which it does not offer", where)
            for chain in unit.chains:
                for step in chain.steps:
                    at = f"{where}, chain {chain.chain}, step {step.step}"
                    for role in step.who:
                        if role not in unit.roles and step.who_from.get(role, "unit") == "unit":
                            bad(f"needs role '{role}', which the unit does not list", at)
                    for role in step.who_from:
                        if role not in step.who:
                            bad(f"says where role '{role}' comes from, not one it needs", at)
                        elif step.who_from[role] != "unit" and not team_roles.get(role):
                            bad(f"takes role '{role}' from a team, and no team has one", at)
                    if step.where and step.where.kind not in place_kinds:
                        bad(f"needs a place of unknown kind '{step.where.kind}'", at)
                    for item in step.with_what:
                        if item.kind not in equipment_kinds:
                            bad(f"needs equipment of unknown kind '{item.kind}'", at)
                    for need in (*step.branches_on, *step.only_if):
                        known(VocabularyKind.NEEDS, need, at)
                    if step.how_long.startswith("need:"):
                        known(VocabularyKind.NEEDS, step.how_long[5:], at)
                    if step.time_limit and step.time_limit.reads_need():
                        known(VocabularyKind.NEEDS, step.time_limit.reads_need() or "", at)
                    if step.time_limit and step.waits_for in stand_in_services:
                        # A stand-in answers after a drawn delay that nobody can act on. A
                        # consequence hung on it would be a problem agents cannot address.
                        bad(
                            f"has a time limit on a wait for '{step.waits_for}', which is a "
                            "stand-in: no consequence may depend on a stand-in's drawn delay",
                            at,
                        )
                    if step.time_limit and step.time_limit.anchor_point():
                        known(VocabularyKind.POINTS, step.time_limit.anchor_point() or "", at)
                    for need in step.finds:
                        known(VocabularyKind.NEEDS, need, at)
                    for role, codes in step.requires.items():
                        if role not in step.who:
                            bad(f"requires a qualification of role '{role}', not one it needs", at)
                        for code in codes:
                            known(VocabularyKind.QUALIFICATIONS, code, at)
                    for asked in step.asks_for:
                        known(VocabularyKind.SERVICES, asked.service, at)
                        for template in (asked.documents_as, asked.closes_as):
                            if template and template not in unit.templates:
                                bad(f"asking writes unknown template '{template}'", at)
                    # Part 6, stage C: finding a place, and moving to it.
                    if step.reserves:
                        for template in (
                            step.reserves.asked_as,
                            step.reserves.documents_as,
                            step.reserves.closes_as,
                            step.reserves.ended_as,
                        ):
                            if template and template not in unit.templates:
                                bad(f"reserving writes unknown template '{template}'", at)
                    if step.placing:
                        for service in step.placing.services:
                            known(VocabularyKind.SERVICES, service, at)
                        for template in (step.placing.documents_as, step.placing.ended_as):
                            if template and template not in unit.templates:
                                bad(f"placing writes unknown template '{template}'", at)
                    if step.moves:
                        for wanted in (step.moves.asks_for_place, step.moves.asks_for_patient):
                            if wanted:
                                known(VocabularyKind.SERVICES, wanted, at)
                        if not any(s.reserves for s in chain.steps):
                            bad("moves a patient, and no step of its chain finds a place", at)
                    for service in (*step.not_while_asked, *step.hastens):
                        known(VocabularyKind.SERVICES, service, at)
                    for name in step.opens:
                        if name not in {s.step for c in unit.chains for s in c.steps}:
                            bad(f"opens unknown step '{name}'", at)
                    # Part 2.5, M6: what intentions, needs and results name.
                    specs = [*step.intends, *(n.then for n in step.needs if n.then)]
                    specs += [a.result for a in step.asks_for if a.result]
                    for spec in specs:
                        if spec.service:
                            known(VocabularyKind.SERVICES, spec.service, at)
                        if spec.role:
                            known(VocabularyKind.ROLES, spec.role, at)
                        for template in (spec.documents_as, spec.closes_as):
                            if template and template not in unit.templates:
                                bad(f"intention '{spec.intention}' writes unknown '{template}'", at)
                    for needed in step.needs:
                        if needed.service:
                            known(VocabularyKind.SERVICES, needed.service, at)
                    for point in (step.point, step.points.start, step.points.finish):
                        if point:
                            points.add(point)
                            known(VocabularyKind.POINTS, point, at)
            for measure in unit.measures:
                for point in (measure.point, measure.from_, measure.to):
                    if point and point != "booked_start":
                        known(VocabularyKind.POINTS, point, f"{where}, measure {measure.name}")

    if package.population is not None:
        journeys = {j.journey for j in package.population.journeys}
        for source in package.population.sources:
            known(VocabularyKind.SERVICES, source.service, f"{here}, source {source.source}")
            for name in source.journeys:
                if name not in journeys:
                    bad(f"source '{source.source}' names unknown journey '{name}'")
        needs = vocabularies.get(VocabularyKind.NEEDS)
        for journey in package.population.journeys:
            where = f"{here}, journey {journey.journey}"
            for service in journey.services:
                known(VocabularyKind.SERVICES, service, where)
            for need in [*journey.needs, *([journey.acuity] if journey.acuity else [])]:
                known(VocabularyKind.NEEDS, need, where)
            if journey.acuity and not journey.acuity_shares:
                bad("names an acuity need but no shares for it", where)
            for branch in journey.branches:
                for service in branch.then:
                    known(VocabularyKind.SERVICES, service, where)
                if branch.need not in journey.needs and branch.need != journey.acuity:
                    bad(f"branches on '{branch.need}', which it does not draw", where)
                entry = needs.entry(branch.need) if needs else None
                if entry and entry.values and branch.value not in entry.values:
                    bad(f"branches on '{branch.need}={branch.value}', not a value of it", where)

    if package.kind is PackageKind.BEHAVIOUR:
        for role in package.keys_by():
            known(VocabularyKind.ROLES, role, here)

    return problems


def check_together(
    hospital: Package,
    population: Package,
    behaviour: Package,
    vocabularies: dict[VocabularyKind, Vocabulary],
) -> list[Problem]:
    """Do these three fit together? A gap is refused; nothing is invented to fill it."""
    problems: list[Problem] = []
    for package, kind in (
        (hospital, PackageKind.HOSPITAL),
        (population, PackageKind.POPULATION),
        (behaviour, PackageKind.BEHAVIOUR),
    ):
        if package.kind is not kind:
            problems.append(Problem(f"'{package.id}'", f"is not a {kind.value} package"))
    if problems:
        return problems
    for package in (hospital, population, behaviour):
        problems.extend(check_package(package, vocabularies))

    pair = f"hospital '{hospital.id}' with population '{population.id}'"
    offered = hospital.offers()
    for service in sorted(population.requires() - offered):
        problems.append(
            Problem(
                pair,
                f"the population requires service '{service}', which the hospital neither "
                "offers nor declares a stand-in for",
            )
        )
    for service in sorted(hospital.requires() - offered):
        problems.append(
            Problem(
                f"hospital '{hospital.id}'",
                f"its chains ask for service '{service}', which it neither offers nor declares "
                "a stand-in for",
            )
        )
    owners: dict[str, str] = {}
    for package in (hospital, population, behaviour):
        for name in package.parameters:
            if name in owners:
                problems.append(
                    Problem(
                        "packages",
                        f"parameter '{name}' is set by both {owners[name]} and "
                        f"{package.kind.value} '{package.id}'",
                    )
                )
            owners[name] = f"{package.kind.value} '{package.id}'"
    for need in sorted(hospital.reads() - population.draws()):
        problems.append(
            Problem(pair, f"a chain reads need '{need}', which the population does not draw")
        )
    # A parameter keyed by role with no default must give every role the hospital staffs (C7):
    # a role it does not name is refused, not given someone else's figure.
    for parameter in behaviour.parameters.values():
        if parameter.keyed_by != "role" or not parameter.by_key or "default" in parameter.by_key:
            continue
        for role in sorted(hospital.staffs() - set(parameter.by_key)):
            problems.append(
                Problem(
                    f"behaviour '{behaviour.id}' with hospital '{hospital.id}'",
                    f"parameter '{parameter.name}' gives no figure for role '{role}', which the "
                    "hospital staffs, and has no default",
                )
            )
    if not behaviour.keys_by() & hospital.staffs() and behaviour.keys_by():
        problems.append(
            Problem(
                f"behaviour '{behaviour.id}' with hospital '{hospital.id}'",
                "the behaviour package keys its parameters by roles the hospital staffs none of",
            )
        )
    problems.extend(_check_clinical_names(hospital, population))
    # Every package must be written against the same version of each vocabulary.
    for vocabulary in VocabularyKind:
        versions = {
            p.manifest.vocabularies[vocabulary]
            for p in (hospital, population, behaviour)
            if vocabulary in p.manifest.vocabularies
        }
        if len(versions) > 1:
            problems.append(
                Problem(
                    "packages",
                    f"are written against different versions of '{vocabulary.value}': "
                    f"{sorted(versions)}",
                )
            )
    return problems


def _check_clinical_names(hospital: Package, population: Package) -> list[Problem]:
    """The clinical names one package gives and another reads (review of part 5): a score a
    unit names that the hospital does not define, a step's effect no episode responds to, a
    reading a score reads that the population does not define, or a banded reading value
    no part of a score takes. Each would otherwise pass in silence or fail days into a run."""
    problems: list[Problem] = []
    pair = f"hospital '{hospital.id}' with population '{population.id}'"
    scores = {s.score: s for s in (hospital.hospital.scores if hospital.hospital else ())}
    effects: set[str] = set()
    for unit in hospital.units.values():
        here = f"unit {unit.unit_definition}"
        named = [(f"{here} due {d.due}", d.score) for d in unit.dues]
        if unit.calls is not None:
            named.append((f"{here} calls", unit.calls.score))
        for where, name in named:
            if name is not None and name not in scores:
                problems.append(
                    Problem(where, f"names score '{name}', which the hospital does not define")
                )
        for chain in unit.chains:
            for step in chain.steps:
                effects.update(step.effects)
    clinical = population.population.clinical if population.population else None
    if clinical is None:
        return problems
    # A step's effect that no episode kind answers is a name misspelt on one side or the
    # other (a kind may answer effects a given hospital never uses: that is not a gap).
    answered = {effect for kind in clinical.episodes for effect in kind.responds}
    for effect in sorted(effects - answered):
        problems.append(
            Problem(pair, f"a step has effect '{effect}', which no episode kind responds to")
        )
    problems.extend(_check_backgrounds(hospital, population, clinical, pair))
    readings = {r.reading: r for r in clinical.readings}
    for score in scores.values():
        for part in score.parts:
            reading = readings.get(part.reading)
            if reading is None:
                problems.append(
                    Problem(
                        pair,
                        f"score '{score.score}' reads '{part.reading}', "
                        "which the population does not define",
                    )
                )
                continue
            if not reading.bands:
                continue
            takes = {b.value for b in part.bands if b.value is not None}
            for value in sorted({b.value for b in reading.bands} - takes):
                problems.append(
                    Problem(
                        pair,
                        f"score '{score.score}' gives no points for "
                        f"'{part.reading}' read as '{value}'",
                    )
                )
    return problems


def _check_backgrounds(
    hospital: Package, population: Package, clinical: ClinicalModel, pair: str
) -> list[Problem]:
    """What part 6 says of patients with a background, or of a hidden dimension, names ones the
    population gives: a name nobody has would never be true, and nothing would say so."""
    known: set[str] = set()
    given: list[tuple[str, str]] = []
    if clinical.backgrounds is not None:
        known |= set(clinical.backgrounds.conditions)
        known |= {m.mark for m in clinical.backgrounds.marks}
        for detail in clinical.backgrounds.then:
            table = population.parameters.get(detail.details[6:])
            if table is not None:
                for value in (table.value, *(table.by_key or {}).values()):
                    known |= set((value.table or {}) if value is not None else {})
        given += [(f"mark '{m.mark}'", m.given) for m in clinical.backgrounds.marks if m.given]
    for consequence in clinical.consequences:
        given += [(f"consequence '{consequence.consequence}'", b) for b in consequence.asked_with]
    if clinical.leaving is not None:
        for sign in clinical.leaving.signs:
            given += [(f"leaving's sign '{sign.reading}'", b) for b in sign.out_below_with]
    problems = []
    for unit in hospital.units.values():
        concern = unit.calls.concern if unit.calls is not None else None
        for about in concern.about if concern is not None else ():
            where = f"unit {unit.unit_definition} concern"
            if about.needs_background:
                given.append((where, about.needs_background))
            if about.dimension and about.dimension not in clinical.dimensions:
                problems.append(Problem(where, f"names unknown dimension '{about.dimension}'"))
    for where, background in given:
        if background not in known:
            problems.append(
                Problem(pair, f"{where} names background '{background}', which nobody is given")
            )
    return problems


def check_run(library: ContentLibrary, manifest: RunManifest) -> list[Problem]:
    """Can this run manifest be honoured? Checked before anything is seeded."""
    problems: list[Problem] = []
    loaded: dict[PackageKind, Package] = {}
    for kind, selection in (
        (PackageKind.HOSPITAL, manifest.hospital),
        (PackageKind.POPULATION, manifest.population),
        (PackageKind.BEHAVIOUR, manifest.behaviour),
    ):
        try:
            package = library.package(kind, selection.id)
        except ContentError as exc:
            problems.append(Problem(f"run '{manifest.run}'", str(exc)))
            continue
        if selection.hash and selection.hash != package.hash:
            problems.append(
                Problem(
                    f"run '{manifest.run}'",
                    f"names {kind.value} '{selection.id}' with hash {selection.hash[:12]}…, "
                    f"but the package present has hash {package.hash[:12]}…",
                )
            )
        loaded[kind] = package
    scripts = []
    for name in manifest.disruptions:
        try:
            scripts.append(library.disruption(name))
        except ContentError as exc:
            problems.append(Problem(f"run '{manifest.run}'", str(exc)))
    if len(loaded) == 3:
        try:
            vocabularies = library.vocabularies()
        except ContentError as exc:
            return [*problems, Problem("vocabulary", str(exc))]
        problems.extend(
            check_together(
                loaded[PackageKind.HOSPITAL],
                loaded[PackageKind.POPULATION],
                loaded[PackageKind.BEHAVIOUR],
                vocabularies,
            )
        )
    if PackageKind.HOSPITAL in loaded:
        for script in scripts:
            problems.extend(disruption_fits(script, loaded[PackageKind.HOSPITAL]))
    return problems


def _equipment_problems(
    here: str, kind: Any, change: Mapping[str, Any], units: Mapping[str, Any]
) -> list[Problem]:
    """Each form of a change that names equipment, against the units' kinds and counts (R1-16).

    ``set_state`` and ``remove_equipment`` name a kind in a unit; a fault or maintenance names a
    device (``unit/kind-N``) or a kind in a unit."""
    found: list[Problem] = []
    unit = units.get(str(change.get("unit", "")))
    if kind in ("set_state", "remove_equipment") and "equipment" in change:
        if unit is not None and str(change["equipment"]) not in unit.equipment:
            found.append(
                Problem(here, f"names equipment '{change['equipment']}', which {unit.id} lacks")
            )
    if kind == "set_state" and "place" in change:
        if unit is not None and str(change["place"]) not in unit.places:
            found.append(
                Problem(here, f"names place kind '{change['place']}', which {unit.id} lacks")
            )
    if kind in ("device_fault", "device_maintenance"):
        named = change.get("equipment")
        if named:
            device = str(named)
            owner, _, rest = device.partition("/")
            kit, _, number = rest.rpartition("-")
            held = units.get(owner)
            count = held.equipment.get(kit, 0) if held is not None else 0
            if not number.isdigit() or not 1 <= int(number) <= count:
                found.append(Problem(here, f"names device '{device}', which the hospital lacks"))
        elif unit is not None and str(change.get("kind", "")) not in unit.equipment:
            found.append(
                Problem(here, f"names equipment '{change.get('kind')}', which {unit.id} lacks")
            )
    return found


def disruption_fits(script: Any, hospital: Package) -> list[Problem]:
    """What in a disruption the hospital cannot support (C2): a unit it does not have, a role
    nobody there holds, an absence reason it does not list, a move to where nobody may work."""
    found: list[Problem] = []
    definition = hospital.hospital
    if definition is None:
        return found
    units = {u.id: u for u in definition.units}
    here = f"disruption '{script.disruption}' with hospital '{hospital.id}'"
    for event in script.events:
        for change in event.changes:
            kind = change.get("change")
            for key in ("unit", "from", "to"):
                if key in change and str(change[key]) not in units:
                    found.append(Problem(here, f"names unit '{change[key]}', which it lacks"))
            found.extend(_equipment_problems(here, kind, change, units))
            if kind in ("staff_absent", "staff_return", "move_staff"):
                role = str(change.get("role", ""))
                source = units.get(str(change.get("unit") or change.get("from") or ""))
                if source is not None and role not in source.staff:
                    found.append(Problem(here, f"names role '{role}', which {source.id} lacks"))
            if kind == "staff_absent" and change.get("reason") is not None:
                if str(change["reason"]) not in definition.absence_reasons:
                    found.append(
                        Problem(here, f"gives absence reason '{change['reason']}', not listed")
                    )
            if kind == "move_staff":
                source = units.get(str(change.get("from", "")))
                role, target = str(change.get("role", "")), str(change.get("to", ""))
                if source is not None and target not in source.may_work_in.get(role, ()):
                    found.append(Problem(here, f"moves {role} to {target}, not allowed"))
    return found
