# SPDX-License-Identifier: Apache-2.0
"""The clock when something is attached (part 4, H79; plan §4.7).

**Wait only after what is followed.** A follower states the stream subjects it wakes on: in its
attachment's declaration, or as ``?subject=`` when it opens the stream. The clock starts a tail
only after an instant that published something a follower follows; with nobody following, no
tail at all. The engine learns subject patterns and nothing else.

**Which event a lease answers.** Every lease from an attachment's identity says which sequence it
answers (``after``): the event or timer that woke the work, or the latest the agent had seen. The
engine writes into the clock's log whether the clock had already left that sequence's instant
when the lease arrived: a **late lease**. "No late leases" then means no agent missed its moment.

None of this is on for a run with nothing attached: such a run is paced as it always was.
"""

from __future__ import annotations

import bisect
import threading
from collections.abc import Callable, Iterable

from wardsim_kernel import EntryKind, LogEntry, Visibility


def subject_matches(pattern: str, subject: str) -> bool:
    """A NATS subject pattern: ``*`` is one token, ``>`` the rest (one token or more)."""
    want, have = pattern.split("."), subject.split(".")
    for i, token in enumerate(want):
        if token == ">":
            return len(have) > i
        if i >= len(have) or (token != "*" and token != have[i]):
            return False
    return len(want) == len(have)


class Following:
    """Who follows which subjects, and whether the instant in hand published any of them."""

    def __init__(self, subject_of: Callable[[LogEntry], str | None]) -> None:
        self._subject_of = subject_of
        self._lock = threading.Lock()
        #: Follower (a label's declaration, or a stream) -> its patterns.
        self._followers: dict[str, tuple[str, ...]] = {}
        self._published = False
        #: How many instants published something followed, and how many published only what
        #: nobody follows: the report's evidence that filtering did what it says.
        self.followed_instants = 0
        self.unfollowed_publishes = 0
        self._last_followed: float | None = None

    def follow(self, follower: str, patterns: Iterable[str]) -> None:
        with self._lock:
            found = tuple(p for p in patterns if p)
            if found:
                self._followers[follower] = found
            else:
                self._followers.pop(follower, None)

    def unfollow(self, follower: str) -> None:
        with self._lock:
            self._followers.pop(follower, None)

    @property
    def patterns(self) -> list[str]:
        with self._lock:
            return sorted({p for ps in self._followers.values() for p in ps})

    def followed(self, subject: str) -> bool:
        with self._lock:
            patterns = [p for ps in self._followers.values() for p in ps]
        return any(subject_matches(p, subject) for p in patterns)

    def see(self, entry: LogEntry) -> None:
        if entry.visibility is not Visibility.OBSERVABLE:
            return
        subject = self._subject_of(entry)
        if subject is None:
            return
        if self.followed(subject):
            self._published = True
            # Counted once an instant, however often ``take`` is asked in it (code review).
            if self._last_followed != entry.sim_time:
                self._last_followed = entry.sim_time
                self.followed_instants += 1
        else:
            self.unfollowed_publishes += 1

    def take(self) -> bool:
        """Whether anything followed was published since last asked; and forget it."""
        published, self._published = self._published, False
        return published


class Instants:
    """The simulated time of each log sequence, kept compactly: where an instant begins."""

    def __init__(self) -> None:
        self._seqs: list[int] = []
        self._times: list[float] = []
        self.last_seq = 0

    def see(self, entry: LogEntry) -> None:
        if not self._times or entry.sim_time != self._times[-1]:
            self._seqs.append(entry.seq)
            self._times.append(entry.sim_time)
        self.last_seq = max(self.last_seq, entry.seq)

    def time_of(self, seq: int) -> float | None:
        if seq > self.last_seq or not self._seqs:
            return None
        i = bisect.bisect_right(self._seqs, seq) - 1
        return self._times[max(i, 0)]


def lease_entry(
    work_id: str, after: int, after_time: float, now: float, ttl: float | None
) -> dict[str, object]:
    """The clock-log entry for a lease that says which event it answers."""
    return {
        "event": "lease_answers",
        "work": work_id,
        "after": after,
        "afterSimTime": after_time,
        "late": now > after_time,
        "ttl": ttl,
    }


#: The kind of entry a late lease is written as.
LEASE_KIND = EntryKind.CLOCK
