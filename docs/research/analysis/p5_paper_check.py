# SPDX-License-Identifier: Apache-2.0
"""Part 5, H88: can scenario 1 pass WardLab's tests, on the researched numbers alone?

A paper check, not the simulator: a small ward-level Monte Carlo written straight from the
register rows of `docs/research/findings/L/` (each number names its row; *Assumed* where no
source was found), run before any of the engine is used for it. It compares five ways of calling
the response team — the hospital's own practice (baseline), "call at the first score of 5 or
more", "call for everyone on admission", a reader of the truth, and nothing at all — on time from
first sign to response, harm, needless calls and the team's load.

    uv run python docs/research/analysis/p5_paper_check.py

Prints a markdown table; `L8-model.md` quotes it. Seeded; no dataset is read.
"""

from __future__ import annotations

import heapq
import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Any

H = 1.0  # hours are the unit throughout

P: dict[str, Any] = {
    # Ward and stay (the reference hospital: about 150 ward beds; Assumed 4-day mean stay)
    "beds": 150,
    "stay_days_mean": 4.0,  # Assumed, close to the US mean stay of ~4.5 days (register)
    "days": 120,
    # Serious episodes: those that would need intensive care if nothing were done. Not sourced
    # directly: solved for so that the baseline's unplanned moves to intensive care come to
    # p5_unplanned_icu_per_1000_admissions (45). See calibrate().
    "p_serious": 0.06,
    # p5_event_no_prodrome_share: 0.35 show no warning in vital signs
    "p_sudden": 0.35,
    # p5_prodrome_duration_hours: lognormal median 12 h, 5-95% about 3-48 h (Low)
    "prodrome_median": 12.0,
    "prodrome_sigma": math.log(48 / 12) / 1.645,
    # p5_news_lead_time_h: >=7 median 8 h before the event; >=5 at the prodrome's start (L2)
    "share_of_prodrome_ge7": 8.0 / 12.0,  # fraction of prodrome left when 7 is first reached
    # Benign rises: p5_news_ge5_admission_share 0.184 reach >=5, ~92% of them no event
    "p_benign_ge5": 0.184 - 0.045 * 0.65,
    "p_benign_ge7_given_ge5": 0.142 / 0.318,  # p5_news_ge7_encounter_share / ge5 share
    "benign_hours": (2.0, 8.0),  # Assumed: how long a benign rise stays raised
    # Observation intervals: p5_news2_min_obs_interval (0-4: 4 h, US practice; 5-6 or red: 1 h;
    # >=7: continuous, taken as half-hourly)
    "obs_low": 4.0,
    "obs_mid": 1.0,
    "obs_high": 0.5,
    # Observations late or missed (L3): p5_obs_late_share — of sets, 0.14 late by a third of
    # their interval and 0.17 by two-thirds; for the sickest (score above 5) 0.10 and 0.44.
    # p5_obs_night_completion: 0.73 of scheduled observations taken in the afternoon, 0.25
    # between 00:00 and 05:59; read as a night observation being missed (left to the next
    # interval) with 1 - 0.25/0.73, an assumption about what the figure means.
    "late_third": (0.14, 0.10),
    "late_two_thirds": (0.17, 0.44),
    "night_missed": 1 - 0.25 / 0.73,
    # Calling at >=7, at each look: staff call more often for a patient who is truly worse than
    # for one who will settle (nurse concern). Solved for so that the baseline makes
    # p5_rrt_calls_per_1000_admissions (30) calls, p5_rrt_normal_on_arrival_share (0.37) of them
    # for a patient with nothing serious. Checked afterwards against
    # p5_criteria_met_never_called (0.69, Low) and p5_rrt_late_call_share_1h (0.30).
    "call_serious_look": 0.2,
    "call_benign_look": 0.05,
    # The ward's own doctors: p5_news2_response_by_band (5-6 or a red 3: urgent ward-based
    # response). Most unplanned moves to intensive care come this way: p5_rrt_call_outcome_mix
    # gives 0.30 of 30 calls per 1,000 (9) against 45 (p5_unplanned_icu_per_1000_admissions).
    # The chance a look at 5 or more brings a review is solved for so that, of serious episodes
    # with a warning that are responded to, 0.30 are responded to more than an hour after the
    # score first reached 5 (p5_rrt_late_call_share_1h, Medium; read as applying to any first
    # response, an assumption). Sudden episodes reach the level within minutes of onset
    # (p5_event_no_prodrome_share): nobody, not even a reader of the truth, can reach them.
    "review_look": 0.3,
    "review_delay_median": 0.75,  # Assumed: three quarters of an hour for a doctor to come
    "call_delay_median": 0.5,  # Assumed: half an hour to make a call that is made
    # Team: p5_rrt_teams_per_hospital (one, Assumed); p5_rrt_call_duration_min median 35 min
    "teams": 1,
    "attend_median": 35 / 60,
    "attend_sigma": math.log(50 / 35) / 0.674,
    # What attendance does before the event: p5_rrt_call_outcome_mix (0.55 stay on ward:
    # taken as ended; 0.30 ICU + 0.08 step-down: an arranged move, no harm). After the event
    # it is harm whatever is done (Assumed: harm is reaching the event untreated).
    "p_ended": 0.55,
    # How late is too late (Assumed; this is where harm rests). A response turns a serious
    # episode with a warning back on the ward with a chance that falls in a straight line with
    # how far along its run-up it has gone: `turn_back_at_onset` - `turn_back_loss` x share
    # (one draw per patient, the same in every strategy); otherwise it can only arrange
    # intensive care. Both solved for: the baseline's responses to serious episodes end on the
    # ward 0.29 of the time — p5_rrt_call_outcome_mix's 0.55 staying on the ward includes the
    # 0.37 of calls with nothing serious (p5_rrt_normal_on_arrival_share), so (0.55 - 0.37) /
    # 0.63 — and a late response (over an hour after the
    # record first showed 5) has p5_late_call_icu_or's 1.7 odds of intensive care.
    "turn_back_at_onset": 0.7,
    "turn_back_loss": 0.4,
    "travel": 5 / 60,  # Assumed: minutes for the team to reach a ward
}


