# SPDX-License-Identifier: Apache-2.0
"""The kernel layer (ARCHITECTURE §5): clock and scheduler, randomness, truth store, recorder.

It knows nothing about hospitals. Nothing here may import the world, the plug-ins or content.
"""

from wardsim_kernel.bundle import BundleError, PackageRef, Provenance, RunBundle, diff_logs
from wardsim_kernel.clock import (
    ClockEvent,
    ClockReading,
    ClockSettings,
    ClockState,
    KernelClock,
    ScheduledEvent,
)
from wardsim_kernel.history import History
from wardsim_kernel.kernel import Kernel, SnapshotError
from wardsim_kernel.randomness import Randomness
from wardsim_kernel.recorder import EntryKind, LogEntry, Recorder, Visibility
from wardsim_kernel.truth import Applied, Change, ChangeKind, Entity, TruthError, TruthStore

__all__ = [
    "History",
    "Applied",
    "BundleError",
    "EntryKind",
    "Kernel",
    "LogEntry",
    "PackageRef",
    "Provenance",
    "Recorder",
    "RunBundle",
    "SnapshotError",
    "Visibility",
    "diff_logs",
    "Change",
    "ChangeKind",
    "Entity",
    "Randomness",
    "TruthError",
    "TruthStore",
    "ClockEvent",
    "ClockReading",
    "ClockSettings",
    "ClockState",
    "KernelClock",
    "ScheduledEvent",
]
