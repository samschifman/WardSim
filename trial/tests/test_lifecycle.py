# SPDX-License-Identifier: Apache-2.0
"""H80: one test run's lifecycle, with a fake stack and fake systems. Each fake gives exactly
its outcome, the run is stopped and closed, nothing is left running, and nothing secret is
written down unless asked for and then only apart."""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

import pytest
from wardsim_contracts.attachment import AttachmentDeclaration
from wardsim_contracts.run_set import RunSet

from wardsim_trial.lifecycle import Driver, Folders, RunPlan, Where

FAKES = Path(__file__).resolve().parent / "fakes"
sys.path.insert(0, str(FAKES))

from fake_stack import FakeStack  # noqa: E402

#: What the fake plants wherever it can, standing for a credential; searched for after.
PLANTED = "planted-mark-for-the-record-search"
RUN_SET = RunSet.model_validate(
    {"name": "t", "manifest": "fixture", "seeds": [1], "attached": ["sys"]}
)


def launched(tmp: Path, mode: str, **extra: Any) -> AttachmentDeclaration:
    return AttachmentDeclaration.model_validate(
        {
            "label": "sys",
            "prepare": {
                "command": {"argv": [sys.executable, str(FAKES / "fake_system.py")], "stays": True}
            },
            "ready": {"kind": "line", "match": "^READY$", "timeoutSeconds": 3},
            "alive": {"kind": "process"},
            "stop": {"graceSeconds": 1.5},
            "options": {"mode": mode},
            "env": ["FAKE_PLANTED"],
            **extra,
        }
    )


def plan(declaration: AttachmentDeclaration, **extra: Any) -> RunPlan:
    base: dict[str, Any] = dict(
        trial="t",
        arm="system",
        seed=1,
        repeat=0,
        attempt=1,
        attempt_id="a-1",
        ordinal=0,
        run_set=RUN_SET,
        declaration=declaration,
        clock=None,
        run_wall_seconds=30.0,
    )
    return RunPlan(**{**base, **extra})


@pytest.fixture
def stack(tmp_path: Path):  # type: ignore[no-untyped-def]
    fake = FakeStack(tmp_path / "runs")
    yield fake
    fake.close()


def drive(
    stack: FakeStack,
    tmp_path: Path,
    declaration: AttachmentDeclaration,
    keep: tuple[str, ...] = (),
    **extra: Any,
) -> Any:
    driver = Driver(
        stack,
        Where(stack.api, stack.runs),
        tmp_path,
        environ={**os.environ, "FAKE_PLANTED": PLANTED},
        watch_seconds=0.01,
    )
    if keep:
        declaration = declaration.model_copy(update={"keep": keep})
    folders = Folders(
        record=tmp_path / "record" / "run",
        scratch=tmp_path / "scratch",
        kept=tmp_path / "record" / "kept",
    )
    return driver.run(plan(declaration, **extra), folders), folders


def nothing_left_running(tmp_path: Path) -> bool:
    import subprocess

    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return str(tmp_path / "scratch") not in out and "fake_system.py" not in "".join(
        line for line in out.splitlines() if str(tmp_path) in line
    )


@pytest.mark.parametrize(
    ("mode", "outcome"),
    [
        ("good", "ran"),
        ("never-ready", "not-ready"),
        ("exit-mid", "lost"),
        ("hold", "hold-limit"),
        ("never-calls", "silent"),
        ("ignore-stop", "ran-degraded"),
    ],
)
def test_each_fake_gives_exactly_its_outcome(
    stack: FakeStack, tmp_path: Path, mode: str, outcome: str
) -> None:
    if mode == "never-calls":
        stack.run_polls = 3  # a system that never calls ends its run only this way
    result, folders = drive(stack, tmp_path, launched(tmp_path, mode))
    assert result.outcome == outcome, result.reasons
    assert stack.state()["state"] == "IDLE"  # stopped, closed and reset
    assert (folders.record / "outcome.json").is_file()
    assert nothing_left_running(tmp_path)
    if outcome == "ran":
        assert result.bundle is not None and result.simulation_digest
        assert stack.notes[:3] == ["attached", "prepared", "ready"]
    if mode == "ignore-stop":
        assert any("stop not answered" in r for r in result.reasons)


