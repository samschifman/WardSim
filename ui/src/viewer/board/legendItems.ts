// SPDX-License-Identifier: Apache-2.0
/** What the legend lists (H49): only the marks drawn on screen now, grouped. */
import type { UnitModel } from "../model/units";

export type Size = "tile" | "panel" | "expanded";

export interface Item {
  group: string;
  key: string;
  label: string;
  className: string;
}

export function legendItems(units: UnitModel[], size: Size): Item[] {
  const items = new Map<string, Item>();
  const add = (group: string, key: string, label: string, className: string) => items.set(key, { group, key, label, className });
  if (size === "tile") {
    add("Places", "bar", "places in use, as a share", "viewer-usebar-swatch");
    return [...items.values()];
  }
  for (const u of units) {
    for (const c of u.kinds.flatMap((k) => k.places)) {
      if (c.status === "held" && !c.reserved) add("Places", "held", "held by a patient", "viewer-cell held");
      if (c.status !== "held") add("Places", "free", "free", "viewer-cell free");
      if (c.reserved) add("Places", "reserved", "held for someone on their way", "viewer-cell reserved");
      if (!c.staffed) add("Places", "unstaffed", "free, but nobody has room for one more patient", "viewer-cell unstaffed");
      if (c.says) add("Places", "differs", "the record says otherwise", "viewer-cell free differs");
    }
    if (u.waiting.length) add("Patients", "waiting", "waiting: the darker, the longer", "viewer-token");
    if (u.heldElsewhere.some((h) => !h.transit)) add("Patients", "elsewhere", "held in another unit for a place here", "viewer-token mark-elsewhere");
    if (u.heldElsewhere.some((h) => h.transit)) add("Patients", "transit", "on their way here", "viewer-token mark-transit");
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
  return [...items.values()];
}

