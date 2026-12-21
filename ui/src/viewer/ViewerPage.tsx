// SPDX-License-Identifier: Apache-2.0
/**
 * The viewer (H48): open a finished run and move through it. The picture is a pure function of
 * the playhead — the state is computed from the index at the address's moment, never kept from
 * having watched (rule 9).
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

import { Board } from "./board/Board";
import { LiveViewSource, apiFeeds } from "./data/live";
import {
  CONTRACT_VERSION,
  type Marker,
  type OutEvent,
  type PlayerState,
  type ViewerConfig,
  SUPPORTS,
  allowed,
  loadConfig,
  readMarkers,
  readMessage,
  selectionOf,
} from "./embed/contract";
import { HttpViewSource, type ViewSource } from "./data/source";
import { OperatorBar } from "./OperatorBar";
import { type Clip, clipLink, readClip } from "./clip";
import { Clock } from "./Clock";
import { recordId } from "./model/board";
import { RECORD_LENS_TYPES, recordHospitalLine, recordSays, recordUnitModels } from "./model/recordModel";
import { hospitalLine, unitModels } from "./model/units";
import { recordScoreMarks, truthScoreMarks } from "./model/scoreMarks";
import { ruleFor, shadeKey } from "./model/scores";
import type { ScoreMark } from "./look";
import { stateAtSeq, stateAtTime } from "./model/reducer";
import type { FhirResource, Layout, LogEntry, State, ViewIndex } from "./model/types";
import { VIEW_FORMAT } from "./model/types";
import { List } from "./lists/Lists";
import { ListRefresh } from "./lists/refresh";
import { Measures } from "./lists/Measures";
import { Schedule } from "./board/Schedule";
import { LISTS, type ListName } from "./lists/names";
import { DetailPanel } from "./panels/DetailPanel";
import { RecordPage } from "./records/Records";
import { LookContext } from "./look";
import { extendTrail } from "./store/address";
import { useAddress } from "./store/useAddress";
import { Timeline } from "./timeline/Timeline";
import { locations } from "./data/names";
import { Strips } from "./timeline/Strips";
import { WINDOWS, jumpKinds, loadBookmarks, nextMoment, quietSteps, saveBookmarks, skipQuiet, windowAround } from "./timeline/model";
import { SPEEDS, clockAt, formatClock } from "./timeline/clock";
import type { Series } from "./data/source";
import { TopBar } from "../layout/TopBar";
import { Missing } from "../layout/NotFound";
import { useTitle } from "../layout/useTitle";
import "./viewer.css";

/** Who embeds the viewer, if anyone: the origin of the page around its frame. ``null`` if it is
 * not framed; ``UNKNOWN`` if it is and the browser will not say by whom — which is refused, not
 * taken for allowed (U19). */
const UNKNOWN = "unknown:";
function embedder(): string | null {
  if (window.parent === window) return null;
  const ancestors = (window.location as Location & { ancestorOrigins?: DOMStringList }).ancestorOrigins;
  if (ancestors && ancestors.length) return ancestors[0];
  try {
    return document.referrer ? new URL(document.referrer).origin : UNKNOWN;
  } catch {
    return UNKNOWN;
  }
}