def test_the_next_run_starts_clean(stack: FakeStack, tmp_path: Path) -> None:
    drive(stack, tmp_path / "1", launched(tmp_path, "exit-mid"))
    second, _ = drive(stack, tmp_path / "2", launched(tmp_path, "good"), attempt_id="a-2")
    assert second.outcome == "ran"


def search(root: Path, mark: str) -> list[str]:
    return [str(p) for p in root.rglob("*") if p.is_file() and mark in p.read_text(errors="ignore")]


def test_a_secret_put_everywhere_is_found_nowhere_by_default(
    stack: FakeStack, tmp_path: Path
) -> None:
    declaration = launched(
        tmp_path, "leak", provenance={"version": PLANTED, "claims": {"k": PLANTED}}
    )
    result, folders = drive(stack, tmp_path, declaration)
    assert result.outcome == "ran", result.reasons
    assert search(tmp_path / "record", PLANTED) == []
    assert any("commit: not a hexadecimal" in r for r in result.reasons)
    kept_card = json.loads((folders.record / "return-card.json").read_text())
    assert kept_card["traces"] == "https://traces.example/q"


def test_what_is_asked_for_is_kept_apart_and_only_there(stack: FakeStack, tmp_path: Path) -> None:
    declaration = launched(tmp_path, "leak")
    _, folders = drive(stack, tmp_path, declaration, keep=("output", "return-card", "claims"))
    found = search(tmp_path / "record", PLANTED)
    assert found and all("/kept/" in f or f.endswith("return-card.json") for f in found)
    assert any("/kept/" in f for f in found)


class Service:
    """A system on another address, reached only by HTTP: it calls the API as an agent from
    ``prepare`` until ``stop``."""

    def __init__(self) -> None:
        self.calling = threading.Event()
        self.alive = True
        self.card: dict[str, Any] = {}
        service = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: Any) -> None:
                return

            def do_GET(self) -> None:  # noqa: N802
                ok = self.path == "/ready" or (self.path == "/alive" and service.alive)
                self.send_response(200 if ok else 503)
                self.end_headers()

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("content-length") or 0)
                body = json.loads(self.rfile.read(length)) if length else {}
                if self.path == "/prepare":
                    service.card = body
                    service.calling.set()
                    threading.Thread(target=service.work, daemon=True).start()
                if self.path == "/stop":
                    service.calling.clear()
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(
                    json.dumps({"status": "ok"} if self.path == "/stop" else {}).encode()
                )

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def work(self) -> None:
        while self.calling.is_set():
            request = Request(
                self.card["api"] + "/api/sim/clock/reading",
                headers={"X-Agent": "svc", "X-WardSim-Run": self.card["run"]},
            )
            try:
                urlopen(request, timeout=2).read()
            except Exception:
                pass
            time.sleep(0.1)


def service_declaration(url: str) -> AttachmentDeclaration:
    return AttachmentDeclaration.model_validate(
        {
            "label": "sys",
            "prepare": {"http": {"url": f"{url}/prepare"}},
            "ready": {"kind": "url", "url": f"{url}/ready"},
            "alive": {"kind": "url", "url": f"{url}/alive", "intervalSeconds": 0.2, "misses": 2},
            "stop": {"hook": {"http": {"url": f"{url}/stop"}}, "graceSeconds": 1},
            "state": {
                "mode": "none",
                "fresh": "reset",
                "reset": {"http": {"url": f"{url}/prepare"}},
            },
        }
    )


