# SPDX-License-Identifier: Apache-2.0
"""The clinical hospital's week gives one run whatever process runs it (decision 452; WardLab's
item 22, decision 460).

``test_same_log_in_any_process.py`` runs one day of ``community-200``; the order fault 0.10.1
fixed first showed at day 4.85 of a week trial of the clinical hospital, so it needs a long run.
This runs the clinical demonstration from empty, headless, under two string-hash seeds at once,
and compares the simulation digests. Slow tier: each process runs six simulated days.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

CONTENT = Path(__file__).resolve().parents[1]
WARDSIM = Path(sys.executable).parent / "wardsim"
#: The seed and length that showed the fault on 0.10.0's code: seeds 1 and 3 did not, under hash
#: seeds 1 and 7 (decision 460).
SEED, LENGTH = "2", "6d"


@pytest.mark.slow
def test_six_days_of_the_clinical_hospital_are_one_run_under_any_hash_seed(
    tmp_path: Path,
) -> None:
    runs = {}
    for hash_seed in ("1", "7"):
        out = tmp_path / f"hash-{hash_seed}"
        runs[hash_seed] = (
            out,
            subprocess.Popen(
                [
                    str(WARDSIM),
                    "run",
                    "start",
                    "hospital-week-clinical-demonstration",
                    "--seed",
                    SEED,
                    "--warm-up",
                    "none",
                    "--length",
                    LENGTH,
                    "--out",
                    str(out),
                    "--content-dir",
                    str(CONTENT),
                ],
                env={**os.environ, "PYTHONHASHSEED": hash_seed},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            ),
        )
    digests = set()
    try:
        for out, process in runs.values():
            _, err = process.communicate()
            assert process.returncode == 0, err
            identities = list(out.glob("*/identity.json"))
            assert len(identities) == 1, identities
            identity = json.loads(identities[0].read_text())
            assert identity["completed"] is True
            digests.add(identity["simulationDigest"])
    finally:
        for _, process in runs.values():
            if process.poll() is None:
                process.kill()
                process.wait()
    assert len(digests) == 1, digests
