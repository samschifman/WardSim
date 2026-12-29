# SPDX-License-Identifier: Apache-2.0
"""A patient's hidden state, and the episodes that move it (part 5, H89).

A patient has a few hidden *dimensions*, each at rest at zero. An *episode* moves one or more of
them by a *shape*: a piecewise-linear curve of its own time, scaled by a size for each dimension
and stretched by a pace, drawn once by name for the patient and the episode. The dimension is the
sum of every episode's contribution. Nothing ticks: the value at a moment is worked out when
someone asks, from what is stored, and asking changes nothing.

An episode's own time runs from its onset, and stands still while an *effect* holds it. An effect
may also end it: from then its contribution falls in a straight line to nothing over a stated
time. Because every piece is a straight line between known moments, the moment a dimension
first reaches a level can be found exactly (``first_reaching``) and an event scheduled for it.

The engine knows dimensions, episodes, shapes, effects and exposures by the names content gives
them. What they stand for is content's business (design rule 9; the plan's rule 6).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from wardsim_world.entities import Patient

HOUR = 3600.0


@dataclass(frozen=True)
class Curve:
    """A shape: points of (hours of the episode's own time, share of its size). Before the first
    point the share is zero; after the last it holds, or — ``continues`` — goes on at the last
    piece's slope."""

    points: tuple[tuple[float, float], ...]
    continues: bool = False

    def __post_init__(self) -> None:
        if not self.points:
            raise ValueError("a shape needs at least one point")
        hours = [h for h, _ in self.points]
        if hours != sorted(hours) or hours[0] < 0:
            raise ValueError("a shape's points go forward in time from zero")

    def share(self, hours: float) -> float:
        pts = self.points
        if hours < pts[0][0]:
            return 0.0
        if len(pts) == 1 or hours == pts[0][0]:
            return pts[0][1] if hours >= pts[0][0] else 0.0
        for (h0, s0), (h1, s1) in zip(pts, pts[1:], strict=False):
            if hours <= h1:
                if h1 == h0:
                    return s1
                return s0 + (s1 - s0) * (hours - h0) / (h1 - h0)
        last_h, last_s = pts[-1]
        if self.continues and len(pts) > 1:
            h0, s0 = pts[-2]
            slope = (last_s - s0) / (last_h - h0) if last_h > h0 else 0.0
            return last_s + slope * (hours - last_h)
        return last_s

    def knots(self) -> tuple[float, ...]:
        return tuple(h for h, _ in self.points)


@dataclass(frozen=True)
class Episode:
    """One episode as stored on the patient: its kind, when it began, how fast its shape runs
    (``pace``: hours of real time for one hour of the shape), its size on each dimension, the
    intervals an effect held it, and when it was ended and over how long it fades."""

    kind: str
    onset: float
    pace: float
    sizes: Mapping[str, float]
    holds: tuple[tuple[float, float], ...] = ()
    ended: float | None = None
    fade: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "kind": self.kind,
            "onset": self.onset,
            "pace": self.pace,
            "sizes": dict(sorted(self.sizes.items())),
        }
        if self.holds:
            out["holds"] = [list(h) for h in self.holds]
        if self.ended is not None:
            out["ended"] = self.ended
            out["fade"] = self.fade
        return out

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Episode:
        return cls(
            kind=str(data["kind"]),
            onset=float(data["onset"]),
            pace=float(data["pace"]),
            sizes={str(k): float(v) for k, v in data["sizes"].items()},
            holds=tuple((float(a), float(b)) for a, b in data.get("holds", ())),
            ended=float(data["ended"]) if data.get("ended") is not None else None,
            fade=float(data.get("fade", 0.0)),
        )

    # ------------------------------------------------------------------ its own time

    def own_seconds(self, at: float) -> float:
        """Seconds of the episode's own time by ``at``: time since onset, less time held."""
        if at <= self.onset:
            return 0.0
        held = sum(max(0.0, min(b, at) - max(a, self.onset)) for a, b in self.holds if a < at)
        return max(0.0, at - self.onset - held)

    def share(self, curve: Curve, at: float) -> float:
        """The share of its size the episode stands at, at ``at``."""
        if at <= self.onset:
            return 0.0
        if self.ended is not None and at > self.ended:
            peak = curve.share(self.own_seconds(self.ended) / HOUR / self.pace)
            if self.fade <= 0:
                return 0.0
            return peak * max(0.0, 1.0 - (at - self.ended) / self.fade)
        return curve.share(self.own_seconds(at) / HOUR / self.pace)

    def held_at(self, at: float) -> bool:
        return any(a <= at < b for a, b in self.holds)

    def is_over(self, curve: Curve, at: float) -> bool:
        """Whether nothing more can come of it: ended and faded, or a shape that has settled
        back to nothing."""
        if self.ended is not None:
            return at >= self.ended + self.fade
        if curve.continues or at <= self.onset:
            return False
        last_h, last_s = curve.points[-1]
        return last_s == 0.0 and self.own_seconds(at) / HOUR / self.pace >= last_h

    def knots(self, curve: Curve) -> list[float]:
        """Moments at which its contribution may change slope: everything between two of them is
        a straight line."""
        out = [self.onset]
        for a, b in self.holds:
            out += [a, b]
        if self.ended is not None:
            out += [self.ended, self.ended + self.fade]
        # Each knot of the shape falls at a real moment once its own time reaches it.
        for knot in curve.knots():
            at = self.moment_of_own(knot * HOUR * self.pace)
            if at is not None:
                out.append(at)
        return out

    def moment_of_own(self, own: float) -> float | None:
        """The moment its own time reaches ``own`` seconds, if it does (before it ends)."""
        at, left = self.onset, own
        for a, b in sorted(self.holds):
            if b <= at:
                continue
            a = max(a, at)
            if left <= a - at:
                break
            left -= a - at
            at = b
        moment = at + left
        if self.ended is not None and moment > self.ended:
            return None
        return moment


