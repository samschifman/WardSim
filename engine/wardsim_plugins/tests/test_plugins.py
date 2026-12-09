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


def test_there_are_ten_plug_ins_each_with_an_interface_a_default_and_a_contract() -> None:
    assert list(INTERFACES) == TEN
    assert set(DEFAULTS) == set(TEN) == set(CONTRACTS)
    registry = default_registry()
    for plugin in TEN:
        assert registry.names(plugin) == [DEFAULT]
        assert registry.origin(plugin, DEFAULT) == "wardsim_plugins.defaults"


@pytest.mark.parametrize("plugin", TEN)
def test_every_default_passes_its_contract(plugin: str) -> None:
    check(plugin, default_registry().create(plugin))


def test_the_whole_set_resolves_with_every_plug_in_at_its_simplest() -> None:
    plugins = default_registry().resolve()
    assert plugins.bound == dict.fromkeys(TEN, DEFAULT)
    for plugin in TEN:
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
    assert registry.names("staff_rules") == ["default", "newest_first"]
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
    nurse = PersonView(id="n", roles=("nurse",))
    rules = FirstComeByRole()

    def steps(ordering: str) -> list[ReadyStep]:
        return [
            ReadyStep("old", "nurse", 10.0, urgency=1, booked_start=900.0, ordering=ordering),
            ReadyStep("urgent", "nurse", 50.0, urgency=5, booked_start=800.0, ordering=ordering),
            ReadyStep(
                "booked-early", "nurse", 70.0, urgency=1, booked_start=100.0, ordering=ordering
            ),
        ]

    assert rules.choose(nurse, steps("first_come"), 100.0) == "old"
    assert rules.choose(nurse, steps("urgency_first"), 100.0) == "urgent"
    assert rules.choose(nurse, steps("schedule_order"), 100.0) == "booked-early"
    assert rules.choose(nurse, steps("urgency_then_schedule_order"), 100.0) == "urgent"
    busy = PersonView(id="n", roles=("nurse",), attention="busy")
    assert rules.choose(busy, steps("first_come"), 100.0) is None


def test_default_conversation_answers_from_the_persons_own_knowledge() -> None:
    talk = default_registry().create("conversation")
    nurse = PersonView(id="n", roles=("nurse",), knowledge={"bed-4": {"clean": "no"}})
    asked = MessageView("m", "agent", "ask_fact", about={"subject": "bed-4", "fact": "clean"})
    assert talk.reply(nurse, asked).facts == {"clean": "no"}
    lost = talk.reply(nurse, MessageView("m", "agent", text="what is the meaning of life"))
    assert lost.understood is False and "ask_fact" in lost.can_answer
