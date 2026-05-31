# SPDX-License-Identifier: Apache-2.0
"""Scenario pack loader — discover, parse, and resolve scenario packs.

Enumerates ``scenarios/<id>/`` directories, parses ``scenario.yaml`` into
a ``ScenarioManifest``, resolves parameters, and loads seed bundles via
their declared Python callable.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import yaml
from wardsim_contracts.scenario import ScenarioManifest, ScenarioParameter, TimelineEntry


class PackNotFoundError(Exception):
    """Raised when a scenario pack directory or manifest is missing."""


class ParameterError(Exception):
    """Raised when parameter resolution fails (missing, out of bounds, etc.)."""


def discover_packs(scenarios_dir: Path) -> list[str]:
    """Return sorted list of pack IDs found under *scenarios_dir*."""
    if not scenarios_dir.is_dir():
        return []
    packs = []
    for child in sorted(scenarios_dir.iterdir()):
        if child.is_dir() and (child / "scenario.yaml").is_file():
            packs.append(child.name)
    return packs


def load_manifest(scenarios_dir: Path, pack_id: str) -> ScenarioManifest:
    """Parse ``scenario.yaml`` from a pack directory into a ``ScenarioManifest``."""
    yaml_path = scenarios_dir / pack_id / "scenario.yaml"
    if not yaml_path.is_file():
        raise PackNotFoundError(
            f"No scenario.yaml found for pack {pack_id!r} at {yaml_path}"
        )
    with open(yaml_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return ScenarioManifest.model_validate(data)


def resolve_params(
    manifest: ScenarioManifest,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge parameter defaults with user overrides, validate bounds."""
    overrides = overrides or {}
    result: dict[str, Any] = {}

    param_map: dict[str, ScenarioParameter] = {p.key: p for p in manifest.parameters}

    for key, param in param_map.items():
        if key in overrides:
            value = _coerce(param, overrides[key])
        else:
            value = param.default

        _validate_bounds(param, value)
        result[key] = value

    unknown = set(overrides) - set(param_map)
    if unknown:
        raise ParameterError(f"Unknown parameters: {sorted(unknown)}")

    return result


def load_seed_bundle(
    manifest: ScenarioManifest,
    scenarios_dir: Path,
) -> tuple[Any, dict[str, str]]:
    """Import and call the seed loader function declared in the manifest.

    Returns ``(bundle, labels)`` from the callable.
    """
    loader_spec = manifest.seed.loader
    module_path, _, func_name = loader_spec.rpartition(":")
    if not module_path or not func_name:
        raise ValueError(
            f"Invalid seed loader spec {loader_spec!r}: "
            "expected 'module.path:function_name'"
        )

    pack_dir = scenarios_dir / manifest.id
    if str(scenarios_dir) not in sys.path:
        sys.path.insert(0, str(scenarios_dir))

    try:
        mod = importlib.import_module(module_path)
    except ModuleNotFoundError as exc:
        raise PackNotFoundError(
            f"Cannot import seed module {module_path!r} "
            f"(pack dir: {pack_dir}): {exc}"
        ) from exc

    func = getattr(mod, func_name, None)
    if func is None:
        raise PackNotFoundError(
            f"Seed function {func_name!r} not found in {module_path!r}"
        )

    result = func()
    if not isinstance(result, tuple) or len(result) != 2:
        raise ValueError(
            f"Seed loader {loader_spec!r} must return (bundle, labels) tuple"
        )
    return result


def resolve_label_refs(
    labels: dict[str, str],
    urn_to_server: dict[str, str],
) -> dict[str, str]:
    """Combine builder labels with load_seed result to get label→server-ref."""
    result: dict[str, str] = {}
    for label, urn in labels.items():
        if urn in urn_to_server:
            result[label] = urn_to_server[urn]
    return result


def load_timeline_entries(
    manifest: ScenarioManifest,
    scenarios_dir: Path,
) -> list[TimelineEntry]:
    """Import and call the timeline loader declared in the manifest.

    Returns a list of ``TimelineEntry`` objects to merge with the YAML
    timeline.  If no ``timeline_loader`` is declared, returns an empty list.
    """
    if manifest.timeline_loader is None:
        return []

    loader_spec = manifest.timeline_loader
    module_path, _, func_name = loader_spec.rpartition(":")
    if not module_path or not func_name:
        raise ValueError(
            f"Invalid timeline loader spec {loader_spec!r}: "
            "expected 'module.path:function_name'"
        )

    if str(scenarios_dir) not in sys.path:
        sys.path.insert(0, str(scenarios_dir))

    try:
        mod = importlib.import_module(module_path)
    except ModuleNotFoundError as exc:
        raise PackNotFoundError(
            f"Cannot import timeline module {module_path!r}: {exc}"
        ) from exc

    func = getattr(mod, func_name, None)
    if func is None:
        raise PackNotFoundError(
            f"Timeline function {func_name!r} not found in {module_path!r}"
        )

    entries = func()
    if not isinstance(entries, list):
        raise ValueError(
            f"Timeline loader {loader_spec!r} must return a list"
        )
    return [
        e if isinstance(e, TimelineEntry) else TimelineEntry.model_validate(e)
        for e in entries
    ]


def _coerce(param: ScenarioParameter, value: Any) -> Any:
    """Coerce a value to the parameter's declared type."""
    type_str = param.type.value
    if type_str == "int":
        return int(value)
    if type_str == "float":
        return float(value)
    if type_str == "str":
        return str(value)
    if type_str == "datetime":
        return str(value)
    return value


def _validate_bounds(param: ScenarioParameter, value: Any) -> None:
    """Validate numeric bounds if declared."""
    if param.min is not None:
        try:
            if float(value) < param.min:
                raise ParameterError(
                    f"Parameter {param.key!r}: {value} < min {param.min}"
                )
        except (TypeError, ValueError):
            pass
    if param.max is not None:
        try:
            if float(value) > param.max:
                raise ParameterError(
                    f"Parameter {param.key!r}: {value} > max {param.max}"
                )
        except (TypeError, ValueError):
            pass
