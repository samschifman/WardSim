// SPDX-License-Identifier: Apache-2.0
/**
 * The detail panels (H50; VIEWER_DESIGN §4.4): one for each kind of thing that can be selected.
 * A panel shows the thing that was clicked and nothing else in its place; from it, every person,
 * place, device and request involved is one click away.
 */
import { useEffect, useState } from "react";
import { Link as RouterLink } from "react-router-dom";

import { useHeldRun } from "../../record/held";
import { PatientClinical } from "./Clinical";

import { recordId } from "../model/board";
import { historyOf } from "../model/history";
import type { Entity, LogEntry } from "../model/types";
import { clockAt, formatClock } from "../timeline/clock";
import { age, capitalise } from "../board/format";
import { usePanel, useRecordAt } from "./context";
import { designator, deviceName, nameOf, patientIdentity } from "./identity";
import { exchangesIn } from "../model/exchanges";
import { Conversations } from "./Conversations";
import { PatientConditions, PersonLoad } from "./Conditions";
import { notable, waitReason } from "./conditionsModel";
import { entrySource, entryWords } from "./words";

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function OpenRecord({ what }: { what: string }) {
  const { openRecord } = usePanel();
  // The record of the run being watched, at the playhead (0.10.1: one name, "Record").
  const whose = what.startsWith("patient:") || what.startsWith("person:") ? "their" : "its";
  return (
    <button type="button" className="viewer-open-record" onClick={() => openRecord(what)}>
      Open {whose} record in this run
    </button>
  );
}

/** A unit by its name, as the record holds it (U8); its id while the record is read or if it has none. */
export function UnitName({ id }: { id: string }) {
  const location = useRecordAt(id ? `Location/${recordId(id)}` : null);
  return <>{str(location?.name) || id}</>;
}

/** The patient's chart on the Record page, when the record server holds this run (N10). */
function AlsoOnRecordPage({ id }: { id: string }) {
  const { index } = usePanel();
  const held = useHeldRun();
  if (!held.runId || held.runId !== index.run) return null;
  return (
    <p className="viewer-also">
      Also: <RouterLink to={`/ehr/patient/${encodeURIComponent(recordId(id))}`}>their chart on the Record page</RouterLink>, as the record server holds it now.
    </p>
  );
}

export function Link({ to, children }: { to: string; children: React.ReactNode }) {
  const { follow } = usePanel();
  return (
    <button type="button" className="viewer-link" onClick={() => follow(to)}>
      {children}
    </button>
  );
}

