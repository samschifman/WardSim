# SPDX-License-Identifier: Apache-2.0
"""Contract tests: the checks **any** implementation of a plug-in must pass (ARCHITECTURE §8).

Each function takes an implementation and raises ``AssertionError`` if it breaks the contract.
They say what the rest of the simulator relies on — never what a particular implementation
should decide. An implementation may be as odd as it likes inside the contract, and swapping it
in cannot break anything else.

Use from a test::

    from wardsim_plugins.contracts import check

    def test_my_staff_rules_keep_the_contract():
        check("staff_rules", MyStaffRules())
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from wardsim_kernel import Randomness
from wardsim_plugins.interfaces import (
    INTERFACES,
    BackgroundRequest,
    CallerView,
    Course,
    JourneyOption,
    MessageView,
    PersonView,
    RateCurve,
    Reading,
    ReadyStep,
    RequestView,
    TruthChange,
    WaitContext,
)

#: Invented roles: the engine names no real one.
WORKER = PersonView(id="p1", roles=("role-a",))


def _arrivals(impl: Any) -> None:
    curve = RateCurve(source="door", per_day=240.0)
    rng = Randomness(1)
    first = impl.next_arrival(curve, 0.0, 0, rng)
    assert first is not None, "a source with a positive rate produces an arrival"
    assert first.at > 0.0, "an arrival is after the time asked about"
    assert first.source == "door" and first.ordinal == 0
    again = impl.next_arrival(curve, 0.0, 0, Randomness(1))
    assert again == first, "the same seed and ordinal give the same arrival"
    later = impl.next_arrival(curve, first.at, 1, rng)
    assert later is not None and later.at > first.at, "arrivals move forward in time"
    assert impl.next_arrival(RateCurve(source="door", per_day=0.0), 0.0, 0, rng) is None


def _clinical_course(impl: Any) -> None:
    options = [
        JourneyOption("a", 0.5, {"1": 0.5, "2": 0.5}, {"disposition": {"admit": 0.3, "home": 0.7}}),
        JourneyOption("b", 0.5, {"3": 1.0}),
    ]
    rng = Randomness(1)
    course = impl.draw("pat-1", options, rng)
    assert isinstance(course, Course)
    chosen = {o.journey: o for o in options}[course.journey]
    assert not chosen.acuity_shares or course.acuity in chosen.acuity_shares
    for need, value in course.needs.items():
        assert value in chosen.need_shares[need], "a need takes a value the journey offers"
    assert set(course.needs) == set(chosen.need_shares), "every need the journey draws is drawn"
    assert impl.draw("pat-1", options, Randomness(1)) == course, "a patient's course is repeatable"


def _staff_rules(impl: Any) -> None:
    ready = [
        ReadyStep("s1", "role-a", ready_since=10.0),
        ReadyStep("s2", "role-b", ready_since=5.0),
        ReadyStep("s3", "role-a", ready_since=20.0),
    ]
    choice = impl.choose(WORKER, ready, 30.0)
    assert choice in {None, "s1", "s3"}, "a person takes only a ready step in their own role"
    assert impl.choose(WORKER, [ready[1]], 30.0) is None, "nothing in their role: nothing taken"
    assert impl.choose(WORKER, [], 30.0) is None
    off = PersonView(id="p1", roles=("role-a",), on_shift=False)
    assert impl.choose(off, ready, 30.0) is None, "a person off shift takes nothing"
    assert impl.choose(WORKER, ready, 30.0) == choice, "the same situation gives the same choice"


def _response(impl: Any) -> None:
    message = MessageView(id="m1", sender="agent-1", purpose="ask_availability")
    delay = impl.delay(WORKER, message, Randomness(1))
    assert delay >= 0.0, "a delay is never negative"
    assert impl.delay(WORKER, message, Randomness(1)) == delay, "a delay is repeatable"
    interrupts = getattr(impl, "interrupts", None)  # optional (H39)
    if interrupts is not None:
        assert isinstance(interrupts(WORKER, message), bool)


def _conversation(impl: Any) -> None:
    nonsense = impl.reply(WORKER, MessageView(id="m1", sender="a", text="qwertyuiop zxcvbnm"))
    if not nonsense.understood:
        assert nonsense.text, "a person who does not understand says so"
        assert nonsense.can_answer, "...and lists what they can answer"
    asked = MessageView(id="m2", sender="a", purpose="ask_availability")
    reply = impl.reply(WORKER, asked)
    assert reply.text, "a reply always says something"
    assert impl.reply(WORKER, asked) == reply, "the same question gets the same answer"


def _documentation(impl: Any) -> None:
    change = TruthChange("thing", "t1", "update", {"status": "a"}, {"status": "b"}, "p1", "tpl")
    writes = impl.document(change, Randomness(1))
    assert all(w.delay >= 0.0 for w in writes), "nothing is written before it happens"
    assert all(w.template for w in writes), "every write names its template"
    untemplated = TruthChange("thing", "t1", "update", {"status": "a"}, {"status": "b"})
    assert impl.document(untemplated, Randomness(1)) == [], "no template: nothing is written"
    assert impl.document(change, Randomness(1)) == writes, "documentation is repeatable"


def _consequences(impl: Any) -> None:
    rng = Randomness(1)
    no_path = WaitContext("pat-1", "wait", waited=7200.0, alternative="", hazard_per_hour=5.0)
    assert impl.consequence(no_path, rng) is None, "no alternative path: no consequence"
    no_risk = WaitContext("pat-1", "wait", waited=7200.0, alternative="leave", hazard_per_hour=0.0)
    assert impl.consequence(no_risk, rng) is None, "no hazard: no consequence"
    risky = WaitContext("pat-1", "wait", waited=7200.0, alternative="leave", hazard_per_hour=0.5)
    result = impl.consequence(risky, rng)
    assert result is None or result.path == "leave", "the only path taken is the one content names"
    assert impl.consequence(risky, Randomness(1)) == result, "a consequence is repeatable"


def _charting(impl: Any) -> None:
    readings = [Reading("pat-1", "hr", float(i * 60), 70.0 + i) for i in range(20)]
    charted = impl.chart(readings)
    assert all(r in readings for r in charted), "charting records readings; it invents none"
    assert len(charted) <= len(readings)
    assert impl.chart([]) == []


def _clock_pacing(impl: Any) -> None:
    for requested in (None, 0.0, 60.0):
        speed = impl.quiet_speed(requested)
        assert speed is None or speed > 0, "a pace is positive, or absent (jump)"


def _access(impl: Any) -> None:
    request = RequestView(kind="read", target="Patient")
    assert impl.allowed(None, request) is False, "a caller with no identity is refused"
    assert impl.allowed(CallerView(id="", role="agent"), request) is False
    answer = impl.allowed(CallerView(id="agent-1", role="agent"), request)
    assert isinstance(answer, bool)


def _identity(impl: Any) -> None:
    from datetime import date

    from wardsim_kernel import Randomness
    from wardsim_plugins.interfaces import IdentityRequest, NameLists

    names = NameLists(
        given={"female": ("Ada", "Bea"), "male": ("Cal", "Dov")}, family=("Eke", "Fo")
    )
    request = IdentityRequest(
        subject="pop/door/7",
        source_index=1,
        ordinal=7,
        arrived_on="2027-03-01",
        names=names,
        age_shares={"18-44": 0.5, "45-64": 0.3, "65+": 0.2},
        sex_shares={"female": 0.55, "male": 0.45},
        open_band_years=20.0,
    )
    one = impl.patient(request, Randomness(1))
    assert one == impl.patient(request, Randomness(1)), "the same subject and seed: the same one"
    assert one.family in names.family and one.given and one.given[0] in names.given[one.sex]
    assert one.sex in {"female", "male", "other", "unknown"}
    born = date.fromisoformat(one.birth_date)
    assert 18 <= (date(2027, 3, 1) - born).days / 365.2425 < 120, "an adult, alive"
    assert one.record_number, "a record number"
    other = impl.patient(IdentityRequest(**{**request.__dict__, "ordinal": 8}), Randomness(1))
    assert other.record_number != one.record_number, "record numbers are unique"
    person = impl.person("unit/role/day-1", names, Randomness(1))
    assert person == impl.person("unit/role/day-1", names, Randomness(1))
    assert person.family in names.family and person.given


def _shortfall(impl: Any) -> None:
    from wardsim_plugins.interfaces import CaseloadView

    def cases_of(answer: Any) -> list[str]:
        return sorted([c for cs in answer.carers.values() for c in cs] + list(answer.uncovered))

    # Room for everyone: everyone gets a carer, nobody goes over.
    roomy = CaseloadView("u", "r", 2, {"a": ("c1",), "b": ()}, unassigned=("c2", "c3"))
    answer = impl.assign(roomy)
    assert cases_of(answer) == ["c1", "c2", "c3"], "every case once, under someone or uncovered"
    assert not answer.uncovered and all(len(c) <= 2 for c in answer.carers.values())
    assert set(answer.carers) <= {"a", "b"}, "only the people offered"
    assert answer == impl.assign(roomy), "the same question, the same answer"
    # Short: three patients, one person of limit two.
    short = CaseloadView("u", "r", 2, {"a": ("c1", "c2")}, unassigned=("c3",))
    answer = impl.assign(short)
    assert cases_of(answer) == ["c1", "c2", "c3"]
    assert answer.ask_cover >= 0
    # Nobody at all: nobody is invented.
    alone = impl.assign(CaseloadView("u", "r", 2, {}, unassigned=("c1",)))
    assert alone.carers == {} and list(alone.uncovered) == ["c1"]


def _staff_move(impl: Any) -> None:
    from wardsim_plugins.interfaces import CoverCandidate, MoveView

    able = MoveView("p", ("r",), "a", "b", allowed=True, on_shift=True, status="free")
    answer = impl.decide(able)
    assert isinstance(answer.accepted, bool) and answer.reason
    assert answer == impl.decide(able), "the same question, the same answer"
    for refused in (
        MoveView("p", ("r",), "a", "b", allowed=False, on_shift=True, status="free"),
        MoveView("p", ("r",), "a", "a", allowed=True, on_shift=True, status="free"),
        MoveView("p", ("r",), "a", "b", allowed=True, on_shift=False, status="free"),
        MoveView("p", ("r",), "a", "b", allowed=True, on_shift=True, status="absent"),
    ):
        assert impl.decide(refused).accepted is False, "nobody goes where they may not, or is away"
    assert impl.cover("u", "r", []) is None, "nobody is invented"
    offered = [CoverCandidate("p1", "a", 2), CoverCandidate("p2", "b", 0)]
    assert impl.cover("u", "r", offered) in {"p1", "p2", None}


def _lending(impl: Any) -> None:
    from wardsim_plugins.interfaces import LendCandidate

    assert impl.source("u", "k", []) is None, "nothing to borrow: nothing is invented"
    offered = [LendCandidate("v/k-2", "v", "v"), LendCandidate("w/k-1", "w", "w")]
    chosen = impl.source("u", "k", offered)
    assert chosen is None or chosen in {c.item for c in offered}, "only what was offered"
    assert chosen == impl.source("u", "k", offered), "the same question, the same answer"


def _placement(impl: Any) -> None:
    from wardsim_plugins.interfaces import PlacementAnswer, PlacementOption, PlacementView

    empty = PlacementView("x", "s", 0.0, ("a",), ())
    answer = impl.place(empty)
    assert isinstance(answer, PlacementAnswer)
    assert answer.unit is None, "no unit outside offered: nobody is placed outside"
    offered = (PlacementOption("b", 1), PlacementOption("c", 3))
    for waited in (0.0, 3600.0, 86400.0):
        view = PlacementView("x", "s", waited, ("a",), offered)
        answer = impl.place(view)
        assert answer.unit in {None, "b", "c"}, "only a unit that was offered"
        assert answer.unit not in view.home, "outside means not one of their own"
        assert answer == impl.place(view), "the same question, the same answer"
        if answer.unit is not None:
            assert answer.cause, "a placement outside says why"
        if answer.ask_again_in is not None:
            assert answer.ask_again_in > 0


def _place_choice(impl: Any) -> None:
    from wardsim_plugins.interfaces import PlaceChoiceView, PlaceOption

    options = (
        PlaceOption("b/2", "b", 3, 4),
        PlaceOption("a/1", "a", 1, 9),
        PlaceOption("a/2", "a", 1, 9),
    )
    view = PlaceChoiceView("x", "s", "k", options)
    answer = impl.choose(view)
    assert answer in {o.place for o in options}, "one of the places offered"
    assert impl.choose(view) == answer, "the same question, the same answer"
    turned = PlaceChoiceView("x", "s", "k", options[::-1])
    assert impl.choose(turned) == answer, "the order they are offered in decides nothing"
    alone = PlaceChoiceView("x", "s", "k", options[:1])
    assert impl.choose(alone) == "b/2", "the only place there is"


def _deferral(impl: Any) -> None:
    from wardsim_plugins.interfaces import DeferralAnswer

    person = PersonView("p", ("r",))
    for relation in ("own", "other", ""):
        step = ReadyStep("case/x/1/a", "r", 0.0, relation=relation)
        answer = impl.decide(person, step, Randomness(1))
        assert isinstance(answer, DeferralAnswer)
        assert not (answer.declined and answer.put_off_for), "declined or put off, not both"
        assert answer.put_off_for is None or answer.put_off_for > 0
        if answer.declined or answer.put_off_for:
            assert answer.reason, "work declined or put off says why"
        again = impl.decide(person, step, Randomness(1))
        assert again == answer, "the same question, the same answer"


def _knowing(impl: Any) -> None:
    rng = Randomness(1)
    person = PersonView("p", ("r",))
    after = impl.recorded_after("f", "x", rng)
    assert after is None or after >= 0
    assert after == impl.recorded_after("f", "x", Randomness(1)), "the same question, same answer"
    read = impl.read_after(person, "f", "x", rng)
    assert read is None or read >= 0
    assert impl.passes("f", "x", "a", "b", "handover", rng) in (True, False)
    assert impl.believed("now", (), "x", rng) == "now", "with nobody before, the one who is"
    assert impl.believed("now", ("before",), "x", rng) in ("now", "before")
    assert impl.acts(person, 1, "x", rng) is True, "a sole recipient acts on what is sent"
    assert impl.acts(person, 2, "x", rng) in (True, False)
    assert impl.misaddressed(person, "off_shift") in ("wait", "forward", "lost")


def _closing(impl: Any) -> None:
    person = PersonView("p", ("r",))
    for becomes in ("line", "message"):
        answer = impl.closes(person, "x|follow-up", becomes, "read", Randomness(1))
        assert answer in (True, False)
        again = impl.closes(person, "x|follow-up", becomes, "read", Randomness(1))
        assert answer == again, "the same question, the same answer"
    assert impl.received("summary", "x", Randomness(1)) in (True, False)


def _upkeep(impl: Any) -> None:
    from wardsim_plugins.interfaces import DueView

    idle = DueView("d", "x", "u", visibility=1.0, waited=3600.0, load=0.0, least_waiting=1.0)
    assert impl.lapses(idle) is False, "with nothing else waiting, nothing is dropped"
    busy = DueView("d", "x", "u", visibility=1.0, waited=3600.0, load=9.0, least_waiting=1.0)
    assert impl.lapses(busy) in (True, False)
    seen = DueView("d", "x", "u", visibility=5.0, waited=3600.0, load=9.0, least_waiting=1.0)
    assert not (impl.lapses(seen) and not impl.lapses(busy)), "the least visible go first"
    assert impl.missed(idle, Randomness(1)) == impl.missed(idle, Randomness(1)), "one draw"
    assert impl.location_recorded("k-1", Randomness(1)) in (True, False)
    assert impl.follows("t", "x", Randomness(1)) in ("now", "late", "asked")
    assert impl.follows("t", "x", Randomness(1)) == impl.follows("t", "x", Randomness(1))


def _calling(impl: Any) -> None:
    from wardsim_plugins.interfaces import CallView

    for night in (False, True):
        for why in ("number", "worry"):
            view = CallView("x", "u", 5.0, 4.0, night, why)
            after = impl.call(PersonView("p", ("r",)), view, Randomness(1))
            assert after is None or after >= 0
            assert after == impl.call(PersonView("p", ("r",)), view, Randomness(1))


def _attention(impl: Any) -> None:
    person = PersonView("p", ("r",))
    for direct in (False, True):
        assert impl.read_time(person, direct, Randomness(1)) >= 0
    assert impl.slowing(person, 0) == 1.0, "with no load, nothing is slower"
    assert impl.slowing(person, 20) >= impl.slowing(person, 5) >= 1.0, "more load, no faster"
    assert impl.acts(person, 0, 1, False, "x", Randomness(1)) in (True, False)
    assert impl.window() > 0


def _patient_source(impl: Any) -> None:
    request = BackgroundRequest(
        subject="pop/door/1",
        journey="j1",
        age_mix={"b1": 0.5, "b2": 0.5},
        class_shares={"b1": {"k1": 1.0}, "b2": {"k1": 0.5, "k2": 0.5}},
        tilts={"k2": 2.0},
        within={"k1": {"c1": 0.5, "c2": 0.1}, "k2": {"c1": 0.9, "c3": 0.9}},
        forced=("c1",),
        details={"c1": {"d1": 0.5, "d2": 0.5}},
    )
    found = impl.background(request, Randomness(1))
    assert found == impl.background(request, Randomness(1)), "the same subject, the same answer"
    assert found.age_band in request.age_mix, "an age band the journey can have"
    known = {"c1", "c2", "c3", "d1", "d2"}
    assert set(found.conditions) <= known, "only conditions and details content named"
    assert "c1" in found.conditions, "a condition the journey brings is always there"
    many = [
        impl.background(
            BackgroundRequest(**{**request.__dict__, "subject": f"pop/door/{i}"}), Randomness(1)
        )
        for i in range(200)
    ]
    assert len({b.conditions for b in many}) > 1, "patients differ"


def _work_order(impl: Any) -> None:
    step = ReadyStep("s1", "role-a", ready_since=10.0, service="x")
    rank = impl.rank(step)
    assert math.isfinite(rank) and rank == impl.rank(step), "one rank for one piece of work"
    later = ReadyStep("s2", "role-a", ready_since=99.0, service="x")
    assert impl.rank(later) == rank, "how long it has waited is the unit's own rule's to weigh"


def _following_up(impl: Any) -> None:
    from wardsim_plugins.interfaces import ResultView

    person = PersonView("p", ("r",))
    for critical, trouble, told in ((True, True, 0), (True, False, 1), (False, False, 3)):
        view = ResultView("result/x/1", "x", critical, True, trouble, told)
        for ask in (impl.telephoned_after, impl.again_after, impl.looked_at_after):
            after = ask(view, Randomness(1))
            assert after is None or after >= 0
            assert after == ask(view, Randomness(1)), "the same question, the same answer"
        for ask in (impl.passed_on_after, impl.answered_after):
            assert ask(view, Randomness(1)) >= 0
        assert impl.directly(view) in (True, False)
        for direct in (False, True):
            heeds = impl.heeds(person, view, direct, Randomness(1))
            assert heeds == impl.heeds(person, view, direct, Randomness(1))
        assert impl.found(view, 3, Randomness(1)) == impl.found(view, 3, Randomness(1))
        assert impl.acts(view, Randomness(1)) == impl.acts(view, Randomness(1))
    assert impl.answers_instead("x", 60, Randomness(1)) in (True, False)
    assert impl.seen_within() >= 0


CONTRACTS: dict[str, Callable[[Any], None]] = {
    "arrivals": _arrivals,
    "clinical_course": _clinical_course,
    "staff_rules": _staff_rules,
    "response": _response,
    "conversation": _conversation,
    "documentation": _documentation,
    "consequences": _consequences,
    "charting": _charting,
    "clock_pacing": _clock_pacing,
    "access": _access,
    "identity": _identity,
    "shortfall": _shortfall,
    "staff_move": _staff_move,
    "lending": _lending,
    "placement": _placement,
    "place_choice": _place_choice,
    "deferral": _deferral,
    "knowing": _knowing,
    "closing": _closing,
    "upkeep": _upkeep,
    "calling": _calling,
    "attention": _attention,
    "patient_source": _patient_source,
    "work_order": _work_order,
    "following_up": _following_up,
}


def check(plugin: str, implementation: Any) -> None:
    """Run the contract for ``plugin`` against ``implementation``."""
    assert isinstance(implementation, INTERFACES[plugin]), (
        f"{type(implementation).__name__} does not implement the '{plugin}' interface"
    )
    CONTRACTS[plugin](implementation)
