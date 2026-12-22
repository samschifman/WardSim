# SPDX-License-Identifier: Apache-2.0
"""The WardSim calibrator (part 3).

It makes a configuration behave like a standard on average, in two stages: the population first,
by generating patients with no simulation; then the hospital, with the population fixed, by
running the simulator over several seeds and asking a judge how far the averages are from the
standard. It changes only numbers that are already parameters, writes new packages that extend
the ones it started from, and never edits those.

Of WardSim it imports the contracts and nothing else. It reaches the simulator and a judge by
command only, and does not import any judge.
"""

from __future__ import annotations

__version__ = "0.10.2"
NAME = "wardsim-calibrate"
