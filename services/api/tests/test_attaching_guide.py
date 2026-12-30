# SPDX-License-Identifier: Apache-2.0
"""Part 4, H84: every example in ``ATTACHING.md`` is exercised, so the guide cannot drift from the
runner: the declarations are accepted by the contract, the run card is one, each request body is
accepted by the API, the token minted in Python is accepted by the API's check, and the minimal
system, copied from the guide alone, attaches to a run and runs it."""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_api.models import TimerRequest, WorkFinishRequest, WorkStartRequest
from wardsim_api.tokens import Attachment, Verifier
from wardsim_contracts.attachment import AttachmentDeclaration, RunCard

ROOT = Path(__file__).resolve().parents[3]
GUIDE = ROOT / "docs" / "guides" / "ATTACHING.md"
EXAMPLE = re.compile(r"<!-- example: ([\w-]+)(?: [^>]*)? -->\s*```(\w+)\n(.*?)```", re.DOTALL)


def examples() -> dict[str, tuple[str, str]]:
    return {m.group(1): (m.group(2), m.group(3)) for m in EXAMPLE.finditer(GUIDE.read_text())}


def test_every_example_the_tests_run_is_in_the_guide() -> None:
    # At least these: a new example is welcome, and is run once a test names it.
    assert set(examples()) >= {
        "declaration-launched",
        "declaration-service",
        "run-card",
        "run-card-told",
        "mint-python",
        "work-start",
        "work-finish",
        "timer",
        "minimal-system",
        "trial-clock",
    }


@pytest.mark.parametrize("name", ["declaration-launched", "declaration-service"])
def test_the_declarations_are_accepted(name: str) -> None:
    AttachmentDeclaration.model_validate(yaml.safe_load(examples()[name][1]))


def test_the_trial_clock_example_is_accepted_and_the_published_defaults_are_the_simulators() -> (
    None
):
    """Decisions 407 and 408: the guide publishes the clock a trial's test run has by default;
    it must be the clock the simulator gives one."""
    from wardsim_contracts.trial import Limits, TrialClock
    from wardsim_kernel.clock import ClockSettings

    example = yaml.safe_load(examples()["trial-clock"][1])
    clock = TrialClock.model_validate(example["clock"])
    assert clock.max_hold_seconds == 1800
    assert Limits.model_validate(example["limits"]).hold_limit == "count"
    published = dict(re.findall(r"^\| `clock\.(\w+)` \| ([\d.]+) \|", GUIDE.read_text(), re.M))
    simulator = ClockSettings()
    assert {k: float(v) for k, v in published.items()} == {
        "tailSeconds": simulator.tail_seconds,
        "maxHoldSeconds": simulator.max_hold_seconds,
        "defaultLeaseTtlSeconds": simulator.default_lease_ttl_seconds,
    }
    assert Limits().hold_limit == "drop"
    # The runner checks a trial's wall-clock limit against this copy (decision 456).
    from wardsim_contracts.trial import SIMULATOR_MAX_HOLD_SECONDS

    assert simulator.max_hold_seconds == SIMULATOR_MAX_HOLD_SECONDS


def test_the_run_card_is_one() -> None:
    RunCard.model_validate_json(examples()["run-card"][1])


def test_the_told_run_card_is_one_with_the_baselines_digest_and_no_other_field_more() -> None:
    plain, told = (json.loads(examples()[name][1]) for name in ("run-card", "run-card-told"))
    card = RunCard.model_validate(told)
    assert card.baseline is not None and card.baseline.digest == told["baseline"]["digest"]
    assert set(told) - set(plain) == {"baseline"}


@pytest.mark.parametrize(
    ("name", "model"),
    [("work-start", WorkStartRequest), ("work-finish", WorkFinishRequest), ("timer", TimerRequest)],
)
def test_each_request_body_is_accepted_by_the_api(name: str, model: Any) -> None:
    model.model_validate(json.loads(examples()[name][1]))


def test_the_token_minted_in_python_is_accepted() -> None:
    scope: dict[str, Any] = {}
    exec(examples()["mint-python"][1], scope)  # noqa: S102 - the guide's own example
    token = scope["token_for"]("case-41")
    attachment = Attachment(
        label="my-system", issuer="https://my-system.example", keys="file", handed_in=scope["jwks"]
    )
    found, agent = asyncio.run(Verifier().verify(token, "run-1", [attachment]))
    assert (found.label, agent) == ("my-system", "case-41")


def test_a_system_written_from_the_guide_alone_attaches_and_runs(tmp_path: Path) -> None:
    """The minimal system, copied from the guide, against the runner's fake stack: it says it is
    ready, calls the API for the run it was given, and writes its return card at stop."""
    import signal
    import subprocess

    from wardsim_testing import wait_until

    sys.path.insert(0, str(ROOT / "trial" / "tests" / "fakes"))
    from fake_stack import FakeStack

    (tmp_path / "my_system.py").write_text(examples()["minimal-system"][1])
    stack = FakeStack(tmp_path / "runs")  # the run ends once the system has called five times
    try:
        made = stack.create_run(
            {"name": "t", "manifest": "m", "seeds": [1]},
            1,
            attempt="a",
            attachments=[{"label": "my-system"}],
        )
        card = json.loads(examples()["run-card"][1])
        card.update(api=stack.api, run=made["runId"])
        (tmp_path / "run-card.json").write_text(json.dumps(card))
        process = subprocess.Popen(
            [sys.executable, "my_system.py"],
            cwd=tmp_path,
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "WARDSIM_RUN_CARD": str(tmp_path / "run-card.json")},
        )
        assert process.stdout is not None
        assert process.stdout.readline().strip() == "READY"
        stack.start()
        wait_until(lambda: stack.state()["state"] != "RUNNING", what="the run ended")
        process.send_signal(signal.SIGTERM)
        assert process.wait(timeout=10) == 0
    finally:
        stack.close()
    log = (tmp_path / "runs" / made["runId"] / "log.ndjson").read_text().splitlines()
    assert log and all(json.loads(line)["actor"].startswith("my-system:") for line in log)
    assert json.loads((tmp_path / "return-card.json").read_text()) == {"status": "ok"}