function Facts({ rows }: { rows: [string, React.ReactNode][] }) {
  return (
    <dl className="viewer-facts">
      {rows.filter(([, v]) => v !== null && v !== undefined && v !== "").map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

/** A patient named inside another thing's panel: a card of its own, so what acts on it is
 * visibly the patient's. */
export function PatientCard({ subject }: { subject: string }) {
  const { index, t } = usePanel();
  const resource = useRecordAt(`Patient/${recordId(subject)}`);
  const who = patientIdentity(resource, clockAt(index.start, t));
  return (
    <div className="viewer-card" aria-label={`patient ${subject}`}>
      <div className="viewer-card-kind">Patient</div>
      <div>{who ? `${who.name}${who.age != null ? `, ${who.age}` : ""}` : resource === undefined ? "…" : "not registered yet"}</div>
      <Link to={`patient:${subject}`}>Open the patient</Link>
    </div>
  );
}

function Activity({ entries }: { entries: LogEntry[] }) {
  const { index } = usePanel();
  const [everything, setEverything] = useState(false);
  if (!entries.length) return <p className="viewer-muted">Nothing yet.</p>;
  // What happened first; the routine changes of state that carry it out on request (part 2.5:
  // a ward patient's dues would otherwise crowd out the entries that matter).
  const shown = everything ? entries : entries.filter(notable);
  return (
    <>
    <button type="button" className="viewer-link" aria-pressed={everything} onClick={() => setEverything(!everything)}>
      {everything ? "Show what happened" : "Show every change"}
    </button>
    {shown.length ? null : <p className="viewer-muted">Nothing but routine changes yet.</p>}
    <ol className="viewer-activity">
      {shown.slice(-12).reverse().map((e) => (
        <li key={e.seq}>
          <span className="viewer-time">{formatClock(index.start, e.simTime).split(" ").pop()}</span>{" "}
          <Link to={`event:${e.seq}`}>{entryWords(e)}</Link>
        </li>
      ))}
    </ol>
    </>
  );
}

function useHistory(name: "subjects" | "people" | "devices" | "units", id: string): LogEntry[] {
  const { source, t } = usePanel();
  const [entries, setEntries] = useState<{ key: string; list: LogEntry[] }>({ key: "", list: [] });
  const key = `${name}|${id}|${Math.floor(t)}`;
  useEffect(() => {
    let live = true;
    historyOf(source, name, id, t).then((list) => live && setEntries({ key, list }));
    return () => {
      live = false;
    };
  }, [source, name, id, t, key]);
  return entries.key === key ? entries.list : [];
}

export function PlacePanel({ id }: { id: string }) {
  const { state } = usePanel();
  const place = state.truth.place?.[id];
  const location = useRecordAt(`Location/${recordId(id)}`);
  if (!place) return null;
  const caseHeld = place.owner ? state.truth.case?.[str(place.owner)] : undefined;
  const aboutPatient = caseHeld && (caseHeld.subject_kind ?? "patient") === "patient";
  const subject = aboutPatient ? str(caseHeld.subject) : str(place.owner).startsWith("reserved:") ? str(place.owner).slice(9) : "";
  const steps = Object.values(state.truth.step ?? {}).filter((s) => s.place === id && s.status === "in_progress");
  const workers = [...new Set(steps.flatMap((s) => (s.workers as string[] | undefined) ?? []))];
  const devices = Object.values(state.truth.equipment ?? {}).filter((d) => d.location === id);
  const recordStatus = (location?.operationalStatus as { code?: string } | undefined)?.code;
  return (
    <>
      <h4>{str(location?.name) || id}</h4>
      <Facts
        rows={[
          ["Unit", <Link to={`unit:${str(place.unit)}`}><UnitName id={str(place.unit)} /></Link>],
          ["Kind", str(place.place_kind)],
          ["Status", `${str(place.status)}${place.staffed === false ? ", not staffed" : ""}`],
          ["State", str(place.state)],
          ["In use for", caseHeld && !aboutPatient ? str(caseHeld.chain) : null],
          ["The record says", recordStatus ? `operational status ${recordStatus}` : location === null ? "nothing yet" : null],
        ]}
      />
      {subject ? <PatientCard subject={subject} /> : null}
      {workers.length ? <p>With them: {workers.map((w) => <Link key={w} to={`person:${w}`}>{designator(w)} </Link>)}</p> : null}
      {devices.length ? <p>Equipment here: {devices.map((d) => <Link key={d.id} to={`device:${d.id}`}>{d.id.split("/").pop()} </Link>)}</p> : null}
      <p><Link to={`resource:Location/${recordId(id)}`}>Its Location in the record</Link></p>
    </>
  );
}

export function PatientPanel({ id }: { id: string }) {
  const { state, index, t, layout, lens } = usePanel();
  const patient = state.truth.patient?.[id];
  const resource = useRecordAt(`Patient/${recordId(id)}`);
  const who = patientIdentity(resource, clockAt(index.start, t));
  const history = useHistory("subjects", id);
  const cases = Object.values(state.truth.case ?? {}).filter((c) => c.subject === id && c.status === "active");
  const steps = Object.values(state.truth.step ?? {}).filter((s) => cases.some((c) => c.id === s.case));
  const doing = steps.filter((s) => s.status === "in_progress");
  const ready = steps.filter((s) => s.status === "ready" || s.status === "queued");
  const requests = Object.values(state.truth.request ?? {}).filter((r) => r.subject === id && r.status !== "done");
  const places = Object.values(state.truth.place ?? {}).filter((p) => cases.some((c) => c.id === p.owner));
  const carers = [...new Set([...doing.flatMap((s) => (s.workers as string[] | undefined) ?? []), ...cases.flatMap((c) => Object.values((c.carers ?? {}) as Record<string, string>))])];
  const needs = (patient?.needs ?? {}) as Record<string, string>;
  return (
    <>
      <h4>{who ? who.name : resource === undefined ? "…" : "Not registered yet"}</h4>
      <Facts
        rows={[
          ["Born", who?.birthDate ? `${who.birthDate}${who.age != null ? ` (${who.age})` : ""}` : null],
          ["Record number", who?.recordNumber ?? null],
          ["Id", id],
          [layout?.acuity ?? "Acuity", layout?.acuity ? needs[layout.acuity] ?? null : str(patient?.acuity)],
          ["Where", patient ? <>{str(patient.unit) ? <UnitName id={str(patient.unit)} /> : "between units"}{patient.transit_to ? <> → <UnitName id={str(patient.transit_to)} /></> : null}</> : "not in the building at this moment"],
          ["Here since", patient ? `${age(t - Number(patient.arrived ?? t))} ago` : null],
        ]}
      />
      {/* What to do with them first, before the lists that grow (V4). */}
      <div className="viewer-actions">
        <OpenRecord what={`patient:${id}`} />
        <Link to={`resource:Patient/${recordId(id)}`}>Their Patient resource</Link>
      </div>
      {places.length ? <p>Holding: {places.map((p) => <Link key={p.id} to={`place:${p.id}`}>{p.id} </Link>)}</p> : null}
      {doing.length ? <p>Now: {doing.map((s) => capitalise(str(s.name)).toLowerCase()).join(", ")}</p> : null}
      {ready.length ? (
        <p>
          Waiting for:{" "}
          {ready
            .map((s) => {
              const why = waitReason(history, str(s.name));
              return `${str(s.name)} (${age(t - Number(s.ready_since ?? t))}${why ? `: ${why}` : ""})`;
            })
            .join(", ")}
        </p>
      ) : null}
      {requests.length ? <p>Asked for them: {requests.map((r) => <Link key={r.id} to={`request:${r.id}`}>{str(r.service)} </Link>)}</p> : null}
      {carers.length ? <p>With them: {carers.map((w) => <Link key={w} to={`person:${w}`}>{designator(w)} </Link>)}</p> : null}
      {Object.keys(needs).length ? (
        <details>
          <summary>What they need</summary>
          <Facts rows={Object.entries(needs).map(([k, v]) => [k, v])} />
        </details>
      ) : null}
      <PatientClinical patient={patient} history={history} layout={layout} t={t} start={index.start} lens={lens ?? "truth"} />
      <PatientConditions id={id} patient={patient} state={state} history={history} t={t} lens={lens ?? "truth"} />
      <Conversations exchanges={exchangesIn(history)} start={index.start} />
      <h5>Their activity up to the playhead</h5>
      <Activity entries={history} />
      <AlsoOnRecordPage id={id} />
    </>
  );
}

export function PersonPanel({ id }: { id: string }) {
  const { state, index, t, lens } = usePanel();
  const person = state.truth.person?.[id];
  const role = useRecordAt(`PractitionerRole/${recordId(id)}`);
  const practitionerRef = str((role?.practitioner as { reference?: string } | undefined)?.reference);
  const practitioner = useRecordAt(practitionerRef || null);
  const history = useHistory("people", id);
  if (!person) return null;
  const step = person.step ? state.truth.step?.[str(person.step)] : undefined;
  const withCase = step ? state.truth.case?.[str(step.case)] : undefined;
  const subject = withCase ? str(withCase.subject) : "";
  return (
    <>
      <h4>{nameOf(practitioner) ?? designator(id)}</h4>
      <Facts
        rows={[
          ["Designator", designator(id)],
          ["Roles", ((person.roles as string[]) ?? []).join(", ")],
          ["Unit", <Link to={`unit:${str(person.unit)}`}><UnitName id={str(person.unit)} /></Link>],
          ["Home unit", person.home_unit && person.home_unit !== person.unit ? <Link to={`unit:${str(person.home_unit)}`}><UnitName id={str(person.home_unit)} /></Link> : null],
          ["Status", `${str(person.status)}${person.on_shift ? ", on shift" : ", off shift"}${person.absence ? ` (${str(person.absence)})` : ""}`],
          ["Shift", str(person.shift)],
          ["Doing", step ? str(step.name) : null],
          ["Messages waiting", ((person.inbox as string[]) ?? []).length || null],
        ]}
      />
      {subject ? <PatientCard subject={subject} /> : null}
      <PersonLoad person={person} t={t} lens={lens ?? "truth"} />
      <div className="viewer-actions"><OpenRecord what={`person:${id}`} /></div>
      <Conversations exchanges={exchangesIn(history)} start={index.start} />
      <h5>Recently</h5>
      <Activity entries={history} />
    </>
  );
}

export function DevicePanel({ id }: { id: string }) {
  const { state, index } = usePanel();
  const device = state.truth.equipment?.[id];
  const resource = useRecordAt(`Device/${recordId(id)}`);
  const history = useHistory("devices", id);
  if (!device) return null;
  const holder = device.owner ? state.truth.case?.[str(device.owner)] : undefined;
  const location = str(device.location);
  return (
    <>
      <h4>{deviceName(resource) ?? id}</h4>
      <Facts
        rows={[
          ["Kind", str(device.equipment_kind)],
          ["Belongs to", <Link to={`unit:${str(device.unit)}`}><UnitName id={str(device.unit)} /></Link>],
          ["Status", str(device.status)],
          ["Where", location ? (state.truth.place?.[location] ? <Link to={`place:${location}`}>{location}</Link> : location) : null],
          ["Lent to", device.lent_to ? <Link to={`unit:${str(device.lent_to)}`}><UnitName id={str(device.lent_to)} /></Link> : null],
          ["Maintenance due", typeof device.maintenance_due === "number" ? formatClock(index.start, device.maintenance_due) : null],
          ["The record says", resource ? `status ${str(resource.status)}` : resource === null ? "nothing yet" : null],
        ]}
      />
      {holder ? <PatientCard subject={str(holder.subject)} /> : null}
      <div className="viewer-actions"><OpenRecord what={`device:${id}`} /></div>
      <h5>Recently</h5>
      <Activity entries={history} />
    </>
  );
}

export function RequestPanel({ id }: { id: string }) {
  const { state, t } = usePanel();
  const request = state.truth.request?.[id];
  if (!request) return null;
  return (
    <>
      <h4>{str(request.service)}</h4>
      <Facts
        rows={[
          ["Asked by", request.from_unit ? <Link to={`unit:${str(request.from_unit)}`}><UnitName id={str(request.from_unit)} /></Link> : null],
          ["Answered by", request.answered_by ? (request.answered_by === "stand-in" ? "a stand-in" : <Link to={`unit:${str(request.answered_by)}`}>{str(request.answered_by)}</Link>) : "nobody yet"],
          ["Status", str(request.status)],
          ["Outstanding for", `${age(t - Number(request.opened ?? t))}`],
          ["Asked in the record by", str(request.origin) ? <Link to={`resource:${str(request.origin)}`}>{str(request.origin)}</Link> : null],
        ]}
      />
      {request.subject_kind === "patient" ? <PatientCard subject={str(request.subject)} /> : null}
      {request.place ? <p>For the place <Link to={`place:${str(request.place)}`}>{str(request.place)}</Link></p> : null}
    </>
  );
}

export function UnitPanel({ id }: { id: string }) {
  const { state } = usePanel();
  const location = useRecordAt(`Location/${recordId(id)}`);
  const history = useHistory("units", id);
  const places = Object.values(state.truth.place ?? {}).filter((p) => p.unit === id);
  const kinds = new Map<string, Entity[]>();
  for (const p of places) kinds.set(str(p.place_kind), [...(kinds.get(str(p.place_kind)) ?? []), p]);
  const people = Object.values(state.truth.person ?? {}).filter((p) => p.unit === id && p.on_shift);
  const asked = Object.values(state.truth.request ?? {}).filter((r) => r.status !== "done" && (r.from_unit === id || r.answered_by === id));
  return (
    <>
      <h4>{str(location?.name) || id}</h4>
      <Facts rows={[...kinds].map(([k, ps]) => [k, `${ps.filter((p) => p.status === "held").length} of ${ps.length} in use`])} />
      <p>On shift: {people.map((p) => <Link key={p.id} to={`person:${p.id}`}>{designator(p.id)} </Link>)}</p>
      {asked.length ? <p>Requests: {asked.map((r) => <Link key={r.id} to={`request:${r.id}`}>{str(r.service)} </Link>)}</p> : null}
      <div className="viewer-actions"><OpenRecord what={`unit:${id}`} /></div>
      <h5>Recently</h5>
      <Activity entries={history} />
    </>
  );
}

export function EventPanel({ seq }: { seq: number }) {
  const { source, index, t, seek } = usePanel();
  const [entry, setEntry] = useState<LogEntry | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    let hour = 0;
    for (const [h, first] of index.hours) {
      if (first > seq) break;
      hour = h;
    }
    source.chunk(hour).then((chunk) => live && setEntry(chunk.find((e) => e.seq === seq) ?? null));
    return () => {
      live = false;
    };
  }, [source, index, seq]);
  if (entry === undefined) return <p>…</p>;
  if (entry === null) return <p>No such entry.</p>;
  const involves = (entry.payload?.involves ?? {}) as { subject?: string; places?: string[]; people?: string[]; devices?: string[]; units?: string[] };
  return (
    <>
      <h4>{entryWords(entry)}</h4>
      <Facts
        rows={[
          ["When", `${formatClock(index.start, entry.simTime)} (${entry.simTime <= t ? `${age(t - entry.simTime)} before` : `${age(entry.simTime - t)} after`} the playhead)`],
          ["Kind", entry.kind],
          ["From", entrySource(entry)],
          ["Sequence", entry.seq],
        ]}
      />
      <button type="button" onClick={() => seek(entry.simTime)}>Move the playhead to it</button>
      {involves.subject ? <PatientCard subject={involves.subject} /> : null}
      <p>
        {(involves.places ?? []).map((p) => <Link key={p} to={`place:${p}`}>{p} </Link>)}
        {(involves.people ?? []).map((p) => <Link key={p} to={`person:${p}`}>{designator(p)} </Link>)}
        {(involves.devices ?? []).map((d) => <Link key={d} to={`device:${d}`}>{d} </Link>)}
        {(involves.units ?? []).map((u) => <Link key={u} to={`unit:${u}`}>{u} </Link>)}
        {typeof entry.payload?.address === "string" ? <Link to={`resource:${entry.payload.address}`}>{entry.payload.address}</Link> : null}
      </p>
    </>
  );
}

const FOLD_AFTER = 12;

export function ResourcePanel({ address }: { address: string }) {
  const resource = useRecordAt(address);
  if (resource === undefined) return <p>…</p>;
  if (resource === null) return <p>The record holds no {address} at this moment.</p>;
  const fields = Object.entries(resource).filter(([k]) => k !== "resourceType" && k !== "id");
  const show = (v: unknown) => (typeof v === "object" ? JSON.stringify(v) : String(v));
  const refs = [...JSON.stringify(resource).matchAll(/"reference":"([A-Za-z]+\/[^"]+)"/g)].map((m) => m[1]);
  return (
    <>
      <h4>{address}</h4>
      <Facts rows={fields.slice(0, FOLD_AFTER).map(([k, v]) => [k, show(v)])} />
      {fields.length > FOLD_AFTER ? (
        <details>
          <summary>{fields.length - FOLD_AFTER} more fields</summary>
          <Facts rows={fields.slice(FOLD_AFTER).map(([k, v]) => [k, show(v)])} />
        </details>
      ) : null}
      {refs.length ? <p>Refers to: {[...new Set(refs)].map((r) => <Link key={r} to={`resource:${r}`}>{r} </Link>)}</p> : null}
      <p className="viewer-muted">An agent reads it at /fhir/{address}</p>
      <details>
        <summary>JSON</summary>
        <pre className="viewer-json">{JSON.stringify(resource, null, 2)}</pre>
      </details>
    </>
  );
}

export function AgentPanel({ id }: { id: string }) {
  return (
    <>
      <h4>{id}</h4>
      <p>An agent outside WardSim. What it wrote and what staff told it are in the activity; what it read and why it acted are the agent system's to show.</p>
    </>
  );
}


/** A task selected in a staff record (U17; VIEWER_DESIGN §4.4): when, how long, by whom, for
 * whom — and the moment. */
export function TaskPanel({ seq }: { seq: number }) {
  const { source, index, state, seek } = usePanel();
  const [entry, setEntry] = useState<LogEntry | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    let hour = 0;
    for (const [h, first] of index.hours) {
      if (first > seq) break;
      hour = h;
    }
    source.chunk(hour).then((chunk) => live && setEntry(chunk.find((e) => e.seq === seq) ?? null));
    return () => {
      live = false;
    };
  }, [source, index, seq]);
  if (entry === undefined) return <p>…</p>;
  const step = entry?.payload?.after as Record<string, unknown> | undefined;
  if (!step) return <p>No such task.</p>;
  const started = Number(step.started ?? entry!.simTime);
  const finished = Number(step.finished ?? entry!.simTime);
  const caseId = str(step.case);
  const subject = caseId.startsWith("case/") ? caseId.slice(5).split("/").slice(0, -1).join("/") : caseId;
  const isPlace = !!state.truth.place?.[subject];
  return (
    <>
      <h4>{str(step.name)}</h4>
      <Facts
        rows={[
          ["Started", formatClock(index.start, started)],
          ["Finished", formatClock(index.start, finished)],
          ["How long", age(finished - started)],
          ["Unit", str(step.unit)],
        ]}
      />
      <button type="button" onClick={() => seek(started)}>Move the playhead to its start</button>
      <p>
        {((step.workers as string[] | undefined) ?? []).map((p) => <Link key={p} to={`person:${p}`}>{designator(p)} </Link>)}
        {subject ? <Link to={`${isPlace ? "place" : "patient"}:${subject}`}>{subject}</Link> : null}
      </p>
    </>
  );
}

