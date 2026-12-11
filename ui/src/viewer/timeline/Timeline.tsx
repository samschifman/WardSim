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
      <button type="button" aria-label="Back an hour" onClick={() => onSeek(Math.max(start, t - 3600))}>⏮</button>
      <button type="button" aria-label="Back a minute" onClick={() => onSeek(Math.max(start, t - 60))}>◀</button>
      <button type="button" aria-label={playing ? "Pause" : "Play"} onClick={() => onPlaying(!playing)}>
        {playing ? "⏸" : "▶"}
      </button>
      <button type="button" aria-label="Forward a minute" onClick={() => onSeek(Math.min(end, t + 60))}>▶|</button>
      <button type="button" aria-label="Forward an hour" onClick={() => onSeek(Math.min(end, t + 3600))}>⏭</button>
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
      <span className="viewer-span">{formatSpan(t)} / {formatSpan(end)}</span>
    </div>
  );
}