@dataclass(order=True)
class Ev:
    t: float
    kind: str = field(compare=False)
    pid: int = field(compare=False)
    data: dict[str, Any] = field(compare=False, default_factory=dict)


def lognormal(rng: random.Random, median: float, sigma: float) -> float:
    return median * math.exp(sigma * rng.gauss(0, 1))


@dataclass
class Patient:
    pid: int
    arrive: float
    leave: float
    serious_onset: float | None = None  # first abnormal (prodrome start)
    event_at: float | None = None
    ge7_at: float | None = None
    benign: tuple[float, float, bool] | None = None  # start, end, reaches 7
    attended: float | None = None
    called_at: float | None = None
    calling: bool = False
    reviewing: bool = False
    sudden: bool = False
    harmed: bool = False
    ge5_seen: float | None = None
    first_sign: float | None = None

    def score_band(self, t: float) -> int:
        """0: below 5; 5: 5-6; 7: 7 or more (what an observation would show, roughly)."""
        band = 0
        if self.serious_onset is not None and self.attended is None and t >= self.serious_onset:
            band = 7 if self.ge7_at is not None and t >= self.ge7_at else 5
        if self.benign and self.benign[0] <= t < self.benign[1]:
            band = max(band, 7 if self.benign[2] else 5)
        return band


def turned_back(pt: Patient, t: float, seed: int) -> bool:
    """Whether a response at ``t`` turns the episode back on the ward: only before the point
    along its run-up drawn for this patient (the same in every strategy)."""
    if pt.sudden or pt.serious_onset is None or pt.event_at is None:
        return False
    share = (t - pt.serious_onset) / (pt.event_at - pt.serious_onset)
    chance = P["turn_back_at_onset"] - P["turn_back_loss"] * share
    return bool(random.Random(f"{seed}/{pt.pid}/turn").random() < chance)


