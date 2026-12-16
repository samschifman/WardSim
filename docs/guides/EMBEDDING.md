# Embedding the viewer

The WardSim viewer can sit in a frame on another system's page — an agent system's own UI, say —
and the two can share one playhead (H57; `VIEWER_DESIGN.md` §8.2). The viewer stores nothing of the
other side's. A minimal working page is [`embed-example.html`](./embed-example.html).

## The frame

```html
<iframe src="https://wardsim.example/viewer/<runId>?embed=1&markers=https://agents.example/markers.json"></iframe>
```

| Parameter | Does |
|---|---|
| `embed=1` | Hides the header and the operator's controls. The run, its seed and the simulated time stay on a line across the top: this is one run |
| `t=<seconds>` | Opens at that simulated moment, as any viewer address does; `lens`, `view`, `sel` and `unit` likewise |
| `live=1` | Watches a run still being written |
| `markers=<url>` | A sidecar file of markers to draw, read each time the viewer opens (below). The viewer fetches it, so it must be served from the viewer's origin or with CORS allowing it |

**Who may embed it.** Only pages whose origin is on the viewer's allow-list. The UI container takes
it from its environment: `WARDSIM_EMBED_ORIGINS` (space-separated, for the
`Content-Security-Policy: frame-ancestors` header the browser enforces) and
`WARDSIM_EMBED_ORIGINS_JSON` (the same origins as JSON strings, for the viewer's own check); Helm
takes `ui.embedOrigins`. A page from any other origin gets a refusal in the frame, and the viewer
neither answers it nor obeys it. With nothing set, only the viewer's own origin may frame it.

## Messages

All by `window.postMessage`, in the vocabulary of a web video element.

**From the viewer** to the page around (and only to it), each as
`{type, version: 1, state, ...}`, where `state` is always
`{runId, simTime, seq, wallTime, rate, paused, live}` — enough to extrapolate between updates:

| `type` | When | More |
|---|---|---|
| `ready` | Once, when the run is open | `span: {simTime: [0, end], seq: [first, last]}`, `supports: ["seek", "play", "pause", "setRate", "select", "setMarkers"]` |
| `play`, `pause` | Playing starts or stops | |
| `ratechange` | The speed changes | |
| `seeking`, `seeked` | The playhead is moved, by either side | |
| `timeupdate` | Five times a second while playing | |
| `ended` | A finished run reaches its end | |
| `durationchange` | A live run has grown | |
| `selectionchange` | The viewer's user selected something | `selection`: `"patient:<id>"`, `"place:<id>"`, `"resource:<Type>/<id>"`… |
| `markerclick` | A marker was clicked | `marker`: the marker as given |

**To the viewer**, all optional; anything else is ignored, as is everything from another origin:

| `type` | Does |
|---|---|
| `seek` with `simTime` or `seq` | Moves the playhead |
| `play`, `pause` | Plays or pauses |
| `setRate` with `rate` | Simulated seconds a wall second |
| `select` with `ref` | Selects a thing: a FHIR reference (`Patient/<id>`) or a viewer selection (`patient:<id>`) |
| `setMarkers` with `markers` | Replaces the markers sent so far (the sidecar file's stay) |

## Markers

A marker is the other system's own moment, drawn on a "from outside" strip of the timeline. The
viewer understands nothing about it; clicking one sends `markerclick`, and opens `href` if there is
one — a link to that system's trace, say.

```json
{
  "markers": [
    {"id": "d-17", "simTime": 43200, "kind": "decision", "label": "Agent moved patient 412 to bay 7",
     "href": "https://traces.example/4bf92f3577b34da6"},
    {"id": "w-3", "simTime": 50400, "simTimeEnd": 54000, "kind": "window", "label": "Agent paused"}
  ]
}
```

| Field | |
|---|---|
| `id` | Required, a string |
| `simTime` | Required, simulated seconds from the start of the run |
| `simTimeEnd` | Optional: a marker that spans a stretch |
| `kind` | Optional, a word of the other system's |
| `label` | Required, what it is in a few words |
| `href` | Optional, an `http` or `https` link; anything else is dropped |

Markers from the sidecar file are read again on every open, so they survive a reload. Markers sent
by message last as long as the page.
