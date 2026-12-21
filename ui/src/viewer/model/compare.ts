// SPDX-License-Identifier: Apache-2.0
/**
 * Two runs of one seed, side by side (H58; VIEWER_DESIGN §9). Patient for patient: the same seed
 * and content give each arriving patient the same id, arrival and course whatever an agent does
 * (tested in services/sim-engine/tests/test_same_patients_whatever_an_agent_does.py), so a patient
 * in one run is the same patient in the other. And the first moment the two worlds differ.
 */
import type { ViewSource } from "../data/source";
import type { LogEntry, Truth, ViewIndex } from "./types";

/** A change to the truth, as two runs can be compared by: what changed, to what, and when — a
 * bed freed ten minutes later is a different world for those ten minutes (U22). The clock's
 * handles for scheduled events (`finish_event`, `deadline_event`) are left out: they number the
 * clock's own bookkeeping, which an agent's timers shift, not the world. */
function shapeOf(entry: LogEntry): string | null {
  const p = entry.payload ?? {};
  if (entry.kind !== "truth" || typeof p.entityKind !== "string") return null;
  const after = p.after && typeof p.after === "object"
    ? Object.fromEntries(Object.entries(p.after as Record<string, unknown>).filter(([k]) => !k.endsWith("_event")))
    : null;
  return JSON.stringify([entry.simTime, p.entityKind, p.entityId, after]);
}

export interface Divergence {
  simTime: number;
  seqA: number;
  seqB: number;
  a: LogEntry | null;
  b: LogEntry | null;
}

/** The first change to the truth that differs between two runs, reading both an hour at a time
 * and stopping there; none if they never differ. */
export async function firstDivergence(
  a: ViewSource,
  indexA: ViewIndex,
  b: ViewSource,
  indexB: ViewIndex,
): Promise<Divergence | null> {
  const hours = [...new Set([...indexA.hours.map((h) => h[0]), ...indexB.hours.map((h) => h[0])])].sort((x, y) => x - y);
  for (const hour of hours) {
    const left = (await a.chunk(hour)).filter((e) => shapeOf(e) !== null);
    const right = (await b.chunk(hour)).filter((e) => shapeOf(e) !== null);
    const n = Math.max(left.length, right.length);
    for (let i = 0; i < n; i++) {
      const x = left[i] ?? null;
      const y = right[i] ?? null;
      if (!x || !y || shapeOf(x) !== shapeOf(y)) {
        return {
          simTime: Math.min(x?.simTime ?? Infinity, y?.simTime ?? Infinity),
          seqA: x?.seq ?? 0,
          seqB: y?.seq ?? 0,
          a: x,
          b: y,
        };
      }
    }
  }
  return null;
}

export interface PatientSide {
  id: string;
  a: string | null;
  b: string | null;
  differs: boolean;
}

function where(truth: Truth, id: string): string | null {
  const patient = truth.patient?.[id];
  if (!patient) return null;
  const cases = new Set(Object.values(truth.case ?? {}).filter((c) => c.subject === id && c.status === "active").map((c) => c.id));
  const place = Object.values(truth.place ?? {}).find((p) => cases.has(String(p.owner)));
  return place ? place.id : String(patient.unit ?? patient.transit_to ?? "");
}

/** Every patient in either run at the moment, and where each run has them. */
export function patientForPatient(a: Truth, b: Truth): PatientSide[] {
  const ids = [...new Set([...Object.keys(a.patient ?? {}), ...Object.keys(b.patient ?? {})])].sort((x, y) => x.localeCompare(y, undefined, { numeric: true }));
  return ids.map((id) => {
    const left = where(a, id);
    const right = where(b, id);
    return { id, a: left, b: right, differs: left !== right };
  });
}

/** Where the two runs' clock stands: the playhead, kept within the runs' span. Before this the
 * header read the playhead unclamped, so a run that begins after a warm-up showed the warm-up's
 * first day where a single run shows its own first moment (0.10.1, U9). */
export function compareMoment(t: number, begin: number, end: number): number {
  return Math.max(begin, end > 0 ? Math.min(t, end) : t);
}
