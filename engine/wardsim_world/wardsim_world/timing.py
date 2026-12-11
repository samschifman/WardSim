# SPDX-License-Identifier: Apache-2.0
"""Things that must happen in step (part 2.5, M7).

* **Timetables** — a unit's named recurring times, read from ``hours`` parameters. They run
  independently of one another and of anyone's shift.
* **Windows** — a step may have to start within a window before or after a timetable's moment or
  another step's finish. Out of window, content says: wait for the next, do it anyway (logged
  ``out_of_step``, with a consequence drawn at a rate if content names one), or skip it.
* **Together** — a step needing several people at once may say what happens when they are not all
  free within a time: done by the first role alone, put off, or dropped.
* **Conditions on a booked slot** — checked when the slot comes; unmet, the slot is lost, with the
  condition named, and booked again.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Step, Window

from wardsim_world.entities import (
    DONE,
    IN_PROGRESS,
    QUEUED,
    READY,
    Booking,
    Case,
    Document,
    Patient,
    StepState,
)

if TYPE_CHECKING:
    from wardsim_world.world import World

DAY = 86400.0
E_TOGETHER = "work.together"


class Timing:
    def __init__(self, world: World) -> None:
        self.world = world
        self.timetables = {
            (unit_id, t.timetable): t
            for unit_id, definition in world.units.items()
            for t in definition.timetables
        }
        world.clock.register_handler(E_TOGETHER, self._on_together)

    # ----------------------------------------------------------------- timetables

    def moments(self, unit: str, name: str, around: float) -> list[float]:
        """The timetable's moments from eight days before ``around`` to eight days after."""
        w = self.world
        spec = self.timetables.get((unit, name))
        if spec is None:
            return []
        day0 = around - w.calendar.second_of_day(around)
        found = []
        for ref in spec.at:
            days, start, _end = w.params.hours(ref[6:])
            for offset in range(-8, 9):
                day = day0 + offset * DAY
                if w.calendar.weekday(day) in days:
                    found.append(day + start)
        return sorted(found)

    # -------------------------------------------------------------------- windows

    def _bounds(self, window: Window, case: Case, step: Step) -> tuple[float, float]:
        w = self.world
        before = w._ref_seconds(window.before, case, step, "window-before")
        after = w._ref_seconds(window.after, case, step, "window-after")
        return before, after

    def check(self, state: StepState, step: Step, case: Case) -> str:
        """``go`` (in window, or out of it and done anyway), ``wait`` (a look is booked for the
        next window) or ``skipped``."""
        window = step.window
        if window is None:
            return "go"
        w = self.world
        now = w.clock.now
        before, after = self._bounds(window, case, step)
        kind, _, name = window.of.partition(":")
        if kind == "timetable":
            moments = self.moments(case.unit, name, now)
            if any(m - before <= now <= m + after for m in moments):
                return "go"
            later = [m - before for m in moments if m - before > now]
            next_open = later[0] if later else None
            what = f"timetable {name}"
        else:
            other = w.truth.get(StepState, f"{case.id}/{name}")
            if other is None or other.status != DONE or other.finished is None:
                return "wait" if other is not None and other.status != DONE else "go"
            if other.finished - before <= now <= other.finished + after:
                return "go"
            next_open = other.finished - before if now < other.finished - before else None
            what = f"step {name}"
        if window.otherwise == "wait" and next_open is not None:
            w._look_at(case.unit, next_open)
            w._note_wait(case, step, "window", of=window.of, opens=next_open)
            return "wait"
        if window.otherwise == "skip":
            self._out_of_step(state, step, case, what, "skipped")
            return "skipped"
        self._out_of_step(state, step, case, what, "done anyway")
        return "go"

    def _out_of_step(self, state: StepState, step: Step, case: Case, what: str, done: str) -> None:
        w = self.world
        if state.out_of_step:
            return
        w._set(state, out_of_step=True)
        w.note(
            "out_of_step",
            step=state.id,
            subject=case.subject,
            unit=case.unit,
            cause=f"outside the window of {what}",
            done=done,
        )
        window = step.window
        if window is not None and window.consequence is not None:
            share = w.params.fixed(window.consequence[6:])
            if w.rng.uniform("out-of-step", state.id) < share:
                w.note(
                    window.consequence_is,
                    step=state.id,
                    subject=case.subject,
                    unit=case.unit,
                    cause=f"out of step with {what}",
                )

    # ------------------------------------------------------------------- together

    def became_ready(self, state: StepState, step: Step, case: Case) -> None:
        if step.together is None:
            return
        w = self.world
        within = w._ref_seconds(step.together.within, case, step, "together")
        w.clock.schedule_event(within, E_TOGETHER, {"step": state.id})

    def _on_together(self, payload: dict[str, Any]) -> None:
        w = self.world
        state = w.truth.get(StepState, str(payload["step"]))
        if state is None or state.status not in (READY, QUEUED) or state.started is not None:
            return
        step = w._step_def(state)
        case = w.truth.require(Case, state.case)
        together = step.together
        assert together is not None
        if together.otherwise == "alone":
            w._set(state, alone=True)
            w.note(
                "done_apart",
                step=state.id,
                subject=case.subject,
                unit=case.unit,
                cause="not all free together in time",
                roles=list(step.who),
            )
            w._dispatch(case.unit)
        elif together.otherwise == "put_off":
            w.note(
                "put_off",
                step=state.id,
                subject=case.subject,
                unit=case.unit,
                reason="not all free together in time",
            )
            self.became_ready(state, step, case)
        else:
            w.note(
                "dropped",
                step=state.id,
                subject=case.subject,
                unit=case.unit,
                cause="not all free together in time",
            )
            w._skip(state)

    # -------------------------------------------------------------- slot conditions

    def slot_unmet(self, booking: Booking) -> str | None:
        """The first condition of a booking's slot not met now, or ``None``."""
        w = self.world
        definition = w.units[booking.unit]
        demand = next(
            (d for d in definition.demand if d.service == booking.service and d.books), None
        )
        if demand is None or demand.books is None or not demand.books.conditions:
            return None
        patient = w.truth.get(Patient, booking.subject)
        for condition in demand.books.conditions:
            if condition.fact is not None:
                state = patient.facts.get(condition.fact) if patient is not None else None
                if state is None:
                    return f"fact {condition.fact}"
            else:
                document = w.truth.get(Document, f"document/{booking.subject}/{condition.document}")
                if document is None or document.status not in ("complete", "received"):
                    return f"document {condition.document}"
        return None


__all__ = ["E_TOGETHER", "IN_PROGRESS", "Timing"]
