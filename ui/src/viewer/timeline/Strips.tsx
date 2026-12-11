// SPDX-License-Identifier: Apache-2.0
/**
 * The timeline in full (H54; VIEWER_DESIGN §5): an overview of the whole run, and the strips for
 * the window around the playhead — the layout's own, disruptions, agents' writes, shift changes,
 * record behind — with night shaded. Counts, never judgements.
 */
import type { Series } from "../data/source";
import type { Marker } from "../embed/contract";
import type { LogEntry } from "../model/types";
import { entryWords } from "../panels/words";
import { formatClock } from "./clock";
import { nightSpans } from "./model";

interface StripsProps {
  series: Series;
  disruptions: LogEntry[];
  start: string | null | undefined;
  end: number;
  t: number;
  window: [number, number];
  collapsed: boolean;
  bookmarks: number[];
  onSeek: (t: number) => void;
  onSelect: (selection: string) => void;
  /** Moments from outside — an agent system's, say (H57): drawn, not understood. */
  markers?: Marker[];
  onMarker?: (marker: Marker) => void;
}

function Line({ values, step, from, to, label, t }: { values: number[]; step: number; from: number; to: number; label: string; t: number }) {
  const first = Math.floor(from / step);
  const last = Math.min(values.length, Math.ceil(to / step));
  const slice = values.slice(first, last);
  const most = Math.max(1, ...slice);
  const now = Math.floor(t / step) - first;
  return (
    <svg className="viewer-line" viewBox={`0 0 ${Math.max(1, slice.length)} ${most}`} preserveAspectRatio="none" role="img" aria-label={`${label}: ${values[Math.floor(t / step)] ?? 0} now, at most ${most} here`}>
      <polyline className="viewer-line-path" fill="none" strokeWidth={most / 25} vectorEffect="non-scaling-stroke" points={slice.map((v, i) => `${i},${most - v}`).join(" ")} />
      {now >= 0 && now < slice.length ? <line x1={now} x2={now} y1={0} y2={most} className="viewer-line-now" vectorEffect="non-scaling-stroke" /> : null}
    </svg>
  );
}

export function Strips({ series, disruptions, start, end, t, window, collapsed, bookmarks, onSeek, onSelect, markers = [], onMarker }: StripsProps) {
  const [from, to] = window;
  const span = Math.max(1, to - from);
  const x = (s: number) => `${((s - from) / span) * 100}%`;
  const strips = series.strips ?? [];
  const shown = collapsed ? strips.slice(0, 1) : strips;
  const nights = nightSpans(start, end).filter(([a, b]) => b > from && a < to);
  const inWindow = disruptions.filter((d) => d.simTime >= from && d.simTime <= to);
  const overview = strips[0]?.values ?? series.activity ?? [];
  const clickTo = (e: React.MouseEvent<HTMLElement>, a: number, b: number) => {
    const box = e.currentTarget.getBoundingClientRect();
    onSeek(a + Math.max(0, Math.min(1, (e.clientX - box.left) / (box.width || 1))) * (b - a));
  };
  return (
    <div className="viewer-strips">
      <div className="viewer-strip-row viewer-overview" aria-label="The whole run" role="button" tabIndex={-1} onClick={(e) => clickTo(e, 0, end)}>
        <span className="viewer-strip-label">whole run</span>
        <div className="viewer-strip-area">
          <Line values={overview} step={series.step} from={0} to={end} label="the whole run" t={t} />
          <span className="viewer-window" style={{ left: `${(from / Math.max(1, end)) * 100}%`, width: `${(span / Math.max(1, end)) * 100}%` }} />
          {disruptions.map((d) => <span key={d.seq} className="viewer-tick" style={{ left: `${(d.simTime / Math.max(1, end)) * 100}%` }} />)}
          {bookmarks.map((b) => <span key={b} className="viewer-bookmark" style={{ left: `${(b / Math.max(1, end)) * 100}%` }} title={`bookmark ${formatClock(start, b)}`} />)}
        </div>
      </div>
      <div className="viewer-strip-axis">
        <span>{formatClock(start, from)}</span>
        <span>{formatClock(start, to)}</span>
      </div>
      <div className="viewer-strip-stack" onClick={(e) => { if ((e.target as HTMLElement).closest("button")) return; }}>
        {shown.map((s) => (
          <div key={s.label} className="viewer-strip-row" role="button" tabIndex={-1} onClick={(e) => clickTo(e, from, to)}>
            <span className="viewer-strip-label">{s.label}</span>
            <div className="viewer-strip-area">
              {nights.map(([a, b]) => <span key={a} className="viewer-night" style={{ left: x(a), width: `${((b - a) / span) * 100}%` }} />)}
              <Line values={s.values} step={series.step} from={from} to={to} label={s.label} t={t} />
            </div>
          </div>
        ))}
        <div className="viewer-strip-row">
          <span className="viewer-strip-label">disruptions · {disruptions.length}</span>
          <div className="viewer-strip-area" aria-label="Disruptions">
            {nights.map(([a, b]) => <span key={a} className="viewer-night" style={{ left: x(a), width: `${((b - a) / span) * 100}%` }} />)}
            {inWindow.map((d) => (
              <button key={d.seq} type="button" className="viewer-disruption" style={{ left: x(d.simTime) }} aria-label={`${entryWords(d)} at ${formatClock(start, d.simTime)}`} title={entryWords(d)} onClick={() => onSelect(`disruption:${d.seq}`)}>
                ◆
              </button>
            ))}
          </div>
        </div>
        {markers.length ? (
          <div className="viewer-strip-row" aria-label="From outside">
            <span className="viewer-strip-label">from outside · {markers.length}</span>
            <div className="viewer-strip-area">
              {markers.filter((m) => (m.simTimeEnd ?? m.simTime) >= from && m.simTime <= to).map((m) => (
                <button
                  key={m.id}
                  type="button"
                  className="viewer-marker"
                  style={{ left: x(m.simTime), width: m.simTimeEnd ? `${((m.simTimeEnd - m.simTime) / span) * 100}%` : undefined }}
                  aria-label={`${m.label} (${m.kind}) at ${formatClock(start, m.simTime)}`}
                  title={`${m.label}${m.href ? " — opens its trace" : ""}`}
                  onClick={() => onMarker?.(m)}
                >
                  ◇
                </button>
              ))}
            </div>
          </div>
        ) : null}
        {!collapsed && series.agents ? (
          <div className="viewer-strip-row">
            <span className="viewer-strip-label">agents' writes</span>
            <div className="viewer-strip-area"><Line values={series.agents} step={series.step} from={from} to={to} label="agents' writes" t={t} /></div>
          </div>
        ) : null}
        {!collapsed && series.shifts ? (
          <div className="viewer-strip-row">
            <span className="viewer-strip-label">shift changes</span>
            <div className="viewer-strip-area"><Line values={series.shifts} step={series.step} from={from} to={to} label="people coming on or off shift" t={t} /></div>
          </div>
        ) : null}
        {series.behind ? (
          <div className="viewer-strip-row" aria-label="Record behind">
            <span className="viewer-strip-label">record behind</span>
            <div className="viewer-strip-area"><Line values={series.behind} step={series.step} from={from} to={to} label="record behind" t={t} /></div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
