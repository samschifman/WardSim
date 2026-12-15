# SPDX-License-Identifier: Apache-2.0
"""Opening a run bundle through the bundle contract, and nothing else."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wardsim_contracts.bundle import (
    LOG,
    OPENING,
    BundleFormatError,
    BundleIdentity,
    open_identity,
    read_entries,
)


@dataclass(frozen=True)
class Bundle:
    """A run bundle as a judge sees it: its identity, its opening state and its log."""

    path: Path
    identity: BundleIdentity

    def opening(self) -> Iterator[dict[str, Any]]:
        """The opening state of the measured period, as log entries."""
        return read_entries(self.path / OPENING)

    def log(self) -> Iterator[dict[str, Any]]:
        """The run log, one entry at a time: never held whole."""
        return read_entries(self.path / LOG)

    def entries(self) -> Iterator[dict[str, Any]]:
        """The opening state, then the log."""
        yield from self.opening()
        yield from self.log()


def open_bundle(path: Path) -> Bundle:
    """A bundle of the contract's form, or a refusal that names the conversion."""
    identity = open_identity(Path(path))
    if identity.simulation_digest is None:
        raise BundleFormatError(f"{path} was not closed: it has no simulation digest")
    if identity.completed is False:
        raise BundleFormatError(f"{path} is of a run that was stopped or failed before its end")
    return Bundle(Path(path), identity)
