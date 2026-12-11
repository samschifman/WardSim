// SPDX-License-Identifier: Apache-2.0
import type { ViewSource } from "./source";
import type { FhirResource, Pointers } from "../model/types";

/** The record bodies a view names things by at a state — Locations for the board; Patients and
 * Devices for the lists — each as the state's pointer names it: the write, not the address, so a
 * status or a name that changed is shown as it stood at that moment, going back as well as
 * forward (U1). Bodies already read are kept by write, up to a bound (U9). */
export async function locations(
  source: ViewSource,
  record: Pointers,
  known: Map<string, FhirResource>,
  prefixes: string[] = ["Location/"],
): Promise<Record<string, FhirResource>> {
  const out: Record<string, FhirResource> = {};
  const byHour = new Map<number, Record<string, FhirResource>>();
  if (known.size > 20000) known.clear();
  for (const [address, [hour, seq]] of Object.entries(record)) {
    if (!prefixes.some((p) => address.startsWith(p))) continue;
    const write = `${hour}:${seq}`;
    let body = known.get(write);
    if (!body) {
      if (!byHour.has(hour)) byHour.set(hour, await source.record(hour));
      body = byHour.get(hour)?.[String(seq)];
      if (body) known.set(write, body);
    }
    if (body) out[address] = body;
  }
  return out;
}