@dataclass
class State:
    """Everything about a patient's state that is stored: their episodes. Built from, and
    written back to, a plain dict on the patient, so a snapshot carries it."""

    episodes: list[Episode] = field(default_factory=list)

    @classmethod
    def of(cls, stored: Mapping[str, Any] | None) -> State:
        if not stored:
            return cls()
        return cls([Episode.from_dict(e) for e in stored.get("episodes", ())])

    def to_dict(self) -> list[dict[str, Any]]:
        return [e.to_dict() for e in self.episodes]

    def value(
        self, dimension: str, at: float, shapes: Mapping[str, Curve], kinds: Mapping[str, str]
    ) -> float:
        """The dimension at ``at``: the sum of every episode's contribution to it."""
        total = 0.0
        for episode in self.episodes:
            size = episode.sizes.get(dimension)
            if size:
                total += size * episode.share(shapes[kinds[episode.kind]], at)
        return total

    def values(
        self,
        dimensions: Iterable[str],
        at: float,
        shapes: Mapping[str, Curve],
        kinds: Mapping[str, str],
    ) -> dict[str, float]:
        return {d: self.value(d, at, shapes, kinds) for d in dimensions}


def first_reaching(
    state: State,
    dimension: str,
    level: float,
    after: float,
    shapes: Mapping[str, Curve],
    kinds: Mapping[str, str],
    horizon: float = 365 * 24 * HOUR,
) -> float | None:
    """The first moment after ``after`` at which ``dimension`` reaches ``level`` (from below),
    with nothing more done; ``None`` if it never does before ``horizon`` seconds on. Exact,
    because the dimension is a straight line between the episodes' knots."""
    end = after + horizon
    knots: set[float] = {after, end}
    for episode in state.episodes:
        if episode.sizes.get(dimension):
            knots.update(k for k in episode.knots(shapes[kinds[episode.kind]]) if after < k < end)
    moments = sorted(knots)
    value = state.value(dimension, after, shapes, kinds)
    if value >= level:
        return after
    for t0, t1 in zip(moments, moments[1:], strict=False):
        v0 = state.value(dimension, t0, shapes, kinds)
        v1 = state.value(dimension, t1, shapes, kinds)
        if v1 >= level:
            if v1 == v0:
                return t0
            return t0 + (level - v0) / (v1 - v0) * (t1 - t0)
    return None


