# SPDX-License-Identifier: Apache-2.0
"""Write the service's OpenAPI document to a file: the control and observer reference.

``python -m wardsim_api.export_openapi <path>``. The document is generated from the code, so the
reference kept beside the guide cannot say something the service does not do.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def document() -> dict[str, Any]:
    from .main import app

    spec: dict[str, Any] = app.openapi()
    return spec


def render() -> str:
    return json.dumps(document(), indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    target = Path(args[0]) if args else Path("docs/fhir-ig/reference/openapi.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render())
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