/** A shift selected in a staff record (U17): when it ran, how long, as what — and the moment. */
export function ShiftPanel({ id }: { id: string }) {
  const { index, seek } = usePanel();
  const [person, from, to, status] = id.split("|");
  const start = Number(from);
  const end = Number(to);
  return (
    <>
      <h4>{designator(person)}: {status}</h4>
      <Facts
        rows={[
          ["From", formatClock(index.start, start)],
          ["To", formatClock(index.start, end)],
          ["How long", age(end - start)],
        ]}
      />
      <button type="button" onClick={() => seek(start)}>Move the playhead to its start</button>
      <p><Link to={`person:${person}`}>{designator(person)}</Link></p>
    </>
  );
}


/** Under the Record lens, an event that is a record write is its resource; any other event is
 * not part of the record, and says so (U12). */
export function RecordWriteOf({ seq }: { seq: number }) {
  const { source, index } = usePanel();
  const [entry, setEntry] = useState<LogEntry | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    let hour = 0;
    for (const [h, first] of index.hours) {
      if (first > seq) break;
      hour = h;
    }
    source.chunk(hour).then((chunk) => live && setEntry(chunk.find((e) => e.seq === seq) ?? null));
    return () => {
      live = false;
    };
  }, [source, index, seq]);
  if (entry === undefined) return <p>…</p>;
  const address = entry?.payload?.address;
  if (entry?.kind === "record" && typeof address === "string") return <ResourcePanel address={address} />;
  return <p className="viewer-muted">This event is not part of the record. Under the Record lens it is not shown.</p>;
}
