// SPDX-License-Identifier: Apache-2.0
/**
 * The board and lists under the Record lens (H53; VIEWER_DESIGN §4.3): built from record resources
 * only — never the truth — so they show what an agent can read. The same shapes as the truth's
 * models, so the same components draw them.
 */
import type { PlaceCell } from "./board";
import type { FhirResource, Layout } from "./types";
import type { HospitalLine, RoleRow, UnitModel } from "./units";

type Res = FhirResource & Record<string, unknown>;

function ref(value: unknown): string {
  return typeof (value as { reference?: unknown })?.reference === "string" ? String((value as { reference: string }).reference) : "";
}

function codeOf(value: unknown): string {
  const v = value as { code?: string; coding?: { code?: string }[] } | undefined;
  return v?.code ?? v?.coding?.[0]?.code ?? "";
}

function of(record: Record<string, FhirResource>, type: string): Res[] {
  return Object.entries(record)
    .filter(([address]) => address.startsWith(`${type}/`))
    .map(([, r]) => r as Res);
}

const OPEN = new Set(["planned", "arrived", "triaged", "in-progress", "onleave"]);

export function openEncounters(record: Record<string, FhirResource>): Res[] {
  return of(record, "Encounter").filter((e) => OPEN.has(String(e.status)));
}

function encounterPlaces(e: Res): string[] {
  return ((e.location as { location?: unknown; status?: string }[] | undefined) ?? [])
    .filter((l) => !l.status || l.status === "active")
    .map((l) => ref(l.location));
}

function started(e: Res): number | null {
  const start = (e.period as { start?: string } | undefined)?.start;
  return start ? Date.parse(start) : null;
}

function state(r: Res): string {
  const ext = (r.extension as { url?: string; valueString?: string }[] | undefined) ?? [];
  return ext.find((x) => x.url?.endsWith("/state"))?.valueString ?? "";
}

