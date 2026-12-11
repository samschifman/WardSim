// SPDX-License-Identifier: Apache-2.0
/** The timeline's pure parts (H54): what can be jumped to, quiet stretches, the zoom window,
 * night, and bookmarks. Built from what the layout and the log offer, not from a fixed list. */
import type { Series } from "../data/source";
import type { LogEntry } from "../model/types";

export interface JumpKind {
  key: string;
  label: string;
  /** Moments, in simulated seconds, at which there is one. */
  moments: number[];
}

/** One kind of thing to jump to for each count strip, for disruptions and for agents' writes. */
export function jumpKinds(series: Series | null, disruptions: LogEntry[]): JumpKind[] {
  const out: JumpKind[] = [];
  const step = series?.step ?? 300;
  const at = (values: number[] | undefined) =>
    (values ?? []).flatMap((v, i) => (v > 0 ? [i * step] : []));
  for (const strip of series?.strips ?? []) {
    if (strip.form === "count") out.push({ key: `strip:${strip.label}`, label: strip.label, moments: at(strip.values) });
  }
  if (disruptions.length) {
    out.push({ key: "disruptions", label: "Disruption", moments: [...new Set(disruptions.map((d) => d.simTime))].sort((a, b) => a - b) });
  }
  const agents = at(series?.agents);
  if (agents.length) out.push({ key: "agents", label: "Agent action", moments: agents });
  return out;
}

export function nextMoment(moments: number[], t: number, forward: boolean): number | null {
  if (forward) return moments.find((m) => m > t + 1e-6) ?? null;
  for (let i = moments.length - 1; i >= 0; i--) if (moments[i] < t - 1e-6) return moments[i];
  return null;
}

/** A step is quiet if no strip changed into it, no agent wrote and nothing was disrupted. */
export function quietSteps(series: Series | null, disruptions: LogEntry[]): boolean[] {
  if (!series) return [];
  const length = Math.max(series.activity?.length ?? 0, ...(series.strips ?? []).map((s) => s.values.length));
  const disrupted = new Set(disruptions.map((d) => Math.floor(d.simTime / series.step)));
  return Array.from({ length }, (_, i) => {
    if (disrupted.has(i) || (series.agents?.[i] ?? 0) > 0) return false;
    return (series.strips ?? []).every((s) => (s.form === "count" ? (s.values[i] ?? 0) === 0 : i === 0 || s.values[i] === s.values[i - 1]));
  });
}

/** Where to be after a moment at which time is skipping quiet stretches: the next step that is not quiet. */
export function skipQuiet(quiet: boolean[], step: number, t: number): number {
  let i = Math.floor(t / step);
  while (i < quiet.length && quiet[i]) i++;
  return Math.max(t, i * step);
}

/** Night on the timeline: from 20:00 to 06:00 by the run's clock. A shading, nothing more. */
export function nightSpans(startIso: string | null | undefined, end: number): [number, number][] {
  const origin = Date.parse(startIso ?? "");
  const offset = Number.isNaN(origin) ? 0 : ((origin / 1000) % 86400 + 86400) % 86400;
  const spans: [number, number][] = [];
  for (let day = -1; day * 86400 < end + 86400; day++) {
    const from = day * 86400 + 20 * 3600 - offset;
    const to = from + 10 * 3600;
    if (to > 0 && from < end) spans.push([Math.max(0, from), Math.min(end, to)]);
  }
  return spans;
}

export const WINDOWS: { label: string; seconds: number | null }[] = [
  { label: "Whole run", seconds: null },
  { label: "A week", seconds: 7 * 86400 },
  { label: "A day", seconds: 86400 },
  { label: "Six hours", seconds: 6 * 3600 },
];

/** The zoom window around the playhead, kept inside the run. */
export function windowAround(t: number, end: number, seconds: number | null): [number, number] {
  if (seconds == null || seconds >= end) return [0, end];
  const from = Math.min(Math.max(0, t - seconds / 2), end - seconds);
  return [from, from + seconds];
}

const KEY = "wardsim.bookmarks.";

export function loadBookmarks(run: string): number[] {
  try {
    return (JSON.parse(localStorage.getItem(KEY + run) ?? "[]") as number[]).filter((n) => typeof n === "number");
  } catch {
    return [];
  }
}

export function saveBookmarks(run: string, moments: number[]): void {
  localStorage.setItem(KEY + run, JSON.stringify([...new Set(moments)].sort((a, b) => a - b)));
}
