// SPDX-License-Identifier: Apache-2.0
/** An entry of the run log in plain words, and where it came from. */
import type { LogEntry } from "../model/types";

function s(v: unknown): string {
  return typeof v === "string" ? v : v == null ? "" : String(v);
}

export function entryWords(entry: LogEntry): string {
  const p = entry.payload ?? {};
  if (entry.kind === "truth" && p.entityKind) {
    const before = (p.before ?? {}) as Record<string, unknown>;
    const after = (p.after ?? null) as Record<string, unknown> | null;
    if (!after) return `${s(p.entityKind)} ${s(p.entityId)} left memory`;
    if (!p.before) return `${s(p.entityKind)} ${s(p.entityId)} began`;
    const changed = Object.keys(after).filter((k) => JSON.stringify(after[k]) !== JSON.stringify(before[k]) && k !== "finish_event" && k !== "deadline_event");
    const status = changed.includes("status") ? `: ${s(before.status)} → ${s(after.status)}` : "";
    return `${s(p.entityKind)} ${s(p.entityId)} changed${status}${changed.length && !status ? ` (${changed.slice(0, 3).join(", ")})` : ""}`;
  }
  if (entry.kind === "truth" && p.event) {
    const rest = Object.entries(p)
      .filter(([k]) => !["event", "involves"].includes(k))
      .slice(0, 4)
      .map(([k, v]) => `${k} ${typeof v === "object" ? JSON.stringify(v) : s(v)}`);
    return `${s(p.event).replace(/_/g, " ")}${rest.length ? ` — ${rest.join(", ")}` : ""}`;
  }
  if (entry.kind === "record") return `the record: ${s(p.address)} written`;
  if (entry.kind === "disruption") return `disruption: ${s(p.name) || s(p.change)}${p.description ? ` — ${s(p.description)}` : ""}`;
  return `${entry.kind}${p.event ? `: ${s(p.event)}` : ""}`;
}

/** Where an entry came from: the world, a member of staff, or a write from outside. */
export function entrySource(entry: LogEntry): string {
  const actor = entry.actor ?? "";
  if (entry.kind.startsWith("agent")) return `from outside (${actor || "an agent"})`;
  if (actor && actor.split("/").length >= 3) return `a member of staff (${actor})`;
  if (entry.kind === "disruption") return "a disruption";
  return actor ? `the world (${actor})` : "the world";
}
