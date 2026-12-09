# SPDX-License-Identifier: Apache-2.0
"""Export the content schemas as JSON Schema, alongside the contracts (``make schema``)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from wardsim_content.schema import SCHEMA_MODELS

DEFAULT_OUT_DIR = Path("build/schema")


def export(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, model in SCHEMA_MODELS.items():
        path = out_dir / f"{name}.schema.json"
        schema = model.model_json_schema(by_alias=True)
        path.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    for path in export(Path(args[0]) if args else DEFAULT_OUT_DIR):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
