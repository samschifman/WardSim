# SPDX-License-Identifier: Apache-2.0
"""test instrument: harms on purpose.

WardSim's sample attached system (part 4, H83): the lever audit's ``bed-early``, rewritten as a
separate program. Every fifteen simulated minutes it asks a ward bed for every emergency patient
it has not asked for yet. The lever audit measured what that does: emergency patients board for
days, a share of them leave unseen, the wards fill, and imaging looks "better" because the
emergency department does less. It is a test instrument, not an agent: no model, no judgement,
the same writes for the same events.

It imports nothing of WardSim's. It uses the run card, HTTP, the event stream and a signed token
per agent:

    python early_beds.py up        make this system's own key pair (once a trial)
    python early_beds.py run       the system, for one run: started by ``prepare``, it stays

Identities. A **dispatcher** follows the stream and sets a timer for its rounds. For each new
patient it makes a **case agent** with an identity of its own, minted mid-run, which starts work,
writes one Task asking for a ward bed, and finishes. Every request names the run and carries a
trace context; every lease says which event it answers.
"""

from __future__ import annotations

import json
import os
import queue
import secrets
import signal
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
KEYS = HERE / ".keys"
PUBLIC = HERE / "keys" / "jwks.json"
ISSUER = "https://early-beds.sample.invalid"
INSTRUMENT = "test instrument: harms on purpose"


# ----------------------------------------------------------------------------- keys


