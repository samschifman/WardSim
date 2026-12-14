// SPDX-License-Identifier: Apache-2.0
/**
 * One thing's history from the index's lookups (H45): read the shard its id names, then only the
 * chunks that shard lists — never a scan of the run.
 */
import type { ViewSource } from "../data/source";
import { sha256Hex } from "./sha256";
import type { LogEntry } from "./types";

export type LookupName = "subjects" | "people" | "devices" | "units";

/** The first two hex digits of the SHA-256 of an id: which shard holds it. */
export function shardOf(id: string): string {
  return sha256Hex(id).slice(0, 2);
}

const FIELD: Record<LookupName, string> = { subjects: "subject", people: "people", devices: "devices", units: "units" };

function about(entry: LogEntry, name: LookupName, id: string): boolean {
  const involves = (entry.payload?.involves ?? {}) as Record<string, unknown>;
  const value = involves[FIELD[name]];
  return value === id || (Array.isArray(value) && value.includes(id));
}

/** The hours with an entry about a thing. */
export async function hoursOf(source: ViewSource, name: LookupName, id: string): Promise<number[]> {
  const table = await source.lookup(name, shardOf(id));
  return table[id] ?? [];
}

/** Every entry about a thing, up to a moment if one is given. */
export async function historyOf(
  source: ViewSource,
  name: LookupName,
  id: string,
  until?: number,
): Promise<LogEntry[]> {
  const out: LogEntry[] = [];
  for (const hour of await hoursOf(source, name, id)) {
    if (until != null && hour * 3600 > until) break;
    for (const entry of await source.chunk(hour)) {
      if (until != null && entry.simTime > until) break;
      if (about(entry, name, id)) out.push(entry);
    }
  }
  return out;
}

/** The moment nearest `t` at which a thing has an entry: the last before it, or the first after. */
export async function nearestMoment(
  source: ViewSource,
  name: LookupName,
  id: string,
  t: number,
): Promise<number | null> {
  const all = await historyOf(source, name, id);
  if (!all.length) return null;
  const before = all.filter((e) => e.simTime <= t);
  return before.length ? before[before.length - 1].simTime : all[0].simTime;
}