def test_a_system_reached_only_by_http_runs_a_whole_run(stack: FakeStack, tmp_path: Path) -> None:
    service = Service()
    result, folders = drive(stack, tmp_path, service_declaration(service.url))
    assert result.outcome == "ran", result.reasons
    assert json.loads((folders.record / "return-card.json").read_text())["status"] == "ok"
    service.server.shutdown()


def test_a_service_that_stops_answering_alive_is_lost(stack: FakeStack, tmp_path: Path) -> None:
    service = Service()
    stack.run_calls = 10**9  # the run does not end of itself: only losing the system ends it
    service.alive = False  # it is ready, and then never answers alive
    result, _ = drive(stack, tmp_path, service_declaration(service.url))
    assert result.outcome == "lost"
    service.server.shutdown()


def test_a_slow_prepare_delays_only_the_clocks_start(stack: FakeStack, tmp_path: Path) -> None:
    slow = [sys.executable, "-c", "import time; time.sleep(1.0)"]
    declaration = launched(tmp_path, "good")
    declaration = declaration.model_copy(
        update={
            "state": declaration.state.model_copy(
                update={
                    "fresh": "reset",
                    "reset": AttachmentDeclaration.model_validate(
                        {
                            "label": "x",
                            "prepare": {"command": {"argv": slow}},
                            "ready": {"kind": "returned"},
                            "alive": {"kind": "url", "url": "http://x"},
                            "state": {"fresh": "reset", "reset": {"command": {"argv": slow}}},
                        }
                    ).prepare,
                }
            )
        }
    )
    result, _ = drive(stack, tmp_path, declaration)
    assert result.outcome == "ran", result.reasons
    # The run began only once the slow reset was done (a lower bound: it cannot fail by load).
    assert result.times["started"] >= result.times["ready"] >= 1.0


# ------------------------------------------------------------- the part 4 code review


def test_a_fetched_bundle_outlives_the_scratch_folder(stack: FakeStack, tmp_path: Path) -> None:
    """Finding 1: on a stack whose runs folder is elsewhere, the bundle is fetched into the
    record, where it is judged later; a failed fetch is a reason, not a lost outcome."""
    import shutil

    def fetch(run_id: str, into: Path) -> Path:
        into.mkdir(parents=True, exist_ok=True)
        shutil.copytree(stack.runs / run_id, into / run_id)
        return into / run_id

    driver = Driver(stack, Where(stack.api, None, fetch=fetch), tmp_path, watch_seconds=0.01)
    folders = Folders(
        record=tmp_path / "record" / "run",
        scratch=tmp_path / "scratch",
        fetched=tmp_path / "record" / "fetched",
    )
    result = driver.run(plan(launched(tmp_path, "good")), folders)
    shutil.rmtree(folders.scratch)
    assert result.outcome == "ran", result.reasons
    assert result.bundle is not None and Path(result.bundle).is_dir()
    assert str(tmp_path / "record" / "fetched") in result.bundle

    def broken(run_id: str, into: Path) -> Path:
        raise OSError("404 from the stack")

    driver = Driver(stack, Where(stack.api, None, fetch=broken), tmp_path, watch_seconds=0.01)
    folders = Folders(record=tmp_path / "record" / "run2", scratch=tmp_path / "scratch2")
    result = driver.run(plan(launched(tmp_path, "good"), attempt_id="a-2"), folders)
    assert result.outcome == "failed"
    assert any("could not be fetched" in r for r in result.reasons)
    assert (folders.record / "outcome.json").is_file()