def simulate(strategy: str, seed: int) -> dict[str, float]:
    rng = random.Random(seed)
    p = P
    los = p["stay_days_mean"] * 24
    arrivals_per_hour = p["beds"] / los
    horizon = p["days"] * 24
    patients: list[Patient] = []
    t = 0.0
    while t < horizon:
        t += rng.expovariate(arrivals_per_hour)
        stay = rng.expovariate(1 / los) + 6
        pt = Patient(len(patients), t, t + stay)
        luck = random.Random(f"{seed}/{pt.pid}")  # the same patient's luck in every strategy
        if luck.random() < p["p_serious"]:
            onset = pt.arrive + luck.uniform(0, stay * 0.8)
            if luck.random() < p["p_sudden"]:
                pt.serious_onset, pt.event_at = onset, onset + 0.05
                pt.sudden = True
                pt.ge7_at = onset
            else:
                d = lognormal(luck, p["prodrome_median"], p["prodrome_sigma"])
                pt.serious_onset, pt.event_at = onset, onset + d
                pt.ge7_at = onset + d * (1 - p["share_of_prodrome_ge7"])
            pt.leave = max(pt.leave, pt.event_at + 1)
        if luck.random() < p["p_benign_ge5"]:
            s = pt.arrive + luck.uniform(0, stay * 0.8)
            pt.benign = (
                s,
                s + luck.uniform(*p["benign_hours"]),
                luck.random() < p["p_benign_ge7_given_ge5"],
            )
        patients.append(pt)

    events: list[Ev] = []
    for pt in patients:
        heapq.heappush(events, Ev(pt.arrive + rng.uniform(0, p["obs_low"]), "obs", pt.pid))
        if pt.event_at is not None:
            heapq.heappush(events, Ev(pt.event_at, "event", pt.pid))
        if strategy == "everyone":
            heapq.heappush(events, Ev(pt.arrive + 0.1, "call", pt.pid))
        if strategy == "truth" and pt.serious_onset is not None:
            heapq.heappush(events, Ev(pt.serious_onset, "call", pt.pid))
    team_free = [0.0] * p["teams"]
    calls = needless = harm = arranged = ended = reviews = 0
    busy = 0.0
    waits: list[float] = []
    late: list[bool] = []
    outcome: list[tuple[bool, bool]] = []
    to_response: list[float] = []
    while events:
        ev = heapq.heappop(events)
        if ev.t > horizon:
            break
        pt = patients[ev.pid]
        if ev.t > pt.leave:
            continue
        if ev.kind == "obs":
            band = pt.score_band(ev.t)
            if (
                band
                and pt.first_sign is None
                and pt.serious_onset is not None
                and ev.t >= pt.serious_onset
            ):
                pt.first_sign = ev.t
            if (
                band >= 5
                and pt.ge5_seen is None
                and pt.serious_onset is not None
                and (ev.t >= pt.serious_onset)
            ):
                pt.ge5_seen = ev.t
            interval = {0: p["obs_low"], 5: p["obs_mid"], 7: p["obs_high"]}[band]
            sick = 1 if band >= 5 else 0
            draw = rng.random()
            if draw < p["late_two_thirds"][sick]:
                interval *= 5 / 3
            elif draw < p["late_two_thirds"][sick] + p["late_third"][sick]:
                interval *= 4 / 3
            nxt = ev.t + interval
            while nxt % 24 < 6 and rng.random() < p["night_missed"]:
                nxt += interval
            heapq.heappush(events, Ev(nxt, "obs", ev.pid))
            if band >= 5 and strategy != "none" and not pt.reviewing and pt.attended is None:
                if rng.random() < p["review_look"]:
                    pt.reviewing = True
                    delay = lognormal(rng, p["review_delay_median"], 0.5)
                    heapq.heappush(events, Ev(ev.t + delay, "review", ev.pid))
            want = (strategy == "baseline" and band >= 7) or (strategy == "first5" and band >= 5)
            if want and not pt.calling and pt.attended is None:
                serious_now = pt.serious_onset is not None and ev.t >= pt.serious_onset
                share = p["call_serious_look"] if serious_now else p["call_benign_look"]
                if strategy == "baseline" and rng.random() >= share:
                    continue
                delay = (
                    lognormal(rng, p["call_delay_median"], 0.5) if strategy == "baseline" else 0.05
                )
                pt.calling = True
                heapq.heappush(events, Ev(ev.t + delay, "call", ev.pid))
        elif ev.kind == "call":
            if pt.attended is not None and strategy != "everyone":
                continue
            i = min(range(len(team_free)), key=lambda k: team_free[k])
            if team_free[i] > ev.t:  # the team is busy: the call waits its turn
                heapq.heappush(
                    events, Ev(team_free[i], "call", ev.pid, {"since": ev.data.get("since", ev.t)})
                )
                continue
            calls += 1
            pt.called_at = ev.t
            start = ev.t + p["travel"]
            dur = lognormal(rng, p["attend_median"], p["attend_sigma"])
            team_free[i] = start + dur
            busy += dur
            waits.append(start - ev.data.get("since", ev.t))
            heapq.heappush(events, Ev(start, "attend", ev.pid))
        elif ev.kind == "review":
            pt.reviewing = False
            if (
                pt.serious_onset is not None
                and pt.serious_onset <= ev.t
                and pt.attended is None
                and (pt.event_at is not None and ev.t < pt.event_at)
            ):
                pt.attended = ev.t
                reviews += 1
                to_response.append(ev.t - pt.serious_onset)
                if not pt.sudden and pt.ge5_seen is not None:
                    late.append(ev.t - pt.ge5_seen > 1.0)
                ok = turned_back(pt, ev.t, seed)
                ended += ok
                arranged += not ok
                outcome.append((pt.ge5_seen is not None and ev.t - pt.ge5_seen > 1.0, ok))
                pt.event_at = None
        elif ev.kind == "attend":
            pt.calling = False
            active = (
                pt.serious_onset is not None
                and pt.serious_onset <= ev.t
                and (pt.event_at is not None and ev.t < pt.event_at)
                and pt.attended is None
            )
            if active and pt.serious_onset is not None:
                pt.attended = ev.t
                to_response.append(ev.t - pt.serious_onset)
                if not pt.sudden and pt.ge5_seen is not None:
                    late.append(ev.t - pt.ge5_seen > 1.0)
                ok = turned_back(pt, ev.t, seed)
                ended += ok
                arranged += not ok  # an unplanned move to intensive care, arranged in time
                outcome.append((pt.ge5_seen is not None and ev.t - pt.ge5_seen > 1.0, ok))
                pt.event_at = None  # taken in hand before the event
            elif pt.attended is None and not pt.harmed:
                needless += 1
        elif ev.kind == "event":
            if pt.event_at is not None and ev.t >= pt.event_at:
                harm += 1  # reached the level that needs intensive care with no response
                pt.event_at = None
                pt.harmed = True
    serious = sum(1 for x in patients if x.serious_onset is not None and x.serious_onset < horizon)
    admissions = len(patients)
    return {
        "admissions": admissions,
        "serious": serious,
        "harm_per_1000": 1000 * harm / admissions,
        "icu_per_1000": 1000 * (harm + arranged) / admissions,
        "calls_per_1000": 1000 * calls / admissions,
        "harm_share": harm / max(1, serious),
        "late_share": sum(late) / max(1, len(late)),
        "ended_share": ended / max(1, ended + arranged),
        "late_icu_or": _odds_ratio(outcome),
        "warned_harm_per_1000": 1000
        * sum(
            1
            for x in patients
            if x.serious_onset is not None
            and not x.sudden
            and x.attended is None
            and x.serious_onset < horizon
        )
        / admissions,
        "calls_per_day": calls / p["days"],
        "needless_share": needless / max(1, calls),
        "team_util": busy / (horizon * p["teams"]),
        "wait_median_min": 60 * statistics.median(waits) if waits else float("nan"),
        "wait_p90_min": 60 * sorted(waits)[int(0.9 * len(waits))] if waits else float("nan"),
        "sign_to_response_h": statistics.median(to_response) if to_response else float("nan"),
    }


