// SPDX-License-Identifier: Apache-2.0
/**
 * The viewer (H48): open a finished run and move through it. The picture is a pure function of
 * the playhead — the state is computed from the index at the address's moment, never kept from
 * having watched (rule 9).
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";

import { Board } from "./board/Board";
import { HttpViewSource, type ViewSource } from "./data/source";
import { hospitalLine, unitModels } from "./model/units";
import { stateAtTime } from "./model/reducer";
import type { FhirResource, Layout, LogEntry, Pointers, State, ViewIndex } from "./model/types";
import { List } from "./lists/Lists";
import { LISTS, type ListName } from "./lists/names";
import { DetailPanel } from "./panels/DetailPanel";
import { RecordPage } from "./records/Records";
import { extendTrail } from "./store/address";
import { useAddress } from "./store/useAddress";
import { Timeline } from "./timeline/Timeline";
import { SPEEDS, formatClock } from "./timeline/clock";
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

  useEffect(() => {
    let live = true;
    Promise.all([source.index(), source.layout()])
      .then(([i, l]) => {
        if (!live) return;
        setIndex(i);
        setLayout(l);
      })
      .catch((e: unknown) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [source]);

  const end = index?.span.simEnd ?? 0;
  const t = Math.min(address.t, end || address.t);

  // The state at the playhead: always recomputed from the index, the latest request winning.
  const asked = useRef(0);
  const named = useRef(new Map<string, FhirResource>());
  useEffect(() => {
    if (!index) return;
    const mine = ++asked.current;
    stateAtTime(source, index, t)
      .then(async (s) => {
        const prefixes = address.view === "board" ? ["Location/"] : ["Location/", "Patient/", "Device/"];
        const found = await locations(source, s.record, named.current, prefixes);
        if (mine !== asked.current) return;
        setState(s);
        setNames(found);
      })
      .catch((e: unknown) => setError(String(e)));
  }, [source, index, t, address.view]);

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
      const next = Math.min(end, playhead.current + ((now - last) / 1000) * speed);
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
  }, [playing, speed, end, index, go]);

  const units = useMemo(
    () => (layout && state ? unitModels(layout, state.truth, names, t) : []),
    [layout, state, names, t],
  );
  const line = useMemo(() => (state ? hospitalLine(state.truth, t) : null), [state, t]);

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
        <span>Lens: Truth</span>
        <span role="group" aria-label="View">
          <button type="button" aria-pressed={!address.record && address.view === "board"} onClick={() => go({ view: "board", record: null })}>Board</button>
          {LISTS.map((l) => (
            <button key={l.name} type="button" aria-pressed={!address.record && address.view === l.name} onClick={() => go({ view: l.name, record: null })}>{l.label}</button>
          ))}
        </span>
        <span role="group" aria-label="Size">
          {(["tile", "panel"] as const).map((s) => (
            <button key={s} type="button" aria-pressed={size === s} onClick={() => setSize(s)}>
              {s === "tile" ? "Tiles" : "Panels"}
            </button>
          ))}
        </span>
      </header>
      <main className="viewer-stage">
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
        ) : address.view !== "board" && state ? (
          <List
            name={address.view as ListName}
            data={{ state, layout, start: index.start, t, record: names, recent, playing, onSelect: (selection) => go({ selection, trail: [] }) }}
          />
        ) : layout && state && line ? (
          <Board
            units={units}
            layout={layout}
            truth={state.truth}
            line={line}
            size={size}
            expanded={address.expand}
            onSelect={(selection) => go({ selection, trail: [] })}
            onExpand={(expand) => go({ expand })}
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
          onSeek={(to, opts) => go({ t: to }, opts)}
          onPlaying={setPlaying}
          onSpeed={setSpeed}
        />
      </footer>
    </div>
  );
}

/** The route `/viewer/:run`. */
export function ViewerPage() {
  const { run = "" } = useParams();
  const source = useMemo(() => new HttpViewSource(run), [run]);
  return <Viewer source={source} />;
}
