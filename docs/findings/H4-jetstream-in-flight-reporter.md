# H4 — JetStream acknowledgements as a reporter of work in flight

Phase H4 of `DEVELOPMENT_PLAN_PART1.md`. Written 9 December 2026.

**The question (Choice 6).** JetStream tracks, for each consumer, the messages delivered but not
yet acknowledged. Could the engine read that count and hold the clock on it, so that an agent
system gets correct clock behaviour just by acknowledging its messages, with no explicit "work
started" and "work finished" calls?

**The verdict: not adopted for now. Decided by assumption, without the experiment.** On
9 December Sam asked that development proceed on the assumption that infrastructure behaves
acceptably rather than spending time on live measurements. The planned experiment was therefore
not run. The neutral "work started / work finished" calls (`DECISIONS.md` §3 [D], built in H3) are
the way work in flight is reported. Nothing later in the plan depends on the other answer.

## What was built anyway, because it was cheap and keeps the door open

- **JetStream is enabled** in `deploy/compose/compose.yaml` and the Helm chart. H14 needs it for the
  event stream regardless of this choice.
- **The clock has in-flight probes** (`KernelClock.add_in_flight_probe`). A probe is asked "how much
  work is in flight that you know of?" each time the clock is about to move; the clock holds while
  any probe answers above zero, and the maximum hold applies as it does to a lease. This is the
  seam an acknowledgement-based reporter would plug into. It is general: it knows nothing about
  JetStream.

## What the experiment would have had to settle, for whoever picks it up

Recorded so the question is not rediscovered from scratch. These are expectations from the
JetStream documentation, **not measurements**.

1. **Which count.** A consumer reports both messages not yet delivered and messages delivered but
   unacknowledged. The clock would need to hold on the sum, or an event published but not yet
   picked up would not hold it.
2. **A consumer that is not listening.** A durable consumer with nobody attached keeps its
   undelivered count above zero indefinitely. The clock would hold every instant until the maximum
   hold. Only consumers with an active subscriber should count.
3. **A consumer that dies mid-message.** After the acknowledgement wait the message is redelivered,
   so the count stays above zero unless redelivery is limited. The acknowledgement wait is in
   effect the lease's time-to-live, and it needs a delivery limit beside it, or the maximum hold is
   the only release.
4. **Long thinking.** An agent that thinks for longer than the acknowledgement wait must send
   "in progress" acknowledgements, which is an explicit call after all — it only has a different
   name.
5. **Cost.** One consumer-information request per instant with agents attached.

Points 2 to 4 suggest the acknowledgement route does not remove explicit calls so much as move
them, which is a further reason not to spend time on it now.

## What this changes downstream

- **H14** builds the event stream on JetStream and does **not** wire an acknowledgement probe.
- `tail_after_publish` (H2) stays on by default: it is what gives an agent the chance to report
  work after learning of an event.
- If the question is reopened, the work is one probe implementation and the test the plan names:
  an agent that only acknowledges its messages gets correct clock behaviour with no explicit calls.