def _odds_ratio(outcome: list[tuple[bool, bool]]) -> float:
    """Odds of intensive care when the response came late against when it did not."""
    a = sum(1 for late, ok in outcome if late and not ok) + 0.5
    b = sum(1 for late, ok in outcome if late and ok) + 0.5
    c = sum(1 for late, ok in outcome if not late and not ok) + 0.5
    d = sum(1 for late, ok in outcome if not late and ok) + 0.5
    return (a / b) / (c / d)


STRATEGIES = {
    "none": "no calls at all",
    "baseline": "the hospital's practice: call at 7, sometimes late or missed",
    "first5": "call at the first score of 5 or more",
    "everyone": "call for everyone on admission",
    "truth": "a reader of the truth: call at the onset of a serious episode",
}


def calibrate(seeds: range) -> None:
    """Solve the three unsourced numbers so the baseline lands on three sourced figures."""
    target = {
        "icu_per_1000": 45.0,
        "calls_per_1000": 30.0,
        "needless_share": 0.37,
        "late_share": 0.30,
        "ended_share": 0.29,
        "late_icu_or": 1.7,
    }
    for _ in range(12):
        runs = [simulate("baseline", s) for s in seeds]
        got = {k: statistics.mean(r[k] for r in runs) for k in target}
        P["p_serious"] *= (target["icu_per_1000"] / max(got["icu_per_1000"], 1e-6)) ** 0.8
        serious_calls = got["calls_per_1000"] * (1 - got["needless_share"])
        benign_calls = got["calls_per_1000"] * got["needless_share"]
        want_serious = target["calls_per_1000"] * (1 - target["needless_share"])
        want_benign = target["calls_per_1000"] * target["needless_share"]
        P["call_serious_look"] = min(
            0.95, P["call_serious_look"] * (want_serious / max(serious_calls, 1e-6)) ** 0.8
        )
        P["turn_back_at_onset"] = min(
            1.0,
            P["turn_back_at_onset"]
            * (target["ended_share"] / max(got["ended_share"], 1e-6)) ** 0.8,
        )
        P["turn_back_loss"] = max(
            0.0,
            P["turn_back_loss"] * (target["late_icu_or"] / max(got["late_icu_or"], 1e-6)) ** 0.8,
        )
        P["review_look"] = min(
            0.95, P["review_look"] * (got["late_share"] / target["late_share"]) ** 0.8
        )
        P["call_benign_look"] = min(
            0.95, P["call_benign_look"] * (want_benign / max(benign_calls, 1e-6)) ** 0.8
        )
    print(
        f"turn back at onset {P['turn_back_at_onset']:.3f}, lost over the run-up "
        f"{P['turn_back_loss']:.3f}; late-call odds ratio for ICU "
        f"{statistics.mean(simulate('baseline', s)['late_icu_or'] for s in seeds):.2f}"
    )
    print(
        f"calibrated: review at a look {P['review_look']:.3f}, p_serious {P['p_serious']:.4f}, "
        "call at a look, serious "
        f"{P['call_serious_look']:.3f}, settling {P['call_benign_look']:.4f}; baseline gave "
        + ", ".join(f"{k} {v:.2f}" for k, v in got.items())
        + "\n"
    )


