# SPDX-License-Identifier: Apache-2.0
"""H74: ``wardsim-trial check`` accepts the examples and refuses, with the reason, what cannot
be run."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.attachment import RunCard, kept_return_card, kept_run_card

from wardsim_trial.cli import main
from wardsim_trial.spec import SpecError, load

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def spec_file(tmp_path: Path):  # type: ignore[no-untyped-def]
    """The example, changed, in the test's own folder: never written into the checkout."""

    def make(change: Any) -> Path:
        spec = yaml.safe_load((EXAMPLES / "launched.yaml").read_text())
        spec["simulator"]["content"] = str((EXAMPLES / spec["simulator"]["content"]).resolve())
        change(spec)
        path = tmp_path / f"{uuid.uuid4().hex}.yaml"
        path.write_text(yaml.safe_dump(spec))
        return path

    return make


@pytest.mark.parametrize("name", ["launched.yaml", "service.yaml"])
def test_the_examples_are_accepted(name: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", str(EXAMPLES / name)]) == 0
    assert "arms" in capsys.readouterr().out


def refused(path: Path) -> str:
    with pytest.raises(SpecError) as caught:
        load(path)
    return " ".join(caught.value.reasons)


def test_a_service_with_no_alive_is_refused(spec_file: Any) -> None:
    def change(spec: dict[str, Any]) -> None:
        system = spec["arms"][1]["attached"]
        system["prepare"] = {"http": {"url": "https://agents.example/prepare"}}
        system["ready"] = {"kind": "url", "url": "https://agents.example/ready"}
        system.pop("alive")
        system["state"] = {"mode": "none", "fresh": "reset", "reset": system["prepare"]}

    assert "needs 'alive' with a url" in refused(spec_file(change))


def test_env_giving_a_value_where_a_name_belongs_is_refused(spec_file: Any) -> None:
    def change(spec: dict[str, Any]) -> None:
        spec["arms"][1]["attached"]["env"] = ["MY_SYSTEM_SETTING=s3cret"]

    assert "give names, never values" in refused(spec_file(change))


def test_a_comparison_naming_no_arm_is_refused(spec_file: Any) -> None:
    def change(spec: dict[str, Any]) -> None:
        spec["comparisons"] = [{"baseline": "baseline", "test": "nobody"}]

    assert "no arm is called 'nobody'" in refused(spec_file(change))


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (
            lambda s: s["arms"][1]["attached"].update(
                prepare={"command": {"argv": ["x"], "cwd": "."}},
                ready={"kind": "returned"},
                alive=None,
                state={"mode": "none"},
            ),
            "",  # a service: both alive and a way to start fresh are missing
        ),
        (
            lambda s: s["arms"][1]["attached"]["identity"].update(
                keys="https://user:pw@login.example/jwks.json"
            ),
            "user name or password",
        ),
        (
            lambda s: s["arms"][1]["attached"]["identity"].update(
                keys="https://login.example/jwks.json?token=abc"
            ),
            "query",
        ),
        (
            lambda s: (
                s["arms"][1].update(repeats=3)
                or s["arms"][1]["attached"].update(state={"mode": "within-trial"})
            ),
            "repeats are refused with carried state",
        ),
        (
            lambda s: s.update(
                stack={"given": {"api": "https://w.example", "operatorTokenEnv": "T"}}
            ),
            "dedicated",
        ),
        (lambda s: s["arms"][1]["attached"]["provenance"].update(commit="v1.2"), "hexadecimal"),
        (lambda s: s["run"].update(manifest="no-such-manifest"), "no manifest"),
        (
            lambda s: s["arms"][1]["attached"]["provenance"].update(sources=["gone.py"]),
            "no file gone.py",
        ),
    ],
)
def test_what_cannot_be_run_is_refused_with_its_reason(
    spec_file: Any, change: Any, reason: str
) -> None:
    assert reason in refused(spec_file(change))


