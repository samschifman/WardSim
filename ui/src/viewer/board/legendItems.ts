// SPDX-License-Identifier: Apache-2.0
/** What the legend lists (H49): only the marks drawn on screen now, grouped. */
import { acuityStep } from "../look";
import type { UnitModel } from "../model/units";

export type Size = "tile" | "panel" | "expanded";

export interface Item {
  group: string;
  key: string;
  label: string;
  className: string;
}

export interface LegendExtra {
  /** What the layout calls the acuity need. */
  acuityWord?: string | null;
  lens?: string;
  /** The score marks drawn, and the words for each shade. */
  scoreKey?: { shade: string; words: string }[];
  marked?: boolean;
}

export function legendItems(units: UnitModel[], size: Size, acuityValues: string[] = [], extra: LegendExtra = {}): Item[] {
  const items = new Map<string, Item>();
  const add = (group: string, key: string, label: string, className: string) => items.set(key, { group, key, label, className });
  if (size === "tile") {
    add("Places", "bar", "places in use, as a share", "viewer-usebar-swatch");
    return [...items.values()];
  }
  for (const u of units) {
    for (const c of u.kinds.flatMap((k) => k.places)) {
      if (c.status === "held" && !c.reserved) add("Places", "held", "held by a patient", "viewer-cell held occupied");
      if (c.status !== "held") add("Places", "free", "free", "viewer-cell free");
      if (c.reserved) add("Places", "reserved", "held for someone on their way", "viewer-cell reserved");
      if (!c.staffed) add("Places", "unstaffed", "free, but nobody has room for one more patient", "viewer-cell unstaffed");
      if (c.says) add("Places", "differs", "the record says otherwise", "viewer-cell free differs");
      if (c.work && !c.holder) add("Places", "working", "being worked on: cleaned, made ready", "viewer-cell free working");
      if (c.state === "dirty" && c.status !== "held") add("Places", "dirty", "left to be cleaned", "viewer-cell free state-dirty");
    }
    if (u.waiting.length) add("Patients", "waiting", "waiting: the darker, the longer", "viewer-token");
    if (u.heldElsewhere.length) add("Patients", "elsewhere", "waiting in another unit for a place here", "viewer-token mark-elsewhere");
    if (u.onTheirWay.length) add("Patients", "transit", "on their way here", "viewer-token mark-transit");
    for (const r of u.staff) {
      for (const d of r.dots) {
        add("Staff", `staff-${d.status}`, d.status, `viewer-dot status-${d.status}`);
        if (d.late) add("Staff", "late", "past the end of their shift", "viewer-dot status-busy late");
        if (d.visiting) add("Staff", "visiting", "from another unit", "viewer-dot status-free visiting");
      }
    }
    for (const k of u.kit) {
      for (const d of k.devices) {
        add("Equipment", `device-${d.status}`, d.status, `viewer-square status-${d.status}`);
        if (d.away) add("Equipment", "away", "away at another unit", "viewer-square status-free away");
      }
    }
  }
  // Acuity's colours, most urgent first, each with its value (V1); only when patients are drawn.
  const drawn = units.some((u) => u.waiting.length || u.kinds.some((k) => k.places.some((c) => c.holder)));
  if (drawn) acuityValues.forEach((v, i) => add("Acuity", `acuity-${v}`, v, `viewer-acuity acuity-${acuityStep(acuityValues, v) || i + 1}`));
  // A grey disc says why it is grey (V3): under the Record lens, the record holds no value for them.
  if (drawn && extra.acuityWord)
    add("Acuity", "acuity-none", extra.lens === "record" ? `grey: the record holds no ${extra.acuityWord} for them` : `grey: no ${extra.acuityWord}`, "viewer-acuity acuity-0");
  // A patient's latest score past the hospital's own totals (31.1; decision 436).
  if (drawn && extra.marked) for (const k of extra.scoreKey ?? []) add("Latest score", `score-${k.shade}`, k.words, `viewer-score-mark ${k.shade}`);
  return [...items.values()];
}

