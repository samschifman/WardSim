// SPDX-License-Identifier: Apache-2.0
/**
 * What a unit shows (H49; VIEWER_DESIGN §4a): one model for every unit, built from the truth at
 * the playhead. It never asks what kind of unit, place, role, device or service anything is —
 * those are codes it carries through, and words come from the layout (rule 2).
 */
import { type KindRow, type PlaceCell, boardModel, recordId } from "./board";
import type { Entity, FhirResource, Layout, Truth } from "./types";

export interface Waiting {
  subject: string;
  /** What the subject is — a patient, or a place being cleaned or turned over (U13). */
  kind: string;
  step: string;
  /** Simulated seconds waited so far. */
  waited: number;
}

export interface StaffDot {
  id: string;
  role: string;
  status: string;
  /** Busy past the end of their shift. */
  late: boolean;
  /** Working here, from another unit. */
  visiting: boolean;
  messages: number;
}

export interface RoleRow {
  role: string;
  dots: StaffDot[];
  free: number;
  /** On shift by the roster: their home unit is here and they are on shift. */
  rostered: number;
  absent: number;
}

export interface DeviceSquare {
  id: string;
  status: string;
  /** Lent to another unit, or borrowed from one. */
  away: string | null;
  at: string | null;
}

export interface KitRow {
  kind: string;
  label: string;
  devices: DeviceSquare[];
  free: number;
  outOfService: number;
  /** The unit that owns them, if not this one: devices borrowed in. */
  owner: string | null;
}

export interface Asked {
  service: string;
  count: number;
  oldest: number;
  standIn: boolean;
}

export interface UnitModel {
  unit: string;
  name: string;
  at: { col: number; row: number; width: number; height: number };
  kinds: KindRow[];
  waiting: Waiting[];
  heldElsewhere: { subject: string; from: string | null; since: number | null; transit: boolean }[];
  /** Patients being taken here between units now (H55): the transit lane. */
  onTheirWay: { subject: string; from: string | null }[];
  /** Patients whose time here ended in the last hour (H55). */
  leftLastHour: { subject: string; at: number }[];
  staff: RoleRow[];
  kit: KitRow[];
  waitingOn: { cause: string; count: number }[];
  askedOfOthers: Asked[];
  askedOfThis: Asked[];
  /** Patients with a place here, against people of each role responsible for them. */
  placesInUse: number;
  placesTotal: number;
}

export interface HospitalLine {
  inBuilding: number;
  arrivedLastHour: number;
  movingBetweenUnits: number;
  placesFree: number;
  staffAbsent: number;
}

const OUT_OF_SERVICE = new Set(["faulty", "maintenance"]);

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function num(v: unknown): number | null {
  return typeof v === "number" ? v : null;
}

function list(v: unknown): string[] {
  return Array.isArray(v) ? v.map(String) : [];
}

function values(truth: Truth, kind: string): Entity[] {
  return Object.values(truth[kind] ?? {});
}

function asked(requests: Entity[], now: number): Asked[] {
  const by = new Map<string, Asked>();
  for (const r of requests) {
    const service = str(r.service);
    const opened = num(r.opened) ?? now;
    const row = by.get(service) ?? { service, count: 0, oldest: 0, standIn: false };
    row.count += 1;
    row.oldest = Math.max(row.oldest, now - opened);
    row.standIn ||= r.answered_by === "stand-in";
    by.set(service, row);
  }
  return [...by.values()].sort((a, b) => a.service.localeCompare(b.service));
}

