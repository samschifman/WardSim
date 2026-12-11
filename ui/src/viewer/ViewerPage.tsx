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
import { HttpViewSource, type ViewSource } from "./data/source";
import { OperatorBar } from "./OperatorBar";
import { recordId } from "./model/board";
import { RECORD_LENS_TYPES, recordHospitalLine, recordSays, recordUnitModels } from "./model/recordModel";
import { hospitalLine, unitModels } from "./model/units";
import { stateAtTime } from "./model/reducer";
import type { FhirResource, Layout, LogEntry, Pointers, State, ViewIndex } from "./model/types";
import { List } from "./lists/Lists";
import { Measures } from "./lists/Measures";
import { Schedule } from "./board/Schedule";
import { LISTS, type ListName } from "./lists/names";
import { DetailPanel } from "./panels/DetailPanel";
import { RecordPage } from "./records/Records";
import { extendTrail } from "./store/address";
import { useAddress } from "./store/useAddress";
import { Timeline } from "./timeline/Timeline";
import { Strips } from "./timeline/Strips";
import { WINDOWS, jumpKinds, loadBookmarks, nextMoment, quietSteps, saveBookmarks, skipQuiet, windowAround } from "./timeline/model";
import { SPEEDS, clockAt, formatClock } from "./timeline/clock";
import type { Series } from "./data/source";
import "./viewer.css";

/** The record bodies a view names things by at a state — Locations for the board; Patients and
 * Devices for the lists. A name does not change once written, so one already read is kept. */
async function locations(
  source: ViewSource,
  record: Pointers,
  known: Map<string, FhirResource>,
  prefixes: string[] = ["Location/"],
): Promise<Record<string, FhirResource>> {
  const wanted = Object.entries(record).filter(
    ([address]) => prefixes.some((p) => address.startsWith(p)) && !known.has(address),
  );
  const out: Record<string, FhirResource> = Object.fromEntries(
    [...known].filter(([address]) => address in record),
  );
  const byHour = new Map<number, Record<string, FhirResource>>();
  for (const [address, [hour, seq]] of wanted) {
    if (!byHour.has(hour)) byHour.set(hour, await source.record(hour));
    const body = byHour.get(hour)?.[String(seq)];
    if (body) {
      out[address] = body;
      known.set(address, body);
    }
  }
  return out;
}

