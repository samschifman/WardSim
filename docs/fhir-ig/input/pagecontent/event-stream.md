# Event stream

One stream, in one order: every change to the record, and every timer that fires. It carries
only what an agent may observe. The truth is never on it.

## How to follow it

| Way | Address | Notes |
|---|---|---|
| Server-sent events | `GET /api/stream` | Each SSE event's name is the event `type`, its id is the event `id`, and its data is the JSON envelope below |
| Resuming | `GET /api/stream` with `Last-Event-ID: evt-<run>-<sequence>` | Every stored event of the run after that one, then the live ones: nothing missed, nothing twice (part 4) |
| Narrowed | `GET /api/stream?subject=wardsim.event.encounter.created.>` | Only events under that subject pattern. On a trial stack, also what the clock waits after (part 4, H79) |
| NATS (JetStream) | subjects under `wardsim.event.>`, stream `WARDSIM_EVENTS` | Stored, so a client that connects late or reconnects can catch up from a sequence number. Subscribe to these and nothing else: the rest of the broker is the simulator's own traffic, and reading it would let an agent see past the record |

The stream takes an identity like every other call. The stored stream is emptied when a run is
made, so it never holds the last run's events. In a trial, a stream opened by an attachment's
agent names its run (`X-WardSim-Run`) and is closed when that run ends.

## Subjects

| Subject | When |
|---|---|
| `wardsim.event.record.<ResourceType>.created.<unit>` | A resource appears in the record |
| `wardsim.event.record.<ResourceType>.updated.<unit>` | A resource in the record changes |
| `wardsim.event.record.<ResourceType>.deleted._` | A resource is deleted from the record (by an agent: the simulator deletes nothing) |
| `wardsim.event.timer.<topic>` | A timer set on `<topic>` fires |

`<unit>` is the unit the resource belongs to, or `_` if it belongs to none. So
`wardsim.event.record.Encounter.*.ed-1` is every change to an encounter in unit `ed-1`, and
`wardsim.event.record.Communication.created.>` is every new message, including replies to yours.

**How the unit is found** — from the record, never from anything the record does not say:

1. A resource that names a place of its own (`location`, as a place, a unit, or an encounter's
   list of places; a `Location`'s `partOf`) is filed under that place's unit.
2. One that names no place — an `Observation`, a `Task`, a `DocumentReference`, a `Condition`,
   a `Communication` about a patient — is filed by its **encounter** (`encounter`, or
   `context.encounter`) when that names a place, and otherwise by its **patient** (`subject`, or
   a `Task`'s `for`): the unit of the patient's newest `Encounter` in progress that names a place
   (0.10.1; before, these were all under `_`).
3. Anything else — no place, no encounter with one, no patient with a stay in progress, a `Task`
   for a member of staff — is under `_`, as are deletions.

The record can be behind the world, and the subject is no wiser: a patient's observation is filed
where the record says they lie. Your own writes are filed the same way, so a system following one
ward sees its own echo there. A follower of `>` or `*` in the unit's place sees every event as
before; a follower of `_` no longer sees a patient's observations, tasks and notes. In a trial,
the clock waits only on the subjects an attached system follows (`follows`, in its attachment),
so following one ward costs less of the clock than following all.

## The envelope

CloudEvents 1.0, structured JSON.

| Field | Meaning |
|---|---|
| `specversion` | `1.0` |
| `id` | Unique to the event |
| `source` | The run that produced it |
| `type` | `org.wardsim.record.created`, `org.wardsim.record.updated`, `org.wardsim.record.deleted` or `org.wardsim.timer.fired` |
| `subject` | The subject above |
| `time` | **Simulated** time, ISO 8601 |
| `walltime` | Wall-clock time, ISO 8601 |
| `runid` | The run |
| `sequence` | The event's place in the run's one order, as a string |
| `traceparent` | W3C trace context, if the change came from a request that carried one |
| `causedby` | If the change follows from an agent's write: the id the gateway gave that write (H37). Every event a write causes at once carries it — the record of the write itself, and whatever the world does about it then — so an agent system can tell its own echo from a new event |
| `datacontenttype` | `application/fhir+json` |
| `data` | For a record event: the whole resource as it now is; for a deletion, only its `resourceType` and `id`. For a timer: its `topic`, who set it, and the simulated time |

## Order, and the clock

Events are published in `sequence` order. Everything that happens at one simulated instant is
written to the record, and announced, before the clock moves on. After announcing, the clock
waits a moment for agents to say they have started work (see *Hold the clock* in the
[agent guide](agent-guide.md)); if nobody does, it carries on.

## What is not on it

Anything that is true but not in the record. The run log, with the truth in it, is on the
observer face, which is closed to agents.
