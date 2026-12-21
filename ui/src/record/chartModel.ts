// SPDX-License-Identifier: Apache-2.0
/** A patient's bedside observations arranged as a ward chart (0.10.1, 31.5): sets by time, rows
 * by kind of reading, scores at the foot. */
import type { FhirResource } from "../fhir/useFhirSearch";
import { ruleFor, scoreOf } from "../viewer/model/scores";
import type { CallingRule, Layout } from "../viewer/model/types";
import { isGroupOnly } from "./observations";
import type { Observation } from "./types";
import { unitOf } from "./entries";
import { type Concept, conceptWords } from "./words";

/** A reading's short name from the layout's words for its code, if the layout gives one (31.7). */
export function shortName(layout: Layout | null | undefined, code: Concept | undefined): string | null {
  for (const c of code?.coding ?? []) {
    const found = layout?.codes?.find((w) => w.code === c.code && (!w.system || w.system === c.system));
    if (found) return found.label;
  }
  return null;
}

export type O = Observation & FhirResource & Record<string, unknown>;

export interface Row {
  key: string;
  label: string;
  score: boolean;
  rule: CallingRule | null;
}

export interface ChartModel {
  /** The sets' times, oldest first. */
  times: string[];
  rows: Row[];
  /** time -> row key -> the reading */
  cells: Map<string, Map<string, O>>;
}

/** Sets by time, rows by kind of reading, scores at the foot. A panel that only groups others
 * has no row. */
export function chartModel(all: O[], layout: Layout | null | undefined): ChartModel {
  const cells = new Map<string, Map<string, O>>();
  const rows = new Map<string, Row>();
  const newestFirst = [...all].filter((o) => !isGroupOnly(o) && o.effectiveDateTime).sort((a, b) => (b.effectiveDateTime ?? "").localeCompare(a.effectiveDateTime ?? ""));
  for (const o of newestFirst) {
    const coding = (o.code as Concept | undefined)?.coding;
    const def = scoreOf(layout, coding);
    const survey = (o.category ?? []).some((c) => c.coding?.some((x) => x.code === "survey")) && typeof o.valueInteger === "number";
    const name = def?.label ?? shortName(layout, o.code as Concept) ?? conceptWords(o.code as Concept);
    const key = def ? `score:${def.score}` : name;
    const unit = def ? null : unitOf(o);
    if (!rows.has(key)) rows.set(key, { key, label: unit ? `${name} (${unit})` : name, score: !!def || survey, rule: def ? ruleFor(layout, def.score) : null });
    const at = o.effectiveDateTime!;
    if (!cells.has(at)) cells.set(at, new Map());
    const set = cells.get(at)!;
    if (!set.has(key)) set.set(key, o);
  }
  const ordered = [...rows.values()];
  return {
    times: [...cells.keys()].sort(),
    rows: [...ordered.filter((r) => !r.score), ...ordered.filter((r) => r.score)],
    cells,
  };
}