def test_check_exits_two_and_names_the_reason(
    spec_file: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    path = spec_file(lambda s: s.update(comparisons=[{"baseline": "baseline", "test": "x"}]))
    assert main(["check", str(path)]) == 2
    assert "no arm is called 'x'" in capsys.readouterr().err


def test_a_run_card_on_disk_holds_no_run_time_field() -> None:
    card = RunCard(
        trial="t",
        arm="a",
        ordinal=0,
        attempt=1,
        run="run-1",
        api="http://h:1",
        fhir="http://h:1/fhir",
        stream="http://h:1/api/stream",
        label="x",
        graceSeconds=5,
        state={"write": "/tmp/state"},
    )
    kept = kept_run_card(card)
    assert {"api", "fhir", "stream", "state"}.isdisjoint(kept)
    assert kept["run"] == "run-1"


def test_a_return_card_keeps_only_what_it_may() -> None:
    card = {
        "status": "degraded",
        "commit": "not a commit",
        "images": ["sha256:" + "a" * 64, "latest"],
        "version": "SECRET",
        "claims": {"k": "SECRET"},
        "notes": "SECRET",
        "traces": "https://u:SECRET@traces.example/q?key=SECRET",
        "extra": "SECRET",
    }
    kept, dropped = kept_return_card(card)
    assert "SECRET" not in repr(kept)
    assert kept["status"] == "degraded" and kept["traces"] == "https://traces.example/q"
    assert any(d.startswith("commit") for d in dropped)
    asked, _ = kept_return_card(card, ("claims", "return-card"))
    assert asked["claims"] == {"k": "SECRET"} and asked["notes"] == "SECRET"


def test_an_ipv6_address_keeps_its_brackets() -> None:
    from wardsim_contracts.attachment import strip_address

    assert strip_address("http://user:pw@[::1]:8080/x?q=1") == "http://[::1]:8080/x"
    assert strip_address("https://example.org/a") == "https://example.org/a"


# ----------------------------------------------- the run's wall-clock limit (0.10.2, item 19)


@pytest.mark.parametrize(("days", "hours"), [(1, 6.0), (2, 6.0), (2.5, 7.5), (7, 21.0), (14, 42.0)])
def test_the_default_run_wall_limit_is_six_hours_or_three_a_simulated_day(
    days: float, hours: float
) -> None:
    from wardsim_trial.limits import run_wall_default

    assert run_wall_default(days * 86400) == hours * 3600


def test_the_default_is_read_from_the_length_then_the_manifest(
    spec_file: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    from wardsim_trial.limits import run_wall_seconds

    def week(spec: dict[str, Any]) -> None:
        spec["run"]["length"] = "7d"

    assert run_wall_seconds(load(spec_file(week))) == (21 * 3600.0, False)

    def manifests(spec: dict[str, Any]) -> None:
        spec["run"].pop("length", None)

    loaded = load(spec_file(manifests))
    manifest = yaml.safe_load(
        (
            loaded.resolve(loaded.spec.simulator.content)
            / "runs"
            / f"{loaded.spec.run.manifest}.yaml"
        ).read_text()
    )
    from wardsim_trial.limits import parse_duration, run_wall_default

    assert run_wall_seconds(loaded) == (run_wall_default(parse_duration(manifest["length"])), False)

    def given(spec: dict[str, Any]) -> None:
        spec["limits"] = {"runWallSeconds": 90000}

    path = spec_file(given)
    assert run_wall_seconds(load(path)) == (90000.0, True)
    assert main(["check", str(path)]) == 0
    assert "each test run's wall-clock limit: 90000 s (25 h 0 min; the trial)" in (
        capsys.readouterr().out
    )


def test_a_wall_limit_not_above_the_hold_limit_is_refused_naming_both(spec_file: Any) -> None:
    def short(spec: dict[str, Any]) -> None:
        spec["clock"] = {"maxHoldSeconds": 36100}
        spec["limits"] = {"runWallSeconds": 36000}

    reason = refused(spec_file(short))
    assert (
        "limits.runWallSeconds (36000 s)" in reason and "clock.maxHoldSeconds (36100 s)" in reason
    )

    def under_the_simulators(spec: dict[str, Any]) -> None:
        spec["limits"] = {"runWallSeconds": 300}

    assert "the simulator's default hold limit (600 s)" in refused(spec_file(under_the_simulators))


def test_a_default_wall_limit_under_the_hold_limit_is_a_note(
    spec_file: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    def long_hold(spec: dict[str, Any]) -> None:
        spec["run"]["length"] = "7d"
        spec["clock"] = {"maxHoldSeconds": 90000}

    path = spec_file(long_hold)
    assert main(["check", str(path)]) == 0
    out = capsys.readouterr().out
    assert "note: the default run wall-clock limit (75600 s) is not above clock.maxHoldSeconds" in (
        out
    )
    assert "set limits.runWallSeconds above it" in out


@pytest.mark.parametrize(
    ("seconds", "words"),
    [
        (0, "0 min"),
        (1799, "30 min"),
        (3599, "1 h 0 min"),
        (21599, "6 h 0 min"),
        (33600, "9 h 20 min"),
    ],
)
def test_wall_time_is_rounded_to_whole_minutes_before_it_is_split(
    seconds: float, words: str
) -> None:
    """Never "5 h 60 min": the progress and warning lines print these words (review of 0.10.2)."""
    from wardsim_trial.limits import wall

    assert wall(seconds) == words


@pytest.mark.parametrize(
    ("seconds", "words"),
    [
        (1800, "30 min"),
        (3600, "1 h"),
        (86400, "1 d"),
        (86400 * 5 + 7 * 3600, "5 d 7 h"),
        (86400 * 2 - 60, "2 d"),
    ],
)
def test_simulated_time_is_given_in_days_and_hours(seconds: float, words: str) -> None:
    from wardsim_trial.limits import span

    assert span(seconds) == words
