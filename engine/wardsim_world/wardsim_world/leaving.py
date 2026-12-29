# SPDX-License-Identifier: Apache-2.0
"""When a patient is fit to go, who says so, and who comes back (part 6).

Off unless the population's clinical model has a ``leaving`` section. Then:

* a patient is **fit to go** when the care they came for is done (the step that says so, with
  ``judged`` or not, has run its time) and none of the signs content names has been out of its
  limits at any measurement within the window. It follows from their state, through what was
  measured, and it is lost if a later measurement is out;
* someone **says so**: a step with ``when_fit`` waits for the signs, or now and then overlooks
  them, one draw a patient, day and number of signs, so asking again the same day changes nothing;
  and a stay with ``judged`` may be called done too early, one draw a patient and day;
* some **come back**: by how many signs were out as they left, by how much of the care they came
  for was still to do, and because an episode nobody ended went on. A patient who comes back is a
  new patient of the run who is the same person: the record says so.

Every one of these is a plain fact in the log. Whether anyone left too soon is not the
simulator's to say.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Leaving as LeavingSpec
from wardsim_content.schema import Step

from wardsim_world.entities import IN_PROGRESS, READY, Case, Patient, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

HOUR, DAY = 3600.0, 86400.0
#: How long after leaving an episode nobody ended is still looked for: a month, as the sources
#: count those who come back.
LOOK_AHEAD = 30 * DAY
E_FIT = "leaving.fit"
E_CARE_DONE = "leaving.care_done"
E_JUDGE = "leaving.judge"
E_RETURN = "leaving.return"


class Leaving:
    def __init__(self, world: World) -> None:
        self.world = world
        model = world.population.clinical if world.population is not None else None
        self.spec: LeavingSpec | None = model.leaving if model is not None else None
        for kind, handler in (
            (E_FIT, self._on_fit),
            (E_CARE_DONE, self._on_care_done),
            (E_JUDGE, self._on_judge),
            (E_RETURN, self._on_return),
        ):
            world.clock.register_handler(kind, handler)

    # ------------------------------------------------------------------- the signs

    def measured(self, patient_id: str, panel: Mapping[str, Any]) -> None:
        """A measurement: which signs are out of their limits, kept with the moment."""
        if self.spec is None:
            return
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None:
            return
        have = tuple(w.states.background(patient))
        found = [
            s.reading
            for s in self.spec.signs
            if s.reading in panel and s.out(panel[s.reading], have)
        ]
        if not found:
            return
        out = {**patient.clinical.get("out", {}), **dict.fromkeys(sorted(found), w.clock.now)}
        lost = patient.clinical.get("fit_since") is not None
        w.states._store(patient, out=out, **({"fit_since": None} if lost else {}))
        if lost:
            w.note("no_longer_fit", subject=patient_id, unit=patient.unit, signs=sorted(found))
            self._reckon(patient_id)

    def signs_out(self, patient: Patient) -> list[str]:
        """The signs out of their limits at any measurement within the window up to now."""
        if self.spec is None:
            return []
        since = self.world.clock.now - self.world.params.fixed_seconds(self.spec.window[6:])
        return sorted(k for k, at in patient.clinical.get("out", {}).items() if float(at) > since)

    def _reckon(self, patient_id: str) -> None:
        """Fit now, or look again when the last sign out of its limits has left the window."""
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care" or self.spec is None:
            return
        clinical = patient.clinical
        if not clinical.get("care_done") or clinical.get("fit_since") is not None:
            return
        out = self.signs_out(patient)
        if out:
            window = w.params.fixed_seconds(self.spec.window[6:])
            clear = max(float(clinical["out"][k]) for k in out) + window
            # A second at least: the sum can come out as now, with the sign still within the window
            # by the last digit of a float, and looking again at once would never end.
            wait = max(1.0, clear - w.clock.now)
            w.clock.schedule_event(wait, E_FIT, {"patient": patient_id})
            return
        w.states._store(patient, fit_since=w.clock.now)
        w.note("fit_to_go", subject=patient_id, unit=patient.unit)
        if patient.unit:
            w._dispatch(patient.unit)

    def _on_fit(self, payload: dict[str, Any]) -> None:
        self._reckon(str(payload["patient"]))

    # ------------------------------------------------------- the care they came for

    def step_started(self, state: StepState, step: Step, case: Case) -> None:
        """A step that is the care they came for has begun: when it will be done, by nature, and
        the days on which someone might call it done sooner."""
        if self.spec is None or step.judged is None or state.finish_event is None:
            return
        w = self.world
        due = next(e.time for e in w.clock.pending_events() if e.seq == state.finish_event)
        patient = w.truth.require(Patient, case.subject)
        w.states._store(patient, care_until=due)
        w.clock.schedule_event(
            max(0.0, due - w.clock.now), E_CARE_DONE, {"patient": case.subject, "at": due}
        )
        self._next_judging(state.id, step)

    def _on_care_done(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        if patient is None or patient.status != "in_care":
            return
        w.states._store(patient, care_done=True)
        w.note("care_done", subject=patient.id, unit=patient.unit)
        self._reckon(patient.id)

    def _next_judging(self, step_id: str, step: Step) -> None:
        """The next time of day at which the stay might be called done."""
        assert step.judged is not None
        w = self.world
        days, start, _ = w.params.hours(step.judged.hours[6:])
        second, day = w.calendar.second_of_day(w.clock.now), w.calendar.weekday(w.clock.now)
        for ahead in range(9):
            wait = ahead * DAY + start - second
            if wait > 0 and (day + ahead) % 7 in days:
                w.clock.schedule_event(wait, E_JUDGE, {"step": step_id})
                return

    def _on_judge(self, payload: dict[str, Any]) -> None:
        w = self.world
        state = w.truth.get(StepState, str(payload["step"]))
        if state is None or state.status != IN_PROGRESS:
            return
        if not self.judge(state):
            self._next_judging(state.id, w._step_def(state))

    def judge(self, state: StepState, asked: bool = False) -> bool:
        """Is the stay called done now, though its time is not up? Only near its end, with no
        sign out of its limits, and by one draw for the patient and the day."""
        w = self.world
        step = w._step_def(state)
        if self.spec is None or step.judged is None or state.finish_event is None:
            return False
        case = w.truth.require(Case, state.case)
        patient = w.truth.require(Patient, case.subject)
        left = float(patient.clinical.get("care_until", 0.0)) - w.clock.now
        if left <= 0 or left > w.params.fixed_seconds(step.judged.within[6:]):
            return False
        if patient.unit != case.unit or self.signs_out(patient):
            return False
        ref = (asked and step.judged.share_asked) or step.judged.share
        share = w.params.fixed(ref[6:])
        if w.rng.uniform("judged-ready", patient.id, self._day()) >= share:
            return False
        w.note("judged_ready_early", subject=patient.id, unit=case.unit, care_left=left)
        w.clock.cancel(state.finish_event)
        w._on_finish({"step": state.id})
        return True

    def _by_count(self, ref: str, count: int) -> float:
        """A share by how many signs are out: a table keyed ``0``, ``1`` and so on, its highest
        key standing for that many or more."""
        table = {int(k): float(v) for k, v in self.world.params.table(ref[6:]).items()}
        return table.get(min(count, max(table)), 0.0)

    def _day(self) -> int:
        return int(self.world.clock.now // DAY)

    # --------------------------------------------------------------- who says so

    def may_say(self, case: Case, step: Step) -> bool:
        """A step that says the patient is fit to go waits for the signs, unless they are
        overlooked: one draw for the patient, the day and how many are out."""
        assert step.when_fit is not None
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if self.spec is None or patient is None:
            return True
        out = self.signs_out(patient)
        if not out:
            return True
        share = self._by_count(step.when_fit, len(out))
        if w.rng.uniform("signs-overlooked", patient.id, self._day(), len(out)) < share:
            return True
        w._note_wait(case, step, "not_fit", signs=out)
        window = w.params.fixed_seconds(self.spec.window[6:])
        clear = max(float(patient.clinical["out"][k]) for k in out) + window
        midnight = (self._day() + 1) * DAY  # another day, another judgement
        w._look_at(case.unit, max(w.clock.now + 1.0, min(clear, midnight)))
        return False

    def said(self, case: Case) -> None:
        """The step that says so has finished."""
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if self.spec is None or patient is None or patient.clinical.get("said_fit"):
            return  # said once a stay: the order that follows is not news
        w.states._store(patient, said_fit=True)
        left = max(0.0, float(patient.clinical.get("care_until", 0.0)) - w.clock.now)
        out = self.signs_out(patient)
        w.note("said_fit", subject=patient.id, unit=case.unit, signs=out, care_left=left)

    def opened(self, case: Case, names: tuple[str, ...]) -> None:
        """Someone came to see whether the patient can go: the named steps of their stay need
        not wait for their hours, and a stay near its end may be called done."""
        w = self.world
        for other in self.world.truth.query(Case, subject=case.subject, status="active"):
            if other.unit != case.unit or other.id == case.id:
                continue
            for state in w.steps_of(other.id):
                if state.status == IN_PROGRESS and w._step_def(state).judged is not None:
                    self.judge(state, asked=True)
            for state in w.steps_of(other.id):
                if state.name in names and state.status == READY and not state.opened:
                    w._set(state, opened=True)
        w._dispatch(case.unit)

    # ------------------------------------------------------------- who comes back

    def departed(self, patient: Patient) -> None:
        """They have gone: whether they come back, and when, is drawn now."""
        if self.spec is None or patient.id not in self._stayed(patient):
            return
        w = self.world
        out = self.signs_out(patient)
        left = max(0.0, float(patient.clinical.get("care_until", 0.0)) - w.clock.now)
        w.note(
            "left_hospital",
            subject=patient.id,
            signs=out,
            care_left=left,
            fit=patient.clinical.get("fit_since") is not None,
        )
        returns = self.spec.returns
        if returns is None:
            return
        ways: list[tuple[float, str]] = []
        worsens = self._worsens(patient, returns.at_level)
        if worsens is not None:
            ways.append((worsens, "worse"))
        share = self._by_count(returns.by_signs, len(out))
        if w.rng.uniform("returns", patient.id, "signs") < share:
            ways.append((w.params.duration(returns.after[6:], patient.id, "signs"), "signs"))
        per_day = w.params.fixed(returns.per_day_of_care_left[6:])
        if left > 0 and w.rng.uniform("returns", patient.id, "care") < min(
            1.0, per_day * left / DAY
        ):
            ways.append(
                (w.params.duration(returns.after_care_left[6:], patient.id, "care"), "care")
            )
        if not ways:
            return
        after, why = min(ways)
        former = patient.returned
        w.clock.schedule_event(
            after,
            E_RETURN,
            {
                "was": patient.id,
                "root": former.get("root", patient.id),
                "times": int(former.get("times", 0)) + 1,
                "first_arrived": former.get("first_arrived", patient.arrived),
                "why": why,
                "after": after,
                "source": patient.source,
                "ordinal": patient.ordinal,
                "journey": patient.journey,
                "acuity": patient.acuity,
                "needs": dict(patient.needs),
                "durations": dict(patient.durations),
                "hazards": {k: list(v) for k, v in patient.hazards.items()},
                "age_band": patient.clinical.get("age_band"),
                "background": list(patient.clinical.get("background", ())),
            },
        )

    def _stayed(self, patient: Patient) -> set[str]:
        """Only a patient who had a stay here can come back to it."""
        return {patient.id} if patient.clinical.get("care_until") is not None else set()

    def _worsens(self, patient: Patient, level: float) -> float | None:
        """How long until an episode still in progress reaches a level, with nobody to end it."""
        w = self.world
        if not w.states.active(patient):
            return None
        after = HOUR
        while after <= LOOK_AHEAD:
            values = w.states.values(patient, w.clock.now + after)
            if max(values.values(), default=0.0) >= level:
                return after
            after += HOUR if after < 2 * DAY else 6 * HOUR
        return None

    def _on_return(self, payload: dict[str, Any]) -> None:
        w = self.world
        assert self.spec is not None and self.spec.returns is not None
        returns = self.spec.returns
        root, times = str(payload["root"]), int(payload["times"])
        patient_id = f"{root}/back-{times}"
        durations = {k: float(v) for k, v in payload["durations"].items()}
        for need, ref in sorted(returns.draws.items()):
            durations[need] = w.params.duration(ref[6:], "course", patient_id, need)
        w._create(
            Patient(
                patient_id,
                source=str(payload["source"]),
                ordinal=int(payload["ordinal"]),
                journey=str(payload["journey"]),
                acuity=str(payload["acuity"]),
                needs=dict(payload["needs"]),
                durations=durations,
                hazards={k: tuple(v) for k, v in payload["hazards"].items()},
                remaining=returns.services_for.get(str(payload["journey"]), returns.services),
                arrived=w.clock.now,
                returned={
                    "root": root,
                    "was": payload["was"],
                    "times": times,
                    "first_arrived": payload["first_arrived"],
                },
                clinical={k: payload[k] for k in ("age_band", "background") if payload.get(k)},
            ),
            actor="arrivals",
        )
        w.note(
            "came_back",
            subject=patient_id,
            was=payload["was"],
            after=payload["after"],
            why=payload["why"],
        )
        w.states.arrived(patient_id, str(payload["journey"]))
        w._next_service(patient_id, None)
