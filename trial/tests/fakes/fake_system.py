# SPDX-License-Identifier: Apache-2.0
"""A fake attached system for the runner's tests: a launched command that stays. It does what
its options say (``mode``), so each outcome of a run can be made on purpose.

It imports nothing of WardSim's: it reads its run card, calls the API by HTTP, and writes its
return card beside its run card."""

from __future__ import annotations

import json
import os
import signal
import sys
import time
import urllib.request
from pathlib import Path

card_path = Path(os.environ["WARDSIM_RUN_CARD"])
card = json.loads(card_path.read_text())
options = card.get("options", {})
mode = options.get("mode", "good")
here = card_path.parent
planted = os.environ.get("FAKE_PLANTED", "")
stopping = False


def on_term(_signum: int, _frame: object) -> None:
    global stopping
    if mode == "ignore-stop":
        return
    stopping = True


signal.signal(signal.SIGTERM, on_term)


def call(path: str, body: dict[str, object] | None = None) -> int:
    """Call the API; the status it answered, or 0."""
    request = urllib.request.Request(
        card["api"].rstrip("/") + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "X-Agent": options.get("agent", "a1"),
            "X-WardSim-Run": card["run"],
            "Content-Type": "application/json",
        },
        method="GET" if body is None else "POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as answer:
            answer.read()
            return int(answer.status)
    except Exception:
        return 0


if mode == "leak":
    print(f"token={planted}", flush=True)
    print(f"password={planted}", file=sys.stderr, flush=True)
if mode != "never-ready":
    ready = options.get("ready_file")
    if ready:
        Path(ready).write_text("ready")
    print("READY", flush=True)

while not stopping:
    answered = 0
    if mode == "hold":
        answered = call("/api/sim/work/start", {"id": "forever", "ttlSeconds": 3600})
    elif mode not in ("never-calls", "never-ready"):
        answered = call("/api/sim/clock/reading")
    if mode == "exit-mid" and answered == 200:
        sys.exit(3)  # mid-run: once its first call in the running run is answered
    time.sleep(0.05)

card_out = {"status": "ok", "notes": "done"}
if mode == "leak":
    card_out = {
        "status": "ok",
        "notes": planted,
        "version": planted,
        "claims": {"k": planted},
        "commit": planted,
        "images": [planted],
        "traces": f"https://user:{planted}@traces.example/q?key={planted}",
    }
where = here
if options.get("card_in_state") and card.get("state"):
    # A system that returns its card in its carried-state folder, inside the trial record.
    where = Path(card["state"]["write"])
    where.mkdir(parents=True, exist_ok=True)
(where / "return-card.json").write_text(json.dumps(card_out))
sys.exit(0)