export function Viewer({ source }: { source: ViewSource }) {
  const [address, go] = useAddress();
  const [index, setIndex] = useState<ViewIndex | null>(null);
  const [layout, setLayout] = useState<Layout | null>(null);
  const [state, setState] = useState<State | null>(null);
  const [names, setNames] = useState<Record<string, FhirResource>>({});
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(SPEEDS[1].perSecond);
  const [size, setSize] = useState<"tile" | "panel">("panel");
  const [recent, setRecent] = useState<LogEntry[]>([]);

  // A live run (H56) grows: its index is read again as it does, and the playhead follows the head
  // until it is pulled back; "Live" returns it.
  const [grown, setGrown] = useState(0);
  const [following, setFollowing] = useState(true);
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
        setIndex(i);
        setLayout(l);
      })
      .catch((e: unknown) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [source, grown]);

  const end = index?.span.simEnd ?? 0;
  const t = isLive && following ? end : Math.min(address.t, end || address.t);

  // The state at the playhead: always recomputed from the index, the latest request winning.
  const asked = useRef(0);
  const named = useRef(new Map<string, FhirResource>());
  useEffect(() => {
    if (!index) return;
    const mine = ++asked.current;
    stateAtTime(source, index, t)
      .then(async (s) => {
        const prefixes =
          address.lens !== "truth"
            ? RECORD_LENS_TYPES
            : address.view === "board"
              ? ["Location/"]
              : ["Location/", "Patient/", "Device/"];
        const found = await locations(source, s.record, named.current, prefixes);
        if (mine !== asked.current) return;
        setState(s);
        setNames(found);
      })
      .catch((e: unknown) => setError(String(e)));
  }, [source, index, t, address.view, address.lens]);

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
  }, [source]);
  const [zoom, setZoom] = useState<number | null>(null);
  const [collapsed, setCollapsed] = useState(false);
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

  // Playing moves the playhead and replaces the address as it goes.
  const playhead = useRef(t);
  useEffect(() => {
    playhead.current = t;
  }, [t]);
  useEffect(() => {
    if (!playing || !index) return;
    let last = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      let next = Math.min(end, playhead.current + ((now - last) / 1000) * speed);
      if (skipping && series) next = Math.min(end, skipQuiet(quiet, series.step, next));
      last = now;
      go({ t: next }, { replace: true });
      if (next >= end) {
        setPlaying(false);
        return;
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed, end, index, go, skipping, series, quiet]);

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
  const differing = units.reduce((n, u) => n + u.kinds.reduce((m, k) => m + k.places.filter((c) => c.says).length, 0), 0);
  // Under the Record lens a thing is selected as its record resource.
  const asRecord = (selection: string): string => {
    if (address.lens !== "record") return selection;
    const at = selection.indexOf(":");
    const id = selection.slice(at + 1);
    return /^[A-Z][A-Za-z]+\//.test(id) ? `resource:${id}` : selection;
  };

  if (error) return <div role="alert">The run could not be opened: {error}</div>;
  if (!index) return <div>Opening the run…</div>;

  return (
    <div className="viewer">
      <header className="viewer-header">
        <strong>WardSim</strong>
        <span>
          run {index.run}
          {index.seed != null ? ` · seed ${index.seed}` : ""} · <em>one run</em>
        </span>
        <span className="viewer-clock" aria-label="Simulated time">{formatClock(index.start, t)}</span>
        {isLive ? (
          <button type="button" aria-pressed={following} onClick={() => setFollowing(true)} title="Follow the run as it is written">
            {following ? "● live" : "Return to live"}
          </button>
        ) : null}
        <span role="group" aria-label="Lens">
          Lens:{" "}
          {(["truth", "record", "difference"] as const).map((l) => (
            <button key={l} type="button" aria-pressed={address.lens === l} onClick={() => go({ lens: l })}>
              {l === "truth" ? "Truth" : l === "record" ? "Record" : "Where they differ"}
            </button>
          ))}
        </span>
        <span role="group" aria-label="View">
          <button type="button" aria-pressed={!address.record && address.view === "board"} onClick={() => go({ view: "board", record: null })}>Board</button>
          {LISTS.map((l) => (
            <button key={l.name} type="button" aria-pressed={!address.record && address.view === l.name} onClick={() => go({ view: l.name, record: null })}>{l.label}</button>
          ))}
          <button type="button" aria-pressed={!address.record && address.view === "measures"} onClick={() => go({ view: "measures", record: null })}>Measures</button>
        </span>
        <span role="group" aria-label="Size">
          {(["tile", "panel"] as const).map((s) => (
            <button key={s} type="button" aria-pressed={size === s} onClick={() => setSize(s)}>
              {s === "tile" ? "Tiles" : "Panels"}
            </button>
          ))}
        </span>
      </header>
      {isLive ? <OperatorBar run={source.run} /> : null}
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
              select: (selection) => go({ selection, trail: [address.record!] }),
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
          <List
            name={address.view as ListName}
            data={{ state, layout, start: index.start, t, record: names, recent, playing, lens: address.lens, onSelect: (selection) => go({ selection, trail: [] }) }}
          />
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
          onClose={() => go({ selection: null, trail: [] })}
        />
      ) : null}
      <footer>
        <Timeline
          t={t}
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
          <select aria-label="Window" value={String(zoom)} onChange={(e) => setZoom(e.target.value === "null" ? null : Number(e.target.value))}>
            {WINDOWS.map((w) => <option key={w.label} value={String(w.seconds)}>{w.label}</option>)}
          </select>
          <button type="button" aria-pressed={collapsed} onClick={() => setCollapsed(!collapsed)}>{collapsed ? "Show every strip" : "One strip"}</button>
          {kinds.length ? (
            <>
              <select aria-label="Jump to" value={jump} onChange={(e) => setJump(Number(e.target.value))}>
                {kinds.map((k, i) => <option key={k.key} value={i}>{k.label}</option>)}
              </select>
              <button type="button" aria-label="Previous" onClick={() => { const m = nextMoment(kinds[jump]?.moments ?? [], t, false); if (m != null) go({ t: m }); }}>◂ previous</button>
              <button type="button" aria-label="Next" onClick={() => { const m = nextMoment(kinds[jump]?.moments ?? [], t, true); if (m != null) go({ t: m }); }}>next ▸</button>
            </>
          ) : null}
          <button type="button" onClick={() => { const b = [...bookmarks, Math.round(t)]; setBookmarks(b); saveBookmarks(source.run, b); }}>★ bookmark</button>
          {bookmarks.length ? (
            <select aria-label="Bookmarks" value="" onChange={(e) => e.target.value && go({ t: Number(e.target.value) })}>
              <option value="">Bookmarks ({bookmarks.length})</option>
              {bookmarks.map((b) => <option key={b} value={b}>{formatClock(index.start, b)}</option>)}
            </select>
          ) : null}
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
          />
        ) : null}
      </footer>
    </div>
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
  return watching?.run === run ? <Viewer source={watching.source} /> : <div>Joining the run…</div>;
}
