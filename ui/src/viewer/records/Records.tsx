// SPDX-License-Identifier: Apache-2.0
/**
 * The record pages (H52): a patient's chart, a member of staff's record, a device's and a unit's.
 * Each reads its history through the index's lookups, never by scanning, and is as it stood at
 * the playhead. Under the Record lens each shows only what the record holds.
 */
import { useCallback, useMemo, useState } from "react";

import { age } from "../board/format";
import type { ViewSource } from "../data/source";
import { ListView } from "../lists/ListView";
import type { Column } from "../lists/table";
import { recordId } from "../model/board";
import { spansOf } from "../model/spans";
import type { FhirResource, Layout, LogEntry, State, ViewIndex } from "../model/types";
import { designator, deviceName, nameOf, patientIdentity } from "../panels/identity";
import { entryWords } from "../panels/words";
import type { Lens } from "../store/address";
import { parseSelection } from "../store/selection";
import { clockAt, formatClock } from "../timeline/clock";
import { referencesOf, says, useAsync, useHistory, useHistoryRead, useResources } from "./data";
import { Days } from "./Days";
import { Graph, type GraphNode } from "./Graph";
import { RecordShell, type Section } from "./Shell";
import { StoryView } from "./Story";
import { storyOf } from "./storyModel";

export interface RecordContext {
  source: ViewSource;
  index: ViewIndex;
  layout: Layout | null;
  state: State;
  t: number;
  lens: Lens;
  /** Select from a row of this record: the trail starts at the record's subject. */
  select: (selection: string) => void;
  seek: (t: number) => void;
  back: { label: string; go: () => void };
}

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function changedFields(before: FhirResource | undefined, after: FhirResource): string {
  if (!before) return "written for the first time";
  const keys = [...new Set([...Object.keys(before), ...Object.keys(after)])].filter(
    (k) => JSON.stringify((before as Record<string, unknown>)[k]) !== JSON.stringify((after as Record<string, unknown>)[k]),
  );
  return keys.length ? `changed ${keys.join(", ")}` : "written again, unchanged";
}

// ------------------------------------------------------------------- patient

