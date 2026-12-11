// SPDX-License-Identifier: Apache-2.0
/** The timeline's controls (H48): play, pause, step, speed, and a scrub bar. Keyboard: space to
 * play or pause; ← and → step a minute, with Shift an hour; Home and End go to either end. */
import { useEffect } from "react";

import { SPEEDS, formatSpan } from "./clock";

export interface TimelineProps {
  t: number;
  /** Where the run begins: a run started from a warm-up begins at the snapshot (R1-8). */
  start?: number;
  end: number;
  playing: boolean;
  speed: number;
  onSeek: (t: number, opts?: { replace?: boolean }) => void;
  onPlaying: (playing: boolean) => void;
  onSpeed: (perSecond: number) => void;
}

/** The transport's icons, drawn: the same in every font and on every system. */
function Icon({ d }: { d: string }) {
  return (
    <svg className="viewer-icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d={d} fill="currentColor" />
    </svg>
  );
}
const ICONS = {
  backHour: "M2 3h2v10H2zM14 3v10L9 8zM9 3v10L4 8z",
  backMinute: "M12 3v10L5 8z",
  play: "M4 2.5v11L13.5 8z",
  pause: "M3.5 2.5h3.2v11H3.5zM9.3 2.5h3.2v11H9.3z",
  forwardMinute: "M4 3v10l7-5zM11.5 3h2v10h-2z",
  forwardHour: "M12 3h2v10h-2zM2 3v10l5-5zM7 3v10l5-5z",
};

export function Timeline({ t, start = 0, end, playing, speed, onSeek, onPlaying, onSpeed }: TimelineProps) {
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target && ["INPUT", "SELECT", "TEXTAREA"].includes(target.tagName) && target.getAttribute("type") !== "range") return;
      const step = event.shiftKey ? 3600 : 60;
      if (event.key === " ") {
        event.preventDefault();
        onPlaying(!playing);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        onSeek(Math.min(end, t + step));
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        onSeek(Math.max(start, t - step));
      } else if (event.key === "Home") {
        onSeek(start);
      } else if (event.key === "End") {
        onSeek(end);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [t, start, end, playing, onSeek, onPlaying]);

  return (
    <div className="viewer-timeline" role="group" aria-label="Timeline">
      <span className="viewer-transport">
        <button type="button" aria-label="Back an hour" title="Back an hour" onClick={() => onSeek(Math.max(start, t - 3600))}><Icon d={ICONS.backHour} /></button>
        <button type="button" aria-label="Back a minute" title="Back a minute" onClick={() => onSeek(Math.max(start, t - 60))}><Icon d={ICONS.backMinute} /></button>
        <button type="button" className="viewer-play" aria-label={playing ? "Pause" : "Play"} title={playing ? "Pause (space)" : "Play (space)"} onClick={() => onPlaying(!playing)}>
          <Icon d={playing ? ICONS.pause : ICONS.play} />
        </button>
        <button type="button" aria-label="Forward a minute" title="Forward a minute" onClick={() => onSeek(Math.min(end, t + 60))}><Icon d={ICONS.forwardMinute} /></button>
        <button type="button" aria-label="Forward an hour" title="Forward an hour" onClick={() => onSeek(Math.min(end, t + 3600))}><Icon d={ICONS.forwardHour} /></button>
      </span>
      <select aria-label="Speed" value={speed} onChange={(e) => onSpeed(Number(e.target.value))}>
        {SPEEDS.map((s) => (
          <option key={s.perSecond} value={s.perSecond}>{s.label}</option>
        ))}
      </select>
      <input
        type="range"
        aria-label="Playhead"
        min={Math.floor(start)}
        max={Math.max(1, Math.floor(end))}
        step={60}
        value={Math.floor(t)}
        onChange={(e) => onSeek(Number(e.target.value), { replace: true })}
      />
      <span className="viewer-span"><b>{formatSpan(t)}</b> / {formatSpan(end)}</span>
    </div>
  );
}
