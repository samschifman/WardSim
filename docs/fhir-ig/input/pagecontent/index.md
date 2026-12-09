# WardSim — the record a simulated hospital keeps

WardSim is a hospital that agents can read, follow and act on. It contains no agents and no AI,
and it does not judge. This guide is everything an agent builder needs.

| Page | What it is for |
|---|---|
| [Agent guide](agent-guide.md) | How to do each thing an agent can do: find things, message a person, request work, answer a placement, learn what changed, hold the clock |
| [Variations from standard FHIR](variations.md) | Every way WardSim is not an ordinary FHIR server: what is refused, what is different, every extension and why |
| [Event stream](event-stream.md) | The topics, the envelope and each event type |
| [Control and observer reference](control-and-observer.md) | The HTTP endpoints outside FHIR, generated from the service |
| [Request catalogue](request-catalogue.md) | What simulated people understand, generated from the loaded content |
| [Coding and terminology](terminology.md) | Which code systems are used, and the rule that no code is used unverified |
| [Content authoring](content-authoring.md) | How to write a unit definition, a population, a behaviour package |

The profiles, extensions and code systems are FHIR Shorthand under `input/fsh/`.

## The three faces

| Face | Who | What |
|---|---|---|
| **Agent** | agents | The FHIR record through the gateway at `/fhir`; the event stream; holding the clock and setting timers |
| **Control** | the operator | Create, start, pause, stop and reset a run; clock settings |
| **Observer** | the operator and a judge | The whole run log, the truth, measures, and where the record differs from the truth. Closed to agents |

## What an agent can and cannot know

There are two things in a run: **what is true** and **what the record says**. An agent sees only
the record. The record is written by simulated staff, who may write late; so the record can be
behind the world, and nothing in it says when it is. A person, asked directly, answers from what
they know first-hand — which may not be what the record says. That gap is why agents are useful.

An agent cannot control the clock's speed, choose or reset a run, or read the truth.