def hold(episode: Episode, at: float, seconds: float) -> Episode:
    """The episode held from ``at`` for ``seconds``: its own time stands still meanwhile. A hold
    over one still running is lengthened, never doubled."""
    if seconds <= 0 or at < episode.onset or (episode.ended is not None and at >= episode.ended):
        return episode
    holds = list(episode.holds)
    for i, (a, b) in enumerate(holds):
        if a <= at < b:
            holds[i] = (a, max(b, at + seconds))
            return Episode(**{**episode.__dict__, "holds": tuple(holds)})
    holds.append((at, at + seconds))
    return Episode(**{**episode.__dict__, "holds": tuple(sorted(holds))})


def end(episode: Episode, at: float, fade: float) -> Episode:
    """The episode ended at ``at``: its contribution falls to nothing over ``fade`` seconds."""
    if at < episode.onset or (episode.ended is not None and episode.ended <= at):
        return episode
    holds = tuple((a, min(b, at)) for a, b in episode.holds if a < at)
    return Episode(**{**episode.__dict__, "holds": holds, "ended": at, "fade": max(0.0, fade)})


def threshold(draw: float, per_unit: float) -> float:
    """How much exposure a patient takes before an episode begins, for a hazard of ``per_unit``
    an hour (or a lapse) of exposure: an exponential threshold from one uniform draw. A patient
    with the same draw and more exposure begins sooner; with none, never."""
    if per_unit <= 0:
        return math.inf
    return -math.log(1.0 - draw) / per_unit


def sorted_kinds(kinds: Sequence[str]) -> list[str]:
    return sorted(set(kinds))


def lowest_between(
    state: State,
    dimension: str,
    t0: float,
    t1: float,
    shapes: Mapping[str, Curve],
    kinds: Mapping[str, str],
) -> tuple[float, float]:
    """The lowest the dimension stands between ``t0`` and ``t1``, and the first moment it does:
    a straight line between knots has its lowest at one of them."""
    knots: set[float] = {t0, t1}
    for episode in state.episodes:
        if episode.sizes.get(dimension):
            knots.update(k for k in episode.knots(shapes[kinds[episode.kind]]) if t0 < k < t1)
    best = (math.inf, t0)
    for at in sorted(knots):
        value = state.value(dimension, at, shapes, kinds)
        if value < best[0]:
            best = (value, at)
    return best


# =========================================================================== the world's side

E_ONSET = "state.onset"
E_CONSEQUENCE = "state.consequence"