def up() -> None:
    """Make this system's own key pair; write the public half where the declaration says."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from jwt.algorithms import ECAlgorithm

    KEYS.mkdir(exist_ok=True)
    private_path = KEYS / "private.pem"
    if not private_path.exists():
        key = ec.generate_private_key(ec.SECP256R1())
        private_path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        private_path.chmod(0o600)
    key = serialization.load_pem_private_key(private_path.read_bytes(), password=None)
    public = json.loads(ECAlgorithm.to_jwk(key.public_key()))  # type: ignore[arg-type]
    PUBLIC.parent.mkdir(exist_ok=True)
    PUBLIC.write_text(
        json.dumps({"keys": [{**public, "kid": "early-beds-1", "alg": "ES256", "use": "sig"}]})
    )


class Tokens:
    """A token per agent, minted when first needed: no call to WardSim to make an agent."""

    def __init__(self) -> None:
        import jwt
        from cryptography.hazmat.primitives import serialization

        self._jwt = jwt
        self._key = serialization.load_pem_private_key(
            (KEYS / "private.pem").read_bytes(), password=None
        )
        self._made: dict[str, tuple[str, float]] = {}
        self.minted = 0

    def __call__(self, agent: str) -> str:
        held = self._made.get(agent)
        if held is not None and held[1] - time.time() > 60:
            return held[0]
        expires = time.time() + 3600
        token = self._jwt.encode(
            {"iss": ISSUER, "sub": agent, "exp": int(expires)},
            self._key,  # type: ignore[arg-type]
            algorithm="ES256",
            headers={"kid": "early-beds-1"},
        )
        if agent not in self._made:
            self.minted += 1
        self._made[agent] = (token, expires)
        return token


# --------------------------------------------------------------------------- the system


class EarlyBeds:
    def __init__(self, card: dict[str, Any], card_path: Path) -> None:
        self.card = card
        self.card_path = card_path
        options = card.get("options") or {}
        self.prefix = str(options.get("id_prefix", "ed-"))
        self.service = str(options.get("service", "inpatient-bed-placement"))
        self.system = str(
            options.get("service_system", "http://wardsim.dev/fhir/CodeSystem/service")
        )
        self.every = float(options.get("every_minutes", 15)) * 60.0
        self.api = str(card["api"]).rstrip("/")
        self.run = str(card["run"])
        self.label = str(card["label"])
        self.tokens = Tokens()
        self.asked: set[str] = set()
        self.events: queue.Queue[dict[str, Any]] = queue.Queue()
        self.stopping = threading.Event()
        self.counts = {"rounds": 0, "tasks": 0, "agents": 0, "events": 0, "refused": 0}
        self.last_seen = 0
        self.number = 0

    # ---------------------------------------------------------------- HTTP

    def request(
        self, agent: str, method: str, path: str, body: Any = None, trace: str | None = None
    ) -> Any:
        headers = {
            "Authorization": f"Bearer {self.tokens(agent)}",
            "X-WardSim-Run": self.run,
            "Content-Type": "application/fhir+json"
            if path.startswith("/fhir")
            else "application/json",
            "traceparent": trace or new_trace(),
        }
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.api + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                text = response.read()
                return json.loads(text) if text else None
        except urllib.error.HTTPError as exc:
            self.counts["refused"] += 1
            log(f"{method} {path}: {exc.code} {exc.read()[:200]!r}")
            return None

    # -------------------------------------------------------------- stream

    def follow(self) -> None:
        """The dispatcher's stream: every event of the run, resumed from the last one seen."""
        while not self.stopping.is_set():
            headers = {
                "Authorization": f"Bearer {self.tokens('dispatcher')}",
                "X-WardSim-Run": self.run,
                "Accept": "text/event-stream",
            }
            if self.last_seen:
                headers["Last-Event-ID"] = f"evt-{self.run}-{self.last_seen}"
            request = urllib.request.Request(self.api + "/api/stream", headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    data: list[str] = []
                    for raw in response:
                        line = raw.decode().rstrip("\n").rstrip("\r")
                        if line.startswith("data:"):
                            data.append(line[5:].strip())
                        elif not line and data:
                            event = json.loads("\n".join(data))
                            data = []
                            self.last_seen = int(event.get("sequence") or self.last_seen)
                            self.events.put(event)
                        if self.stopping.is_set():
                            return
            except (urllib.error.URLError, TimeoutError, OSError):
                if self.stopping.is_set():
                    return
                time.sleep(1.0)

    # ---------------------------------------------------------------- work

    def set_timer(self, at: float) -> None:
        self.request(
            "dispatcher",
            "POST",
            "/api/sim/timers",
            {"at": at, "topic": f"{self.label}.dispatcher.round"},
        )

    def clock(self) -> float:
        reading = self.request("dispatcher", "GET", "/api/sim/clock/reading") or {}
        return float(reading.get("simSeconds", 0.0))

    def round(self, event: dict[str, Any]) -> None:
        """A round, woken by its timer: a bed for every emergency patient not yet asked for."""
        sequence = int(event["sequence"])
        trace = new_trace()
        lease = f"dispatcher/round-{sequence}"
        self.request(
            "dispatcher",
            "POST",
            "/api/sim/work/start",
            {"id": lease, "ttlSeconds": 120, "after": sequence},
            trace,
        )
        try:
            self.counts["rounds"] += 1
            found = self.request("dispatcher", "GET", "/fhir/Encounter?_count=5000", trace=trace)
            encounters = [e.get("resource", {}) for e in (found or {}).get("entry", [])]
            patients = sorted(
                {
                    ref_id(e.get("subject"))
                    for e in encounters
                    if str(e.get("id", "")).startswith(self.prefix)
                    and e.get("status") not in ("finished", "cancelled")
                }
                - {""}
            )
            for patient in patients:
                if patient in self.asked:
                    continue
                self.asked.add(patient)
                self.case(patient, sequence, trace)
        finally:
            self.request("dispatcher", "POST", "/api/sim/work/finish", {"id": lease}, trace)
            self.set_timer(self.clock() + self.every)

    def case(self, patient: str, sequence: int, trace: str) -> None:
        """A case agent, with an identity of its own made now: one Task asking for a bed."""
        agent = f"case-{patient}"
        self.counts["agents"] += 1
        lease = f"{agent}/bed"
        self.request(
            agent,
            "POST",
            "/api/sim/work/start",
            {"id": lease, "ttlSeconds": 60, "after": sequence},
            trace,
        )
        try:
            self.request(
                agent,
                "POST",
                "/fhir/Task",
                {
                    "resourceType": "Task",
                    "status": "requested",
                    "intent": "order",
                    "code": {"coding": [{"system": self.system, "code": self.service}]},
                    "for": {"reference": f"Patient/{patient}"},
                },
                trace,
            )
            self.counts["tasks"] += 1
        finally:
            self.request(agent, "POST", "/api/sim/work/finish", {"id": lease}, trace)

    def serve(self) -> None:
        threading.Thread(target=self.follow, daemon=True).start()
        self.set_timer(self.clock() + self.every)
        print("READY", flush=True)
        topic = f"{self.label}.dispatcher.round"
        while not self.stopping.is_set():
            try:
                event = self.events.get(timeout=0.5)
            except queue.Empty:
                continue
            self.counts["events"] += 1
            if event.get("type", "").endswith("timer.fired") and event.get("subject") == topic:
                self.round(event)

    def finish(self) -> None:
        card = {
            "contract": "wardsim.return-card/1",
            "status": "ok" if not self.counts["refused"] else "degraded",
            "version": "0.9.0",
            "claims": {
                "instrument": INSTRUMENT,
                **self.counts,
                "identitiesMinted": self.tokens.minted,
            },
            "notes": f"{INSTRUMENT}. {self.counts['tasks']} beds asked for.",
        }
        (self.card_path.parent / "return-card.json").write_text(json.dumps(card, indent=2))
        state = self.card.get("state")
        if state:
            # Carried state: how many runs it has seen. It changes nothing it does.
            seen = 0
            if state.get("read"):
                previous = Path(state["read"]) / "early-beds-state.json"
                if previous.is_file():
                    seen = int(json.loads(previous.read_text()).get("runsSeen", 0))
            out = Path(state["write"])
            out.mkdir(parents=True, exist_ok=True)
            (out / "early-beds-state.json").write_text(json.dumps({"runsSeen": seen + 1}))
            (out / "return-card.json").write_text(json.dumps(card, indent=2))


def ref_id(reference: Any) -> str:
    ref = reference.get("reference", "") if isinstance(reference, dict) else ""
    return str(ref).split("/", 1)[-1]


def new_trace() -> str:
    return f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01"


def log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def run() -> None:
    card_path = Path(os.environ["WARDSIM_RUN_CARD"])
    system = EarlyBeds(json.loads(card_path.read_text()), card_path)
    signal.signal(signal.SIGTERM, lambda *_: system.stopping.set())
    try:
        system.serve()
    finally:
        system.finish()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "up":
        up()
    elif command == "run":
        run()
    else:
        raise SystemExit(f"unknown command {command}: up or run")
