# SPDX-License-Identifier: Apache-2.0
"""Export the WardSim contracts as JSON Schema.

These JSON Schema files are the language-neutral form of the contracts, consumed by the UI and
by any non-Python agent. Regenerate with ``make schema`` (or
``python -m wardsim_contracts.export_schema [out_dir]``); default ``out_dir`` is ``build/schema``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pydantic import BaseModel

from .attachment import AttachmentDeclaration, ReturnCard, RunCard
from .bundle import BundleIdentity, LogEntryEnvelope
from .cloud_events import CloudEvent
from .judgement import JudgeDescription, Judgement
from .run_set import RunSet, RunSetIndex
from .scenario_judgement import ScenarioJudgement
from .standard import Inputs, Standard
from .trial import Ledger, Pin, TrialOutcome, TrialSpec
from .view_index import LiveKey, ViewCatalogue, ViewIndex, ViewKey, ViewSeries

#: Contract name → its class. Each is written to ``<name>.schema.json``.
SCHEMA_MODELS: dict[str, type[BaseModel]] = {
    "CloudEvent": CloudEvent,
    "ViewIndex": ViewIndex,
    "ViewKey": ViewKey,
    "ViewSeries": ViewSeries,
    "ViewCatalogue": ViewCatalogue,
    "LiveKey": LiveKey,
    "BundleIdentity": BundleIdentity,
    "LogEntryEnvelope": LogEntryEnvelope,
    "RunSet": RunSet,
    "RunSetIndex": RunSetIndex,
    "Standard": Standard,
    "StandardInputs": Inputs,
    "JudgeDescription": JudgeDescription,
    "Judgement": Judgement,
    "ScenarioJudgement": ScenarioJudgement,
    "AttachmentDeclaration": AttachmentDeclaration,
    "RunCard": RunCard,
    "ReturnCard": ReturnCard,
    "TrialSpec": TrialSpec,
    "TrialOutcome": TrialOutcome,
    "TrialLedger": Ledger,
    "TrialPin": Pin,
}

DEFAULT_OUT_DIR = Path("build/schema")


def export(out_dir: Path) -> list[Path]:
    """Write every contract's JSON Schema (by alias / camelCase) into ``out_dir``.

    Returns the list of written paths.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, model in SCHEMA_MODELS.items():
        schema = model.model_json_schema(by_alias=True)
        path = out_dir / f"{name}.schema.json"
        path.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    out_dir = Path(args[0]) if args else DEFAULT_OUT_DIR
    written = export(out_dir)
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
