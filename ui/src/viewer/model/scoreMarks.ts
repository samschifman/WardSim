// SPDX-License-Identifier: Apache-2.0
/**
 * Which patients on the board carry a score mark (0.10.1, 31.1): those whose latest score is at or
 * past the total at which their ward's own rule asks for a review. Under the Truth lens the score
 * is the world's (the last one measured); under the Record lens it is the record's newest score
 * Observation. The rule and the score's codes come from the run's layout (decision 436).
 */
import type { ScoreMark } from "../look";
import { locations } from "../data/names";
import type { ViewSource } from "../data/source";
import { recordId } from "./board";
import { ruleFor, scoreOf, shadeOf } from "./scores";
import type { FhirResource, Layout, Pointers, Truth } from "./types";

/** By the truth: each patient's last measured score, by their own unit's rule. */
export function truthScoreMarks(layout: Layout | null, truth: Truth): Map<string, ScoreMark> {
  const marks = new Map<string, ScoreMark>();
  if (!layout?.calls?.length) return marks;
  for (const patient of Object.values(truth.patient ?? {})) {
    const last = (patient.clinical as { last?: { score?: unknown } } | undefined)?.last;
    const total = typeof last?.score === "number" ? last.score : null;
    if (total == null) continue;
    const own = layout.calls.find((c) => c.unit === patient.unit) ?? null;
    const shade = shadeOf(total, own);
    if (shade) marks.set(patient.id, { total, shade });
  }
  return marks;
}

/** By the record: each patient's newest score Observation, keyed as the Record lens draws them
 * (`Patient/<record id>`). Only the newest few writes about each patient are read. */
export async function recordScoreMarks(
  source: ViewSource,
  layout: Layout | null,
  record: Pointers,
  known: Map<string, FhirResource>,
): Promise<Map<string, ScoreMark>> {
  const marks = new Map<string, ScoreMark>();
  if (!layout?.scores?.length) return marks;
  const byPatient = new Map<string, [string, [number, number, (string | null)?]][]>();
  for (const [address, pointer] of Object.entries(record)) {
    const about = pointer[2];
    if (!about || !address.startsWith("Observation/")) continue;
    const list = byPatient.get(about) ?? [];
    list.push([address, pointer]);
    byPatient.set(about, list);
  }
  const newest: Pointers = {};
  for (const list of byPatient.values()) {
    list.sort((a, b) => b[1][0] - a[1][0] || b[1][1] - a[1][1]);
    for (const [address, pointer] of list.slice(0, 4)) newest[address] = pointer;
  }
  const bodies = await locations(source, newest, known, ["Observation/"]);
  for (const [patient, list] of byPatient) {
    for (const [address] of list.slice(0, 4)) {
      const body = bodies[address] as FhirResource & { code?: { coding?: { system?: string; code?: string }[] }; valueInteger?: number };
      const def = body ? scoreOf(layout, body.code?.coding) : null;
      if (!def || typeof body.valueInteger !== "number") continue;
      const shade = shadeOf(body.valueInteger, ruleFor(layout, def.score));
      if (shade) marks.set(`Patient/${recordId(patient)}`, { total: body.valueInteger, shade });
      break;
    }
  }
  return marks;
}
