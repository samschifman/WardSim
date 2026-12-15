# SPDX-License-Identifier: Apache-2.0
"""``wardsim content`` — list, validate, describe and check content packages."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from wardsim_content.loader import (
    ContentError,
    ContentLibrary,
    check_package,
    check_run,
    check_together,
)
from wardsim_content.schema import PackageKind


def default_content_dir() -> Path:
    return Path(os.environ.get("WARDSIM_CONTENT_DIR", "content"))


def add_content_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the ``content`` group to a ``wardsim`` command line."""
    group = sub.add_parser("content", help="Content package tools")
    group.add_argument("--content-dir", type=Path, default=None)
    commands = group.add_subparsers(dest="command")
    commands.add_parser("list", help="List vocabularies and packages")
    for name, text in (
        ("validate", "Check one package on its own"),
        ("describe", "Show what a package offers, requires, draws, reads and keys by"),
    ):
        one = commands.add_parser(name, help=text)
        one.add_argument("kind", choices=[k.value for k in PackageKind])
        one.add_argument("package")
    check = commands.add_parser("check", help="Do a hospital, a population and a behaviour fit?")
    check.add_argument("hospital")
    check.add_argument("population")
    check.add_argument("behaviour")
    commands.add_parser(
        "verify-codes", help="Look up every code the templates use on a terminology server"
    )
    catalogue = commands.add_parser(
        "catalogue", help="What the people of a hospital understand, generated from its content"
    )
    catalogue.add_argument("hospital")
    catalogue.add_argument("--json", action="store_true", help="As data rather than as a page")
    diagram = commands.add_parser("bpmn", help="A chain of a unit definition as a BPMN diagram")
    diagram.add_argument("hospital")
    diagram.add_argument("unit", help="The unit definition")
    diagram.add_argument("chain", nargs="?", help="The chain (default: the unit's first)")
    layout = commands.add_parser(
        "layout", help="How the viewer draws a hospital: its layout.yaml, or the default (H40)"
    )
    layout.add_argument("hospital")
    tunable = commands.add_parser(
        "tunable",
        help="Every number a calibration may move, with address, range and constraints (H64)",
    )
    tunable.add_argument(
        "configuration",
        help="A configuration under configurations/, or hospital,population,behaviour",
    )
    tunable.add_argument("--movable", action="store_true", help="Only those that may move")
    tunable.add_argument("--json", action="store_true")
    extend = commands.add_parser(
        "extend",
        help="Write a package extending another with numbers moved by address (a calibration's)",
    )
    extend.add_argument("kind", choices=[k.value for k in PackageKind])
    extend.add_argument("base")
    extend.add_argument("new")
    extend.add_argument("--moves", type=Path, required=True, help="JSON: address -> number")
    extend.add_argument("--standard", required=True)
    extend.add_argument("--calibration", required=True)
    extend.add_argument("--digest", required=True)
    extend.add_argument("--out", type=Path, help="Default: the content folder of that kind")
    run = commands.add_parser("check-run", help="Can a run manifest be honoured?")
    run.add_argument("run")


def content_command(args: argparse.Namespace) -> int:
    library = ContentLibrary(args.content_dir or default_content_dir())
    try:
        if args.command == "list":
            print(json.dumps(library.listing(), indent=2))
            return 0
        if args.command == "describe":
            package = library.package(PackageKind(args.kind), args.package)
            print(json.dumps(package.describe(), indent=2))
            return 0
        if args.command == "tunable":
            return _tunable(library, args)
        if args.command == "extend":
            from .loader import FOLDERS
            from .tunable import extend_package

            kind = PackageKind(args.kind)
            base = library.package(kind, args.base)
            out = args.out or library.root / FOLDERS[kind] / args.new
            files = extend_package(
                (base,),
                args.kind,
                args.base,
                args.new,
                json.loads(args.moves.read_text()),
                {"standard": args.standard, "calibration": args.calibration, "digest": args.digest},
                out,
            )
            print(json.dumps({"package": args.new, "folder": str(out), "files": files}))
            return 0
        if args.command == "layout":
            from .loader import layout_of

            drawn = layout_of(library.package(PackageKind.HOSPITAL, args.hospital))
            print(json.dumps(drawn.model_dump(mode="json", exclude_none=True), indent=2))
            return 0
        if args.command == "bpmn":
            from .bpmn import chain_to_bpmn

            unit = library.package(PackageKind.HOSPITAL, args.hospital).units.get(args.unit)
            if unit is None:
                raise ContentError(f"'{args.hospital}' has no unit definition '{args.unit}'")
            chain = next((c for c in unit.chains if args.chain in (None, c.chain)), None)
            if chain is None:
                raise ContentError(f"unit definition '{args.unit}' has no chain '{args.chain}'")
            print(chain_to_bpmn(chain))
            return 0
        if args.command == "validate":
            package = library.package(PackageKind(args.kind), args.package)
            problems = check_package(package, library.vocabularies())
        elif args.command == "check":
            problems = check_together(
                library.package(PackageKind.HOSPITAL, args.hospital),
                library.package(PackageKind.POPULATION, args.population),
                library.package(PackageKind.BEHAVIOUR, args.behaviour),
                library.vocabularies(),
            )
        elif args.command == "check-run":
            problems = check_run(library, library.run_manifest(args.run))
        else:
            print("usage: wardsim content {list,validate,describe,check,check-run,bpmn}")
            return 2
    except ContentError as exc:
        print(f"error: {exc}")
        return 2
    for problem in problems:
        print(f"problem: {problem}")
    print("ok" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def _tunable(library: ContentLibrary, args: argparse.Namespace) -> int:
    from .configurations import load_configuration
    from .tunable import tunable_values

    if ":" in args.configuration:
        kind, _, one = args.configuration.partition(":")
        packages_one = (library.package(PackageKind(kind), one),)
        values = [v for v in tunable_values(packages_one) if v.movable or not args.movable]
        print(json.dumps([v.to_dict() for v in values], indent=2))
        return 0
    if "," in args.configuration:
        ids = args.configuration.split(",")
    else:
        found = load_configuration(library.root, args.configuration)
        ids = [found.hospital.id, found.population.id, found.behaviour.id]
    packages = tuple(
        library.package(kind, name)
        for kind, name in zip(
            (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR), ids, strict=True
        )
    )
    values = [v for v in tunable_values(packages) if v.movable or not args.movable]
    if args.json:
        print(json.dumps([v.to_dict() for v in values], indent=2))
        return 0
    kind = None
    for value in values:
        if value.address.kind != kind:
            kind = value.address.kind
            print(f"\n## {kind}\n")
            print("| address | value | type | unit | range | constraints | confidence |")
            print("|---|---|---|---|---|---|---|")
        shown = f"{value.range[0]:g}-{value.range[1]:g}" if value.range else "fixed"
        if not value.movable:
            shown = f"fixed ({value.why_not})"
        print(
            f"| `{value.address}` | {value.value:g} | {value.type} | {value.unit} | {shown} | "
            f"{', '.join(value.constraints)} | {value.confidence} |"
        )
    return 0
