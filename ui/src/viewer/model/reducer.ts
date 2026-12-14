// SPDX-License-Identifier: Apache-2.0
/**
 * The viewer's reducer: the state at a moment, from one keyframe and the chunks after it. It must
 * agree with the reference reducer, `wardsim_kernel.view` (tested against the committed fixture).
 * The picture is a pure function of the playhead: nothing here depends on how the viewer got there.
 */
import type { ViewSource } from "../data/source";
import type { FhirResource, LogEntry, Pointers, State, Truth, ViewIndex } from "./types";

const HOUR = 3600;

export function hourOf(simTime: number): number {
  return Math.floor(simTime / HOUR);
}

/** Apply one chunk entry forward, in place. */
export function applyEntry(entry: LogEntry, truth: Truth, record: Pointers, hour: number): void {
  const p = entry.payload ?? {};
  if (entry.kind === "truth" && typeof p.entityKind === "string") {
    const kind = p.entityKind;
    const id = String(p.entityId);
    const after = p.after as Truth[string][string] | null | undefined;
    if (after == null) {
      if (truth[kind]) delete truth[kind][id];
      // What the record says of a thing gone from the truth is no longer part of the state
      // (format 2): its history reaches it.
      for (const [address, at] of Object.entries(record)) if (at[2] === id) delete record[address];
    } else {
      (truth[kind] ??= {})[id] = after;
    }
  } else if (entry.kind === "record" && typeof p.address === "string" && p.deleted) {
    delete record[p.address]; // deleted by an agent (A17)
  } else if (entry.kind === "record" && typeof p.address === "string") {
    record[p.address] = [hour, entry.seq, typeof p.about === "string" ? p.about : null];
  }
}

/** The hour whose chunk holds `seq`, or the last before it. */
export function hourHolding(index: ViewIndex, seq: number): number {
  let found = 0;
  for (const [hour, first] of index.hours) {
    if (first > seq) break;
    found = hour;
  }
  return found;
}

function keyFor(index: ViewIndex, hour: number): number {
  // A run from a snapshot has no key at hour zero: its first key is where it begins (R1-8).
  let best = index.keys.length ? Math.min(...index.keys) : 0;
  for (const k of index.keys) if (k <= hour && k > best) best = k;
  return best;
}

function clone<T>(value: T): T {
  return structuredClone(value);
}

/** The state after entry `seq`. */
export async function stateAtSeq(source: ViewSource, index: ViewIndex, seq: number): Promise<State> {
  return reduce(source, index, hourHolding(index, seq), (e) => e.seq <= seq);
}

/** The state at simulated time `t`: every entry at or before it applied. */
export async function stateAtTime(source: ViewSource, index: ViewIndex, t: number): Promise<State> {
  return reduce(source, index, hourOf(t), (e) => e.simTime <= t, t);
}

async function reduce(
  source: ViewSource,
  index: ViewIndex,
  hour: number,
  keep: (e: LogEntry) => boolean,
  t?: number,
): Promise<State> {
  const start = keyFor(index, hour);
  const key = await source.key(start);
  const truth = clone(key.truth);
  const record = clone(key.record);
  // A moment with no entry since its key has the key's seq, not 0 (U4).
  let seq = key.seq ?? 0;
  let simTime = start * HOUR;
  for (let h = start; h <= hour; h++) {
    for (const entry of await source.chunk(h)) {
      if (!keep(entry)) break;
      applyEntry(entry, truth, record, h);
      seq = entry.seq;
      simTime = entry.simTime;
    }
  }
  return { seq, simTime: t ?? simTime, truth, record };
}

/** The bodies of the record at a state: "Type/id" -> resource. Reads each hour's file once. */
export async function recordBodies(source: ViewSource, record: Pointers): Promise<Record<string, FhirResource>> {
  const byHour = new Map<number, Record<string, FhirResource>>();
  const out: Record<string, FhirResource> = {};
  for (const [address, [hour, seq]] of Object.entries(record)) {
    if (!byHour.has(hour)) byHour.set(hour, await source.record(hour));
    const body = byHour.get(hour)?.[String(seq)];
    if (body) out[address] = body;
  }
  return out;
}

/** One record resource as it stood at a state, or nothing. */
export async function recordOf(
  source: ViewSource,
  record: Pointers,
  address: string,
): Promise<FhirResource | null> {
  const at = record[address];
  if (!at) return null;
  const bodies = await source.record(at[0]);
  return bodies[String(at[1])] ?? null;
}
