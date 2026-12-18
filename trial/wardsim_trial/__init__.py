# SPDX-License-Identifier: Apache-2.0
"""The WardSim trial runner (part 4): an outsider like the judge and the calibrator.

From one trial specification it runs the baseline set, brings up a stack, attaches a system,
runs every test run, judges the pairs and writes a report, unattended, and can be stopped and
resumed. It imports the contracts and nothing else of WardSim's (rule 1).
"""

from __future__ import annotations

__version__ = "0.10.0"