export function unitModels(
  layout: Layout,
  truth: Truth,
  record: Record<string, FhirResource>,
  now: number,
): UnitModel[] {
  const panels = boardModel(layout, truth, record);
  const cases = truth.case ?? {};
  const steps = values(truth, "step");
  const people = values(truth, "person");
  const devices = values(truth, "equipment");
  const patients = values(truth, "patient");
  const requests = values(truth, "request").filter((r) => r.status !== "done");
  const places = truth.place ?? {};
  const deviceWords = new Map(layout.devices.map((d) => [d.kind, d]));

  return panels.map((panel) => {
    const unit = panel.unit;
    // One entry a subject: the steps it is ready for, and how long since the first was ready.
    const bySubject = new Map<string, Waiting>();
    for (const s of steps) {
      if (s.unit !== unit || (s.status !== "ready" && s.status !== "queued")) continue;
      const subject = str(cases[str(s.case)]?.subject) || str(s.case);
      const waited = now - (num(s.ready_since) ?? now);
      const known = bySubject.get(subject);
      if (known) {
        known.step = [...new Set([...known.step.split(", "), str(s.name)])].sort().join(", ");
        known.waited = Math.max(known.waited, waited);
      } else {
        bySubject.set(subject, { subject, kind: str(cases[str(s.case)]?.subject_kind) || "patient", step: str(s.name), waited });
      }
    }
    const waiting = [...bySubject.values()].sort(
      (a, b) => b.waited - a.waited || a.subject.localeCompare(b.subject),
    );

    const heldElsewhere = patients
      .filter((p) => {
        const reserved = str(p.reserved);
        const placeUnit = reserved ? str(places[reserved]?.unit) : "";
        return placeUnit === unit && p.unit !== unit && p.transit_to !== unit;
      })
      .map((p) => ({ subject: p.id, from: str(p.unit) || str(p.transit_from) || null, since: null, transit: false }))
      .sort((a, b) => a.subject.localeCompare(b.subject));
    const onTheirWay = patients
      .filter((p) => p.transit_to === unit)
      .map((p) => ({ subject: p.id, from: str(p.transit_from) || null }))
      .sort((a, b) => a.subject.localeCompare(b.subject));
    const leftBy = new Map<string, number>();
    for (const c of Object.values(cases)) {
      const finished = num(c.finished);
      if (c.unit !== unit || c.status !== "done" || c.subject_kind !== "patient" || finished == null) continue;
      if (finished < now - 3600 || finished > now) continue;
      const subject = str(c.subject);
      const stillHere = Object.values(cases).some((o) => o.unit === unit && o.status === "active" && o.subject === subject);
      if (!stillHere) leftBy.set(subject, Math.max(leftBy.get(subject) ?? 0, finished));
    }
    const leftLastHour = [...leftBy].map(([subject, at]) => ({ subject, at })).sort((a, b) => b.at - a.at);

    const here = people.filter((p) => p.unit === unit && (p.on_shift || p.status === "busy" || p.status === "absent"));
    const roles = new Map<string, RoleRow>();
    for (const person of people) {
      for (const role of list(person.roles)) {
        const atHome = person.home_unit === unit || (!person.home_unit && person.unit === unit);
        const working = here.includes(person);
        if (!atHome && !working) continue;
        const row = roles.get(role) ?? { role, dots: [], free: 0, rostered: 0, absent: 0 };
        if (atHome && person.on_shift) row.rostered += 1;
        if (person.status === "absent" && atHome) row.absent += 1;
        if (working && (person.on_shift || person.status !== "free")) {
          row.dots.push({
            id: person.id,
            role,
            status: str(person.status),
            late: !person.on_shift && person.status === "busy",
            visiting: !atHome,
            messages: list(person.inbox).length,
          });
          if (person.status === "free") row.free += 1;
        }
        roles.set(role, row);
      }
    }
    const staff = [...roles.values()]
      .filter((r) => r.dots.length > 0 || r.rostered > 0)
      .map((r) => ({ ...r, dots: r.dots.sort((a, b) => a.id.localeCompare(b.id)) }))
      .sort((a, b) => a.role.localeCompare(b.role));

    const kits = new Map<string, KitRow>();
    for (const d of devices) {
      const owned = d.unit === unit;
      const borrowed = d.lent_to === unit && !owned;
      if (!owned && !borrowed) continue;
      const kind = str(d.equipment_kind);
      const key = `${kind}|${borrowed ? str(d.unit) : ""}`;
      const row = kits.get(key) ?? {
        kind,
        label: deviceWords.get(kind)?.label ?? kind,
        devices: [],
        free: 0,
        outOfService: 0,
        owner: borrowed ? str(d.unit) : null,
      };
      const status = str(d.status);
      row.devices.push({ id: d.id, status, away: owned ? str(d.lent_to) || null : str(d.unit), at: str(d.location) || null });
      if (status === "free") row.free += 1;
      if (OUT_OF_SERVICE.has(status)) row.outOfService += 1;
      kits.set(key, row);
    }
    const kit = [...kits.values()]
      .map((k) => ({ ...k, devices: k.devices.sort((a, b) => a.id.localeCompare(b.id)) }))
      .sort((a, b) => (a.owner ?? "").localeCompare(b.owner ?? "") || a.kind.localeCompare(b.kind));

    // Asked of others: what this unit is still waiting on — the request's patient is still here,
    // or it is not about a patient. A patient who has gone on is no longer waiting here.
    const fromHere = requests.filter((r) => {
      if (r.from_unit !== unit) return false;
      if (r.subject_kind && r.subject_kind !== "patient") return true;
      const patient = truth.patient?.[str(r.subject)];
      return !patient || patient.unit === unit;
    });
    const toHere = requests.filter((r) => r.answered_by === unit);
    const causes = new Map<string, number>();
    const subjectsHere = new Set(Object.values(cases).filter((c) => c.unit === unit && c.status === "active").map((c) => str(c.subject)));
    for (const r of fromHere) if (subjectsHere.has(str(r.subject))) causes.set(`asked: ${str(r.service)}`, (causes.get(`asked: ${str(r.service)}`) ?? 0) + 1);
    for (const w of waiting) for (const step of w.step.split(", ")) causes.set(step, (causes.get(step) ?? 0) + 1);

    const cells = panel.kinds.flatMap((k) => k.places);
    return {
      ...panel,
      waiting,
      heldElsewhere,
      onTheirWay,
      leftLastHour,
      staff,
      kit,
      waitingOn: [...causes].map(([cause, count]) => ({ cause, count })).sort((a, b) => b.count - a.count || a.cause.localeCompare(b.cause)),
      askedOfOthers: asked(fromHere, now),
      askedOfThis: asked(toHere, now),
      placesInUse: cells.filter((c) => c.status === "held").length,
      placesTotal: cells.length,
    };
  });
}

