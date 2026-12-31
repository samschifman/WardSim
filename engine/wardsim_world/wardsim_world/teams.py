# SPDX-License-Identifier: Apache-2.0
"""Responsibility apart from location (part 2.5, M3).

A *team* is a unit of the hospital whose staff look after patients wherever those patients lie.
A patient becomes a team's when a request for the team's service is made for them; from then the
team's people do the steps content marks ``who_from: team`` for them, in whatever unit they are,
travelling there first by the hospital's travel table. Until the team has *taken them up* —
the team's take-up chain has ended — content says who acts for them: the team, the unit they are
in, or nobody.

Placement outside a patient's service is here too: when no unit that takes a patient has a place,
the placement plug-in may choose a unit that offers the same service but does not take patients
like them. The patient keeps their service and their team; the log says
``placed_outside_service`` with the cause.

Nothing here names a kind of team, unit or service: they are whatever the content says.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wardsim_content.schema import Step, Team
from wardsim_plugins.interfaces import PlacementOption, PlacementView, ReadyStep

from wardsim_world.entities import QUEUED, READY, Case, Patient, Person, Place, StepState

if TYPE_CHECKING:
    from wardsim_world.world import World

E_TEAM_ARRIVE = "people.team_arrive"
#: The roles of a step filled by a team, by where they come from.
FROM_TEAM = ("team", "team_or_unit")


class Teams:
    """The world's teams: who is responsible for which patients, and getting them there."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.by_unit: dict[str, Team] = {t.team: t for t in world.hospital.teams}
        #: A choice of a unit outside a patient's service, made while looking for a place and
        #: taken up (logged, marked on the patient) only when the place is taken.
        self.outside_choice: dict[str, str] = {}
        world.clock.register_handler(E_TEAM_ARRIVE, self._on_arrive)

    @property
    def on(self) -> bool:
        return bool(self.by_unit)

    # ------------------------------------------------------------------ belonging

    def asked(self, service: str, patient_id: str) -> None:
        """A request for a service is made for a patient: if a team answers for that service and
        patient, they become the team's (the decision to admit, in a hospital's words)."""
        if not self.on:
            return
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.team is not None:
            return
        for team in self.by_unit.values():
            if team.service != service or not self._fits(team, patient):
                continue
            w._set(patient, team=team.team, team_since=w.clock.now)
            member = self._assign(team, patient_id)
            w.note(
                "team_assigned",
                subject=patient_id,
                team=team.team,
                person=member,
                acting=team.acting_before,
                unit=patient.unit,
            )
            self._write(team.documents_assigned_as, team, patient_id, member)
            if team.take_up:
                w.start_case(team.team, team.take_up, "patient", patient_id)
            else:
                self._taken_up(patient_id)
            w._dispatch(team.team)
            return

    def arrived(self, patient_id: str) -> None:
        """A patient of a team has come to a unit: the team looks again at what it has to do for
        them, which it could not while they were nowhere (the review of part 2.5)."""
        patient = self.world.truth.get(Patient, patient_id)
        if self.on and patient is not None and patient.team:
            self.world._dispatch(patient.team)

    def _fits(self, team: Team, patient: Patient) -> bool:
        acuity = self.world._acuity_need(patient)
        for need, values in team.only_if.items():
            value = patient.acuity if need == acuity else patient.needs.get(need)
            if value not in values:
                return False
        return True

    def _assign(self, team: Team, patient_id: str) -> str | None:
        """Put the patient on the list of the team's member on shift with fewest patients."""
        w = self.world
        members = self._members(team.team, on_shift=True) or self._members(team.team)
        if not members:
            return None
        counts = {m.id: len(self._list_of(m.id)) for m in members}
        chosen = min(members, key=lambda m: (counts[m.id], m.id))
        w._set(w.truth.require(Patient, patient_id), team_member=chosen.id, regular=chosen.id)
        return chosen.id

    def _members(self, team: str, *, on_shift: bool = False) -> list[Person]:
        people = [p for p in self.world.truth.query(Person, unit=team) if p.status != "absent"]
        if on_shift:
            people = [p for p in people if p.on_shift]
        return sorted(people, key=lambda p: p.id)

    def _list_of(self, person_id: str) -> list[str]:
        person = self.world.truth.get(Person, person_id)
        if person is None:
            return []
        return [
            p.id
            for p in self.world.truth.query(Patient, team=person.unit)
            if p.team_member == person_id
        ]

    def case_ended(self, case: Case) -> None:
        """A team's take-up chain has ended for a patient: the team has taken them up."""
        team = self.by_unit.get(case.unit)
        if team is not None and team.take_up == case.chain and case.subject_kind == "patient":
            self._taken_up(case.subject)

    def _taken_up(self, patient_id: str) -> None:
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.team is None or patient.taken_up is not None:
            return
        w._set(patient, taken_up=w.clock.now)
        team = self.by_unit[patient.team]
        w.note(
            "taken_up",
            subject=patient_id,
            team=patient.team,
            person=patient.team_member,
            waited=w.clock.now - (patient.team_since or w.clock.now),
            unit=patient.unit,
        )
        self._write(team.documents_as, team, patient_id, patient.team_member)
        if patient.unit:
            w._dispatch(patient.unit)

    def _write(self, template: str | None, team: Team, patient_id: str, author: str | None) -> None:
        """Write one of the team's templates for a patient. Written as the team's: its unit holds
        the template, whichever case is nearest (the take-up case may have just ended; the review
        of part 2.5, finding 4)."""
        if not template:
            return
        case = self._a_case_of(patient_id) or self._last_case_of(patient_id)
        if case is None:
            # Taken up before any work of theirs began: written as the team's own, not kept.
            case = Case(f"team/{patient_id}", unit=team.team, subject=patient_id)
        self.world._document(template, case, unit=team.team, team=team.team, author=author)

    def _last_case_of(self, patient_id: str) -> Case | None:
        cases = sorted(
            self.world.truth.query(Case, subject=patient_id),
            key=lambda c: (c.finished or c.started, c.id),
        )
        return cases[-1] if cases else None

    def _a_case_of(self, patient_id: str) -> Case | None:
        cases = sorted(
            self.world.truth.query(Case, subject=patient_id, status="active"),
            key=lambda c: (c.started, c.id),
        )
        return cases[-1] if cases else None

    def delivered(self, patient_id: str, services: tuple[str, ...]) -> None:
        """A service of the patient's journey is delivered: the team lets them go if it was the
        one their responsibility lasts until."""
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.team is None:
            return
        team = self.by_unit[patient.team]
        if team.until is not None and team.until in services:
            self.release(patient_id)

    def release(self, patient_id: str) -> None:
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.team is None:
            return
        w.note("team_released", subject=patient_id, team=patient.team, unit=patient.unit)
        if patient.taken_up is not None or self.by_unit[patient.team].documents_assigned_as:
            # What the record says of the team is ended, so no reader takes them to have one
            # (the fifth review of part 2.5, §17.14). Not written for a patient never taken up:
            # the record holds nothing of the team for them.
            team = self.by_unit[patient.team]
            self._write(team.documents_release_as, team, patient_id, patient.team_member)
        w._set(patient, team=None, team_member=None, team_since=None, taken_up=None)

    def shift_changed(self, units: set[str]) -> None:
        """At a change of shift, the patients of a member who has gone pass to whoever covers."""
        w = self.world
        for unit in sorted(units):
            team = self.by_unit.get(unit)
            if team is None:
                continue
            present = self._members(unit, on_shift=True)
            if not present:
                continue
            counts = {m.id: len(self._list_of(m.id)) for m in present}
            ids = {m.id for m in present}
            for patient in sorted(w.truth.query(Patient, team=unit), key=lambda p: p.id):
                if patient.team_member in ids:
                    continue
                cover = min(present, key=lambda m: (counts[m.id], m.id))
                counts[cover.id] += 1
                before = patient.team_member
                history = ((before,) if before else ()) + patient.team_before
                w._set(patient, team_member=cover.id, team_before=history[:3])
                if patient.taken_up is not None:
                    # The record names who has them now, not who had them (§17.14).
                    self._write(team.documents_cover_as, team, patient.id, cover.id)
                if before:
                    w.knowledge.pass_on(
                        before,
                        cover.id,
                        "cover",
                        nothing=not team.cover_knows_patients,
                        subject=patient.id,
                    )
                w.results.passed(patient.id, before, cover.id)
                w.note(
                    "team_cover",
                    subject=patient.id,
                    team=unit,
                    person=cover.id,
                    previous=patient.team_member,
                    knows=team.cover_knows_patients,
                )

    # ------------------------------------------------------------- who does it

    def is_team_unit(self, unit: str) -> bool:
        return unit in self.by_unit

    def work_unit(self, case: Case) -> str | None:
        """Where the work of a step of this case is done: the patient's unit for the team's own
        chains (the patient is not in the team's base), otherwise the case's unit."""
        if case.unit in self.by_unit and case.subject_kind == "patient":
            patient = self.world.truth.get(Patient, case.subject)
            return patient.unit if patient is not None else None
        return case.unit

    def source(self, step: Step, role: str, case: Case) -> str:
        """Where a role of this step is filled from for this case: ``unit``, ``team``,
        ``team_or_unit``, ``sending`` (the unit acts for a team that has not taken the patient
        up) or ``nobody``."""
        if case.unit in self.by_unit:
            return "team"  # the team's own chains are the team's work
        wanted = step.who_from.get(role, "unit")
        if wanted == "unit":
            return "unit"
        patient = (
            self.world.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        )
        if patient is None or patient.team is None:
            return "unit" if wanted == "team_or_unit" else "nobody"
        if patient.taken_up is None:
            acting = self.by_unit[patient.team].acting_before
            if acting == "sending":
                return "unit"
            if acting == "nobody":
                return "nobody"
        return wanted

    def unit_may_fill(self, step: Step, role: str, case: Case) -> bool:
        return self.source(step, role, case) in ("unit", "team_or_unit")

    def person_for(
        self, case: Case, step: Step, role: str, chooser: Person | None, used: set[str]
    ) -> Person | None:
        """A member of the patient's team, free and in the unit where the work is, to fill a
        role; or ``None``."""
        w = self.world
        team = self._team_of(case)
        here = self.work_unit(case)
        if team is None or here is None:
            return None
        candidates = []
        if chooser is not None and chooser.unit == team:
            candidates.append(chooser)
        candidates += [
            p
            for p in sorted(w.truth.query(Person, unit=team, status="free"), key=lambda p: p.id)
            if p.on_shift and p.owner in (None, case.id)
        ]
        for person in candidates:
            if (
                role in person.roles
                and person.id not in used
                and (person.at or person.unit) == here
                and w._may_do(person, case, step, role)
                and w._knows_for(person, case, step, role)
            ):
                return person
        return None

    def _patient(self, case: Case) -> Patient | None:
        if case.subject_kind != "patient":
            return None
        return self.world.truth.get(Patient, case.subject)

    def _team_of(self, case: Case) -> str | None:
        if case.unit in self.by_unit:
            return case.unit
        patient = (
            self.world.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        )
        return patient.team if patient is not None else None

    def note_unqualified_team(self, case: Case, step: Step, role: str) -> None:
        """A role the patient's team may fill, which none of the team is qualified for: it falls
        to the unit's own staff, and the log says what it waits for."""
        needed = step.requires.get(role, ())
        team = self._team_of(case)
        if not needed or team is None:
            return
        members = [p for p in self._members(team) if role in p.roles]
        if members and not any(set(needed) <= set(p.qualifications) for p in members):
            self.world._note_wait(
                case,
                step,
                "qualification_outside_team",
                role=role,
                needs=list(needed),
                team=team,
            )

    def note_no_owner(self, case: Case, step: Step, role: str) -> None:
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        w._note_wait(
            case,
            step,
            "no_acting_owner",
            role=role,
            team=patient.team if patient else None,
        )

    # ------------------------------------------------------------- dispatch

    def dispatch_for(self, unit: str) -> None:
        """After a unit's own dispatch: let the teams with work waiting there look at it."""
        if not self.on or unit in self.by_unit:
            return
        w = self.world
        teams: set[str] = set()
        for state in w._waiting_steps(unit):
            if state.coming:
                continue
            case = w.truth.require(Case, state.case)
            step = w._step_def(state)
            for role in step.who:
                if step.who_from.get(role, "unit") not in FROM_TEAM:
                    continue
                source = self.source(step, role, case)
                if source == "nobody":
                    self.note_no_owner(case, step, role)
                team = self._team_of(case)
                if team and source in FROM_TEAM:
                    teams.add(team)
        for team in sorted(teams):
            w._dispatch(team)

    def start_team(self, team: str) -> bool:
        """Free members of a team take on its work wherever its patients are."""
        w = self.world
        members = [
            p
            for p in w.truth.query(Person, unit=team, status="free")
            if p.on_shift and p.owner is None
        ]
        if not members:
            return False
        work = self._team_work(team)
        for member in sorted(members, key=lambda p: p.id):
            candidates: list[ReadyStep] = []
            for state, step, case in work:
                if state.coming is not None or not any(
                    r in member.roles and self.source(step, r, case) in FROM_TEAM for r in step.who
                ):
                    continue
                if self.work_unit(case) is None or not w._may_choose(member, state):
                    continue
                candidates.append(w._ready_view(state, step, case, member))
            while candidates:
                choice = w.plugins.staff_rules.choose(
                    w._view(member), candidates, w.clock.now, w.record
                )
                if choice is None:
                    break
                state = w.truth.require(StepState, choice)
                chosen = next(c for c in candidates if c.id == choice)
                if w._defers(member, state, chosen):
                    candidates = [c for c in candidates if c.id != choice]
                    continue
                case = w.truth.require(Case, state.case)
                here = self.work_unit(case)
                if here is not None and (member.at or member.unit) != here:
                    self._travel(member, state, here)
                    return True
                if w._try_start(state, member):
                    return True
                candidates = [c for c in candidates if c.id != choice]
        return False

    def _team_work(self, team: str) -> list[tuple[StepState, Step, Case]]:
        """Ready steps the team may do: its own chains' and its patients' in any unit."""
        w = self.world
        work = []
        only_to_begin = self.by_unit[team].goes_only_to_begin
        subjects = {p.id for p in w.truth.query(Patient, team=team)}
        states = w._waiting_steps(team)
        for subject in sorted(subjects):
            for case in w.truth.query(Case, subject=subject, status="active"):
                if case.unit != team:
                    states += [s for s in w.steps_of(case.id) if s.status in (READY, QUEUED)]
        for state in sorted(states, key=lambda s: (s.ready_since or 0.0, s.id)):
            case = w.truth.require(Case, state.case)
            patient = w.truth.get(Patient, case.subject)
            if patient is not None and patient.transit_to is not None:
                continue
            step = w._step_def(state)
            if only_to_begin and not w.could_begin(state, step, case):
                continue
            work.append((state, step, case))
        return work

    def _travel(self, member: Person, state: StepState, to_unit: str) -> None:
        w = self.world
        origin = member.at or member.unit
        seconds = w._travel(origin, to_unit)
        w._set(member, status="travelling", step=None)
        w._set(state, coming=member.id)
        w.note(
            "team_travel",
            person=member.id,
            from_unit=origin,
            to_unit=to_unit,
            seconds=seconds,
            step=state.id,
        )
        w.clock.schedule_event(
            seconds, E_TEAM_ARRIVE, {"person": member.id, "step": state.id, "to": to_unit}
        )

    def _on_arrive(self, payload: dict[str, Any]) -> None:
        w = self.world
        member = w.truth.get(Person, str(payload["person"]))
        if member is None or member.status != "travelling":
            return
        to_unit = str(payload["to"])
        w._set(member, status="free", at=to_unit)
        member = w.truth.require(Person, member.id)
        state = w.truth.get(StepState, str(payload["step"]))
        if state is not None and state.coming == member.id:
            w._set(state, coming=None)
            state = w.truth.require(StepState, state.id)
            if state.status in (READY, QUEUED) and member.on_shift:
                w._try_start(state, member)
        w._dispatch(to_unit)
        w._dispatch(member.unit)

    # --------------------------------------------------- placement outside service

    def outside_options(
        self,
        service: str,
        kind: str,
        state: str | None,
        case: Case,
        spoken_for: set[str] | None = None,
    ) -> list[tuple[str, list[Place]]]:
        """Units offering ``service`` that do not take this patient, with their free places of
        ``kind`` that are ready and staffed."""
        w = self.world
        patient = w.truth.get(Patient, case.subject) if case.subject_kind == "patient" else None
        if patient is None:
            return []
        home = {u for u, _ in w._units_offering(service, patient.id)}
        found = []
        for unit_id, _demand in w._units_offering(service, None):
            if unit_id in home:
                continue
            places = [
                p
                for p in sorted(
                    w.truth.query(Place, unit=unit_id, status="free"), key=lambda p: p.id
                )
                if p.place_kind == kind
                and (state is None or p.state == state)
                and p.id not in (spoken_for or ())
            ]
            if places and w._room_for(case, unit_id, kind):
                found.append((unit_id, places))
        return found

    def choose_outside(
        self,
        case: Case,
        step: Step,
        service: str,
        kind: str,
        state: str | None,
        coming: int = 0,
        spoken_for: set[str] | None = None,
    ) -> Place | None:
        """Ask the placement plug-in whether to place the patient outside their service. Returns
        a place, or ``None``; asks to be woken when the plug-in says to ask again."""
        w = self.world
        options = self.outside_options(service, kind, state, case, spoken_for)
        if not options:
            return None
        step_state = next((s for s in w.steps_of(case.id) if s.name == step.step), None)
        since = step_state.ready_since if step_state and step_state.ready_since else w.clock.now
        view = PlacementView(
            subject=case.subject,
            service=service,
            waited=w.clock.now - since,
            home=tuple(u for u, _ in w._units_offering(service, case.subject)),
            outside=tuple(PlacementOption(u, len(p)) for u, p in options),
            coming=coming,
        )
        answer = w.plugins.placement.place(view)
        if answer.unit is None:
            if answer.ask_again_in is not None and answer.ask_again_in > 0:
                w._look_at(case.unit, w.clock.now + answer.ask_again_in)
            return None
        chosen = next((p for u, p in options if u == answer.unit), None)
        if not chosen:
            return None
        self.outside_choice[case.id] = answer.cause or "placed outside its service"
        return chosen[0]

    def placed(self, case: Case, place: Place) -> None:
        """The place chosen outside the patient's service is now theirs: mark it and log it."""
        cause = self.outside_choice.pop(case.id, None)
        if cause is None:
            return
        w = self.world
        patient = w.truth.get(Patient, case.subject)
        if patient is None:
            return
        w._set(patient, outside=place.unit)
        w.note(
            "placed_outside_service",
            subject=case.subject,
            unit=place.unit,
            place=place.id,
            team=patient.team,
            cause=cause,
            case=case.id,
        )
