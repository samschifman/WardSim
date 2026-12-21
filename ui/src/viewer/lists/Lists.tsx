// SPDX-License-Identifier: Apache-2.0
/** The six lists (H51): Patients, Staff, Equipment, Requests, Agents and Activity — each the
 * state at the playhead as rows. Words come from the record and the engine; none is invented. */
import { recordId } from "../model/board";
import { openEncounters } from "../model/recordModel";
import type { Entity, FhirResource, Layout, LogEntry, State } from "../model/types";
import { age, capitalise } from "../board/format";
import { designator, deviceName, nameOf, patientIdentity } from "../panels/identity";
import { entrySource, entryWords } from "../panels/words";
import { formatClock } from "../timeline/clock";
import { ListView } from "./ListView";
import type { Column, Filter } from "./table";

import type { ListName } from "./names";

export type { ListName };

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

/** A unit by its name in the record (U8), or its id where the record has none. */
function unitWords(record: Record<string, FhirResource>, id: string): string {
  if (!id) return "";
  const named = record[`Location/${recordId(id)}`]?.name;
  return typeof named === "string" && named ? named : id;
}

/** A step's name in words: "find-bed" is "find bed" (U8). */
function stepWords(name: string): string {
  return name.replace(/[-_]/g, " ");
}

function values(state: State, kind: string): Entity[] {
  return Object.values(state.truth[kind] ?? {});
}

export interface ListData {
  state: State;
  layout: Layout | null;
  start: string | null | undefined;
  t: number;
  /** Record bodies at the playhead that the lists name things by: Patients, Devices. */
  record: Record<string, FhirResource>;
  /** Log entries up to the playhead, for Activity and Agents: the last two hours. */
  recent: LogEntry[];
  playing: boolean;
  onSelect: (selection: string) => void;
  /** Under the Record lens the lists are built from the record only (H53). */
  lens?: "truth" | "record" | "difference";
}