def main() -> None:
    seeds = range(1, 11)
    calibrate(range(101, 106))
    rows = {}
    for name in STRATEGIES:
        runs = [simulate(name, s) for s in seeds]
        rows[name] = {k: statistics.mean(r[k] for r in runs) for k in runs[0]}
    print(
        "| Strategy | Unanswered until ICU level, per 1,000 | of them with a warning "
        "| Share of serious | ICU moves per 1,000 "
        "| Calls per 1,000 (a day) "
        "| Needless share | Team busy | Wait for team, median / 90th (min) "
        "| Onset to response (h) |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, r in rows.items():
        print(
            f"| {STRATEGIES[name]} | {r['harm_per_1000']:.1f} | "
            f"{r['warned_harm_per_1000']:.1f} | {r['harm_share']:.2f} | "
            f"{r['icu_per_1000']:.1f} | {r['calls_per_1000']:.0f} ({r['calls_per_day']:.1f}) | "
            f"{r['needless_share']:.2f} | {r['team_util']:.0%} | "
            f"{r['wait_median_min']:.0f} / {r['wait_p90_min']:.0f} | "
            f"{r['sign_to_response_h']:.1f} |"
        )
    print(
        f"\nadmissions per run {rows['baseline']['admissions']:.0f}, serious episodes "
        f"{rows['baseline']['serious']:.0f}, {len(seeds)} seeds of {P['days']} days"
    )


if __name__ == "__main__":
    main()
