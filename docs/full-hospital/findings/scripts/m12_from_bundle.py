# SPDX-License-Identifier: Apache-2.0
"""M12's counts (``m12_scenarios.py``'s ``count``) taken from a run bundle's log (part 3, H61).

uv run python docs/full-hospital/findings/scripts/m12_from_bundle.py <bundle> > out.json
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from wardsim_world.harness import RunLog

HERE = Path(__file__).resolve().parent


def main() -> int:
    spec = importlib.util.spec_from_file_location("m12", HERE / "m12_scenarios.py")
    assert spec is not None and spec.loader is not None
    m12 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m12)
    bundle = Path(sys.argv[1])
    seed = json.loads((bundle / "identity.json").read_text())["seed"]
    entries = []
    with (bundle / "log.ndjson").open() as fh:
        for line in fh:
            entry = json.loads(line)
            if entry["kind"] == "truth":
                entries.append({**entry["payload"], "at": entry["simTime"]})
    log = RunLog(seed, tuple(entries))
    print(json.dumps({"seed": seed, "counts": m12.count(log)}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