export function List({ name, data }: { name: ListName; data: ListData }) {
  if (data.lens === "record") return <RecordList name={name} data={data} />;
  const { state, layout, t, record, recent, playing, onSelect } = data;
  const at = new Date(Date.parse(data.start ?? "") + t * 1000);
  if (name === "patients") {
    const cases = values(state, "case").filter((c) => c.status === "active" && c.subject_kind === "patient");
    const steps = values(state, "step");
    const requests = values(state, "request").filter((r) => r.status !== "done");
    const places = values(state, "place");
    type Row = { id: string; name: string; unit: string; place: string; acuity: string; stage: string; here: number; waiting: string; asked: number };
    const rows: Row[] = values(state, "patient")
      .filter((p) => p.status !== "departed")
      .map((p) => {
        const mine = cases.filter((c) => c.subject === p.id);
        const myCases = new Set(mine.map((c) => c.id));
        const mySteps = steps.filter((s) => myCases.has(str(s.case)));
        const who = patientIdentity(record[`Patient/${recordId(p.id)}`], Number.isNaN(at.getTime()) ? null : at);
        const needs = (p.needs ?? {}) as Record<string, string>;
        return {
          id: p.id,
          name: who ? who.name : "not registered yet",
          unit: unitWords(record, str(p.unit)) || (p.transit_to ? `→ ${unitWords(record, str(p.transit_to))}` : ""),
          place: places.filter((pl) => myCases.has(str(pl.owner))).map((pl) => pl.id.split("/").pop()).join(", "),
          acuity: layout?.acuity ? needs[layout.acuity] ?? "" : str(p.acuity),
          stage: mySteps.filter((s) => s.status === "in_progress").map((s) => stepWords(str(s.name))).join(", "),
          here: t - Number(p.arrived ?? t),
          waiting: mySteps.filter((s) => s.status === "ready" || s.status === "queued").map((s) => stepWords(str(s.name))).join(", "),
          asked: requests.filter((r) => r.subject === p.id).length,
        };
      });
    const columns: Column<Row>[] = [
      { key: "name", label: "Name", value: (r) => r.name },
      { key: "id", label: "Id", value: (r) => r.id },
      { key: "unit", label: "Unit", value: (r) => r.unit },
      { key: "place", label: "Place", value: (r) => r.place },
      { key: "acuity", label: layout?.acuity ? capitalise(layout.acuity) : "Acuity", value: (r) => r.acuity },
      { key: "stage", label: "Now", value: (r) => r.stage },
      { key: "here", label: "Here for", value: (r) => r.here, text: (r) => age(r.here) },
      { key: "waiting", label: "Waiting for", value: (r) => r.waiting },
      { key: "asked", label: "Requests", value: (r) => r.asked },
    ];
    const units = [...new Set(rows.map((r) => r.unit))].sort();
    const filters: Filter<Row>[] = [{ label: "Every unit", keep: () => true }, ...units.map((u) => ({ label: u, keep: (r: Row) => r.unit === u }))];
    return <ListView title="Patients" rows={rows} columns={columns} filters={filters} rowKey={(r) => r.id} selectionOf={(r) => `patient:${r.id}`} onSelect={(r) => onSelect(`patient:${r.id}`)} playing={playing} initialSort={{ key: "here", descending: true }} />;
  }
  if (name === "staff") {
    type Row = { id: string; name: string; designator: string; roles: string; unit: string; status: string; onShift: boolean; doing: string; messages: number; qualifications: string[] };
    const steps = state.truth.step ?? {};
    const rows: Row[] = values(state, "person").map((p) => ({
      id: p.id,
      // Their name as the record has it, on their Practitioner (U14).
      name: nameOf(record[`Practitioner/${recordId(p.id)}`]) ?? "",
      designator: designator(p.id),
      roles: ((p.roles as string[]) ?? []).join(", "),
      unit: unitWords(record, str(p.unit)),
      status: str(p.status),
      onShift: !!p.on_shift,
      doing: p.step ? str(steps[str(p.step)]?.name) : "",
      messages: ((p.inbox as string[]) ?? []).length,
      qualifications: (p.qualifications as string[]) ?? [],
    }));
    const quals = [...new Set(rows.flatMap((r) => r.qualifications))].sort();
    const filters: Filter<Row>[] = [
      { label: "On shift", keep: (r) => r.onShift || r.status === "busy" },
      { label: "Everyone", keep: () => true },
      ...quals.map((q) => ({ label: `Holds ${q}`, keep: (r: Row) => r.qualifications.includes(q) })),
    ];
    const columns: Column<Row>[] = [
      { key: "designator", label: "Who", value: (r) => r.designator },
      { key: "name", label: "Name", value: (r) => r.name },
      { key: "roles", label: "Role", value: (r) => r.roles },
      { key: "unit", label: "Unit", value: (r) => r.unit },
      { key: "status", label: "Status", value: (r) => `${r.status}${r.onShift ? "" : " (off shift)"}` },
      { key: "doing", label: "Doing", value: (r) => r.doing },
      { key: "messages", label: "Messages", value: (r) => r.messages },
      { key: "qualifications", label: "Qualifications", value: (r) => r.qualifications.join(", ") },
    ];
    return <ListView title="Staff" rows={rows} columns={columns} filters={filters} rowKey={(r) => r.id} selectionOf={(r) => `person:${r.id}`} onSelect={(r) => onSelect(`person:${r.id}`)} playing={playing} />;
  }
  if (name === "equipment") {
    type Row = { id: string; name: string; kind: string; unit: string; status: string; where: string; lent: string; patient: string };
    const cases = state.truth.case ?? {};
    const rows: Row[] = values(state, "equipment").map((d) => ({
      id: d.id,
      name: deviceName(record[`Device/${recordId(d.id)}`]) ?? d.id.split("/").pop() ?? d.id,
      kind: str(d.equipment_kind),
      unit: unitWords(record, str(d.unit)),
      status: str(d.status),
      where: str(d.location),
      lent: unitWords(record, str(d.lent_to)),
      patient: d.owner ? str(cases[str(d.owner)]?.subject) : "",
    }));
    const filters: Filter<Row>[] = [
      { label: "All", keep: () => true },
      { label: "Free", keep: (r) => r.status === "free" },
      { label: "In use", keep: (r) => r.status === "held" },
      { label: "Out of service", keep: (r) => r.status === "faulty" || r.status === "maintenance" },
      { label: "On loan", keep: (r) => !!r.lent },
    ];
    const columns: Column<Row>[] = [
      { key: "name", label: "Device", value: (r) => r.name },
      { key: "kind", label: "Kind", value: (r) => r.kind },
      { key: "unit", label: "Belongs to", value: (r) => r.unit },
      { key: "status", label: "Status", value: (r) => r.status },
      { key: "where", label: "Where", value: (r) => r.where },
      { key: "lent", label: "Lent to", value: (r) => r.lent },
      { key: "patient", label: "With", value: (r) => r.patient },
    ];
    return <ListView title="Equipment" rows={rows} columns={columns} filters={filters} rowKey={(r) => r.id} selectionOf={(r) => `device:${r.id}`} onSelect={(r) => onSelect(`device:${r.id}`)} playing={playing} />;
  }
  if (name === "requests") {
    type Row = { id: string; service: string; subject: string; from: string; by: string; status: string; open: number };
    const rows: Row[] = values(state, "request").map((r) => ({
      id: r.id,
      service: str(r.service),
      subject: str(r.subject),
      from: unitWords(record, str(r.from_unit)),
      by: str(r.answered_by),
      status: str(r.status),
      open: t - Number(r.opened ?? t),
    }));
    const filters: Filter<Row>[] = [
      { label: "Outstanding", keep: (r) => r.status !== "done" },
      { label: "All in memory", keep: () => true },
    ];
    const columns: Column<Row>[] = [
      { key: "service", label: "Service", value: (r) => r.service },
      { key: "subject", label: "For", value: (r) => r.subject },
      { key: "from", label: "Asked by", value: (r) => r.from },
      { key: "by", label: "Answered by", value: (r) => r.by },
      { key: "status", label: "Status", value: (r) => r.status },
      { key: "open", label: "Open for", value: (r) => r.open, text: (r) => age(r.open) },
    ];
    return <ListView title="Requests" rows={rows} columns={columns} filters={filters} rowKey={(r) => r.id} selectionOf={(r) => `request:${r.id}`} onSelect={(r) => onSelect(`request:${r.id}`)} playing={playing} initialSort={{ key: "open", descending: true }} />;
  }
  if (name === "agents") {
    type Row = { id: string; writes: number; last: number };
    const by = new Map<string, Row>();
    for (const e of recent) {
      if (!e.kind.startsWith("agent")) continue;
      const id = e.actor || "an agent";
      const row = by.get(id) ?? { id, writes: 0, last: 0 };
      row.writes += 1;
      row.last = Math.max(row.last, e.simTime);
      by.set(id, row);
    }
    const columns: Column<Row>[] = [
      { key: "id", label: "Agent", value: (r) => r.id },
      { key: "writes", label: "Writes in the last two hours", value: (r) => r.writes },
      { key: "last", label: "Last active", value: (r) => r.last, text: (r) => formatClock(data.start, r.last) },
    ];
    return <ListView title="Agents" rows={[...by.values()]} columns={columns} rowKey={(r) => r.id} selectionOf={(r) => `agent:${r.id}`} onSelect={(r) => onSelect(`agent:${r.id}`)} playing={playing} />;
  }
  type Row = { seq: number; at: number; kind: string; what: string; from: string; subject: string };
  const rows: Row[] = recent.map((e) => ({
    seq: e.seq,
    at: e.simTime,
    kind: e.kind,
    what: entryWords(e),
    from: entrySource(e),
    subject: str((e.payload?.involves as { subject?: string } | undefined)?.subject),
  }));
  const kinds = [...new Set(rows.map((r) => r.kind))].sort();
  const filters: Filter<Row>[] = [{ label: "Every kind", keep: () => true }, ...kinds.map((k) => ({ label: k, keep: (r: Row) => r.kind === k }))];
  const columns: Column<Row>[] = [
    { key: "at", label: "When", value: (r) => r.seq, text: (r) => formatClock(data.start, r.at) },
    { key: "kind", label: "Kind", value: (r) => r.kind },
    { key: "what", label: "What happened", value: (r) => r.what },
    { key: "from", label: "From", value: (r) => r.from },
    { key: "subject", label: "Patient", value: (r) => r.subject },
  ];
  return <ListView title="Activity" rows={rows} columns={columns} filters={filters} rowKey={(r) => String(r.seq)} selectionOf={(r) => `event:${r.seq}`} onSelect={(r) => onSelect(`event:${r.seq}`)} playing={playing} initialSort={{ key: "at", descending: true }} />;
}

