// SPDX-License-Identifier: Apache-2.0
/** The simulated clock, as the header shows it: the run's start plus simulated seconds. */
export function clockAt(start: string | null | undefined, t: number): Date | null {
  if (!start) return null;
  const origin = Date.parse(start);
  return Number.isNaN(origin) ? null : new Date(origin + t * 1000);
}

export function formatClock(start: string | null | undefined, t: number): string {
  const at = clockAt(start, t);
  if (!at) return `T+${formatSpan(t)}`;
  const day = at.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  const time = at.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
  return `${day} ${time}`;
}

export function formatSpan(seconds: number): string {
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return d > 0 ? `${d}d ${h}h ${m}m` : h > 0 ? `${h}h ${m}m` : `${m}m`;
}

/** Simulated seconds a wall second, for each speed offered. */
export const SPEEDS: { label: string; perSecond: number }[] = [
  { label: "1 min/s", perSecond: 60 },
  { label: "10 min/s", perSecond: 600 },
  { label: "1 h/s", perSecond: 3600 },
  { label: "6 h/s", perSecond: 21600 },
];