export function hospitalLine(truth: Truth, now: number): HospitalLine {
  const patients = values(truth, "patient").filter((p) => p.status !== "departed");
  return {
    inBuilding: patients.length,
    arrivedLastHour: patients.filter((p) => (num(p.arrived) ?? -Infinity) >= now - 3600).length,
    movingBetweenUnits: patients.filter((p) => p.reserved || p.transit_to).length,
    placesFree: values(truth, "place").filter((p) => p.status === "free" && p.staffed !== false).length,
    staffAbsent: values(truth, "person").filter((p) => p.status === "absent").length,
  };
}

/** The acuity a token carries: the patient's value of the need the layout names, or none. */
export function acuityOf(layout: Layout, truth: Truth, subject: string | null): string | null {
  if (!subject || !layout.acuity) return null;
  const patient = truth.patient?.[subject];
  if (!patient) return null;
  const needs = patient.needs as Record<string, string> | undefined;
  return needs?.[layout.acuity] ?? (str(patient.acuity) || null);
}

/** The devices at a place, for the mark on its cell. */
export function devicesAt(truth: Truth, place: string): string[] {
  return values(truth, "equipment")
    .filter((d) => d.location === place)
    .map((d) => d.id)
    .sort();
}

export type { KindRow, PlaceCell };
export { recordId };
