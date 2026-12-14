# SPDX-License-Identifier: Apache-2.0
"""The same seed gives the same log whatever process runs it (E7): nothing the engine does may
hang on the order Python happens to keep a set in, which changes with ``PYTHONHASHSEED``."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]

RUN = r"""
import hashlib, json, sys
from pathlib import Path
from wardsim_kernel import Kernel
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import FakeWall, ListSink
from wardsim_world.testing import make_world

sink = ListSink()
kernel = Kernel(11, clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False),
                wall=FakeWall(), sink=sink)
world = make_world(Path(sys.argv[1]), "community-200", "community-adults", "shift-frictions",
                   seed=11, kernel=kernel, retire=True)
world.clock.set_horizon(86400.0)
world.kernel.run_to_end()
digest = hashlib.sha256()
for e in sink.entries:
    digest.update(json.dumps([e.seq, e.payload], sort_keys=True, default=str).encode())
print(len(sink.entries), digest.hexdigest())
"""


def test_a_day_of_the_whole_hospital_logs_the_same_under_any_hash_seed(tmp_path: Path) -> None:
    script = tmp_path / "run.py"
    script.write_text(RUN)
    outs = {
        subprocess.run(
            [sys.executable, str(script), str(CONTENT)],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        for seed in ("1", "7")
    }
    assert len(outs) == 1, outs
