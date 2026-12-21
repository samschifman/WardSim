// SPDX-License-Identifier: Apache-2.0
/** What a record page loads: a whole history through the lookups, and resources at the playhead. */
import { useEffect, useState } from "react";

import type { ViewSource } from "../data/source";
import { historyOf, type LookupName } from "../model/history";
import { recordOf } from "../model/reducer";
import type { FhirResource, LogEntry, Pointers } from "../model/types";

/** A value loaded for a key. While the next key's loads, the last one stays shown if it is of
 * the same ``family`` — the same thing at another moment — rather than emptying on every tick
 * (U16); another thing's is never shown as this one's. */
export function useAsync<T>(make: () => Promise<T>, key: string, initial: T, family?: string): T {
  const [value, setValue] = useState<{ key: string; family?: string; value: T }>({ key: "", value: initial });
  useEffect(() => {
    let live = true;
    make().then((v) => live && setValue({ key, family, value: v }));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  if (value.key === key) return value.value;
  return family !== undefined && value.family === family ? value.value : initial;
}

export function useHistory(source: ViewSource, name: LookupName, id: string, t: number): LogEntry[] {
  return useAsync(() => historyOf(source, name, id, t), `${name}|${id}|${Math.floor(t)}`, [], `${name}|${id}`);
}

/** The same, or null while it is still being read: a page can then say it is reading rather than
 * that there is nothing (CHANGES_NEEDED 30.15). */
export function useHistoryRead(source: ViewSource, name: LookupName, id: string, t: number): LogEntry[] | null {
  return useAsync<LogEntry[] | null>(() => historyOf(source, name, id, t), `${name}|${id}|${Math.floor(t)}`, null, `${name}|${id}`);
}

/** Resources as the record held them at the playhead, by address. */
export function useResources(source: ViewSource, record: Pointers, addresses: string[], seq: number): Record<string, FhirResource> {
  const key = `${seq}|${addresses.join(",")}`;
  return useAsync(
    async () => {
      const out: Record<string, FhirResource> = {};
      for (const a of addresses) {
        const r = await recordOf(source, record, a);
        if (r) out[a] = r;
      }
      return out;
    },
    key,
    {},
    addresses.join(","),
  );
}

/** Every reference a resource makes: "Type/id". */
export function referencesOf(resource: FhirResource): string[] {
  return [...new Set([...JSON.stringify(resource).matchAll(/"reference":"([A-Za-z]+\/[^"]+)"/g)].map((m) => m[1]))];
}

/** A resource in a few words: its name, code, status or type, whatever it has. */
export function says(resource: FhirResource | undefined): string {
  if (!resource) return "";
  const r = resource as Record<string, unknown>;
  const code = r.code as { coding?: { display?: string; code?: string }[]; text?: string } | undefined;
  const parts = [
    typeof r.name === "string" ? r.name : Array.isArray(r.name) ? JSON.stringify(r.name[0]).replace(/[{}"[\]]/g, " ").trim() : "",
    code?.text ?? code?.coding?.[0]?.display ?? code?.coding?.[0]?.code ?? "",
    typeof r.status === "string" ? r.status : "",
    typeof r.intent === "string" ? r.intent : "",
  ].filter(Boolean);
  return parts.join(" · ").slice(0, 80);
}
