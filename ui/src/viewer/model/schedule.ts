// SPDX-License-Identifier: Apache-2.0
/**
 * Booked against what happened (H55; §4d): for a unit that takes bookings, each booking of the
 * playhead's day — when it was booked for and how long, and when the step that used the booked
 * kind of place began and ended. Read from the unit's history through its lookup. Numbers only.
 */
import type { ViewSource } from "../data/source";
import { hoursOf } from "./history";
import type { LogEntry } from "./types";

export interface Booked {
  id: string;
  subject: string;
  status: string;
  start: number;
  end: number;
  /** When the step using the booked kind of place began and ended, if it has. */
  began: number | null;
  ended: number | null;
  /** The place it happened in. */
  place: string | null;
}

function s(v: unknown): string {
  return typeof v === "string" ? v : "";
}

/** The day's bookings at a unit, from the entries of that day: pure, for tests. */
export function bookedAgainstActual(entries: LogEntry[], unit: string, dayStart: number): Booked[] {
  const bookings = new Map<string, Record<string, unknown>>();
  const caseOf = new Map<string, string>();
  const kindOf = new Map<string, string>();
  const steps = new Map<string, Record<string, unknown>>();
  for (const e of entries) {
    const p = e.payload ?? {};
    const after = (p.after ?? null) as Record<string, unknown> | null;
    if (!after) continue;
    const kind = p.entityKind;
    if (kind === "booking" && after.unit === unit) bookings.set(String(p.entityId), after);
    else if (kind === "case" && typeof after.booking === "string") caseOf.set(String(p.entityId), after.booking);
    else if (kind === "place") kindOf.set(String(p.entityId), s(after.place_kind));
    else if (kind === "step" && after.unit === unit && after.place) steps.set(String(p.entityId), after);
  }
  const out: Booked[] = [];
  for (const [id, b] of bookings) {
    const start = Number(b.start ?? 0);
    if (start < dayStart || start >= dayStart + 86400) continue;
    const used = [...steps.values()].find(
      (st) => caseOf.get(s(st.case)) === id && kindOf.get(s(st.place)) === s(b.place),
    );
    out.push({
      id,
      subject: s(b.subject),
      status: s(b.status),
      start,
      end: start + Number(b.duration ?? 0),
      began: typeof used?.started === "number" ? used.started : null,
      ended: typeof used?.finished === "number" ? used.finished : null,
      place: used ? s(used.place) : null,
    });
  }
  return out.sort((a, b) => a.start - b.start || a.id.localeCompare(b.id));
}

/** The same, read through the unit's lookup for the day and the day before (bookings are made a
 * day ahead). */
export async function scheduleFor(source: ViewSource, unit: string, t: number): Promise<Booked[]> {
  const dayStart = Math.floor(t / 86400) * 86400;
  const firstHour = dayStart / 3600 - 24;
  const lastHour = Math.floor(t / 3600);
  const hours = (await hoursOf(source, "units", unit)).filter((h) => h >= firstHour && h <= lastHour);
  const entries: LogEntry[] = [];
  for (const h of hours) for (const e of await source.chunk(h)) if (e.simTime <= t) entries.push(e);
  return bookedAgainstActual(entries, unit, dayStart);
}
