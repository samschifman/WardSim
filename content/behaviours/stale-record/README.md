# Behaviour package: `stale-record`

[`human-limits`](../human-limits/README.md), and a record that is sometimes **behind the world**.
It extends that package and adds one thing: the second implementation of the **documentation**
plug-in, which writes what is true, correctly, but writes some of it late.

| Parameter | Value | Register row | Confidence |
|---|---|---|---|
| `record-lag-share` — the share of changes written late | 0.3 | `documentation_lag_share` | **Assumed** |
| `record-lag` — how late | a median of 15 minutes, long-tailed | `documentation_lag` | **Assumed** |

Neither has a source: the register holds how long clinicians spend charting, not how promptly an
entry follows the event. Both are settings to be varied.

## What lags, and what does not

- **Changes** to things already in the record may lag: a bay that has been freed still shows as
  occupied, a patient who has left still shows as present, a step that was done is not yet charted.
- **Anything new** is in the record at once: a patient who arrives, a member of staff.
- What is written late is **what was true**. Nothing false is written, and writes about the same
  thing land in the order the events happened. The record can be behind; it is never out of order.
- A **reply** from a person is theirs, not the record's: it is never late and is what they know
  first-hand. Asking the nurse and reading the board can therefore disagree.

## Level zero

Set the share to zero and the record is true at every instant — the mechanism adds nothing of
its own. In a run manifest:

```yaml
overrides:
  record-lag-share: {value: {dist: fixed, value: 0, unit: share}}
```

## Who can see the difference

An agent cannot. It reads the record, and a late entry looks exactly like a prompt one. The
operator and a judge can: the observer face has `GET /api/observer/divergence`, which lists every
place, piece of equipment, person and patient whose record differs from the truth at that moment.

## What it does not do

The other three ways a record diverges — an entry that is **wrong**, a fact that is **never
recorded**, and **local practice** that differs from what the record implies — are later work.

Staff with human limits go by the board for work that needs a place in a particular state: if the
record shows none ready, they do not set off, and the run log notes it
(`passed_over_on_record`). The emergency department's content has no such step yet — a treatment
bay has no clean or dirty state — so here the lag shows in the record and in what agents see, and
not in what staff do.