export function PatientRecord({ id, ctx }: { id: string; ctx: RecordContext }) {
  const { source, index, layout, state, t } = ctx;
  const loaded = useHistoryRead(source, "subjects", id, t);
  const history = useMemo(() => loaded ?? [], [loaded]);
  const writes = useMemo(() => history.filter((e) => e.kind === "record"), [history]);
  const about = useMemo(() => [...new Set(writes.map((e) => str(e.payload.address)))], [writes]);
  // Each write with the body it wrote, to say what it changed.
  // Null while their history is still being read: not "not registered" (CHANGES_NEEDED 30.15 —
  // on a live run the history is read slowly, and the page said so of a patient the record held).
  const read = useAsync<{ entry: LogEntry; body: FhirResource }[] | null>(
    async () => {
      const out: { entry: LogEntry; body: FhirResource }[] = [];
      for (const e of writes) {
        const file = await source.record(Math.floor(e.simTime / 3600));
        const body = file[String(e.seq)];
        if (body) out.push({ entry: e, body });
      }
      return out;
    },
    `${id}|${writes.length}|${loaded === null}`,
    null,
  );
  const written = useMemo(() => read ?? [], [read]);
  // Their chart as it stood: the last write of each resource up to now, from their history — so it
  // is there after they have left, when the state holds only what is in the hospital (format 2).
  const bodies = useMemo(() => {
    const out: Record<string, FhirResource> = {};
    for (const { entry, body } of written) out[str(entry.payload.address)] = body;
    return out;
  }, [written]);
  const referred = useMemo(
    () => [...new Set(Object.values(bodies).flatMap(referencesOf))].filter((r) => !about.includes(r)),
    [bodies, about],
  );
  const others = useResources(source, state.record, referred, state.seq);
  // Their story first (D2): what a clip of a patient's record shows.
  const [section, setSection] = useState("story");
  const [picked, setPicked] = useState<string | null>(null);
  const me = `Patient/${recordId(id)}`;
  const story = useMemo(
    () => storyOf({ writes: written, history, layout, lens: ctx.lens, unit: str(state.truth.patient?.[id]?.unit) || null }),
    [written, history, layout, ctx.lens, state.truth.patient, id],
  );
  const storyFrom = history.length ? history[0].simTime : t;
  const who = patientIdentity(bodies[me], clockAt(index.start, t));
  const chart = layout?.chart ?? [];
  const typeOf = (address: string) => address.split("/")[0];
  const sectionOf = (address: string) => chart.find((c) => c.resources.includes(typeOf(address)))?.section ?? null;
  const sections: Section[] = [
    { key: "story", label: "Their story", count: story.scores.length + story.marks.length },
    { key: "all", label: "All", count: about.length },
    ...chart.map((c) => ({ key: c.section, label: c.label, count: about.filter((a) => sectionOf(a) === c.section).length })),
    { key: "referred", label: "Referred to", count: referred.length },
    { key: "writes", label: "Writes", count: writes.length },
  ];
  const inSection = (address: string) =>
    section === "all" || section === "writes" ? about.includes(address) : section === "referred" ? referred.includes(address) : sectionOf(address) === section;
  const lastWrite = (address: string) => writes.filter((w) => w.payload.address === address).pop();
  const encounter = Object.entries(bodies).filter(([a]) => a.startsWith("Encounter/")).map(([, b]) => b).pop();

  type Row = { address: string; type: string; says: string; last: number; count: number };
  const rows: Row[] = [...about, ...referred].filter(inSection).map((address) => ({
    address,
    type: typeOf(address),
    says: says(bodies[address] ?? others[address]),
    last: lastWrite(address)?.simTime ?? -1,
    count: writes.filter((w) => w.payload.address === address).length,
  }));
  const columns: Column<Row>[] = [
    { key: "type", label: "Type", value: (r) => r.type },
    { key: "says", label: "Says", value: (r) => r.says },
    { key: "last", label: "Last written", value: (r) => (r.last < 0 ? null : r.last), text: (r) => (r.last < 0 ? "" : formatClock(index.start, r.last)) },
    { key: "count", label: "Writes", value: (r) => r.count },
  ];
  type WriteRow = { seq: number; at: number; address: string; what: string };
  const writeRows: WriteRow[] = written.map(({ entry, body }, i) => {
    const before = written.slice(0, i).reverse().find((w) => w.entry.payload.address === entry.payload.address)?.body;
    return { seq: entry.seq, at: entry.simTime, address: str(entry.payload.address), what: changedFields(before, body) };
  });
  const writeColumns: Column<WriteRow>[] = [
    { key: "at", label: "When", value: (r) => r.seq, text: (r) => formatClock(index.start, r.at) },
    { key: "address", label: "Resource", value: (r) => r.address },
    { key: "what", label: "What it changed", value: (r) => r.what },
  ];

  const pick = useCallback((address: string) => {
    setPicked(address);
    ctx.select(`resource:${address}`);
  }, [ctx]);
  const nodes: GraphNode[] = useMemo(() => {
    const all = [...about, ...referred];
    return all.map((a) => ({ id: a, label: a.split("/")[0], type: typeOf(a), centre: a === me, dim: !inSection(a) && section !== "all" }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [about, referred, section, me]);
  const edges = useMemo(
    () => Object.entries({ ...bodies }).flatMap(([from, body]) => referencesOf(body).filter((to) => to !== from).map((to) => ({ from, to }))),
    [bodies],
  );

  return (
    <RecordShell
      kind="Patient"
      banner={
        <>
          <strong>{who ? who.name : loaded === null || read === null ? "Reading their record…" : "Not registered yet"}</strong>
          {who?.recordNumber ? ` · ${who.recordNumber}` : ""}
          {who?.age != null ? ` · ${who.age}` : ""}
          {encounter ? ` · encounter ${str(encounter.status)}` : ""}
          {` · as at ${formatClock(index.start, t)}`}
        </>
      }
      sections={sections}
      active={section}
      onSection={setSection}
      list={
        section === "story" ? (
          <StoryView story={story} from={storyFrom} to={t} start={index.start} onSeek={ctx.seek} />
        ) : section === "writes" ? (
          <ListView title="Writes" rows={writeRows} columns={writeColumns} rowKey={(r) => String(r.seq)} selectionOf={(r) => `resource:${r.address}`} onSelect={(r) => pick(r.address)} playing={false} initialSort={{ key: "at", descending: true }} />
        ) : (
          <ListView title="Resources" rows={rows} columns={columns} rowKey={(r) => r.address} selectionOf={(r) => `resource:${r.address}`} onSelect={(r) => pick(r.address)} playing={false} initialSort={{ key: "last", descending: true }} />
        )
      }
      visual={section === "story" ? null : nodes.length ? <Graph nodes={nodes} edges={edges} selected={picked} onSelect={pick} /> : <p className="viewer-muted">The record holds nothing about them yet.</p>}
      back={ctx.back}
    />
  );
}

// ------------------------------------------------------------------- staff

export function StaffRecord({ id, ctx }: { id: string; ctx: RecordContext }) {
  const { source, index, state, t, lens } = ctx;
  const history = useHistory(source, "people", id, t);
  const roleAddress = `PractitionerRole/${recordId(id)}`;
  const inRecord = useResources(source, state.record, [roleAddress], state.seq);
  const practitionerRef = str((inRecord[roleAddress]?.practitioner as { reference?: string } | undefined)?.reference);
  const practitioner = useResources(source, state.record, practitionerRef ? [practitionerRef] : [], state.seq);
  const person = state.truth.person?.[id];
  const [section, setSection] = useState(lens === "record" ? "record" : "schedule");
  const spans = useMemo(
    () => spansOf(history, "person", id, (a) => (a.status === "absent" ? "absent" : a.on_shift || a.status === "busy" ? String(a.status) : "off shift"), t),
    [history, id, t],
  );
  const shifts = spans.filter((s) => s.status !== "off shift");
  const steps = useMemo(() => {
    const done = new Map<string, { seq: number; name: string; subject: string; kind: string; started: number; finished: number }>();
    for (const e of history) {
      const a = e.payload?.after as Record<string, unknown> | undefined;
      if (e.payload?.entityKind !== "step" || !a || a.status !== "done") continue;
      if (!((a.workers as string[] | undefined) ?? []).includes(id)) continue;
      const caseId = str(a.case);
      const subject = caseId.startsWith("case/") ? caseId.slice(5).split("/").slice(0, -1).join("/") : caseId;
      done.set(str(e.payload.entityId), {
        seq: e.seq,
        name: str(a.name),
        subject,
        // A place's own work — a clean, a turnover — is about the place, not a patient (U13).
        kind: state.truth.place?.[subject] ? "place" : "patient",
        started: Number(a.started ?? e.simTime),
        finished: Number(a.finished ?? e.simTime),
      });
    }
    return [...done.values()];
  }, [history, id, state.truth.place]);
  const replies = history.filter((e) => e.payload?.entityKind === "message" && (e.payload.after as Record<string, unknown> | undefined)?.status === "answered");
  const patients = new Map<string, { subject: string; tasks: number; first: number; last: number }>();
  for (const s of steps) {
    if (s.kind !== "patient") continue;
    const p = patients.get(s.subject) ?? { subject: s.subject, tasks: 0, first: s.started, last: s.finished };
    p.tasks += 1;
    p.first = Math.min(p.first, s.started);
    p.last = Math.max(p.last, s.finished);
    patients.set(s.subject, p);
  }
  // What they hold, as the record says it: Practitioner.qualification, PractitionerRole.code and
  // its locations — descriptive data lives in the record (U14; CHANGES_NEEDED §0).
  const roleBody = inRecord[roleAddress] as Record<string, unknown> | undefined;
  const practitionerBody = practitioner[practitionerRef] as Record<string, unknown> | undefined;
  const codesIn = (list: unknown) =>
    ((list as { code?: { coding?: { code?: string; display?: string }[] }; coding?: { code?: string; display?: string }[] }[] | undefined) ?? [])
      .flatMap((q) => (q.code?.coding ?? q.coding ?? []).map((c) => c.display || c.code || ""))
      .filter(Boolean);
  const quals = [
    ...codesIn(practitionerBody?.qualification),
    ...codesIn(roleBody?.code).map((r) => `role: ${r}`),
    ...((roleBody?.location as { reference?: string }[] | undefined) ?? []).map((l) => `works in ${str(l.reference).split("/").pop()}`),
  ];
  const recordRows = [...Object.entries(inRecord), ...Object.entries(practitioner)];
  const truthSections: Section[] = [
    { key: "schedule", label: "Schedule", count: shifts.length },
    { key: "work", label: "Work done", count: steps.length },
    { key: "patients", label: "Patients cared for", count: patients.size },
    { key: "replies", label: "Replies to agents", count: replies.length },
    { key: "qualifications", label: "Qualifications", count: quals.length },
  ];
  const sections: Section[] = [...(lens === "record" ? [] : truthSections), { key: "record", label: "In the record", count: recordRows.length }];
  const shown = sections.some((s) => s.key === section) ? section : sections[0].key;
  let list: React.ReactNode = null;
  if (shown === "schedule") {
    list = <ListView title="Schedule" rows={shifts} columns={[
      { key: "from", label: "From", value: (r) => r.from, text: (r) => formatClock(index.start, r.from) },
      { key: "to", label: "To", value: (r) => r.to, text: (r) => formatClock(index.start, r.to) },
      { key: "status", label: "Status", value: (r) => r.status },
      { key: "long", label: "How long", value: (r) => r.to - r.from, text: (r) => age(r.to - r.from) },
    ]} rowKey={(r) => String(r.from)} selectionOf={(r) => `shift:${id}|${r.from}|${r.to}|${r.status}`} onSelect={(r) => ctx.select(`shift:${id}|${r.from}|${r.to}|${r.status}`)} playing={false} initialSort={{ key: "from", descending: true }} />;
  } else if (shown === "work") {
    list = <ListView title="Work done" rows={steps} columns={[
      { key: "finished", label: "Finished", value: (r) => r.finished, text: (r) => formatClock(index.start, r.finished) },
      { key: "name", label: "Task", value: (r) => r.name },
      { key: "subject", label: "For", value: (r) => r.subject },
      { key: "long", label: "How long", value: (r) => r.finished - r.started, text: (r) => age(r.finished - r.started) },
    ]} rowKey={(r) => `${r.subject}|${r.name}|${r.started}`} selectionOf={(r) => `task:${r.seq}`} onSelect={(r) => ctx.select(`task:${r.seq}`)} playing={false} initialSort={{ key: "finished", descending: true }} />;
  } else if (shown === "patients") {
    list = <ListView title="Patients cared for" rows={[...patients.values()]} columns={[
      { key: "subject", label: "Patient", value: (r) => r.subject },
      { key: "tasks", label: "Tasks", value: (r) => r.tasks },
      { key: "first", label: "First", value: (r) => r.first, text: (r) => formatClock(index.start, r.first) },
      { key: "last", label: "Last", value: (r) => r.last, text: (r) => formatClock(index.start, r.last) },
    ]} rowKey={(r) => r.subject} selectionOf={(r) => `patient:${r.subject}`} onSelect={(r) => ctx.select(`patient:${r.subject}`)} playing={false} />;
  } else if (shown === "replies") {
    list = <ListView title="Replies to agents" rows={replies} columns={[
      { key: "at", label: "When", value: (r) => r.simTime, text: (r) => formatClock(index.start, r.simTime) },
      { key: "what", label: "Reply", value: (r) => str((r.payload.after as Record<string, unknown>).reply) },
    ]} rowKey={(r) => String(r.seq)} selectionOf={(r) => `event:${r.seq}`} onSelect={(r) => ctx.select(`event:${r.seq}`)} playing={false} />;
  } else if (shown === "qualifications") {
    list = <ul>{quals.map((q) => <li key={q}>{q}</li>)}</ul>;
  } else {
    list = <ListView title="In the record" rows={recordRows} columns={[
      { key: "address", label: "Resource", value: (r) => r[0] },
      { key: "says", label: "Says", value: (r) => says(r[1]) },
    ]} rowKey={(r) => r[0]} selectionOf={(r) => `resource:${r[0]}`} onSelect={(r) => ctx.select(`resource:${r[0]}`)} playing={false} />;
  }
  return (
    <RecordShell
      kind="Staff"
      banner={
        lens === "record" ? (
          // Under the Record lens, only what the record holds (U12).
          <><strong>{nameOf(practitioner[practitionerRef]) ?? designator(id)}</strong> · {designator(id)} · {quals.filter((q) => q.startsWith("role: ") || q.startsWith("works in")).join(" · ")} · {roleBody?.active === false ? "not active" : "active"} · as at {formatClock(index.start, t)}</>
        ) : (
          <><strong>{nameOf(practitioner[practitionerRef]) ?? designator(id)}</strong> · {designator(id)} · {str(person?.unit)}{person?.step ? ` · ${str(state.truth.step?.[str(person.step)]?.name)}` : ""} · {str(person?.shift)} · as at {formatClock(index.start, t)}</>
        )
      }
      sections={sections}
      active={shown}
      onSection={setSection}
      list={list}
      visual={lens === "record" ? <p className="viewer-muted">Under the Record lens: only what the record holds of them.</p> : <Days spans={spans} start={index.start} t={t} seek={ctx.seek} />}
      back={ctx.back}
    />
  );
}

// ------------------------------------------------------------------- device

export function DeviceRecord({ id, ctx }: { id: string; ctx: RecordContext }) {
  const { source, index, state, t, lens } = ctx;
  const history = useHistory(source, "devices", id, t);
  const address = `Device/${recordId(id)}`;
  const inRecord = useResources(source, state.record, [address], state.seq);
  const record = inRecord[address] as Record<string, unknown> | undefined;
  // The kind and owner, as the record says them: Device.type and the owning-unit extension (U14).
  const kindOf = (r: Record<string, unknown> | undefined) =>
    str(((r?.type as { coding?: { code?: string }[] } | undefined)?.coding ?? [])[0]?.code);
  const ownerOf = (r: Record<string, unknown> | undefined) =>
    str(
      ((r?.extension as { url?: string; valueReference?: { reference?: string } }[] | undefined) ?? [])
        .find((x) => str(x.url).endsWith("/owning-unit"))
        ?.valueReference?.reference,
    ).split("/").pop() ?? "";
  const device = state.truth.equipment?.[id];
  const [section, setSection] = useState(lens === "record" ? "record" : "history");
  const mine = history.filter((e) => e.payload?.entityKind === "equipment" && e.payload.entityId === id);
  const after = (e: LogEntry) => (e.payload.after ?? {}) as Record<string, unknown>;
  const before = (e: LogEntry) => (e.payload.before ?? {}) as Record<string, unknown>;
  const uses = mine.filter((e) => after(e).status === "held" && before(e).status !== "held");
  const faults = mine.filter((e) => ["faulty", "maintenance"].includes(str(after(e).status)) && before(e).status !== after(e).status);
  const moves = mine.filter((e) => after(e).location !== before(e).location);
  const cases = state.truth.case ?? {};
  const patientOf = (e: LogEntry) => {
    const owner = str(after(e).owner);
    return owner.startsWith("case/") ? str(cases[owner]?.subject) || owner.slice(5).split("/").slice(0, -1).join("/") : "";
  };
  const patients = [...new Set(uses.map(patientOf).filter(Boolean))];
  const spans = useMemo(() => spansOf(history, "equipment", id, (a) => String(a.status), t), [history, id, t]);
  const sections: Section[] = [
    ...(lens === "record" ? [] : [
      { key: "history", label: "History", count: history.length },
      { key: "uses", label: "Uses", count: uses.length },
      { key: "faults", label: "Faults and maintenance", count: faults.length + (typeof device?.maintenance_due === "number" ? 1 : 0) },
      { key: "patients", label: "Patients", count: patients.length },
      { key: "where", label: "Where it has been", count: moves.length },
    ]),
    { key: "record", label: "In the record", count: Object.keys(inRecord).length },
  ];
  const shown = sections.some((s) => s.key === section) ? section : sections[0].key;
  const entryColumns: Column<LogEntry>[] = [
    { key: "at", label: "When", value: (r) => r.seq, text: (r) => formatClock(index.start, r.simTime) },
    { key: "what", label: "What happened", value: (r) => entryWords(r) },
  ];
  const listOf = (title: string, rows: LogEntry[], extra?: Column<LogEntry>) => (
    <ListView title={title} rows={rows} columns={extra ? [...entryColumns, extra] : entryColumns} rowKey={(r) => String(r.seq)} selectionOf={(r) => `event:${r.seq}`} onSelect={(r) => ctx.select(`event:${r.seq}`)} playing={false} initialSort={{ key: "at", descending: true }} />
  );
  let list: React.ReactNode;
  if (shown === "history") list = listOf("History", history);
  else if (shown === "uses") list = listOf("Uses", uses, { key: "patient", label: "Patient", value: patientOf });
  else if (shown === "faults")
    list = (
      <>
        {typeof device?.maintenance_due === "number" ? <p>Maintenance planned for {formatClock(index.start, device.maintenance_due)}.</p> : null}
        {listOf("Faults and maintenance", faults, { key: "status", label: "Status", value: (r) => str(after(r).status) })}
      </>
    );
  else if (shown === "patients") list = <ul>{patients.map((p) => <li key={p}><button type="button" className="viewer-link" onClick={() => ctx.select(`patient:${p}`)}>{p}</button></li>)}</ul>;
  else if (shown === "where") list = listOf("Where it has been", moves, { key: "to", label: "To", value: (r) => str(after(r).location) });
  else list = <ListView title="In the record" rows={Object.entries(inRecord)} columns={[
    { key: "address", label: "Resource", value: (r) => r[0] },
    { key: "says", label: "Says", value: (r) => says(r[1]) },
  ]} rowKey={(r) => r[0]} selectionOf={(r) => `resource:${r[0]}`} onSelect={(r) => ctx.select(`resource:${r[0]}`)} playing={false} />;
  return (
    <RecordShell
      kind="Device"
      banner={
        <>
          <strong>{deviceName(inRecord[address]) ?? id}</strong> · {kindOf(record)} · {ownerOf(record)} ·{" "}
          {lens === "record" ? (record?.status === "inactive" ? "out of service, the record says" : "in service, the record says") : str(device?.status)} · as at{" "}
          {formatClock(index.start, t)}
        </>
      }
      sections={sections}
      active={shown}
      onSection={setSection}
      list={list}
      visual={lens === "record" ? <p className="viewer-muted">Under the Record lens: only what the record holds of it.</p> : <Days spans={spans} start={index.start} t={t} seek={ctx.seek} />}
      back={ctx.back}
    />
  );
}

// ------------------------------------------------------------------- unit

export function UnitRecord({ id, ctx }: { id: string; ctx: RecordContext }) {
  const { source, index, state, t, lens } = ctx;
  const series = useAsync(() => source.series(), "series", null);
  const measures = useAsync(() => source.measures(), "measures", null);
  const disruptions = useAsync(() => source.disruptions(), "disruptions", [] as LogEntry[]);
  const location = useResources(source, state.record, [`Location/${recordId(id)}`], state.seq);
  const [section, setSection] = useState(lens === "record" ? "record" : "occupancy");
  const people = Object.values(state.truth.person ?? {}).filter((p) => p.home_unit === id || p.unit === id);
  const requests = Object.values(state.truth.request ?? {}).filter((r) => r.status !== "done" && (r.from_unit === id || r.answered_by === id));
  const here = disruptions.filter((d) => {
    const involves = (d.payload?.involves ?? {}) as { units?: string[] };
    return (involves.units ?? []).includes(id) || d.payload?.unit === id || d.payload?.from === id || d.payload?.to === id;
  });
  const devices = Object.values(state.truth.equipment ?? {}).filter((d) => d.unit === id);
  const mine = (measures?.[id] ?? {}) as Record<string, unknown>;
  const kinds = series?.held[id] ?? {};
  const sections: Section[] = [
    ...(lens === "record" ? [] : [
      { key: "occupancy", label: "Places in use over the run", count: Object.keys(kinds).length },
      { key: "roster", label: "Roster", count: people.length },
      { key: "requests", label: "Requests", count: requests.length },
      { key: "disruptions", label: "Disruptions", count: here.length },
      { key: "equipment", label: "Equipment", count: devices.length },
      { key: "measures", label: "Measures", count: Object.keys(mine).length },
    ]),
    { key: "record", label: "In the record", count: Object.keys(location).length },
  ];
  const shown = sections.some((s) => s.key === section) ? section : sections[0].key;
  let list: React.ReactNode;
  if (shown === "occupancy") {
    const step = series?.step ?? 300;
    const now = Math.floor(t / step);
    list = (
      <div>
        {Object.entries(kinds).map(([kind, points]) => {
          const most = Math.max(1, ...points);
          return (
            <div key={kind} className="viewer-occupancy">
              <div>{kind}: {points[Math.min(now, points.length - 1)] ?? 0} in use now, at most {most}</div>
              <svg viewBox={`0 0 ${points.length} ${most}`} preserveAspectRatio="none" role="img" aria-label={`${kind} in use over the run`}>
                <polyline className="viewer-line-path" fill="none" strokeWidth={most / 40} points={points.map((v, i) => `${i},${most - v}`).join(" ")} />
                <line x1={now} x2={now} y1={0} y2={most} className="viewer-line-now" strokeWidth={Math.max(1, points.length / 400)} />
              </svg>
            </div>
          );
        })}
      </div>
    );
  } else if (shown === "roster") {
    list = <ListView title="Roster" rows={people} columns={[
      { key: "who", label: "Who", value: (r) => designator(r.id) },
      { key: "status", label: "Status", value: (r) => `${str(r.status)}${r.on_shift ? "" : " (off shift)"}` },
      { key: "where", label: "Working in", value: (r) => str(r.unit) },
    ]} rowKey={(r) => r.id} selectionOf={(r) => `person:${r.id}`} onSelect={(r) => ctx.select(`person:${r.id}`)} playing={false} />;
  } else if (shown === "requests") {
    list = <ListView title="Requests" rows={requests} columns={[
      { key: "service", label: "Service", value: (r) => str(r.service) },
      { key: "way", label: "Way", value: (r) => (r.from_unit === id ? "sent" : "received") },
      { key: "open", label: "Open for", value: (r) => t - Number(r.opened ?? t), text: (r) => age(t - Number(r.opened ?? t)) },
    ]} rowKey={(r) => r.id} selectionOf={(r) => `request:${r.id}`} onSelect={(r) => ctx.select(`request:${r.id}`)} playing={false} />;
  } else if (shown === "disruptions") {
    list = <ListView title="Disruptions" rows={here} columns={[
      { key: "at", label: "When", value: (r) => r.simTime, text: (r) => formatClock(index.start, r.simTime) },
      { key: "what", label: "What", value: (r) => entryWords(r) },
    ]} rowKey={(r) => String(r.seq)} selectionOf={(r) => `disruption:${r.seq}`} onSelect={(r) => ctx.select(`disruption:${r.seq}`)} playing={false} />;
  } else if (shown === "equipment") {
    list = <ListView title="Equipment" rows={devices} columns={[
      { key: "id", label: "Device", value: (r) => r.id },
      { key: "kind", label: "Kind", value: (r) => str(r.equipment_kind) },
      { key: "status", label: "Status", value: (r) => str(r.status) },
    ]} rowKey={(r) => r.id} selectionOf={(r) => `device:${r.id}`} onSelect={(r) => ctx.select(`device:${r.id}`)} playing={false} />;
  } else if (shown === "measures") {
    list = <pre className="viewer-json">{JSON.stringify(mine, null, 2)}</pre>;
  } else {
    list = <ListView title="In the record" rows={Object.entries(location)} columns={[
      { key: "address", label: "Resource", value: (r) => r[0] },
      { key: "says", label: "Says", value: (r) => says(r[1]) },
    ]} rowKey={(r) => r[0]} selectionOf={(r) => `resource:${r[0]}`} onSelect={(r) => ctx.select(`resource:${r[0]}`)} playing={false} />;
  }
  return (
    <RecordShell
      kind="Unit"
      banner={<><strong>{str(location[`Location/${recordId(id)}`]?.name) || id}</strong> · as at {formatClock(index.start, t)}</>}
      sections={sections}
      active={shown}
      onSection={setSection}
      list={list}
      visual={null}
      back={ctx.back}
    />
  );
}

export function RecordPage({ record, ctx }: { record: string; ctx: RecordContext }) {
  const { kind, id } = parseSelection(record);
  if (kind === "patient") return <PatientRecord id={id} ctx={ctx} />;
  if (kind === "person") return <StaffRecord id={id} ctx={ctx} />;
  if (kind === "device") return <DeviceRecord id={id} ctx={ctx} />;
  if (kind === "unit") return <UnitRecord id={id} ctx={ctx} />;
  return <p>No record page for {record}.</p>;
}
