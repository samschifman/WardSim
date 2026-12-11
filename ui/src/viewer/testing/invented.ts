// SPDX-License-Identifier: Apache-2.0
/** An invented hospital for tests: two units whose names mean nothing, so a test passing on it
 * shows the viewer depends on no kind of unit, place, role or device. */
import type { Layout, Truth } from "../model/types";

export const LAYOUT: Layout = {
  board: [
    { unit: "alpha-1", at: { col: 1, row: 1 }, places: [{ kind: "nook", label: "Nooks", one: "nook" }] },
    { unit: "beta-1", at: { col: 2, row: 1 }, places: [{ kind: "cot", label: "Cots", one: "cot" }] },
  ],
  acuity: "urgency",
  strips: [],
  chart: [],
  devices: [{ kind: "widget", label: "Widgets", one: "widget" }],
};

const NOW = 10 * 3600;

export function inventedTruth(): Truth {
  const place = (id: string, unit: string, kind: string, extra: Record<string, unknown> = {}) => ({
    id, unit, place_kind: kind, status: "free", state: "", staffed: true, owner: null, ...extra,
  });
  const person = (id: string, extra: Record<string, unknown>) => ({
    id, unit: "alpha-1", home_unit: "alpha-1", roles: ["helper"], on_shift: true, status: "free", inbox: [], ...extra,
  });
  return {
    place: {
      "alpha-1/nook-1": place("alpha-1/nook-1", "alpha-1", "nook", { status: "held", owner: "case/p/a/1/1" }),
      "alpha-1/nook-2": place("alpha-1/nook-2", "alpha-1", "nook", { staffed: false }),
      "beta-1/cot-1": place("beta-1/cot-1", "beta-1", "cot", { status: "held", owner: "reserved:p/a/2" }),
      "beta-1/cot-2": place("beta-1/cot-2", "beta-1", "cot"),
    },
    case: {
      "case/p/a/1/1": { id: "case/p/a/1/1", unit: "alpha-1", subject: "p/a/1", status: "active" },
      "case/p/a/2/1": { id: "case/p/a/2/1", unit: "alpha-1", subject: "p/a/2", status: "active" },
      "case/p/b/9/1": { id: "case/p/b/9/1", unit: "beta-1", subject: "p/b/9", subject_kind: "patient", status: "done", finished: NOW - 1200 },
    },
    step: {
      "s1": { id: "s1", unit: "alpha-1", case: "case/p/a/2/1", name: "look", status: "ready", ready_since: NOW - 5400 },
    },
    patient: {
      "p/a/1": { id: "p/a/1", status: "in_care", unit: "alpha-1", needs: { urgency: "2" }, arrived: NOW - 1800 },
      "p/a/2": { id: "p/a/2", status: "in_care", unit: "alpha-1", needs: { urgency: "4" }, arrived: NOW - 7200, reserved: "beta-1/cot-1" },
      "p/b/9": { id: "p/b/9", status: "in_care", unit: null, transit_from: "beta-1", transit_to: "alpha-1", needs: { urgency: "3" }, arrived: NOW - 9000 },
    },
    person: {
      "alpha-1/helper/day-1": person("alpha-1/helper/day-1", { status: "busy", inbox: ["m1", "m2"] }),
      "alpha-1/helper/day-2": person("alpha-1/helper/day-2", { status: "absent" }),
      "alpha-1/helper/day-3": person("alpha-1/helper/day-3", { status: "busy", on_shift: false }),
      "beta-1/helper/day-1": person("beta-1/helper/day-1", { home_unit: "beta-1" }),
    },
    equipment: {
      "alpha-1/widget-1": { id: "alpha-1/widget-1", unit: "alpha-1", equipment_kind: "widget", status: "held", location: "alpha-1/nook-1" },
      "alpha-1/widget-2": { id: "alpha-1/widget-2", unit: "alpha-1", equipment_kind: "widget", status: "faulty" },
      "alpha-1/widget-3": { id: "alpha-1/widget-3", unit: "alpha-1", equipment_kind: "widget", status: "free", lent_to: "beta-1" },
    },
    request: {
      "r1": { id: "r1", service: "fetching", from_unit: "alpha-1", answered_by: "beta-1", status: "answered", subject: "p/a/2", opened: NOW - 3600 },
      "r2": { id: "r2", service: "guessing", from_unit: "alpha-1", answered_by: "stand-in", status: "open", subject: "p/a/1", opened: NOW - 600 },
    },
  } as unknown as Truth;
}

export const INVENTED_NOW = NOW;
