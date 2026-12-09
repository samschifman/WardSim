# SPDX-License-Identifier: Apache-2.0
"""WardSim CLI — scenario authoring and validation tools.

Entry point: ``wardsim scenario <subcommand>``.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from wardsim_contracts.scenario import EffectVerb

from wardsim_sim.effects import DryRunFHIRBackend, EffectContext, apply_effects
from wardsim_sim.pack_loader import (
    PackNotFoundError,
    ParameterError,
    discover_packs,
    load_manifest,
    load_seed_bundle,
    resolve_params,
)
from wardsim_sim.timeline import compute_sim_start, resolve_timeline

_DEFAULT_SCENARIOS_DIR = Path("scenarios")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(prog="wardsim", description="WardSim CLI")
    sub = parser.add_subparsers(dest="group")

    from wardsim_engine.cli import add_run_commands, run_command

    add_run_commands(sub)
    from wardsim_content.cli import add_content_commands, content_command

    add_content_commands(sub)

    scenario_parser = sub.add_parser("scenario", help="Scenario pack tools")
    scenario_sub = scenario_parser.add_subparsers(dest="command")

    scenario_sub.add_parser("list", help="List available scenario packs")

    new_parser = scenario_sub.add_parser("new", help="Scaffold a new pack")
    new_parser.add_argument("pack_id", help="Pack identifier")
    new_parser.add_argument("--scenarios-dir", type=Path, default=_DEFAULT_SCENARIOS_DIR)

    validate_parser = scenario_sub.add_parser("validate", help="Validate a scenario pack")
    validate_parser.add_argument("pack_id", help="Pack identifier")
    validate_parser.add_argument("--scenarios-dir", type=Path, default=_DEFAULT_SCENARIOS_DIR)

    dryrun_parser = scenario_sub.add_parser("dry-run", help="Dry-run a scenario timeline")
    dryrun_parser.add_argument("pack_id", help="Pack identifier")
    dryrun_parser.add_argument("--params", nargs="*", metavar="KEY=VAL", default=[])
    dryrun_parser.add_argument("--scenarios-dir", type=Path, default=_DEFAULT_SCENARIOS_DIR)

    args = parser.parse_args(argv)
    if args.group == "run":
        return run_command(args)
    if args.group == "content" and args.command == "verify-codes":
        from wardsim_content.cli import default_content_dir
        from wardsim_engine.codes import verify

        lines, missing = verify(args.content_dir or default_content_dir())
        print("\n".join(lines))
        print("ok" if not missing else f"{len(missing)} code(s) not found")
        return 0 if not missing else 1
    if args.group == "content" and args.command == "catalogue":
        import json

        from wardsim_content.cli import default_content_dir
        from wardsim_world.catalogue import catalogue_markdown, conversation_catalogue

        from wardsim_content import ContentLibrary, PackageKind

        library = ContentLibrary(args.content_dir or default_content_dir())
        found = conversation_catalogue(library.package(PackageKind.HOSPITAL, args.hospital))
        print(json.dumps(found, indent=2) if args.json else catalogue_markdown(found), end="")
        return 0
    if args.group == "content":
        return content_command(args)

    if args.group != "scenario" or not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "list":
            return _cmd_list(args)
        if args.command == "new":
            return _cmd_new(args)
        if args.command == "validate":
            return _cmd_validate(args)
        if args.command == "dry-run":
            return _cmd_dry_run(args)
    except (PackNotFoundError, ParameterError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    scenarios_dir = getattr(args, "scenarios_dir", _DEFAULT_SCENARIOS_DIR)
    packs = discover_packs(scenarios_dir)
    if not packs:
        print("No scenario packs found.")
        return 0
    for pack_id in packs:
        try:
            m = load_manifest(scenarios_dir, pack_id)
            print(f"  {pack_id}: {m.name}")
        except Exception:
            print(f"  {pack_id}: (invalid manifest)")
    return 0


def _cmd_new(args: argparse.Namespace) -> int:
    pack_dir = args.scenarios_dir / args.pack_id
    if pack_dir.exists():
        print(f"ERROR: {pack_dir} already exists", file=sys.stderr)
        return 1

    pack_dir.mkdir(parents=True)
    (pack_dir / "seed").mkdir()
    (pack_dir / "handlers").mkdir()

    (pack_dir / "scenario.yaml").write_text(
        f"# SPDX-License-Identifier: Apache-2.0\n"
        f"id: {args.pack_id}\n"
        f'name: "TODO: Scenario Name"\n'
        f"description: TODO\n"
        f"seed:\n"
        f'  loader: "{args.pack_id}.seed.baseline:build_baseline_bundle"\n'
        f"anchor: surgery_time\n"
        f"parameters:\n"
        f"  - key: surgery_time\n"
        f"    type: datetime\n"
        f'    default: "2026-01-01T08:00:00Z"\n'
        f"timeline: []\n"
        f"branches: []\n",
        encoding="utf-8",
    )

    (pack_dir / "seed" / "__init__.py").write_text(
        "# SPDX-License-Identifier: Apache-2.0\n",
        encoding="utf-8",
    )

    (pack_dir / "handlers" / "__init__.py").write_text(
        "# SPDX-License-Identifier: Apache-2.0\n",
        encoding="utf-8",
    )

    (pack_dir / "README.md").write_text(
        f"<!-- SPDX-License-Identifier: Apache-2.0 -->\n"
        f"# Scenario: {args.pack_id}\n\n"
        f"TODO: Document the scenario narrative, domain grounding, "
        f"resolution space, and FHIR mapping.\n",
        encoding="utf-8",
    )

    print(f"Scaffolded scenario pack at {pack_dir}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    manifest = load_manifest(args.scenarios_dir, args.pack_id)
    errors: list[str] = []

    for entry in manifest.timeline:
        for effect in entry.effects:
            try:
                EffectVerb(effect.verb)
            except ValueError:
                errors.append(f"Timeline '{entry.event}': unknown verb '{effect.verb}'")

    for branch in manifest.branches:
        for effect in branch.effects:
            try:
                EffectVerb(effect.verb)
            except ValueError:
                errors.append(f"Branch '{branch.on_command}': unknown verb '{effect.verb}'")

    _validate_seed_loader(manifest, args.scenarios_dir, errors)

    label_names = _get_seed_labels(manifest, args.scenarios_dir)
    _validate_label_refs(manifest, label_names, errors)

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"Validation passed: {args.pack_id}")
    return 0


def _cmd_dry_run(args: argparse.Namespace) -> int:
    manifest = load_manifest(args.scenarios_dir, args.pack_id)

    overrides = _parse_param_args(args.params)
    params = resolve_params(manifest, overrides)

    anchor_value = params.get(manifest.anchor)
    if anchor_value is None:
        print(
            f"ERROR: anchor parameter '{manifest.anchor}' not set",
            file=sys.stderr,
        )
        return 1

    anchor_dt = _parse_datetime(anchor_value)
    resolved = resolve_timeline(manifest.timeline, params, anchor_dt)
    sim_start = compute_sim_start(resolved)

    print(f"Scenario: {manifest.name}")
    print(f"Anchor: {anchor_dt.isoformat()}")
    print(f"Sim start: {sim_start.isoformat()}")
    print(f"Timeline ({len(resolved)} events):")
    print()

    backend = DryRunFHIRBackend()

    label_refs = _get_seed_labels(manifest, args.scenarios_dir)
    label_refs_resolved: dict[str, str] = {
        k: f"{k.title().replace('_', '')}/dry-{k}" for k in label_refs
    }

    for abs_time, entry in resolved:
        offset = abs_time - anchor_dt
        print(f"  [{_format_offset(offset)}] {entry.event}")
        if entry.effects:
            ctx = EffectContext(
                label_refs=label_refs_resolved,
                params=params,
                run_id="dry-run",
                sim_time=abs_time,
            )
            results = apply_effects(backend, entry.effects, ctx)
            for r in results:
                print(f"    -> {r.verb}: {_summarize_result(r.result)}")
        print()

    print(f"Total effects applied: {len(backend.operations)} FHIR operations")
    return 0


def _validate_seed_loader(
    manifest: Any,
    scenarios_dir: Path,
    errors: list[str],
) -> None:
    """Check that the seed loader is importable and callable."""
    try:
        load_seed_bundle(manifest, scenarios_dir)
    except Exception as exc:
        errors.append(f"Seed loader: {exc}")


def _get_seed_labels(manifest: Any, scenarios_dir: Path) -> dict[str, str]:
    """Load the seed bundle and return label names."""
    try:
        _, labels = load_seed_bundle(manifest, scenarios_dir)
        return labels
    except Exception:
        return {}


def _validate_label_refs(
    manifest: Any,
    label_names: dict[str, str],
    errors: list[str],
) -> None:
    """Check that @label references in effects refer to known labels."""
    for entry in manifest.timeline:
        for effect in entry.effects:
            for _key, value in effect.params.items():
                if isinstance(value, str) and value.startswith("@"):
                    label = value[1:]
                    if label not in label_names:
                        errors.append(
                            f"Timeline '{entry.event}', "
                            f"effect '{effect.verb}': "
                            f"unknown label ref '{value}'"
                        )


def _parse_param_args(param_args: list[str]) -> dict[str, str]:
    """Parse KEY=VAL command-line param overrides."""
    result: dict[str, str] = {}
    for arg in param_args:
        if "=" not in arg:
            raise ValueError(f"Invalid parameter format: {arg!r} (expected KEY=VAL)")
        key, val = arg.split("=", 1)
        result[key] = val
    return result


def _parse_datetime(value: Any) -> datetime:
    """Parse a datetime string."""
    if isinstance(value, datetime):
        return value
    s = str(value).replace("Z", "+00:00")
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


def _format_offset(delta: Any) -> str:
    """Format a timedelta as a human-readable offset."""
    total_seconds = int(delta.total_seconds())
    if total_seconds == 0:
        return "T-0"
    sign = "-" if total_seconds < 0 else "+"
    total_seconds = abs(total_seconds)
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    return f"T{sign}{' '.join(parts) if parts else '0'}"


def _summarize_result(result: dict[str, Any]) -> str:
    """One-line summary of an effect result."""
    if "signal" in result:
        return f"signal -> {result.get('target', '?')}"
    rt = result.get("resourceType", "")
    rid = result.get("id", "")
    if rt:
        return f"{rt}/{rid}"
    return str(result)[:80]


if __name__ == "__main__":
    raise SystemExit(main())
