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