// ------------------------------------------------------------ under the Record lens

function refOf(value: unknown): string {
  return typeof (value as { reference?: unknown })?.reference === "string" ? String((value as { reference: string }).reference) : "";
}

function codeOf(value: unknown): string {
  const v = value as { code?: string; coding?: { code?: string }[] } | undefined;
  return v?.code ?? v?.coding?.[0]?.code ?? "";
}

/** The lists as the record has them: nothing here reads the truth. */
function RecordList({ name, data }: { name: ListName; data: ListData }) {
  const { record, recent, playing, onSelect } = data;
  const all = (type: string) => Object.entries(record).filter(([a]) => a.startsWith(`${type}/`)) as [string, FhirResource & Record<string, unknown>][];
  type Row = { address: string; cells: Record<string, string> };
  let title = "";
  let keys: [string, string][] = [];
  let rows: Row[] = [];
  if (name === "patients") {
    title = "Patients (open encounters)";
    keys = [["patient", "Patient"], ["name", "Name"], ["status", "Status"], ["where", "Where"], ["class", "Class"]];
    const open = new Set(openEncounters(record).map((e) => `Encounter/${e.id}`));
    rows = all("Encounter")
      .filter(([address]) => open.has(address))
      .map(([address, e]) => {
        const subject = refOf(e.subject);
        const who = patientIdentity(record[subject], null);
        const where = ((e.location as { location?: unknown }[] | undefined) ?? []).map((l) => refOf(l.location)).join(", ");
        return { address, cells: { patient: subject, name: who?.name ?? "not registered yet", status: String(e.status), where, class: codeOf(e.class) } };
      });
  } else if (name === "staff") {
    title = "Staff (roles in the record)";
    keys = [["role", "Role"], ["where", "Location"], ["active", "Active"], ["id", "Resource"]];
    rows = all("PractitionerRole").map(([address, r]) => ({
      address,
      cells: { role: codeOf((r.code as unknown[] | undefined)?.[0]), where: ((r.location as unknown[] | undefined) ?? []).map(refOf).join(", "), active: r.active === false ? "no" : "yes", id: address },
    }));
  } else if (name === "equipment") {
    title = "Equipment (devices in the record)";
    keys = [["name", "Device"], ["kind", "Type"], ["status", "Status"], ["where", "Location"]];
    rows = all("Device").map(([address, d]) => ({
      address,
      cells: { name: deviceName(d) ?? address, kind: codeOf(d.type), status: String(d.status ?? ""), where: refOf(d.location) },
    }));
  } else if (name === "requests") {
    title = "Requests (in the record)";
    keys = [["address", "Resource"], ["status", "Status"], ["for", "For"], ["says", "Says"]];
    rows = [...all("ServiceRequest"), ...all("Task")].map(([address, r]) => ({
      address,
      cells: { address, status: String(r.status ?? ""), for: refOf(r.subject) || refOf(r.for), says: codeOf(r.code) },
    }));
  } else {
    title = name === "agents" ? "Agents (their writes)" : "Writes to the record";
    keys = [["at", "When"], ["address", "Resource"], ["actor", "By"]];
    rows = recent
      .filter((e) => e.kind === "record" || (name === "agents" && e.kind.startsWith("agent")))
      .filter((e) => name !== "agents" || e.kind.startsWith("agent"))
      .map((e) => ({ address: String(e.payload.address ?? `event:${e.seq}`), cells: { at: formatClock(data.start, e.simTime), address: String(e.payload.address ?? e.kind), actor: e.actor ?? "" } }));
  }
  const columns: Column<Row>[] = keys.map(([key, label]) => ({ key, label, value: (r) => r.cells[key] ?? "" }));
  return (
    <ListView
      title={title}
      rows={rows}
      columns={columns}
      rowKey={(r) => `${r.address}|${r.cells.at ?? ""}`}
      selectionOf={(r) => (r.address.startsWith("event:") ? r.address : `resource:${r.address}`)}
      onSelect={(r) => onSelect(r.address.startsWith("event:") ? r.address : `resource:${r.address}`)}
      playing={playing}
    />
  );
}