export function Viewer({ source }: { source: ViewSource }) {
  const [address, go] = useAddress();
  const [search] = useSearchParams();
  const embed = search.get("embed") === "1";
  const markersUrl = search.get("markers");
  // A clip's link (H58) plays its stretch once, at its speed, and stops at its end.
  const clipParam = search.get("clip");
  const rateParam = search.get("rate");
  const clip = useMemo(
    () => readClip(new URLSearchParams({ clip: clipParam ?? "", rate: rateParam ?? "" })),
    [clipParam, rateParam],
  );
  const [index, setIndex] = useState<ViewIndex | null>(null);
  const [layout, setLayout] = useState<Layout | null>(null);
  const [state, setState] = useState<State | null>(null);
  const [names, setNames] = useState<Record<string, FhirResource>>({});
  const [error, setError] = useState<string | null>(null);
  // Embedding (H57): who may embed, and the markers the page around has given.
  const [config, setConfig] = useState<ViewerConfig | null>(null);
  const [fileMarkers, setFileMarkers] = useState<Marker[]>([]);
  const [sentMarkers, setSentMarkers] = useState<Marker[]>([]);
  const outside = useMemo(() => embedder(), []);
  useEffect(() => {
    loadConfig().then(setConfig);
  }, []);
  useEffect(() => {
    if (!markersUrl) return;
    let live = true;
    fetch(markersUrl)
      .then((r) => (r.ok ? r.json() : []))
      .then((body: unknown) => live && setFileMarkers(readMarkers(body)))
      .catch(() => live && setFileMarkers([]));
    return () => {
      live = false;
    };
  }, [markersUrl]);
  const refused =
    outside != null && (outside === UNKNOWN || (config != null && !allowed(outside, config.embedOrigins, window.location.origin)));
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(() => clip?.rate ?? SPEEDS[1].perSecond);
  const [clipFrom, setClipFrom] = useState<number | null>(null);
  const [clipTo, setClipTo] = useState<number | null>(null);
  const [clipNote, setClipNote] = useState<string | null>(null);
  const [size, setSize] = useState<"tile" | "panel">("panel");
  const [recent, setRecent] = useState<LogEntry[]>([]);

  // A live run (H56) grows: its index is read again as it does, and the playhead follows the head
  // until it is pulled back; "Live" returns it.
  const [grown, setGrown] = useState(0);
  // Following the head of a live run, unless the link opened at a moment of its own (U6).
  const [following, setFollowing] = useState(() => !search.has("t"));
  const isLive = source instanceof LiveViewSource;
  useEffect(() => {
    if (!(source instanceof LiveViewSource)) return;
    let pending = false;
    return source.onChange(() => {
      if (pending) return;
      pending = true;
      setTimeout(() => {
        pending = false;
        setGrown((g) => g + 1);
      }, 250);
    });
  }, [source]);
  useEffect(() => {
    let live = true;
    Promise.all([source.index(), source.layout()])
      .then(([i, l]) => {
        if (!live) return;
        if (!i?.span || !Array.isArray(i.hours)) {
          setError("what came back is not a view index");
          return;
        }
        if (i.format !== VIEW_FORMAT) {
          // An index from before format 2 is not guessed at (U20): it is built again, from the log.
          setError(
            `its view index is format ${i.format}, and this viewer reads format ${VIEW_FORMAT}. ` +
              `Build it again with: wardsim run index <the run's bundle>`,
          );
          return;
        }
        setIndex(i);
        setLayout(l);
        setError(null); // a read that failed before and works now puts the page right (R1-13)
      })
      .catch((e: unknown) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [source, grown]);

  const end = index?.span.simEnd ?? 0;
  // Where the run begins: a run from a warm-up's snapshot begins there, not at zero (R1-8).
  const begin = index?.span.simStart ?? 0;
  // While playing, the playhead is kept here to the fraction of a second, and the address is
  // written now and then (U7, U8); stopped, the address is the playhead.
  const [playT, setPlayT] = useState<number | null>(null);
  const t = Math.max(
    begin,
    isLive && following ? end : playT != null ? Math.min(playT, end || playT) : Math.min(address.t, end || address.t),
  );
  // Any move to a moment while live — previous and next, a bookmark, a strip, "go to this
  // moment" — stops following the head; "Return to live" starts it again (U6).
  const lastAddressT = useRef(address.t);
  useEffect(() => {
    if (address.t !== lastAddressT.current && playT == null) setFollowing(false);
    lastAddressT.current = address.t;
  }, [address.t, playT]);

  // The state at the playhead, from the index. One computation at a time, the latest moment
  // asked for winning: while it plays the picture follows as fast as it can be drawn, and work
  // does not pile up behind a playhead that moves faster than a state is built (U8).
  const named = useRef(new Map<string, FhirResource>());
  const busy = useRef(false);
  const wanted = useRef<{ t: number; view: string; lens: string } | null>(null);
  const compute = useRef<() => void>(() => {});
  useEffect(() => {
    compute.current = () => {
      if (!index || busy.current || !wanted.current) return;
      const ask = wanted.current;
      wanted.current = null;
      busy.current = true;
      stateAtTime(source, index, ask.t)
        .then(async (s) => {
          const prefixes =
            ask.lens !== "truth"
              ? RECORD_LENS_TYPES
              : ask.view === "board"
                ? ["Location/"]
                : ["Location/", "Patient/", "Device/", "Practitioner/"];
          const found = await locations(source, s.record, named.current, prefixes);
          setState(s);
          setNames(found);
          setError(null);
        })
        .catch((e: unknown) => setError(String(e)))
        .finally(() => {
          busy.current = false;
          compute.current(); // the latest moment asked for meanwhile, if any
        });
    };
  });
  useEffect(() => {
    if (!index) return;
    wanted.current = { t, view: address.view, lens: address.lens };
    compute.current();
  }, [index, t, address.view, address.lens]);

  // The series and disruptions of the whole run (H53, H54), from the index.
  const [series, setSeries] = useState<Series | null>(null);
  const [disruptions, setDisruptions] = useState<LogEntry[]>([]);
  useEffect(() => {
    let live = true;
    source.series().then((s) => live && setSeries(s && Array.isArray(s.behind ?? []) ? s : null)).catch(() => undefined);
    source.disruptions().then((d) => live && setDisruptions(Array.isArray(d) ? d : [])).catch(() => undefined);
    return () => {
      live = false;
    };
    // Asked again when a live run finishes: they are written with its finished index (U5).
  }, [source, index?.live]);
  const [zoom, setZoom] = useState<number | null>(null);
  // A short window opens the timeline as one strip, leaving the board its room (V2).
  const [collapsed, setCollapsed] = useState(() => typeof window !== "undefined" && window.innerHeight < 800);
  const [skipping, setSkipping] = useState(false);
  const [jump, setJump] = useState(0);
  const [bookmarks, setBookmarks] = useState<number[]>(() => loadBookmarks(source.run));
  const kinds = useMemo(() => jumpKinds(series, disruptions), [series, disruptions]);
  const quiet = useMemo(() => quietSteps(series, disruptions), [series, disruptions]);
  // The three axes (decision 10): simulated time, sequence, and the wall clock of the entry.
  const [wall, setWall] = useState<number | null>(null);
  useEffect(() => {
    if (!state) return;
    let live = true;
    source.chunk(Math.floor(state.simTime / 3600)).then((chunk) => {
      const entry = [...chunk].reverse().find((e) => e.seq <= state.seq);
      if (live) setWall(entry?.wallTime ?? null);
    });
    return () => {
      live = false;
    };
  }, [source, state]);

  // Activity and Agents: the entries of the last two hours up to the playhead.
  const wantsRecent = address.view === "activity" || address.view === "agents";
  useEffect(() => {
    if (!index || !wantsRecent) return;
    let live = true;
    const hour = Math.floor(t / 3600);
    Promise.all([source.chunk(hour - 1), source.chunk(hour)]).then(([a, b]) => {
      if (live) setRecent([...a, ...b].filter((e) => e.simTime <= t && e.simTime > t - 7200));
    });
    return () => {
      live = false;
    };
  }, [source, index, t, wantsRecent]);

  // Playing moves the playhead, to the fraction of a second, and replaces the address now and
  // then: at most once a second, within what browsers allow (U7, U8).
  const playhead = useRef(t);
  useEffect(() => {
    if (!playing) playhead.current = t;
  }, [t, playing]);
  useEffect(() => {
    if (!playing || !index) return;
    // A timer, not animation frames: frames stop in a hidden or background page — an embedded
    // viewer's, say — and the playhead must still move by the time that has passed.
    let last = performance.now();
    let written = last;
    // A clip's end binds only while it is played from within it (U10).
    const inClip = clip != null && playhead.current < clip.end;
    const stopAt = inClip && clip ? Math.min(end, clip.end) : end;
    const timer = setInterval(() => {
      const now = performance.now();
      let next = Math.min(stopAt, playhead.current + ((now - last) / 1000) * speed);
      if (skipping && series) next = Math.min(stopAt, skipQuiet(quiet, series.step, next));
      last = now;
      playhead.current = next;
      setPlayT(next);
      if (now - written >= 1000) {
        written = now;
        go({ t: next }, { replace: true });
      }
      if (next >= stopAt) {
        clearInterval(timer);
        setPlaying(false);
      }
    }, 50);
    return () => {
      clearInterval(timer);
      // Stopped: the address says exactly where, and is the playhead again.
      go({ t: playhead.current }, { replace: true });
      setPlayT(null);
    };
  }, [playing, speed, end, index, go, skipping, series, quiet, clip]);
  // Opening a clip's link starts it playing.
  const clipStarted = useRef(false);
  useEffect(() => {
    if (!clip || !index || clipStarted.current) return;
    clipStarted.current = true;
    setPlaying(true);
  }, [clip, index]);

  // The contract's events out, to the page around only, and its messages in, from it only.
  const talk = outside != null && config != null && !refused;
  const playerState = (): PlayerState => ({
    runId: index?.run ?? source.run,
    simTime: t,
    seq: state?.seq ?? 0,
    wallTime: wall,
    rate: speed,
    paused: !playing,
    live: source instanceof LiveViewSource,
  });
  const post = (type: OutEvent, extra: Record<string, unknown> = {}) => {
    if (talk && outside) window.parent.postMessage({ type, version: CONTRACT_VERSION, state: playerState(), ...extra }, outside);
  };
  const postRef = useRef(post);
  useEffect(() => {
    postRef.current = post;
  });
  const said = useRef({ ready: false, t: -1, playing: false, speed: 0, end: 0, selection: null as string | null });
  useEffect(() => {
    // Only once the state is the playhead's, so every event carries the right sequence number.
    if (!talk || !index || !state || Math.abs(state.simTime - t) > 1e-6) return;
    const was = said.current;
    if (!was.ready) {
      was.ready = true;
      postRef.current("ready", {
        span: { simTime: [0, index.span.simEnd], seq: [index.span.firstSeq, index.span.lastSeq] },
        supports: SUPPORTS,
      });
    }
    if (playing !== was.playing) postRef.current(playing ? "play" : "pause");
    if (speed !== was.speed && was.speed !== 0) postRef.current("ratechange");
    if (index.span.simEnd !== was.end && was.end !== 0) postRef.current("durationchange");
    if (!playing && t !== was.t && was.t >= 0) postRef.current("seeked");
    if (address.selection !== was.selection && was.selection !== null) postRef.current("selectionchange", { selection: address.selection });
    if (t >= index.span.simEnd && was.t < index.span.simEnd && was.t >= 0 && !(source instanceof LiveViewSource)) postRef.current("ended");
    Object.assign(was, { t, playing, speed, end: index.span.simEnd, selection: address.selection });
  }, [talk, index, state, t, playing, speed, address.selection, source]);
  useEffect(() => {
    if (!talk || !playing) return;
    const timer = setInterval(() => postRef.current("timeupdate"), 200);
    return () => clearInterval(timer);
  }, [talk, playing]);
  useEffect(() => {
    if (!talk || !outside) return;
    const onMessage = async (event: MessageEvent) => {
      // Only the page around may drive the viewer: its origin, and its window (U19).
      if (event.origin !== outside || event.source !== window.parent) return;
      const message = readMessage(event.data);
      if (!message || !index) return;
      if (message.type === "seek") {
        let to = message.simTime;
        if (to == null && message.seq != null) {
          const at = await stateAtSeq(source, index, message.seq);
          to = at.simTime;
        }
        if (to != null) {
          postRef.current("seeking");
          setFollowing(false);
          go({ t: Math.max(index.span.simStart ?? 0, Math.min(index.span.simEnd, to)) });
        }
      } else if (message.type === "play") setPlaying(true);
      else if (message.type === "pause") setPlaying(false);
      else if (message.type === "setRate") setSpeed(message.rate);
      else if (message.type === "select") go({ selection: selectionOf(message.ref), trail: [] });
      else if (message.type === "setMarkers") setSentMarkers(message.markers);
    };
    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, [talk, outside, index, source, go]);
  const markers = useMemo(() => [...fileMarkers, ...sentMarkers], [fileMarkers, sentMarkers]);

  const nowMs = index ? clockAt(index.start, t)?.getTime() ?? null : null;
  const units = useMemo(() => {
    if (!layout || !state) return [];
    // Under the Record lens the board is drawn from the record alone (H53).
    if (address.lens === "record") return recordUnitModels(layout, names, nowMs);
    const models = unitModels(layout, state.truth, names, t);
    if (address.lens !== "difference") return models;
    const says = recordSays(names);
    return models.map((u) => ({
      ...u,
      kinds: u.kinds.map((k) => ({
        ...k,
        places: k.places.map((c) => {
          const expected = c.status === "held" ? "O" : c.staffed ? "U" : "C";
          const said = says.get(recordId(c.id)) ?? "nothing";
          return said === expected ? c : { ...c, says: said };
        }),
      })),
    }));
  }, [layout, state, names, t, address.lens, nowMs]);
  const line = useMemo(
    () => (state ? (address.lens === "record" ? recordHospitalLine(names, nowMs) : hospitalLine(state.truth, t)) : null),
    [state, t, address.lens, names, nowMs],
  );
  // A patient's latest score on their disc, by their ward's own rule (31.1): the truth's, or the
  // record's under the Record lens.
  const [recordMarks, setRecordMarks] = useState<Map<string, ScoreMark>>(new Map());
  useEffect(() => {
    if (!state || address.lens !== "record" || !layout?.scores?.length) return;
    let live = true;
    recordScoreMarks(source, layout, state.record, named.current).then((m) => live && setRecordMarks(m)).catch(() => undefined);
    return () => {
      live = false;
    };
  }, [source, layout, state, address.lens]);
  const scoreMarks = useMemo(
    () => (address.lens === "record" ? recordMarks : state ? truthScoreMarks(layout, state.truth) : new Map<string, ScoreMark>()),
    [address.lens, recordMarks, state, layout],
  );
  // The legend's words for the marks: the rule's own totals where every ward shares one.
  const scoreRule = layout?.calls?.length ? ruleFor(layout, layout.calls[0].score) : null;
  const scoreKey = scoreRule
    ? shadeKey(scoreRule)
    : layout?.calls?.length
      ? [
          { shade: "score-review" as const, words: "at or past the total at which their ward asks for a review" },
          { shade: "score-call" as const, words: "at or past the total at which their ward calls the team" },
        ]
      : [];
  const differing = units.reduce((n, u) => n + u.kinds.reduce((m, k) => m + k.places.filter((c) => c.says).length, 0), 0);
  // Under the Record lens a thing is selected as its record resource.
  const asRecord = (selection: string): string => {
    if (address.lens !== "record") return selection;
    const at = selection.indexOf(":");
    const id = selection.slice(at + 1);
    return /^[A-Z][A-Za-z]+\//.test(id) ? `resource:${id}` : selection;
  };

  useTitle(embed ? null : index?.run ?? source.run);
  if (refused) {
    return <div className="viewer-message" role="alert">This page may not embed the WardSim viewer: {outside} is not on its list of origins.</div>;
  }
  if (error) {
    const absent = /\b404\b/.test(error);
    const again = (
        <button
          type="button"
          onClick={() => {
            // Read again (R1-13): the source keeps no failed read, so this asks afresh.
            setError(null);
            setGrown((g) => g + 1);
            if (index) {
              wanted.current = { t, view: address.view, lens: address.lens };
              compute.current();
            }
          }}
        >
          Try again
        </button>
    );
    // A run that is not there says so in plain words, and leads to the run list (N8).
    return (
      <div className={`viewer viewer-page${embed ? " viewer-embed" : ""}`}>
        {embed ? null : <TopBar />}
        <main className="viewer-stage">
          {absent ? (
            <Missing title={<>There is no run <span className="viewer-muted">{source.run}</span> here</>} detail="It may have been removed, or the address may be mistyped.">{again}</Missing>
          ) : (
            <Missing title="This run could not be opened" detail={error}>{again}</Missing>
          )}
        </main>
      </div>
    );
  }
  if (!index) return <div className="viewer-message">Opening the run…</div>;

  return (
    <LookContext.Provider
      value={{
        selection: address.selection,
        acuityValues: layout?.acuityValues ?? [],
        acuityWord: layout?.acuity ?? null,
        lens: address.lens,
        scores: scoreMarks,
        scoreKey,
      }}
    >
    <div className={`viewer${embed ? " viewer-embed" : ""}`}>
      {embed ? (
        <div className="viewer-embed-line">
          run {index.run}{index.seed != null ? ` · seed ${index.seed}` : ""} · one run of this scenario · <span aria-label="Simulated time">{formatClock(index.start, t)}</span>
        </div>
      ) : null}
      {embed ? null : (
      <TopBar
        trail={
          <>
            run <b>{index.run}</b>
            {index.seed != null ? <> · <span className="viewer-run-seed">seed {index.seed}</span></> : ""} · <em className="viewer-one-run">one run of this scenario</em>
            {isLive ? (
              <>
                {" "}
                <button type="button" className="viewer-live" aria-pressed={following} onClick={() => setFollowing(true)} title="Follow the run as it is written">
                  {following ? "● live" : "Return to live"}
                </button>
              </>
            ) : null}
          </>
        }
        clock={<Clock text={formatClock(index.start, t)} />}
      >
        <span className="viewer-seg">
        <span className="viewer-seg-label" aria-hidden="true">View</span>
        <span role="group" aria-label="View">
          <button type="button" aria-pressed={!address.record && address.view === "board"} onClick={() => go({ view: "board", record: null })}>Board</button>
          {LISTS.map((l) => (
            <button key={l.name} type="button" aria-pressed={!address.record && address.view === l.name} onClick={() => go({ view: l.name, record: null })}>{l.label}</button>
          ))}
          <button type="button" aria-pressed={!address.record && address.view === "measures"} onClick={() => go({ view: "measures", record: null })}>Measures</button>
        </span>
        </span>
        <span className="viewer-seg">
        <span className="viewer-seg-label" aria-hidden="true">Lens</span>
        <span role="group" aria-label="Lens">
          {(["truth", "record", "difference"] as const).map((l) => (
            <button key={l} type="button" aria-pressed={address.lens === l} onClick={() => go({ lens: l })}>
              {l === "truth" ? "Truth" : l === "record" ? "Record" : "Where they differ"}
            </button>
          ))}
        </span>
        </span>
        <span className="viewer-seg">
        <span className="viewer-seg-label" aria-hidden="true">Size</span>
        <span role="group" aria-label="Size">
          {(["tile", "panel"] as const).map((s) => (
            <button key={s} type="button" aria-pressed={size === s} onClick={() => setSize(s)}>
              {s === "tile" ? "Tiles" : "Panels"}
            </button>
          ))}
        </span>
        </span>
      </TopBar>
      )}
      {isLive && !embed ? <OperatorBar run={source.run} start={false} /> : null}
      <main className="viewer-stage">
        {address.lens !== "truth" ? (
          <div className="viewer-lens-line" role="note">
            {address.lens === "record"
              ? "Record lens: only what the record holds — what an agent can read."
              : `Where they differ: the truth, with ${differing} place${differing === 1 ? "" : "s"} marked where the record says otherwise.`}
          </div>
        ) : null}
        {address.record && state ? (
          <RecordPage
            record={address.record}
            ctx={{
              source,
              index,
              layout,
              state,
              t,
              lens: address.lens,
              // A pick on the record page grows the trail from whose record it is (V5).
              select: (selection) =>
                go({
                  selection,
                  trail:
                    address.selection && address.selection !== address.record && address.trail[0] === address.record
                      ? extendTrail(address.trail, address.selection)
                      : [address.record!],
                }),
              seek: (to) => go({ t: to }),
              back: {
                label: `Back to the ${address.view === "board" ? "board" : LISTS.find((l) => l.name === address.view)?.label ?? address.view}`,
                go: () => go({ record: null }),
              },
            }}
          />
        ) : address.view === "measures" ? (
          <Measures source={source} run={index.run} seed={index.seed} />
        ) : address.view !== "board" && state ? (
          <ListRefresh.Provider value={isLive && following ? 10000 : null}>
          <List
            name={address.view as ListName}
            data={{ state, layout, start: index.start, t, record: names, recent, playing: playing || (isLive && following) /* holds still while live too (U18) */, lens: address.lens, onSelect: (selection) => go({ selection, trail: [] }) }}
          />
          </ListRefresh.Provider>
        ) : layout && state && line ? (
          <Board
            units={units}
            layout={layout}
            truth={address.lens === "record" ? {} : state.truth}
            line={line}
            size={size}
            expanded={address.expand}
            onSelect={(selection) => go({ selection: asRecord(selection), trail: [] })}
            onExpand={(expand) => go({ expand })}
            extra={address.lens === "record" ? undefined : (unit) => <Schedule source={source} unit={unit} t={t} start={index.start} onSelect={(selection) => go({ selection, trail: [] })} />}
          />
        ) : layout ? null : (
          <p>This run's index holds no layout.</p>
        )}
      </main>
      {address.selection && state ? (
        <DetailPanel
          selection={address.selection}
          trail={address.trail}
          ctx={{
            source,
            index,
            layout,
            state,
            t,
            follow: (selection) => go({ selection, trail: extendTrail(address.trail, address.selection) }),
            seek: (to) => go({ t: to }),
            openRecord: (record) => go({ record }),
            lens: address.lens,
          }}
          onCrumb={(i) => go({ selection: address.trail[i], trail: address.trail.slice(0, i) })}
          home={
            address.record && address.selection !== address.record
              ? { label: `Back to ${address.record.startsWith("patient:") ? "the patient" : "whose record this is"}`, go: () => go({ selection: address.record, trail: [] }) }
              : null
          }
          onClose={() => go({ selection: null, trail: [] })}
        />
      ) : null}
      <footer>
        <Timeline
          t={t}
          start={begin}
          end={end}
          playing={playing}
          speed={speed}
          onSeek={(to, opts) => {
            setFollowing(false);
            go({ t: to }, opts);
          }}
          onPlaying={setPlaying}
          onSpeed={setSpeed}
        />
        <div className="viewer-timeline-tools" role="group" aria-label="Timeline tools">
          <span className="viewer-tool-set">
          <select aria-label="Window" value={String(zoom)} onChange={(e) => setZoom(e.target.value === "null" ? null : Number(e.target.value))}>
            {WINDOWS.map((w) => <option key={w.label} value={String(w.seconds)}>{w.label}</option>)}
          </select>
          <button type="button" aria-pressed={collapsed} onClick={() => setCollapsed(!collapsed)}>{collapsed ? "Show every strip" : "One strip"}</button>
          </span>
          {kinds.length ? (
            <span className="viewer-tool-set">
              <select aria-label="Jump to" value={jump} onChange={(e) => setJump(Number(e.target.value))}>
                {kinds.map((k, i) => <option key={k.key} value={i}>{k.label}</option>)}
              </select>
              <button type="button" aria-label="Previous" onClick={() => { const m = nextMoment(kinds[jump]?.moments ?? [], t, false); if (m != null) go({ t: m }); }}>◂ previous</button>
              <button type="button" aria-label="Next" onClick={() => { const m = nextMoment(kinds[jump]?.moments ?? [], t, true); if (m != null) go({ t: m }); }}>next ▸</button>
            </span>
          ) : null}
          <span className="viewer-tool-set">
          <button type="button" onClick={() => { const b = [...bookmarks, Math.round(t)]; setBookmarks(b); saveBookmarks(source.run, b); }}>★ bookmark</button>
          {bookmarks.length ? (
            <select aria-label="Bookmarks" value="" onChange={(e) => e.target.value && go({ t: Number(e.target.value) })}>
              <option value="">Bookmarks ({bookmarks.length})</option>
              {bookmarks.map((b) => <option key={b} value={b}>{formatClock(index.start, b)}</option>)}
            </select>
          ) : null}
          </span>
          <span role="group" aria-label="Clip" className="viewer-tool-set">
            <span className="viewer-tool-label">clip</span>
            <button type="button" onClick={() => setClipFrom(Math.round(t))}>from here{clipFrom != null ? ` (${formatClock(index.start, clipFrom).split(" ").pop()})` : ""}</button>
            <button type="button" onClick={() => setClipTo(Math.round(t))}>to here{clipTo != null ? ` (${formatClock(index.start, clipTo).split(" ").pop()})` : ""}</button>
            {clipFrom != null && clipTo != null && clipTo > clipFrom ? (() => {
              const made: Clip = { format: "wardsim-clip", version: 1, run: index.run, start: clipFrom, end: clipTo, rate: speed, lens: address.lens, view: address.view, selection: address.selection };
              return (
                <>
                  <button type="button" onClick={() => navigator.clipboard?.writeText(clipLink(made, window.location.origin)).then(() => setClipNote("link copied"), () => setClipNote(clipLink(made, window.location.origin)))}>Copy the link</button>
                  <a download={`clip-${index.run}-${clipFrom}-${clipTo}.json`} href={`data:application/json,${encodeURIComponent(JSON.stringify(made, null, 2))}`}>Save as a file</a>
                </>
              );
            })() : null}
            {clipNote ? <span className="viewer-muted">{clipNote}</span> : null}
          </span>
          <label><input type="checkbox" checked={skipping} onChange={(e) => setSkipping(e.target.checked)} /> skip quiet stretches</label>
          <span className="viewer-axes" aria-label="Axes">
            seq {state?.seq ?? "—"} · wall {wall != null ? new Date(wall * 1000).toISOString().replace("T", " ").slice(0, 19) : "—"}
          </span>
        </div>
        {series ? (
          <Strips
            series={series}
            disruptions={disruptions}
            start={index.start}
            end={end}
            t={t}
            window={windowAround(t, end, zoom)}
            collapsed={collapsed}
            bookmarks={bookmarks}
            onSeek={(to) => go({ t: to })}
            onSelect={(selection) => go({ selection, trail: [] })}
            markers={markers}
            onMarker={(marker) => {
              post("markerclick", { marker });
              if (marker.href) window.open(marker.href, "_blank", "noopener");
            }}
          />
        ) : null}
      </footer>
    </div>
    </LookContext.Provider>
  );
}

/** The route `/viewer/:run`; `?live=1` watches a run still being written (H56). */
export function ViewerPage() {
  const { run = "" } = useParams();
  const [params] = useSearchParams();
  const live = params.get("live") === "1";
  const replay = useMemo(() => new HttpViewSource(run), [run]);
  const [watching, setWatching] = useState<{ run: string; source: ViewSource } | null>(null);
  useEffect(() => {
    if (!live) return;
    const source = new LiveViewSource(apiFeeds(run));
    let open = true;
    source
      .start()
      .then(() => open && setWatching({ run, source }))
      .catch(() => open && setWatching({ run, source: replay })); // finished, or not live: play back
    return () => {
      open = false;
      source.close();
    };
  }, [run, live, replay]);
  if (!live) return <Viewer source={replay} />;
  return watching?.run === run ? <Viewer source={watching.source} /> : <div className="viewer-message">Joining the run…</div>;
}