/** `nowMs`: the simulated moment as a calendar time, to age what the record dates. */
export function recordUnitModels(layout: Layout, record: Record<string, FhirResource>, nowMs: number | null): UnitModel[] {
  const locations = of(record, "Location");
  const encounters = openEncounters(record);
  const holders = new Map<string, string>();
  for (const e of encounters) for (const place of encounterPlaces(e)) holders.set(place, ref(e.subject));
  const roles = of(record, "PractitionerRole");
  const devices = of(record, "Device");
  return layout.board.map((spec) => {
    const unitAddress = `Location/${spec.unit.replace(/[^A-Za-z0-9\-.]/g, "-")}`;
    const unit = record[unitAddress] as Res | undefined;
    const kinds = spec.places.map((words) => {
      const places: PlaceCell[] = locations
        .filter((l) => ref(l.partOf) === unitAddress && codeOf((l.type as unknown[] | undefined)?.[0]) === words.kind)
        .sort((a, b) => String(a.id).localeCompare(String(b.id), undefined, { numeric: true }))
        .map((l) => {
          const code = codeOf(l.operationalStatus);
          const address = `Location/${l.id}`;
          return {
            id: address,
            name: typeof l.name === "string" ? l.name : String(l.id),
            status: code === "O" ? "held" : "free",
            state: state(l),
            staffed: code !== "C",
            holder: holders.get(address) ?? null,
            reserved: false,
          };
        });
      return { kind: words.kind, label: words.label, places, inUse: places.filter((p) => p.status === "held").length };
    });
    const placeAddresses = new Set(kinds.flatMap((k) => k.places.map((p) => p.id)));
    const waiting = encounters
      .filter((e) => encounterPlaces(e).includes(unitAddress) && !encounterPlaces(e).some((p) => placeAddresses.has(p)))
      .map((e) => ({ subject: ref(e.subject), kind: "patient", step: String(e.status), waited: nowMs != null && started(e) != null ? Math.max(0, (nowMs - started(e)!) / 1000) : 0 }));
    const byRole = new Map<string, RoleRow>();
    for (const r of roles.filter((r) => ((r.location as unknown[] | undefined) ?? []).some((l) => ref(l) === unitAddress))) {
      const role = codeOf((r.code as unknown[] | undefined)?.[0]);
      const row = byRole.get(role) ?? { role, dots: [], free: 0, rostered: 0, absent: 0 };
      const active = r.active !== false;
      row.dots.push({ id: `PractitionerRole/${r.id}`, role, status: active ? "free" : "absent", late: false, visiting: false, messages: 0 });
      row.rostered += 1;
      if (active) row.free += 1;
      else row.absent += 1;
      byRole.set(role, row);
    }
    const kit = new Map<string, UnitModel["kit"][number]>();
    for (const d of devices) {
      const owner = ((d.extension as { url?: string; valueReference?: unknown }[] | undefined) ?? []).find((x) => x.url?.endsWith("/owning-unit"));
      if (ref(owner?.valueReference) !== unitAddress) continue;
      const kind = codeOf(d.type);
      const row = kit.get(kind) ?? { kind, label: layout.devices.find((w) => w.kind === kind)?.label ?? kind, devices: [], free: 0, outOfService: 0, owner: null };
      const usable = d.status !== "inactive";
      row.devices.push({ id: `Device/${d.id}`, status: usable ? "free" : "faulty", away: null, at: ref(d.location) || null });
      if (usable) row.free += 1;
      else row.outOfService += 1;
      kit.set(kind, row);
    }
    const cells = kinds.flatMap((k) => k.places);
    return {
      unit: spec.unit,
      name: unit && typeof unit.name === "string" ? unit.name : spec.unit,
      at: { col: spec.at.col, row: spec.at.row, width: spec.at.width ?? 1, height: spec.at.height ?? 1 },
      kinds,
      waiting,
      heldElsewhere: [],
      onTheirWay: [],
      leftLastHour: [],
      staff: [...byRole.values()].sort((a, b) => a.role.localeCompare(b.role)),
      kit: [...kit.values()],
      waitingOn: [],
      askedOfOthers: [],
      askedOfThis: [],
      placesInUse: cells.filter((c) => c.status === "held").length,
      placesTotal: cells.length,
    };
  });
}

export function recordHospitalLine(record: Record<string, FhirResource>, nowMs: number | null): HospitalLine {
  const open = openEncounters(record);
  const patients = new Set(open.map((e) => ref(e.subject)));
  return {
    inBuilding: patients.size,
    arrivedLastHour: nowMs == null ? 0 : open.filter((e) => started(e) != null && started(e)! >= nowMs - 3600_000).length,
    movingBetweenUnits: 0,
    placesFree: of(record, "Location").filter((l) => codeOf(l.operationalStatus) === "U").length,
    staffAbsent: of(record, "PractitionerRole").filter((r) => r.active === false).length,
  };
}

/** Whether what a place's Location says of it is so. A hospital may say more than taken, free or
 * closed (part 6, stage C): a place kept for someone still to come is unoccupied, and one that is
 * not in its usual state is being got ready. */
export function recordAgrees(said: string, cell: Pick<PlaceCell, "status" | "staffed" | "state" | "reserved">): boolean {
  if (said === "H") return !!cell.state && cell.state !== "clean";
  if (said === "U" && cell.reserved) return true;
  return said === (cell.status === "held" ? "O" : cell.staffed ? "U" : "C");
}

/** What each place's Location says of it (O, U, C or H), by the place's record id: for the
 * Difference lens. */
export function recordSays(record: Record<string, FhirResource>): Map<string, string> {
  return new Map(of(record, "Location").filter((l) => l.operationalStatus).map((l) => [String(l.id), codeOf(l.operationalStatus)]));
}

/** The record types the Record lens needs bodies of. */
export const RECORD_LENS_TYPES = ["Location/", "Encounter/", "PractitionerRole/", "Device/", "Patient/", "ServiceRequest/", "Task/"];
