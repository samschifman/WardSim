# SPDX-License-Identifier: Apache-2.0
"""The plug-in mechanism: interfaces, registry, binding, defaults and contracts (phase H7)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest
from wardsim_plugins.contracts import CONTRACTS, check
from wardsim_plugins.defaults import DEFAULTS, FirstComeByRole, RateCurveArrivals
from wardsim_plugins.interfaces import (
    CallerView,
    Consequence,
    Course,
    JourneyOption,
    MessageView,
    PersonView,
    RateCurve,
    Reading,
    ReadyStep,
    RecordWrite,
    Reply,
    RequestView,
    TruthChange,
    WaitContext,
)

from wardsim_kernel import Randomness
from wardsim_plugins import DEFAULT, INTERFACES, PluginError, PluginRegistry, default_registry

TEN = [
    "arrivals",
    "clinical_course",
    "staff_rules",
    "response",
    "conversation",
    "documentation",
    "consequences",
    "charting",
    "clock_pacing",
    "access",
]
#: The plug-ins part 2 adds, in the order it adds them.
PART_2 = ["identity", "shortfall", "staff_move", "lending"]
#: The plug-ins part 2.5 adds.
PART_2_5 = [
    "placement",
    "deferral",
    "knowing",
    "closing",
    "upkeep",
    "calling",
    "attention",
]
ALL = TEN + PART_2 + PART_2_5


def test_every_plug_in_has_an_interface_a_default_and_a_contract() -> None:
    assert list(INTERFACES) == ALL
    assert set(DEFAULTS) == set(ALL) == set(CONTRACTS)
    registry = default_registry()
    for plugin in ALL:
        assert DEFAULT in registry.names(plugin)
        assert registry.origin(plugin, DEFAULT) == "wardsim_plugins.defaults"
    # Second implementations a behaviour package may bind, beside the defaults.
    second = {p: [n for n in registry.names(p) if n != DEFAULT] for p in ALL}
    assert {p: names for p, names in second.items() if names} == {
        "staff_rules": ["human_limits"],
        "response": ["interrupting", "variable"],
        "documentation": ["imperfect", "written_late"],
        "shortfall": ["call_in", "uncovered"],
        "staff_move": ["keep_cover"],
        "lending": ["borrow"],
        "placement": ["after_wait", "preference"],
        "deferral": ["by_rate"],
        "knowing": ["imperfect"],
        "closing": ["by_rate"],
        "upkeep": ["least_visible"],
        "calling": ["by_rate"],
        "attention": ["costly"],
    }


@pytest.mark.parametrize("plugin", ALL)
def test_every_default_passes_its_contract(plugin: str) -> None:
    check(plugin, default_registry().create(plugin))


@pytest.mark.parametrize(
    ("plugin", "name"),
    [
        ("placement", "after_wait"),
        ("placement", "preference"),
        ("deferral", "by_rate"),
        ("knowing", "imperfect"),
        ("closing", "by_rate"),
        ("upkeep", "least_visible"),
        ("calling", "by_rate"),
        ("attention", "costly"),
    ],
)
def test_every_part_2_5_rule_passes_its_contract(plugin: str, name: str) -> None:
    check(plugin, default_registry().create(plugin, name))


def test_the_whole_set_resolves_with_every_plug_in_at_its_simplest() -> None:
    plugins = default_registry().resolve()
    assert plugins.bound == dict.fromkeys(ALL, DEFAULT)
    for plugin in ALL:
        assert isinstance(getattr(plugins, plugin), INTERFACES[plugin])


# --------------------------------------------- deliberately odd, but inside the contract


class OneAtMidnight:
    """Arrivals: exactly one a day, a second after whatever time was asked about."""

    def next_arrival(self, curve: RateCurve, after: float, ordinal: int, rng: Randomness) -> Any:
        from wardsim_plugins.interfaces import Arrival

        return Arrival(curve.source, ordinal, after + 1.0) if curve.per_day > 0 else None


class AlwaysTheLastJourney:
    def draw(self, patient: str, options: list[JourneyOption], rng: Randomness) -> Course:
        last = options[-1]
        return Course(
            last.journey,
            sorted(last.acuity_shares)[-1] if last.acuity_shares else "",
            {need: sorted(values)[-1] for need, values in last.need_shares.items()},
        )


class NewestFirst:
    """Staff rules: take the step that became ready most recently."""

    def choose(
        self, person: PersonView, ready: list[ReadyStep], now: float, record: Any = None
    ) -> str | None:
        mine = [s for s in ready if s.role in person.roles and person.on_shift]
        return max(mine, key=lambda s: s.ready_since).id if mine else None


class AnHourExactly:
    def delay(self, person: PersonView, message: MessageView, rng: Randomness) -> float:
        return 3600.0


class Taciturn:
    def reply(self, person: PersonView, message: MessageView) -> Reply:
        return Reply(understood=False, text="Hm.", can_answer=("nothing",))


class WritesItTwiceALittleLate:
    def document(self, change: TruthChange, rng: Randomness) -> list[RecordWrite]:
        if not change.template:
            return []
        subject = f"{change.entity_kind}/{change.entity_id}"
        return [RecordWrite(change.template, subject, {}, delay=d) for d in (60.0, 120.0)]


class NothingEverHappens:
    def consequence(self, wait: WaitContext, rng: Randomness) -> Consequence | None:
        return None


class EveryOtherReading:
    def chart(self, readings: list[Reading]) -> list[Reading]:
        return readings[::2]


class AlwaysAStroll:
    def quiet_speed(self, requested: float | None) -> float | None:
        return 1.0


class OperatorsOnly:
    def allowed(self, caller: CallerView | None, request: RequestView) -> bool:
        return caller is not None and bool(caller.id) and caller.role == "operator"


ODD = {
    "arrivals": OneAtMidnight,
    "clinical_course": AlwaysTheLastJourney,
    "staff_rules": NewestFirst,
    "response": AnHourExactly,
    "conversation": Taciturn,
    "documentation": WritesItTwiceALittleLate,
    "consequences": NothingEverHappens,
    "charting": EveryOtherReading,
    "clock_pacing": AlwaysAStroll,
    "access": OperatorsOnly,
}


@pytest.mark.parametrize("plugin", TEN)
def test_a_deliberately_odd_implementation_still_passes_the_contract(plugin: str) -> None:
    check(plugin, ODD[plugin]())


@pytest.mark.parametrize("plugin", TEN)
def test_swapping_any_default_for_an_odd_one_leaves_the_rest_resolving(plugin: str) -> None:
    registry = default_registry()
    registry.register(plugin, "odd", ODD[plugin], origin="tests")
    plugins = registry.resolve({plugin: "odd"})
    assert isinstance(getattr(plugins, plugin), ODD[plugin])
    assert plugins.bound[plugin] == "odd"
    for other in TEN:
        if other != plugin:
            assert plugins.bound[other] == DEFAULT
            check(other, getattr(plugins, other))


def test_a_contract_catches_an_implementation_that_breaks_it() -> None:
    class TakesAnyonesWork:
        def choose(
            self, person: PersonView, ready: list[ReadyStep], now: float, record: Any = None
        ) -> str | None:
            return ready[0].id if ready else None

    with pytest.raises(AssertionError, match="their own role|nothing taken"):
        check("staff_rules", TakesAnyonesWork())

    class NotAPlugin:
        pass

    with pytest.raises(AssertionError, match="does not implement"):
        check("staff_rules", NotAPlugin())


# ----------------------------------------------------------------- registry and binding


def test_registering_and_binding_are_separate_acts() -> None:
    registry = default_registry()
    registry.register("staff_rules", "newest_first", NewestFirst, origin="a hospital's pack code")
    # Registered, but nothing uses it until it is bound.
    assert isinstance(registry.resolve().staff_rules, FirstComeByRole)
    assert isinstance(registry.resolve({"staff_rules": "newest_first"}).staff_rules, NewestFirst)
    assert registry.names("staff_rules") == ["default", "human_limits", "newest_first"]
    assert registry.origin("staff_rules", "newest_first") == "a hospital's pack code"


def test_the_registry_refuses_what_it_cannot_honour() -> None:
    registry = default_registry()
    with pytest.raises(PluginError, match="no plug-in called"):
        registry.register("weather", "rain", object)
    with pytest.raises(PluginError, match="already has"):
        registry.register("access", DEFAULT, object)
    with pytest.raises(PluginError, match="no implementation called 'missing'"):
        registry.resolve({"access": "missing"})
    with pytest.raises(PluginError, match="no plug-in called"):
        registry.resolve({"weather": "rain"})
    registry.register("access", "broken", object)
    with pytest.raises(PluginError, match="does not implement"):
        registry.create("access", "broken")


def test_an_implementation_registered_from_outside_the_engine_is_found_and_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "a_hospitals_own_code.py").write_text(
        "class BedsFirst:\n"
        "    def choose(self, person, ready, now, record=None):\n"
        "        mine = [s for s in ready if s.role in person.roles and person.on_shift]\n"
        "        return sorted(mine, key=lambda s: s.id)[-1].id if mine else None\n"
        "\n"
        "def register(registry):\n"
        "    registry.register('staff_rules', 'beds_first', BedsFirst, origin='pack code')\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    registry = default_registry()
    registry.load("a_hospitals_own_code:register")
    rules = registry.resolve({"staff_rules": "beds_first"}).staff_rules
    assert type(rules).__module__ == "a_hospitals_own_code"
    check("staff_rules", rules)
    sys.modules.pop("a_hospitals_own_code", None)

    with pytest.raises(PluginError, match="cannot load"):
        registry.load("no_such_module:register")
    with pytest.raises(PluginError, match="module:function"):
        registry.load("just_a_name")


def test_installed_packages_join_through_the_entry_point_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeEntry:
        name = "model-backed-conversation"

        @staticmethod
        def load() -> Any:
            return lambda registry: registry.register("conversation", "taciturn", Taciturn)

    seen: list[str] = []

    def entry_points(*, group: str) -> list[Any]:
        seen.append(group)
        return [FakeEntry()]

    monkeypatch.setattr("wardsim_plugins.registry.metadata.entry_points", entry_points)
    registry = PluginRegistry()
    assert registry.load_entry_points() == ["model-backed-conversation"]
    assert seen == ["wardsim.plugins"]
    assert registry.names("conversation") == ["taciturn"]


# ------------------------------------------------------------- the defaults themselves


def test_default_arrivals_follow_the_curve() -> None:
    by_hour = tuple(3.0 if 8 <= h < 20 else 1.0 for h in range(24))
    curve = RateCurve(source="door", per_day=120.0, by_hour=by_hour)
    arrivals, rng, t = RateCurveArrivals(), Randomness(9), 0.0
    times: list[float] = []
    for ordinal in range(14 * 120):
        nxt = arrivals.next_arrival(curve, t, ordinal, rng)
        assert nxt is not None
        t = nxt.at
        times.append(t)
    days = times[-1] / 86400.0
    assert 110 < len(times) / days < 130  # the absolute level
    daytime = sum(1 for x in times if 8 <= (x % 86400) // 3600 < 20)
    assert 0.70 < daytime / len(times) < 0.80  # three quarters fall in the busy half of the day


def test_default_staff_rules_honour_the_ordering_rule_a_unit_names() -> None:
    carer = PersonView(id="n", roles=("carer",))
    rules = FirstComeByRole()

    def steps(ordering: str) -> list[ReadyStep]:
        return [
            ReadyStep("old", "carer", 10.0, urgency=1, booked_start=900.0, ordering=ordering),
            ReadyStep("urgent", "carer", 50.0, urgency=5, booked_start=800.0, ordering=ordering),
            ReadyStep(
                "booked-early", "carer", 70.0, urgency=1, booked_start=100.0, ordering=ordering
            ),
        ]

    assert rules.choose(carer, steps("first_come"), 100.0) == "old"
    assert rules.choose(carer, steps("urgency_first"), 100.0) == "urgent"
    assert rules.choose(carer, steps("schedule_order"), 100.0) == "booked-early"
    assert rules.choose(carer, steps("urgency_then_schedule_order"), 100.0) == "urgent"
    busy = PersonView(id="n", roles=("carer",), attention="busy")
    assert rules.choose(busy, steps("first_come"), 100.0) is None


def test_default_conversation_answers_from_the_persons_own_knowledge() -> None:
    talk = default_registry().create("conversation")
    carer = PersonView(id="n", roles=("carer",), knowledge={"nook-4": {"clean": "no"}})
    asked = MessageView("m", "agent", "ask_fact", about={"subject": "nook-4", "fact": "clean"})
    assert talk.reply(carer, asked).facts == {"clean": "no"}
    lost = talk.reply(carer, MessageView("m", "agent", text="what is the meaning of life"))
    assert lost.understood is False and "ask_fact" in lost.can_answer


# ---------------------------------------------------------------- human limits


class FixedNumbers:
    """Parameters as a plug-in reads them, for a test."""

    def __init__(self, **numbers: float) -> None:
        self.numbers = numbers

    def has(self, name: str) -> bool:
        return name.replace("-", "_") in self.numbers

    def fixed(self, name: str, key: str | None = None) -> float:
        return self.numbers[name.replace("-", "_")]

    def fixed_seconds(self, name: str, key: str | None = None) -> float:
        return self.fixed(name, key)

    def duration(self, name: str, *draw: object, key: str | None = None) -> float:
        return self.fixed(name, key)


def limited(**numbers: float):  # type: ignore[no-untyped-def]
    rules = default_registry().create("staff_rules", "human_limits")
    rules.configure(FixedNumbers(**numbers))
    return rules


def test_both_staff_rules_pass_the_contract() -> None:
    registry = default_registry()
    check("staff_rules", registry.create("staff_rules"))
    check("staff_rules", registry.create("staff_rules", "human_limits"))
    check("staff_rules", limited(board_check_interval=600.0))
    check("response", registry.create("response", "variable"))


def test_with_human_limits_work_is_not_seen_until_the_person_next_looks() -> None:
    rules = limited(board_check_interval=600.0)
    worker = PersonView(id="p1", roles=("role-a",))
    step = ReadyStep("s1", "role-a", ready_since=1000.0)
    looks = rules.next_look(worker, [step], 1000.0)
    assert looks is not None and 1000.0 < looks <= 1600.0  # within one interval
    assert rules.choose(worker, [step], looks - 1) is None  # ready, and nobody has noticed
    assert rules.choose(worker, [step], looks) == "s1"
    assert rules.next_look(worker, [step], looks) is None  # nothing further to wait for
    # Each person looks at moments of their own, and always the same ones.
    other = PersonView(id="p2", roles=("role-a",))
    assert rules.next_look(other, [step], 1000.0) != looks
    assert rules.next_look(worker, [step], 1000.0) == looks
    # What was ready before the same look is taken together, in the usual order.
    older = ReadyStep("s0", "role-a", ready_since=990.0)
    assert rules.choose(worker, [step, older], looks) == "s0"


def test_without_an_interval_human_limits_notice_at_once() -> None:
    rules = limited()
    worker = PersonView(id="p1", roles=("role-a",))
    step = ReadyStep("s1", "role-a", ready_since=1000.0)
    assert rules.choose(worker, [step], 1000.0) == "s1"
    assert rules.next_look(worker, [step], 1000.0) is None


def test_interruptions_stretch_work_that_can_be_interrupted() -> None:
    rules = limited(interruptions_per_hour=6.0, interruption_cost=60.0)
    worker = PersonView(id="p1", roles=("role-a",))
    rng = Randomness(4)
    hour = 3600.0
    taken = [rules.time_taken(worker, f"s{n}", hour, True, rng) for n in range(400)]
    assert all(t >= hour for t in taken) and len(set(taken)) > 5
    mean_extra = sum(taken) / len(taken) - hour
    assert 300 < mean_extra < 420  # six interruptions an hour at a minute each
    assert rules.time_taken(worker, "s1", hour, False, rng) == hour  # cannot be interrupted
    assert rules.time_taken(worker, "s1", hour, True, rng) == taken[1]  # repeatable
    assert limited().time_taken(worker, "s1", hour, True, rng) == hour  # no rate set: no cost


def test_both_documentation_plug_ins_pass_the_contract() -> None:
    registry = default_registry()
    check("documentation", registry.create("documentation"))
    late = registry.create("documentation", "written_late")
    check("documentation", late)  # with nothing configured it writes at once
    late.configure(FixedNumbers(record_lag_share=1.0, record_lag=900.0))
    check("documentation", late)


def test_written_late_delays_changes_and_never_what_is_new() -> None:
    late = default_registry().create("documentation", "written_late")
    late.configure(FixedNumbers(record_lag_share=1.0, record_lag=900.0))
    rng = Randomness(2)
    changed = TruthChange("thing", "t1", "update", {"state": "a"}, {"state": "b"}, "p1", "tpl")
    (write,) = late.document(changed, rng)
    assert write.delay == 900.0 and write.content == {"state": "b"}  # late, and correct
    assert late.document(changed, rng) == [write]  # the same change, the same delay
    created = TruthChange("thing", "t2", "create", None, {"state": "a"}, "p1", "tpl")
    assert late.document(created, rng)[0].delay == 0.0
    late.configure(FixedNumbers(record_lag_share=0.0, record_lag=900.0))
    assert late.document(changed, rng)[0].delay == 0.0  # level zero: the record is always true


def test_arrivals_follow_the_month_when_a_source_gives_a_seasonal_curve() -> None:
    """H39: seasonal variation is loaded. A January at 1.15 brings about 15% more."""
    from datetime import date

    from wardsim_plugins.defaults import RateCurveArrivals

    def january(by_month: tuple[float, ...]) -> int:
        curve = RateCurve("s", 100.0, by_month=by_month, start_ordinal=date(2027, 1, 1).toordinal())
        arrivals, after, n = RateCurveArrivals(), 0.0, 0
        while True:
            found = arrivals.next_arrival(curve, after, n, Randomness(1))
            assert found is not None
            if found.at > 31 * 86400:
                return n
            after, n = found.at, n + 1

    flat, winter = january((1.0,) * 12), january((1.15,) + (1.0,) * 11)
    assert 3000 * 0.95 < flat < 3100 * 1.05
    assert 1.10 < winter / flat < 1.20


def test_e11_an_open_age_band_spans_what_the_population_says_and_is_refused_without() -> None:
    from datetime import date

    import pytest as _pytest
    from wardsim_plugins.defaults import DrawnIdentity
    from wardsim_plugins.interfaces import IdentityRequest, NameLists

    from wardsim_kernel import Randomness

    names = NameLists(given={"female": ("Ada",)}, family=("Eke",))
    request = IdentityRequest(
        subject="pop/door/1",
        source_index=1,
        ordinal=1,
        arrived_on="2027-03-01",
        names=names,
        age_shares={"70+": 1.0},
    )
    with _pytest.raises(ValueError, match="open"):
        DrawnIdentity().patient(request, Randomness(1))
    spanned = IdentityRequest(**{**request.__dict__, "open_band_years": 5.0})
    born = date.fromisoformat(DrawnIdentity().patient(spanned, Randomness(1)).birth_date)
    assert 70 <= (date(2027, 3, 1) - born).days / 365.2425 < 75