def test_a_service_is_told_to_stop_when_its_run_is_abandoned(
    stack: FakeStack, tmp_path: Path
) -> None:
    """Finding 5: a run abandoned before it starts still sends ``stop`` once prepare has been
    called, with the reason ``abandoned``."""
    log = tmp_path / "stops.jsonl"
    stopper = tmp_path / "stopper.py"
    stopper.write_text(
        "import json, os, sys\n"
        "body = json.loads(open(os.environ['WARDSIM_RUN_CARD']).read())\n"
        f"open({str(log)!r}, 'a').write(json.dumps(body) + '\\n')\n"
    )
    declaration = launched(
        tmp_path,
        "never-ready",
    ).model_copy(
        update={
            "stop": AttachmentDeclaration.model_validate(
                {
                    "label": "sys",
                    "prepare": {"command": {"argv": ["true"], "stays": True}},
                    "ready": {"kind": "line", "match": "^READY$"},
                    "stop": {
                        "hook": {"command": {"argv": [sys.executable, str(stopper)]}},
                        "graceSeconds": 1.5,
                    },
                }
            ).stop
        }
    )
    result, _ = drive(stack, tmp_path, declaration)
    assert result.outcome == "not-ready"
    bodies = [json.loads(line) for line in log.read_text().splitlines()]
    assert [b["reason"] for b in bodies] == ["abandoned"]


def test_a_ready_file_left_by_the_last_run_does_not_make_the_next_ready(
    stack: FakeStack, tmp_path: Path
) -> None:
    """Finding 7: the ready file is removed before prepare."""
    (tmp_path / "ready.flag").write_text("from the last run")
    declaration = launched(tmp_path, "never-ready").model_copy(
        update={
            "ready": launched(tmp_path, "x").ready.model_copy(
                update={"kind": "file", "file": "ready.flag", "match": None, "timeout_seconds": 2}
            )
        }
    )
    result, _ = drive(stack, tmp_path, declaration)
    assert result.outcome == "not-ready"


def test_a_card_returned_in_the_state_folder_is_not_kept_there(
    stack: FakeStack, tmp_path: Path
) -> None:
    """Second review, finding 3: the state folder is in the record; the card as written is read
    and removed, so only the filtered copy is kept."""
    declaration = launched(tmp_path, "leak").model_copy(
        update={"options": {"mode": "leak", "card_in_state": True}}
    )
    state_out = tmp_path / "record" / "state" / "out-0"
    result, folders = drive(stack, tmp_path, declaration, state_out=state_out)
    assert result.outcome == "ran", result.reasons
    assert not (state_out / "return-card.json").exists()
    assert search(tmp_path / "record", PLANTED) == []
    assert json.loads((folders.record / "return-card.json").read_text())["status"] == "ok"


# ---------------------------------------------------- how far a run got (0.10.2, item 20)

WEEK_AFTER_WARM_UP = (3 * 86400.0, 10 * 86400.0)


class Paced:
    """A wall clock that moves only when the run's clock is read: each reading is ``wall``
    seconds later and ``sim`` simulated seconds further on. No test waits on a real clock."""

    def __init__(self, *, wall: float, sim: float, start: float) -> None:
        self.wall, self.sim = wall, sim
        self.t = 0.0
        self.sim_seconds = start

    def now(self) -> float:
        return self.t

    def read(self) -> float:
        self.t += self.wall
        self.sim_seconds += self.sim
        return self.sim_seconds


def paced_driver(stack: FakeStack, tmp_path: Path, pace: Paced, lines: list[str]) -> Driver:
    stack.measured = WEEK_AFTER_WARM_UP
    stack.sim_seconds = pace.read
    return Driver(
        stack,
        Where(stack.api, stack.runs),
        tmp_path,
        environ=dict(os.environ),
        watch_seconds=0.01,
        log=lines.append,
        now=pace.now,
    )


def folders_in(tmp_path: Path) -> Folders:
    return Folders(record=tmp_path / "record" / "run", scratch=tmp_path / "scratch")


