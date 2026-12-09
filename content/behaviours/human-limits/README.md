# Behaviour package: `human-limits`

Staff as people rather than ideal workers. It binds the second implementation of the
**staff rules** plug-in and a **response** plug-in that draws from this package's own
distribution; everything else stays at its default.

| What changes | How | Parameter | Value | Register row | Confidence |
|---|---|---|---|---|---|
| **Noticing work** | A member of staff looks for new work every so often, at moments of their own, instead of knowing the instant something is ready. Work that became ready since the last look waits for the next one, so it gathers and is taken in batches | `board-check-interval` | 10 minutes | `board_check_interval` | **Assumed** |
| **Interruptions** | A background rate of interruptions, each adding a little time to the step in hand, for steps that can be interrupted | `interruptions-per-hour` | nurses 5; physicians 9; anyone else 9 | `interruptions_per_hour_nurse`, `interruptions_per_hour_physician` | Low (nurses: intensive-care nurses, one study); Medium (physicians: two emergency-department studies) |
| | | `interruption-cost` | 1 minute each | `interruption_cost` | **Assumed** |
| **Answering messages** | A reply after a time drawn from a long-tailed distribution, scaled by the person | `message-response` | median 2.4 minutes | `message_response_time` | Low (secure chat, fourteen hospitals, includes outpatient) |

Which work is taken first once it has been seen is unchanged: the ordering the unit names.

## What it is for

With [`plain`](../plain/README.md) the hospital is too good at noticing things: a free nurse takes
a ready step in the same instant. That leaves an agent nothing to add. With `human-limits` a step
sits ready until somebody next looks, which is the gap an agent that watches the record can close.

The two packages run the **same work**: the same patients arrive at the same moments needing the
same things, and the same steps exist. Only the waits differ, so the difference can be measured by
running one manifest with each:

```bash
uv run wardsim content check-run ed-two-weeks-human-limits
```

## What it does not do

- It does not make the record lag: staff here still write everything down at once and correctly.
  That is a further behaviour package (phase H24).
- Interruptions are a background rate only. Messages and pages an agent sends are answered after
  `message-response`; they do not yet interrupt the step the person is doing.
- A person keys their look to a fixed interval. Real attention is burstier.
- A behaviour package may key a parameter only by roles that every hospital it is used with
  staffs, so advanced-practice providers take the "anyone else" figure.
