// SPDX-License-Identifier: Apache-2.0
/**
 * A patient's story, drawn (0.10.1, D2): time across on the run's own clock, from their first
 * entry to the playhead; the score as a stepped line over the hospital's own bands; a lane each
 * for notes, Tasks, attendances and (Truth lens) episodes; and the same in words below, so a clip
 * or an embedded viewer reads it too. Selecting a mark moves the playhead there.
 */
import { useEffect, useRef, useState } from "react";

import { formatClock } from "../timeline/clock";
import { shadeKey } from "../model/scores";
import type { Lane, Story } from "./storyModel";

/** A moment, short: "1 Mar 00:04". */
function moment(start: string | null | undefined, t: number): string {
  const p = formatClock(start, t).split(" ");
  return p.length >= 5 ? `${p[1]} ${p[2]} ${p[4]}` : p.join(" ");
}

const LANES: Lane[] = ["note", "task", "attendance", "episode"];
const SHAPE: Record<Lane, string> = { note: "◆", task: "■", attendance: "●", episode: "▲" };

function useWidth(): [React.RefObject<HTMLDivElement>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(800);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const read = () => el.clientWidth > 0 && setWidth(el.clientWidth);
    read();
    const watch = new ResizeObserver(read);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  return [ref, width];
}

export function StoryView({ story, from, to, start, onSeek }: {
  story: Story;
  /** The span drawn, in simulated seconds: their first entry to the playhead. */
  from: number;
  to: number;
  start: string | null | undefined;
  onSeek: (t: number) => void;
}) {
  const [ref, width] = useWidth();
  const lanes = LANES.filter((l) => story.marks.some((m) => m.lane === l));
  const left = 150;
  const right = 16;
  const plot = Math.max(120, width - left - right);
  const span = Math.max(60, to - from);
  const x = (t: number) => left + ((Math.min(to, Math.max(from, t)) - from) / span) * plot;
  const scoreTop = 10;
  const scoreHeight = story.scores.length ? 110 : 0;
  const laneHeight = 26;
  const height = scoreTop + scoreHeight + (story.scores.length ? 16 : 0) + lanes.length * laneHeight + 30;
  const highest = Math.max(story.rule?.call ?? 0, ...story.scores.map((s) => s.total), 1) + 1;
  const y = (v: number) => scoreTop + scoreHeight - (v / highest) * scoreHeight;
  const laneY = (i: number) => scoreTop + scoreHeight + (story.scores.length ? 16 : 0) + i * laneHeight + laneHeight / 2;
  const ticks = Array.from({ length: 5 }, (_, i) => from + (span * i) / 4);
  // The stepped line: each total holds until the next set.
  const steps = story.scores.flatMap((s, i) => {
    const next = story.scores[i + 1]?.t ?? to;
    return [`${i === 0 ? "M" : "L"}${x(s.t)},${y(s.total)}`, `L${x(next)},${y(s.total)}`];
  });
  const rows = [
    ...story.scores.map((s) => ({ t: s.t, key: `s${s.t}`, text: <><b className={s.shade ?? undefined}>&nbsp;{s.total}&nbsp;</b> {story.scoreLabel}</>, who: s.who })),
    ...story.marks.map((m) => ({ t: m.t, key: `m${m.seq}${m.lane}`, text: <>{SHAPE[m.lane]} {m.words}</>, who: m.who })),
  ].sort((a, b) => a.t - b.t);
  if (!rows.length) return <p className="viewer-muted">The record holds nothing for their story up to the playhead.</p>;
  return (
    <section className="viewer-story" aria-label="Their story">
      <div ref={ref} className="viewer-story-chart">
        <svg width={width} height={height} role="img" aria-label={`Their story from ${formatClock(start, from)} to ${formatClock(start, to)}`}>
          {story.scores.length ? (
            <g>
              <text x={8} y={scoreTop + 12} className="viewer-story-label">{story.scoreLabel}</text>
              {story.rule ? (
                <>
                  {story.rule.review != null ? <rect className="score-review" x={left} width={plot} y={y(Math.min(story.rule.call, highest))} height={y(story.rule.review) - y(Math.min(story.rule.call, highest))} /> : null}
                  <rect className="score-call" x={left} width={plot} y={y(highest)} height={y(story.rule.call) - y(highest)} />
                </>
              ) : null}
              <line x1={left} x2={left + plot} y1={y(0)} y2={y(0)} className="viewer-story-axis" />
              <path d={steps.join(" ")} className="viewer-story-line" />
              {story.scores.map((s) => (
                <g key={s.t} className="viewer-story-mark" onClick={() => onSeek(s.t)}>
                  <title>{`${formatClock(start, s.t)}: ${story.scoreLabel} ${s.total}, by ${s.who}`}</title>
                  <circle cx={x(s.t)} cy={y(s.total)} r={4} />
                  <text x={x(s.t)} y={y(s.total) - 7} textAnchor="middle" className="viewer-story-figure">{s.total}</text>
                </g>
              ))}
            </g>
          ) : null}
          {lanes.map((lane, i) => (
            <g key={lane}>
              <text x={8} y={laneY(i) + 4} className="viewer-story-label">{story.lanes[lane]}</text>
              <line x1={left} x2={left + plot} y1={laneY(i)} y2={laneY(i)} className="viewer-story-lane" />
              {story.marks.filter((m) => m.lane === lane).map((m) => (
                <g key={`${m.seq}${m.lane}`} className="viewer-story-mark" onClick={() => onSeek(m.t)}>
                  <title>{`${formatClock(start, m.t)}: ${m.words} — ${m.who}`}</title>
                  <text x={x(m.t)} y={laneY(i) + 5} textAnchor="middle" className={`viewer-story-shape lane-${lane}`}>{SHAPE[lane]}</text>
                </g>
              ))}
            </g>
          ))}
          {ticks.map((t, i) => (
            <text key={t} x={x(t)} y={height - 8} textAnchor={i === 0 ? "start" : i === ticks.length - 1 ? "end" : "middle"} className="viewer-story-tick">{moment(start, t)}</text>
          ))}
          <line x1={x(to)} x2={x(to)} y1={scoreTop} y2={height - 22} className="viewer-story-now" />
        </svg>
        {story.rule ? (
          <div className="viewer-score-key">
            {shadeKey(story.rule).map((k) => <span key={k.shade}><i className={k.shade} aria-hidden="true" />{k.words}</span>)}
            <span>(the hospital's own rule, from this run)</span>
          </div>
        ) : null}
      </div>
      <ol className="viewer-story-list">
        {rows.map((r) => (
          <li key={r.key}>
            <button type="button" className="viewer-link" onClick={() => onSeek(r.t)}>{moment(start, r.t)}</button>{" "}
            {r.text} <span className="viewer-muted">· {r.who}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
