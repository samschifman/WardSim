# SPDX-License-Identifier: Apache-2.0
"""A judge of WardSim runs (part 3).

It reads what the simulator produced — run bundles and population samples — and a reference: a
standard (figures about who arrives and what happens) or a baseline (the same runs with one
declared difference). It writes a judgement and changes nothing. It gives no single number.

Of WardSim it imports the contracts and nothing else; the simulator never imports it.
"""

from __future__ import annotations

__version__ = "0.10.0"
NAME = "wardsim-judge"
