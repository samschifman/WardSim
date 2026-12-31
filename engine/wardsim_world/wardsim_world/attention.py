# SPDX-License-Identifier: Apache-2.0
"""What a message costs the one who gets it (part 2.5, M11).

Every message a person gets counts — an agent's, a fact told (M5), an intention sent (M6) — and
so does every direct contact. Reading takes time, owed against their next step; each adds to their
*load*, the messages and interruptions in a recent window; past a threshold their steps take
longer. A message may be read and not acted on, more so under load and when sent to several. A
*direct contact* needs both people free at once, takes both people's time, and is acted on more
often. The log says, for each: what, to whom, the receiver's load then, the time it took, and
whether it was acted on. Nothing here judges anyone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_world.entities import Person

if TYPE_CHECKING:
    from wardsim_world.world import World

E_CONTACT, E_CONTACT_END = "people.contact", "people.contact_end"
#: How long until a direct contact is tried again when one of the two is not free: a behaviour
#: parameter, an hour's sixth if the package gives none.
P_RETRY = "direct-retry"


class Attention:
    def __init__(self, world: World) -> None:
        self.world = world
        world.clock.register_handler(E_CONTACT, self._on_contact)
        world.clock.register_handler(E_CONTACT_END, self._on_contact_end)

    def load(self, person: Person) -> int:
        horizon = self.world.clock.now - self.world.plugins.attention.window()
        return sum(1 for t in person.load_times if t > horizon)

    def _count(self, person: Person, seconds: float) -> Person:
        """One more message or contact against a person: their load, and the reading they owe."""
        w = self.world
        horizon = w.clock.now - w.plugins.attention.window()
        times = (*(t for t in person.load_times if t > horizon), w.clock.now)
        w._set(person, load_times=times, owed=person.owed + seconds)
        return w.truth.require(Person, person.id)

    def counted(self, person_id: str) -> None:
        """An agent's message landed: it counts, and costs its reading."""
        w = self.world
        person = w.truth.get(Person, person_id)
        if person is None:
            return
        seconds = w.plugins.attention.read_time(w._view(person), False, w.rng)
        if seconds <= 0 and not self._costly():
            return
        person = self._count(person, seconds)
        w.note(
            "message_read", person=person_id, load=self.load(person), seconds=seconds, how="message"
        )

    def _costly(self) -> bool:
        return type(self.world.plugins.attention).__name__ != "TellingIsFree"

    def receive(
        self,
        person: Person,
        subject: str,
        recipients: int,
        *,
        direct: bool,
        what: str,
        about: str = "",
    ) -> bool:
        """A message, or the receiving end of a contact: counted, and acted on or not."""
        w = self.world
        if not self._costly():
            return True  # the world before part 2.5: free, and always acted on
        seconds = 0.0 if direct else w.plugins.attention.read_time(w._view(person), False, w.rng)
        person = self._count(person, seconds)
        load = self.load(person)
        name = f"{subject}|{about or what}|{int(w.clock.now)}"
        acted = w.plugins.attention.acts(w._view(person), load, recipients, direct, name, w.rng)
        w.note(
            "message_read",
            person=person.id,
            subject=subject,
            what=what,
            how="direct" if direct else "message",
            load=load,
            seconds=seconds,
            recipients=recipients,
            acted=acted,
        )
        return acted

    def owed_and_slowing(self, workers: list[Person], seconds: float) -> float:
        """A step's time for these workers: their owed reading added, and slowed by load."""
        if not workers:
            return seconds
        w = self.world
        factor = max(w.plugins.attention.slowing(w._view(p), self.load(p)) for p in workers)
        owed = 0.0
        for person in workers:
            if person.owed:
                owed += person.owed
                w._set(person, owed=0.0)
        if factor == 1.0 and owed == 0.0:
            return seconds
        return seconds * factor + owed

    # ------------------------------------------------------------- direct contact

    def contact(self, giver: str | None, receiver: str, payload: dict[str, Any]) -> None:
        """One person reaching another directly: both must be free at once."""
        w = self.world
        w.clock.schedule_event(
            0.0, E_CONTACT, {**payload, "giver": giver, "receiver": receiver, "tries": 0}
        )

    def _on_contact(self, payload: dict[str, Any]) -> None:
        w = self.world
        receiver = w.truth.get(Person, str(payload["receiver"]))
        giver = w.truth.get(Person, str(payload["giver"])) if payload.get("giver") else None
        if receiver is None:
            return

        def free(p: Person | None) -> bool:
            return p is None or (p.status == "free" and p.owner is None and p.on_shift)

        if not (free(receiver) and free(giver)):
            retry = w.params.fixed_seconds(P_RETRY) if w.params.has(P_RETRY) else 600.0
            w.clock.schedule_event(retry, E_CONTACT, {**payload, "tries": payload["tries"] + 1})
            return
        seconds = w.plugins.attention.read_time(w._view(receiver), True, w.rng)
        for person in (receiver, giver):
            if person is not None:
                w._set(person, status="busy", step=None)
        w.note(
            "direct_contact",
            person=receiver.id,
            by=giver.id if giver else None,
            seconds=seconds,
            tries=payload["tries"],
            subject=payload.get("subject"),
        )
        w.clock.schedule_event(seconds, E_CONTACT_END, payload)

    def _on_contact_end(self, payload: dict[str, Any]) -> None:
        w = self.world
        for key in ("receiver", "giver"):
            person_id = payload.get(key)
            person = w.truth.get(Person, str(person_id)) if person_id else None
            if person is not None and person.status == "busy" and person.step is None:
                w._free(person.id)
                w._dispatch(person.unit)
        receiver = w.truth.require(Person, str(payload["receiver"]))
        subject = str(payload.get("subject") or "")
        about = str(payload.get("fact") or payload.get("intention") or "")
        acted = self.receive(
            receiver, subject, 1, direct=True, what=str(payload.get("what")), about=about
        )
        if payload.get("what") == "fact":
            if acted:
                w.knowledge.learn(receiver.id, subject, str(payload["fact"]), "told")
        elif payload.get("what") == "intention":
            w.intentions.contacted(str(payload["intention"]), receiver, acted)
        elif payload.get("what") == "result":
            w.results.contacted(payload, w.truth.require(Person, receiver.id), acted)
