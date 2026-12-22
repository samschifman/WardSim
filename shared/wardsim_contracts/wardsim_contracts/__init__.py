# SPDX-License-Identifier: Apache-2.0
"""WardSim shared contracts: what the engine service and the API service must agree on.

The run lifecycle and the event envelope. Import these in every service rather than redefining
shapes locally.
"""

from __future__ import annotations

from .cloud_events import CloudEvent, CloudEventType
from .run_state import (
    TERMINAL_STATES,
    VALID_TRANSITIONS,
    RunState,
    can_reset,
    can_transition,
)

__version__ = "0.10.2"

__all__ = [
    "TERMINAL_STATES",
    "VALID_TRANSITIONS",
    "CloudEvent",
    "CloudEventType",
    "RunState",
    "__version__",
    "can_reset",
    "can_transition",
]