class States:
    """A patient's hidden state in a running world (part 5, H89 and H92): episodes drawn at
    arrival or begun by exposure, effects of steps, and consequences of a dimension left high.
    Everything here is off unless the population names a clinical model."""

    def __init__(self, world: Any) -> None:
        self.world = world
        model = world.population.clinical if world.population is not None else None
        self.model = model
        self.shapes: dict[str, Curve] = {}
        self.kinds: dict[str, str] = {}
        self.by_kind: dict[str, Any] = {}
        if model is not None:
            self.shapes = {
                s.shape: Curve(tuple((float(h), float(v)) for h, v in s.points), s.continues)
                for s in model.shapes
            }
            self.kinds = {k.episode: k.shape for k in model.episodes}
            self.by_kind = {k.episode: k for k in model.episodes}
        for kind, handler in ((E_ONSET, self._on_onset), (E_CONSEQUENCE, self._on_consequence)):
            world.clock.register_handler(kind, handler)

    @property
    def on(self) -> bool:
        return self.model is not None

    # ------------------------------------------------------------------- reading it

    def state_of(self, patient: Any) -> State:
        return State.of(patient.clinical)

    def value(self, patient: Any, dimension: str, at: float | None = None) -> float:
        when = self.world.clock.now if at is None else at
        return self.state_of(patient).value(dimension, when, self.shapes, self.kinds)

    def values(self, patient: Any, at: float | None = None) -> dict[str, float]:
        if self.model is None:
            return {}
        when = self.world.clock.now if at is None else at
        state = self.state_of(patient)
        return state.values(self.model.dimensions, when, self.shapes, self.kinds)

    def background(self, patient: Any) -> tuple[str, ...]:
        return tuple(patient.clinical.get("background", ()))

    def active(self, patient: Any, at: float | None = None) -> list[str]:
        """The kinds of episode in progress at a moment: begun and not yet over."""
        when = self.world.clock.now if at is None else at
        return [
            e.kind
            for e in self.state_of(patient).episodes
            if e.onset <= when and not e.is_over(self.shapes[self.kinds[e.kind]], when)
        ]

    # -------------------------------------------------------------- how they begin

    def arrived(self, patient_id: str, journey: str) -> None:
        """At arrival: which episodes this patient will have from what they came with, and from
        when. Each is a draw named by patient and kind."""
        if self.model is None:
            return
        w = self.world
        patient = w.truth.require(Patient, patient_id)
        if self.model.backgrounds is not None and not patient.returned:
            self._draw_background(patient, journey)
            patient = w.truth.require(Patient, patient_id)
        pending = dict(patient.clinical.get("pending", {}))
        for kind in self.model.episodes:
            if kind.begins != "arrival" or (kind.journeys and journey not in kind.journeys):
                continue
            if not self._may_have(patient, kind):
                continue
            assert kind.chance is not None and kind.onset is not None
            chance = w.params.number(
                kind.chance[6:], "state", patient_id, kind.episode, "chance", key=journey
            )
            chance *= self._multiplier(patient, kind)
            if w.rng.uniform("state", patient_id, kind.episode, "begins") >= chance:
                continue
            after = w.params.duration(
                kind.onset[6:], "state", patient_id, kind.episode, "onset", key=journey
            )
            at = w.clock.now + after
            pending[kind.episode] = at
            w.clock.schedule_event(
                after, E_ONSET, {"patient": patient_id, "kind": kind.episode, "at": at}
            )
        if pending:
            self._store(patient, pending=pending)

    def _keyed_table(self, ref: str | None, key: str) -> dict[str, float]:
        if ref is None:
            return {}
        params = self.world.params
        parameter = params.get(ref[6:])
        if parameter.by_key and key not in parameter.by_key and "default" not in parameter.by_key:
            return {}
        table = params.value_of(ref[6:], key).table
        return dict(table) if table else {}

    def _draw_background(self, patient: Patient, journey: str) -> None:
        """Who the patient is beyond why they came (H91): asked of the patient source once, at
        arrival, from the population's tables. Kept with their state; written to the record
        when they are registered."""
        from wardsim_plugins.interfaces import BackgroundRequest

        assert self.model is not None and self.model.backgrounds is not None
        spec = self.model.backgrounds
        mix = self._keyed_table(spec.age_mix, journey)
        bands = sorted(mix)
        classes = sorted({c for b in bands for c in self._keyed_table(spec.class_shares, b)})
        request = BackgroundRequest(
            subject=patient.id,
            journey=journey,
            age_mix=mix,
            class_shares={b: self._keyed_table(spec.class_shares, b) for b in bands},
            tilts=self._keyed_table(spec.tilts, journey),
            within={c: self._keyed_table(spec.within, c) for c in classes},
            odds=self._keyed_table(spec.odds, journey),
            forced=tuple(spec.forced.get(journey, ())),
            details={d.condition: self._keyed_table(d.details, d.condition) for d in spec.then},
        )
        found = self.world.plugins.patient_source.background(request, self.world.rng)
        have = list(found.conditions)
        for each in spec.marks:
            if each.given is not None and each.given not in have:
                continue
            share = self.world.params.fixed(each.share[6:], found.age_band)
            if self.world.rng.uniform("background", patient.id, "mark", each.mark) < share:
                have.append(each.mark)
        self._store(patient, age_band=found.age_band, background=have)
        self.world.note(
            "background",
            subject=patient.id,
            age_band=found.age_band,
            conditions=have,
        )

    def _may_have(self, patient: Any, kind: Any) -> bool:
        have = set(self.background(patient))
        if not all(b in have for b in kind.needs_background):
            return False
        if kind.needs_any_background and not have.intersection(kind.needs_any_background):
            return False
        acuity = self.world._acuity_need(patient)
        for need, values in kind.only_if.items():
            value = patient.acuity if need == acuity else patient.needs.get(need)
            if value is not None and value not in values:
                return False  # a need the patient's journey does not draw holds nothing back
        return True

    def _multiplier(self, patient: Any, kind: Any) -> float:
        w, out = self.world, 1.0
        for name in self.background(patient):
            ref = kind.more_likely_with.get(name)
            if ref is not None:
                out *= w.params.number(ref[6:], "state", patient.id, kind.episode, "with", name)
        return out

    def _store(self, patient: Any, **fields: Any) -> None:
        """Set fields of a patient's clinical state, on the patient as the truth holds them now:
        never on an older copy, whose other fields would be written back over newer ones."""
        patient = self.world.truth.get(Patient, patient.id) or patient
        clinical = dict(patient.clinical)
        for key, value in fields.items():
            if value in (None, {}, [], ()):
                clinical.pop(key, None)
            else:
                clinical[key] = value
        self.world._set(patient, clinical=clinical)

    def _on_onset(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        kind_name, at = str(payload["kind"]), float(payload["at"])
        if patient is None or patient.status != "in_care":
            return
        pending = dict(patient.clinical.get("pending", {}))
        if pending.get(kind_name) != at:
            return  # reckoned again since: a later event stands for it, or none
        pending.pop(kind_name)
        kind = self.by_kind[kind_name]
        pid = patient.id
        sizes = {
            dim: w.params.number(ref[6:], "state", pid, kind_name, "size", dim)
            for dim, ref in sorted(kind.sizes.items())
        }
        pace = (
            max(1e-6, w.params.number(kind.pace[6:], "state", pid, kind_name, "pace"))
            if kind.pace
            else 1.0
        )
        state = self.state_of(patient)
        state.episodes.append(Episode(kind_name, w.clock.now, pace, sizes))
        begun = tuple(sorted({*patient.clinical.get("begun", ()), kind_name}))
        self._store(patient, episodes=state.to_dict(), pending=pending, begun=list(begun))
        w.note(
            "episode_began",
            subject=pid,
            unit=patient.unit,
            episode=kind_name,
            begins=kind.begins,
        )
        self.reckon(pid)

    # -------------------------------------------------------------------- exposure

    def exposed(
        self, patient_id: str, exposure: str, act: str, lasts: float | None, amount: float
    ) -> None:
        """A step began, ended or added to an exposure for the patient: their exposure so far is
        brought up to now, and the moment it passes each threshold reckoned again."""
        if self.model is None or not any(
            k.begins == "exposure" and k.exposure == exposure for k in self.model.episodes
        ):
            return
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care":
            return
        now = w.clock.now
        exposures = {k: dict(v) for k, v in patient.clinical.get("exposure", {}).items()}
        mine = exposures.get(exposure, {"amount": 0.0})
        mine["amount"] = self._amount(mine, now)
        if act == "adds":
            # An occurrence added during an exposure leaves it running: the hours so far are
            # banked and it goes on from now, to the end it had.
            mine["amount"] = mine["amount"] + amount
            if mine.get("since") is not None:
                if mine.get("until") is not None and float(mine["until"]) <= now:
                    mine.pop("since")
                    mine.pop("until")
                else:
                    mine["since"] = now
        else:
            mine.pop("since", None)
            mine.pop("until", None)
            if act == "begins":
                mine["since"] = now
                if lasts is not None:
                    mine["until"] = now + lasts
        exposures[exposure] = mine
        w.note(
            "exposure",
            subject=patient_id,
            unit=patient.unit,
            exposure=exposure,
            act=act,
            amount=round(mine["amount"], 6),
        )
        self._store(patient, exposure=exposures)
        self._reckon_exposure(w.truth.require(Patient, patient_id), exposure)

    @staticmethod
    def _amount(mine: Mapping[str, float], at: float) -> float:
        """Exposure taken by ``at``: hours while exposed, plus occurrences added."""
        amount = float(mine.get("amount", 0.0))
        since = mine.get("since")
        if since is not None and at > since:
            until = mine.get("until")
            stop = at if until is None else min(at, float(until))
            amount += max(0.0, stop - float(since)) / HOUR
        return amount

    def _reckon_exposure(self, patient: Any, exposure: str) -> None:
        w = self.world
        mine = patient.clinical.get("exposure", {}).get(exposure)
        if mine is None:
            return
        pending = dict(patient.clinical.get("pending", {}))
        begun = set(patient.clinical.get("begun", ()))
        changed = False
        now = w.clock.now
        for kind in self.model.episodes if self.model else ():
            if kind.begins != "exposure" or kind.exposure != exposure or kind.episode in begun:
                continue
            if not self._may_have(patient, kind):
                continue
            assert kind.hazard is not None
            per_unit = w.params.number(kind.hazard[6:], "state", patient.id, kind.episode, "hazard")
            per_unit *= self._multiplier(patient, kind)
            need = threshold(
                w.rng.uniform("state", patient.id, kind.episode, "threshold"), per_unit
            )
            have = self._amount(mine, now)
            if have >= need:
                at = now
            elif mine.get("since") is not None:
                at = now + (need - have) * HOUR
                until = mine.get("until")
                if until is not None and at > float(until):
                    at = math.inf
            else:
                at = math.inf
            old = pending.get(kind.episode)
            if not math.isfinite(at):
                if old is not None:
                    pending.pop(kind.episode)
                    changed = True
                continue
            if old == at:
                continue
            pending[kind.episode] = at
            changed = True
            w.clock.schedule_event(
                at - now, E_ONSET, {"patient": patient.id, "kind": kind.episode, "at": at}
            )
        if changed:
            self._store(patient, pending=pending)

    # --------------------------------------------------------------------- effects

    def affected(self, patient_id: str, effects: Sequence[str], unit: str | None) -> None:
        """A step with effects finished for the patient: each episode in progress that responds
        to one is held or ended. Before onset an effect does nothing."""
        if self.model is None or not effects:
            return
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None:
            return
        now = w.clock.now
        state = self.state_of(patient)
        touched = []
        for i, episode in enumerate(state.episodes):
            kind = self.by_kind[episode.kind]
            if episode.onset > now or episode.is_over(self.shapes[kind.shape], now):
                continue
            for effect in effects:
                response = kind.responds.get(effect)
                if response is None:
                    continue
                if response.how == "hold":
                    assert response.lasts is not None
                    lasts = w.params.duration(
                        response.lasts[6:], "state", patient_id, episode.kind, "hold", effect
                    )
                    state.episodes[i] = hold(state.episodes[i], now, lasts)
                    how = "hold"
                elif self._takes(patient_id, episode, kind, response, now):
                    fades = (
                        w.params.duration(
                            response.fades[6:], "state", patient_id, episode.kind, "fade", effect
                        )
                        if response.fades
                        else 0.0
                    )
                    state.episodes[i] = end(state.episodes[i], now, fades)
                    how = "end"
                elif response.otherwise_lasts is not None:
                    lasts = w.params.duration(
                        response.otherwise_lasts[6:], "state", patient_id, episode.kind, "else"
                    )
                    state.episodes[i] = hold(state.episodes[i], now, lasts)
                    how = "hold"
                else:
                    how = "none"
                touched.append((episode.kind, effect, how, self._along(episode, kind, now)))
        if not touched:
            w.note("effect_none", subject=patient_id, unit=unit, effects=list(effects))
            return
        self._store(patient, episodes=state.to_dict())
        for kind_name, effect, how, along in touched:
            w.note(
                "effect",
                subject=patient_id,
                unit=unit,
                episode=kind_name,
                effect=effect,
                how=how,
                along=round(along, 3),
            )
        self.reckon(patient_id)

    def _along(self, episode: Episode, kind: Any, now: float) -> float:
        """How far along its shape an episode's own time has run, to its last point (0 to 1)."""
        span = self.shapes[kind.shape].points[-1][0] or 1.0
        return min(1.0, episode.own_seconds(now) / HOUR / episode.pace / span)

    def _takes(
        self, patient_id: str, episode: Episode, kind: Any, response: Any, now: float
    ) -> bool:
        """Whether an ``end`` takes: always, unless the response gives a chance, which falls
        with how far along its shape the episode's own time has run (to its last point). One
        draw for the patient and episode, so the same patient has the same luck in both arms
        and differs only in when."""
        if response.chance_at_onset is None:
            return True
        w = self.world
        at_onset = w.params.number(
            response.chance_at_onset[6:], "state", patient_id, kind.episode, "c0"
        )
        lost = (
            w.params.number(response.chance_lost[6:], "state", patient_id, kind.episode, "c1")
            if response.chance_lost
            else 0.0
        )
        along = self._along(episode, kind, now)
        # Named by the kind alone (a patient has each kind once), never by its place in the
        # patient's list, which differs between arms when an earlier episode does.
        draw = w.rng.uniform("state", patient_id, kind.episode, "takes")
        return bool(draw < at_onset - lost * along)

    # ----------------------------------------------------------------- consequences

    def reckon(self, patient_id: str) -> None:
        """When each consequence would come, if nothing more is done: the first moment its
        dimension reaches its level and stays there for its time. Reckoned again whenever the
        state changes; an event that no longer matches does nothing."""
        if self.model is None or not self.model.consequences:
            return
        w = self.world
        patient = w.truth.get(Patient, patient_id)
        if patient is None or patient.status != "in_care":
            return
        state = self.state_of(patient)
        done = set(patient.clinical.get("happened", ()))
        # Consequences that are the same event (a move to intensive care from either of two
        # dimensions, say) happen once: the first.
        assert self.model is not None
        done_is = {c.consequence_is for c in self.model.consequences if c.consequence in done}
        due = dict(patient.clinical.get("due", {}))
        now = w.clock.now
        for consequence in self.model.consequences:
            name = consequence.consequence
            if name in done or consequence.consequence_is in done_is:
                due.pop(name, None)
                continue
            after = w.params.duration(consequence.after[6:], "state", patient_id, name, "after")
            at = self._when(state, consequence.dimension, consequence.level, now, after)
            if at is None:
                due.pop(name, None)
                continue
            if due.get(name) == at:
                continue
            due[name] = at
            w.clock.schedule_event(
                at - now, E_CONSEQUENCE, {"patient": patient_id, "name": name, "at": at}
            )
        self._store(patient, due=due)

    def _when(
        self, state: State, dimension: str, level: float, now: float, after: float
    ) -> float | None:
        """When the dimension will have stood at its level for ``after``. Time already spent
        there counts: a change now alters nothing before now (an onset begins now; a hold or an
        end acts from now), so the search starts ``after`` back, and a stretch at the level that
        began then is carried on, not begun again."""
        start = max(0.0, now - after)
        for _ in range(64):
            reached = first_reaching(state, dimension, level, start, self.shapes, self.kinds)
            if reached is None:
                return None
            low, at = lowest_between(
                state, dimension, reached, reached + after, self.shapes, self.kinds
            )
            if low >= level - 1e-9:
                return max(now, reached + after)
            start = at
        return None

    def arrived_in_unit(self, patient_id: str) -> None:
        """A patient reached a unit: a consequence that fell due while they were between units
        is reckoned again, and comes at once if its state still stands."""
        if self.model is None:
            return
        patient = self.world.truth.get(Patient, patient_id)
        if patient is None or not patient.clinical.get("waiting"):
            return
        self._store(patient, waiting=None)
        self.reckon(patient_id)

    def _still_asked(self, patient: Any, consequence: Any) -> bool:
        """Whether a patient with something that limits what is asked for them (part 6) is still
        sent: one draw, named by the patient and the consequence."""
        have = set(self.background(patient))
        for name, ref in sorted(consequence.asked_with.items()):
            if name in have:
                share = self.world.params.fixed(ref[6:])
                draw = self.world.rng.uniform("state", patient.id, "asked-with", name)
                if draw >= share:
                    return False
        return True

    def _on_consequence(self, payload: dict[str, Any]) -> None:
        w = self.world
        patient = w.truth.get(Patient, str(payload["patient"]))
        name, at = str(payload["name"]), float(payload["at"])
        if patient is None or patient.status != "in_care":
            return
        due = dict(patient.clinical.get("due", {}))
        if due.get(name) != at:
            return
        due.pop(name)
        assert self.model is not None
        consequence = next(c for c in self.model.consequences if c.consequence == name)
        done = set(patient.clinical.get("happened", ()))
        if any(
            c.consequence_is == consequence.consequence_is and c.consequence in done
            for c in self.model.consequences
        ):
            self._store(patient, due=due)
            return
        if consequence.asks_for and not patient.unit:
            # Between units (taken to imaging, say): asked for when they arrive, not lost.
            waiting = sorted({*patient.clinical.get("waiting", ()), name})
            self._store(patient, due=due, waiting=waiting)
            w.note("consequence_waits", subject=patient.id, consequence=name, cause="in transit")
            return
        if consequence.asks_for and patient.unit in w.units_answering(
            consequence.asks_for, patient.id
        ):
            # Already where that service is given: nothing to move them to.
            self._store(patient, due=due, happened=sorted({*done, name}))
            w.note(
                "consequence_already_there",
                subject=patient.id,
                unit=patient.unit,
                consequence=name,
                service=consequence.asks_for,
            )
            return
        happened = sorted({*done, name})
        if consequence.asks_for and not self._still_asked(patient, consequence):
            self._store(patient, due=due, happened=happened, waiting=None)
            w.note(
                "consequence_stays",
                subject=patient.id,
                unit=patient.unit,
                consequence=name,
                service=consequence.asks_for,
            )
            for also in consequence.also_is:
                w.note(
                    also,
                    subject=patient.id,
                    unit=patient.unit,
                    consequence=name,
                    dimension=consequence.dimension,
                    level=consequence.level,
                    cause="state left at its level",
                )
            self.affected(patient.id, consequence.instead, patient.unit)
            return
        self._store(patient, due=due, happened=happened, waiting=None)
        w.note(
            consequence.consequence_is,
            subject=patient.id,
            unit=patient.unit,
            consequence=name,
            dimension=consequence.dimension,
            level=consequence.level,
            cause="state left at its level",
        )
        for also in consequence.also_is:
            w.note(
                also,
                subject=patient.id,
                unit=patient.unit,
                consequence=name,
                dimension=consequence.dimension,
                level=consequence.level,
                cause="state left at its level",
            )
        if consequence.draws:
            current = w.truth.require(Patient, patient.id)
            drawn = {
                need: w.params.duration(ref[6:], "state", patient.id, name, "draws", need)
                for need, ref in sorted(consequence.draws.items())
            }
            w._set(current, durations={**current.durations, **drawn})
        if consequence.asks_for and patient.unit:
            w.request_service(consequence.asks_for, "patient", patient.id, from_unit=patient.unit)
        elif consequence.instead and not consequence.asks_for:
            self.affected(patient.id, consequence.instead, patient.unit)