def test_a_run_past_its_wall_limit_says_how_far_it_got_day_by_day(
    stack: FakeStack, tmp_path: Path
) -> None:
    # Each look: ten wall-clock minutes and three simulated hours. A week would take 9 h 20 min,
    # past a 6 h limit: it is warned of once, after the first simulated day, and stopped.
    lines: list[str] = []
    pace = Paced(wall=600.0, sim=3 * 3600.0, start=WEEK_AFTER_WARM_UP[0])
    driver = paced_driver(stack, tmp_path, pace, lines)
    result = driver.run(
        plan(launched(tmp_path, "never-calls"), run_wall_seconds=21600.0), folders_in(tmp_path)
    )
    assert result.outcome == "wall-limit"
    assert result.measured_from == WEEK_AFTER_WARM_UP[0]
    assert result.measured_to == WEEK_AFTER_WARM_UP[1]
    assert result.reached is not None
    assert WEEK_AFTER_WARM_UP[0] + 4 * 86400 < result.reached < WEEK_AFTER_WARM_UP[1]
    assert any(
        r.startswith("past the run's wall-clock limit (21600 s) at 4 d") and r.endswith("of 7 d")
        for r in result.reasons
    ), result.reasons
    days = [line for line in lines if " reached; " in line]
    assert [line.split(": day ")[1].split(" of")[0] for line in days] == ["1", "2", "3", "4"]
    assert all("the limit is 6 h 0 min" in line for line in days)
    assert "about 9 h 20 min for the whole run" in days[0]
    warnings = [line for line in lines if line.startswith("warning:")]
    assert len(warnings) == 1 and "STOP" in warnings[0]
    saved = json.loads((folders_in(tmp_path).record / "outcome.json").read_text())
    assert saved["reached"] == result.reached and saved["measuredTo"] == WEEK_AFTER_WARM_UP[1]


def test_a_run_on_pace_is_not_warned_and_a_slow_start_does_not_cry_wolf(
    stack: FakeStack, tmp_path: Path
) -> None:
    # The first look is slow (half an hour of wall time for an hour simulated: a week at that
    # pace is 84 h); then it is quick. No projection is made before a simulated day has passed,
    # by when the pace says under 4 h, so nothing is warned of.
    lines: list[str] = []
    pace = Paced(wall=1800.0, sim=3600.0, start=WEEK_AFTER_WARM_UP[0])
    driver = paced_driver(stack, tmp_path, pace, lines)
    original = pace.read

    def read() -> float:
        seconds = original()
        pace.wall, pace.sim = 60.0, 6 * 3600.0
        return seconds

    stack.sim_seconds = read
    stack.run_polls = 40  # ends, completed, after about a week of looks
    result = driver.run(
        plan(launched(tmp_path, "never-calls"), run_wall_seconds=21600.0), folders_in(tmp_path)
    )
    assert not [line for line in lines if line.startswith("warning:")], lines
    assert result.measured_to == WEEK_AFTER_WARM_UP[1]


def test_a_stop_file_ends_the_run_in_hand_as_interrupted(stack: FakeStack, tmp_path: Path) -> None:
    lines: list[str] = []
    stop = tmp_path / "STOP"
    pace = Paced(wall=60.0, sim=3600.0, start=WEEK_AFTER_WARM_UP[0])
    driver = paced_driver(stack, tmp_path, pace, lines)
    original = pace.read

    def read() -> float:
        seconds = original()
        if seconds >= WEEK_AFTER_WARM_UP[0] + 86400:
            stop.write_text("")
        return seconds

    stack.sim_seconds = read
    result = driver.run(
        plan(launched(tmp_path, "never-calls"), stop_file=stop, run_wall_seconds=21600.0),
        folders_in(tmp_path),
    )
    assert result.outcome == "interrupted"
    assert result.reached is not None and result.reached >= WEEK_AFTER_WARM_UP[0] + 86400


def test_a_run_never_made_has_no_reach(stack: FakeStack, tmp_path: Path) -> None:
    result, _ = drive(stack, tmp_path, launched(tmp_path, "never-ready"))
    assert result.outcome == "not-ready"
    assert result.reached is None
