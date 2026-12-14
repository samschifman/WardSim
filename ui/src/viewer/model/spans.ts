// SPDX-License-Identifier: Apache-2.0
/** How a thing stood over time, from its history: spans of one status after another (H52). */
import type { LogEntry } from "./types";

export interface Span {
  from: number;
  to: number;
  status: string;
}

/** Spans of `status(after)` for one entity, from its truth entries, up to `end`. */
export function spansOf(
  entries: LogEntry[],
  kind: string,
  id: string,
  status: (after: Record<string, unknown>) => string,
  end: number,
): Span[] {
  const spans: Span[] = [];
  for (const e of entries) {
    const p = e.payload ?? {};
    if (e.kind !== "truth" || p.entityKind !== kind || p.entityId !== id) continue;
    const after = p.after as Record<string, unknown> | null;
    const now = after ? status(after) : "gone";
    const last = spans[spans.length - 1];
    if (last && last.status === now) continue;
    if (last) last.to = e.simTime;
    spans.push({ from: e.simTime, to: end, status: now });
  }
  if (spans.length) spans[spans.length - 1].to = Math.max(spans[spans.length - 1].from, end);
  return spans;
}

/** The same spans cut into days, midnight to midnight from the run's start. */
export function byDay(spans: Span[], dayLength = 86400): { day: number; spans: Span[] }[] {
  if (!spans.length) return [];
  const first = Math.floor(spans[0].from / dayLength);
  const last = Math.floor((spans[spans.length - 1].to - 1e-6) / dayLength);
  const days: { day: number; spans: Span[] }[] = [];
  for (let d = first; d <= last; d++) {
    const start = d * dayLength;
    const end = start + dayLength;
    days.push({
      day: d,
      spans: spans
        .filter((s) => s.to > start && s.from < end)
        .map((s) => ({ from: Math.max(s.from, start), to: Math.min(s.to, end), status: s.status })),
    });
  }
  return days;
}
