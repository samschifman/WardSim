# SPDX-License-Identifier: Apache-2.0
"""The resolved parameter set: every parameter after extension and override (§5.4 of the plan).

Packages may extend one another, and a run manifest may override any parameter. What a run
actually drew from is the result of all that — the **resolved parameter set**. It is written to
the run bundle with its own hash, and that hash, with the seed, is the identity of the run.
"""

from __future__ import annotations

from typing import Any

from wardsim_content.loader import ContentError, Package
from wardsim_content.schema import Override, Parameter


def resolve_parameters(
    packages: tuple[Package, ...], overrides: dict[str, Override] | None = None
) -> tuple[dict[str, Parameter], dict[str, Any]]:
    """Every parameter the run uses, and the same as plain data for the bundle.

    The plain form records, for each override, the value it replaced.
    """
    resolved: dict[str, Parameter] = {}
    owner: dict[str, str] = {}
    for package in packages:
        for name, parameter in package.parameters.items():
            resolved[name] = parameter
            owner[name] = f"{package.kind.value}:{package.id}"
    applied = []
    for name, override in sorted((overrides or {}).items()):
        if name not in resolved:
            raise ContentError(f"the run overrides parameter '{name}', which no package sets")
        before = resolved[name]
        update: dict[str, Any] = {}
        if override.value is not None:
            update["value"] = override.value
        if override.by_key is not None:
            if not before.keyed_by:
                raise ContentError(f"parameter '{name}' has no key to override values by")
            update["by_key"] = {**(before.by_key or {}), **override.by_key}
        resolved[name] = before.model_copy(update=update)
        applied.append(
            {
                "parameter": name,
                "replaced": before.model_dump(mode="json", exclude_none=True),
                "by": resolved[name].model_dump(mode="json", exclude_none=True),
            }
        )
    plain = {
        "parameters": {
            name: {"from": owner[name], **resolved[name].model_dump(mode="json", exclude_none=True)}
            for name in sorted(resolved)
        },
        "overrides": applied,
    }
    return resolved, plain
