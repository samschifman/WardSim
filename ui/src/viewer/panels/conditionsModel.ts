// SPDX-License-Identifier: Apache-2.0
/** Plain functions behind the part 2.5 sections of the detail panels (M13). */
import type { LogEntry } from "../model/types";

function str(v: unknown): string {
  return typeof v === "string" ? v : v == null ? "" : String(v);
}

/** The true level of a patient's course at time t, as the world computes it: a level that holds,
 * or rises from an onset, or holds or falls once taken in hand. */
export function trueLevel(course: Record<string, number> | undefined, t: number): number | null {
  if (!course || course.start === undefined) return null;
  if (course.since !== undefined) {
    if (course.mode === 2) return Math.max(course.start, course.base - (course.improve_rate ?? 0) * (t - course.since) / 3600);
    return course.base;
  }
  if (course.worsens && t > course.onset_at) return course.start + course.rate * (t - course.onset_at) / 3600;
  return course.start;
}

/** Why a waiting step waits, from the last entry the log has for it. */
export function waitReason(history: LogEntry[], step: string): string {
  const said = [...history].reverse().find((e) => e.payload?.event === "waiting_for" && e.payload?.step === step);
  if (!said) return "";
  const p = said.payload;
  const parts = [str(p.why).replace(/_/g, " ")];
  for (const key of ["fact", "role", "needs", "team", "thing", "held_for"]) {
    if (p[key] !== undefined && p[key] !== null && p[key] !== "") parts.push(`${key} ${Array.isArray(p[key]) ? (p[key] as string[]).join(", ") : str(p[key])}`);
  }
  return parts.join(", ");
}
