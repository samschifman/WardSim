# SPDX-License-Identifier: Apache-2.0
"""Is a run on the stack the same run as one made with no services? (part 4, H76; T15)

Equivalence is established for a build and a configuration, not once for all. Before a trial's
first test run the runner makes one run on the stack with nothing attached, for the trial's first
seed, and requires its simulation digest to equal the headless baseline's. If they differ, every
baseline of that trial is run on the stack, and no headless baseline enters its comparisons.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wardsim_contracts.bundle import BundleIdentity
from wardsim_contracts.run_set import RunSet

from .stack import StackClient, StackError


@dataclass
class StackRun:
    """One run made on a stack and watched to its end."""

    run_id: str
    bundle: Path
    identity: BundleIdentity
    wall_seconds: float
    made_seconds: float


def sealed_identity(bundle: Path, timeout: float) -> BundleIdentity:
    """A bundle's identity once it has its simulation digest."""
    deadline = time.monotonic() + timeout
    path = bundle / "identity.json"
    while True:
        if path.is_file():
            try:
                identity = BundleIdentity.model_validate_json(path.read_text())
            except ValueError:
                identity = None  # being written
            if identity is not None and identity.simulation_digest is not None:
                return identity
        if time.monotonic() > deadline:
            raise StackError(f"{bundle}: not sealed within {timeout:.0f} s")
        time.sleep(1.0)


def run_on_stack(
    client: StackClient,
    run_set: RunSet,
    seed: int,
    *,
    runs_dir: Path | None,
    fetch_into: Path | None = None,
    attempt: str | None = None,
    limit: float = 6 * 3600.0,
    clock: dict[str, Any] | None = None,
) -> StackRun:
    """Make one run of ``run_set`` on the stack with nothing attached, start it and wait for its
    sealed bundle. ``runs_dir`` is where the stack writes bundles, if on this machine."""
    began = time.monotonic()
    state = client.state()
    if state.get("state") not in ("IDLE", None):
        client.reset()
    made = client.create_run(
        run_set.model_dump(mode="json", by_alias=True),
        seed,
        attempt=attempt or f"sameness-{uuid.uuid4().hex[:8]}",
        clock=clock,
    )
    run_id = str(made["runId"])
    client.wait_made(run_id, timeout=limit)
    made_at = time.monotonic()
    client.start()
    client.wait_state({"COMPLETED", "FAILED", "STOPPED"}, timeout=limit, poll=2.0)
    if runs_dir is not None:
        bundle = runs_dir / run_id
    else:
        assert fetch_into is not None
        bundle = client.fetch_bundle(run_id, fetch_into)
    identity = sealed_identity(bundle, timeout=600.0)
    client.reset()
    return StackRun(
        run_id=run_id,
        bundle=bundle,
        identity=identity,
        wall_seconds=round(time.monotonic() - began, 1),
        made_seconds=round(made_at - began, 1),
    )


@dataclass
class Sameness:
    """The result of the gate, as the trial record keeps it."""

    seed: int
    build: str
    headless: str | None
    stack: str | None
    same: bool
    stack_bundle: str
    wall_seconds: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "build": self.build,
            "headlessSimulationDigest": self.headless,
            "stackSimulationDigest": self.stack,
            "same": self.same,
            "stackBundle": self.stack_bundle,
            "wallSeconds": self.wall_seconds,
        }


def check_one_seed(
    client: StackClient,
    run_set: RunSet,
    seed: int,
    headless_bundle: Path,
    *,
    runs_dir: Path | None,
    fetch_into: Path | None = None,
    limit: float = 6 * 3600.0,
    attempt: str | None = None,
) -> Sameness:
    """Make ``seed`` of ``run_set`` on the stack and compare it with the headless bundle."""
    headless = BundleIdentity.model_validate_json((headless_bundle / "identity.json").read_text())
    made = run_on_stack(
        client,
        run_set,
        seed,
        runs_dir=runs_dir,
        fetch_into=fetch_into,
        limit=limit,
        attempt=attempt,
    )
    same = (
        made.identity.simulation_digest == headless.simulation_digest
        and made.identity.run_spec_digest == headless.run_spec_digest
        and made.identity.build == headless.build
    )
    return Sameness(
        seed=seed,
        build=made.identity.build,
        headless=headless.simulation_digest,
        stack=made.identity.simulation_digest,
        same=same,
        stack_bundle=str(made.bundle),
        wall_seconds=made.wall_seconds,
    )


def write(result: Sameness, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.as_dict(), indent=2))
