// SPDX-License-Identifier: Apache-2.0
/** Searches of the record outside a table: how many there are, and the resources themselves. */
import { useEffect, useState } from "react";

/** How many of a search the record holds. */
export function useCount(type: string, params: Record<string, string> | null, refreshKey?: number): number | null {
  const [count, setCount] = useState<{ key: string; n: number | null } | null>(null);
  const key = params ? `${type}?${new URLSearchParams({ ...params, _summary: "count" }).toString()}` : null;
  useEffect(() => {
    if (!key) return;
    let live = true;
    fetch(`/fhir/${key}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((b: { total?: number } | null) => live && setCount({ key, n: typeof b?.total === "number" ? b.total : null }))
      .catch(() => live && setCount({ key, n: null }));
    return () => {
      live = false;
    };
  }, [key, refreshKey]);
  return count?.key === key ? count.n : null;
}

/** One search of the record: the resources found, and how many there are in all. */
export async function searchRecord<T>(type: string, params: Record<string, string>): Promise<{ entries: T[]; total: number }> {
  const res = await fetch(`/fhir/${type}?${new URLSearchParams(params).toString()}`);
  if (!res.ok) throw new Error(`FHIR ${res.status}`);
  const bundle = (await res.json()) as { total?: number; entry?: { resource: T }[] };
  return { entries: bundle.entry?.map((e) => e.resource) ?? [], total: bundle.total ?? 0 };
}

/** How many each of several groups of searches finds, summed within a group; null until read. */
export function useCounts(groups: Record<string, { type: string; params: Record<string, string> }[]>, refreshKey?: number): Record<string, number | null> {
  const key = JSON.stringify(groups);
  const [found, setFound] = useState<{ key: string; counts: Record<string, number | null> } | null>(null);
  useEffect(() => {
    let live = true;
    const asked = JSON.parse(key) as typeof groups;
    Promise.all(
      Object.entries(asked).map(async ([name, searches]) => {
        try {
          const totals = await Promise.all(searches.map((s) => searchRecord(s.type, { ...s.params, _summary: "count" }).then((r) => r.total)));
          return [name, totals.reduce((a, b) => a + b, 0)] as const;
        } catch {
          return [name, null] as const;
        }
      }),
    ).then((pairs) => live && setFound({ key, counts: Object.fromEntries(pairs) }));
    return () => {
      live = false;
    };
  }, [key, refreshKey]);
  return found?.key === key ? found.counts : {};
}
