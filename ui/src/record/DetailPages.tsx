// SPDX-License-Identifier: Apache-2.0
/** The Record's other pages (0.10.1, B6): an appointment, a member of staff, a place and an
 * organization, each with the same banner, trail and tables as a patient's chart. */
import { useEffect, useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";

import { useLoadVersion } from "../context/SimContext";
import type { FhirResource } from "../fhir/useFhirSearch";
import { useFhirRead } from "../fhir/useFhirRead";
import { Missing } from "../layout/NotFound";
import { useTitle } from "../layout/useTitle";
import { Banner, RecordFrame, RefLink } from "./Frame";
import { useHeldRun } from "./held";
import { type Column, SearchTable } from "./SearchTable";
import { searchRecord } from "./search";
import { type Concept, codeWords, conceptWords, personName, recordTime, type Name } from "./words";

type R = FhirResource & Record<string, unknown>;
type Ref = { reference?: string; display?: string };

function Facts({ rows }: { rows: [string, ReactNode][] }) {
  const kept = rows.filter(([, v]) => v !== null && v !== undefined && v !== "" && v !== "—");
  if (!kept.length) return null;
  return (
    <dl className="viewer-facts viewer-section">
      {kept.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

function PlainTable({ label, columns, rows }: { label: string; columns: string[]; rows: ReactNode[][] }) {
  return (
    <section className="viewer-table-block" aria-label={label}>
      <h3 className="viewer-table-title">{label}</h3>
      <div className="viewer-table-frame">
        {rows.length === 0 ? (
          <p className="viewer-empty viewer-none">None in the record</p>
        ) : (
          <table className="viewer-list-table" aria-label={label}>
            <thead><tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>{rows.map((r, i) => <tr key={i}>{r.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody>
          </table>
        )}
      </div>
    </section>
  );
}

/** Read one resource and frame its page: the trail back to its list, or what was not found. */
function Detail({ type, list, name, children }: {
  type: string;
  /** The list it is in on the Record page: its label, and the pill that shows it. */
  list: [string, string];
  name: (r: R) => string;
  children: (r: R, ctx: { refreshKey: number; now: string | null }) => ReactNode;
}) {
  const { id = "" } = useParams<{ id: string }>();
  const refreshKey = useLoadVersion();
  const held = useHeldRun();
  const { data, loading, error } = useFhirRead<R>(type, id, refreshKey);
  const title = data ? name(data) : null;
  useTitle(title, "Record");
  const parts = [<Link key="l" to={`/ehr?tab=${list[1]}`}>{list[0]}</Link>, <b key="n">{title ?? id}</b>];
  return (
    <RecordFrame run={held.runId} unanswered={held.unanswered} parts={parts}>
      {error || (!loading && !data) ? (
        <Missing title={<>The record holds no {type} <span className="viewer-muted">{id}</span></>} detail={error?.message}>
          <Link className="viewer-go" to={`/ehr?tab=${list[1]}`}>See the {list[0].toLowerCase()}</Link>
        </Missing>
      ) : data ? (
        children(data, { refreshKey, now: held.simTime })
      ) : (
        <p className="viewer-none">…</p>
      )}
    </RecordFrame>
  );
}

const APPOINTMENT_COLUMNS: Column<R>[] = [
  { header: "Starts", sort: "date", cell: (a) => <RefLink reference={`Appointment/${a.id}`} display={recordTime(a.start as string)} /> },
  { header: "What", cell: (a) => ((a.serviceType as Concept[] | undefined)?.length ? conceptWords((a.serviceType as Concept[])[0]) : (a.description as string) ?? "—") },
  { header: "Status", sort: "status", cell: (a) => (a.status as string) ?? "—" },
  {
    header: "Patient",
    cell: (a) => {
      const p = (a.participant as { actor?: Ref }[] | undefined)?.find((x) => x.actor?.reference?.startsWith("Patient/"));
      return <RefLink reference={p?.actor?.reference} display={p?.actor?.display} />;
    },
  },
];

const ROLE_COLUMNS: Column<R>[] = [
  { header: "Who", cell: (r) => <RefLink reference={(r.practitioner as Ref)?.reference} display={(r.practitioner as Ref)?.display} /> },
  { header: "Role", cell: (r) => (r.code as Concept[] | undefined)?.map(conceptWords).join(", ") || "—" },
  { header: "Speciality", cell: (r) => (r.specialty as Concept[] | undefined)?.map(conceptWords).join(", ") || "—" },
  { header: "Where", cell: (r) => (r.location as Ref[] | undefined)?.map((l, i) => <span key={i}>{i ? ", " : ""}<RefLink reference={l.reference} display={l.display} /></span>) ?? "—" },
];

export function AppointmentRecord() {
  return (
    <Detail type="Appointment" list={["Appointments", "appointments"]} name={(a) => `Appointment, ${recordTime(a.start as string)}`}>
      {(a) => {
        const people = (a.participant as { actor?: Ref; status?: string; type?: Concept[] }[] | undefined) ?? [];
        return (
          <>
            <Banner kind="Appointment" who={(a.serviceType as Concept[] | undefined)?.length ? conceptWords((a.serviceType as Concept[])[0]) : (a.description as string) ?? "Appointment"}>
              <span className="viewer-banner-facts">{recordTime(a.start as string)}{a.end ? ` to ${recordTime(a.end as string)}` : ""}</span>
              <span className="viewer-muted">{a.status as string}</span>
            </Banner>
            <Facts rows={[["Description", a.description as string], ["Minutes", a.minutesDuration as number], ["Comment", a.comment as string]]} />
            <PlainTable
              label="Who and what takes part"
              columns={["Who or what", "Kind", "Status"]}
              rows={people.map((p) => [<RefLink reference={p.actor?.reference} display={p.actor?.display} />, p.type?.map(codeWords).join(", ") || p.actor?.reference?.split("/")[0] || "—", p.status ?? "—"])}
            />
          </>
        );
      }}
    </Detail>
  );
}

/** A member of staff's shifts: the slots of the schedules that name them or their roles. */
function Shifts({ id, refreshKey, now }: { id: string; refreshKey: number; now: string | null }) {
  const [rows, setRows] = useState<R[] | null>(null);
  useEffect(() => {
    let live = true;
    (async () => {
      const roles = await searchRecord<R>("PractitionerRole", { practitioner: `Practitioner/${id}`, _count: "50" });
      const actors = [`Practitioner/${id}`, ...roles.entries.map((r) => `PractitionerRole/${r.id}`)].join(",");
      const slots = await searchRecord<R>("Slot", { "schedule.actor": actors, _sort: "-start", _count: "50" });
      if (live) setRows(slots.entries);
    })().catch(() => live && setRows([]));
    return () => {
      live = false;
    };
  }, [id, refreshKey]);
  if (rows === null) return <p className="viewer-none">…</p>;
  const at = now ? Date.parse(now) : NaN;
  return (
    <PlainTable
      label="Shifts"
      columns={["Shift", "Starts", "Ends", "Status"]}
      rows={rows.map((s) => {
        const kind = (s.extension as { url?: string; valueCoding?: { display?: string; code?: string } }[] | undefined)?.find((e) => e.url?.endsWith("/shift-type"))?.valueCoding;
        const on = Number.isFinite(at) && Date.parse(s.start as string) <= at && at <= Date.parse(s.end as string);
        return [kind?.display ?? kind?.code ?? "—", recordTime(s.start as string), recordTime(s.end as string), on ? <b>on duty now</b> : (s.status as string) ?? "—"];
      })}
    />
  );
}

export function PractitionerRecord() {
  return (
    <Detail type="Practitioner" list={["Staff", "staff"]} name={(p) => personName(p.name as Name[])}>
      {(p, { refreshKey, now }) => (
        <>
          <Banner kind="Person" who={personName(p.name as Name[])}>
            <span className="viewer-banner-facts">{(p.qualification as { code?: Concept }[] | undefined)?.map((q) => conceptWords(q.code)).join(", ")}</span>
          </Banner>
          <Facts rows={(p.telecom as { system?: string; value?: string; use?: string }[] | undefined)?.map((t) => [t.system ?? "contact", `${t.value ?? "—"}${t.use ? ` (${t.use})` : ""}`]) ?? []} />
          <h3 className="viewer-table-title">Roles</h3>
          <SearchTable<R> type="PractitionerRole" label="Roles" params={{ practitioner: `Practitioner/${p.id}` }} sort="_id" refreshKey={refreshKey} columns={ROLE_COLUMNS.slice(1)} />
          <Shifts id={p.id ?? ""} refreshKey={refreshKey} now={now} />
          <h3 className="viewer-table-title">Appointments</h3>
          <SearchTable<R> type="Appointment" label="Appointments" params={{ practitioner: `Practitioner/${p.id}` }} sort="-date" refreshKey={refreshKey} columns={APPOINTMENT_COLUMNS} />
        </>
      )}
    </Detail>
  );
}

export function LocationRecord() {
  return (
    <Detail type="Location" list={["Locations", "locations"]} name={(l) => (l.name as string) ?? `Location ${l.id}`}>
      {(l, { refreshKey }) => {
        const op = l.operationalStatus as { display?: string; code?: string } | undefined;
        const since = (l.extension as { url?: string; valueInstant?: string }[] | undefined)?.find((e) => e.url?.endsWith("-status-since"))?.valueInstant;
        return (
          <>
            <Banner kind="Place" who={(l.name as string) ?? l.id}>
              <span className="viewer-banner-facts">{conceptWords((l.type as Concept[] | undefined)?.[0] ?? (l.physicalType as Concept))}</span>
              <span className="viewer-muted">{l.status as string}{op ? ` · ${op.display ?? op.code}` : ""}{since ? ` since ${recordTime(since)}` : ""}</span>
            </Banner>
            <Facts
              rows={[
                ["Physical kind", l.physicalType ? conceptWords(l.physicalType as Concept) : null],
                ["Part of", (l.partOf as Ref | undefined) ? <RefLink reference={(l.partOf as Ref).reference} display={(l.partOf as Ref).display} /> : null],
                ["Run by", (l.managingOrganization as Ref | undefined) ? <RefLink reference={(l.managingOrganization as Ref).reference} display={(l.managingOrganization as Ref).display} /> : null],
              ]}
            />
            <h3 className="viewer-table-title">Places within it</h3>
            <SearchTable<R> type="Location" label="Places within it" params={{ partof: `Location/${l.id}` }} sort="name" refreshKey={refreshKey} columns={[
              { header: "Name", sort: "name", cell: (x) => <RefLink reference={`Location/${x.id}`} display={(x.name as string) ?? x.id} /> },
              { header: "Status", cell: (x) => (x.operationalStatus as { display?: string; code?: string } | undefined)?.display ?? (x.status as string) ?? "—" },
            ]} />
            <h3 className="viewer-table-title">Staff here</h3>
            <SearchTable<R> type="PractitionerRole" label="Staff here" params={{ location: `Location/${l.id}` }} sort="_id" refreshKey={refreshKey} columns={ROLE_COLUMNS.slice(0, 3)} />
            <h3 className="viewer-table-title">Appointments</h3>
            <SearchTable<R> type="Appointment" label="Appointments" params={{ location: `Location/${l.id}` }} sort="-date" refreshKey={refreshKey} columns={APPOINTMENT_COLUMNS} />
          </>
        );
      }}
    </Detail>
  );
}

export function OrganizationRecord() {
  return (
    <Detail type="Organization" list={["Locations", "locations"]} name={(o) => (o.name as string) ?? `Organization ${o.id}`}>
      {(o, { refreshKey }) => (
        <>
          <Banner kind="Organization" who={(o.name as string) ?? o.id}>
            <span className="viewer-banner-facts">{(o.type as Concept[] | undefined)?.map(conceptWords).join(", ")}</span>
          </Banner>
          <h3 className="viewer-table-title">Its places</h3>
          <SearchTable<R> type="Location" label="Its places" params={{ organization: `Organization/${o.id}` }} sort="name" refreshKey={refreshKey} columns={[
            { header: "Name", sort: "name", cell: (x) => <RefLink reference={`Location/${x.id}`} display={(x.name as string) ?? x.id} /> },
            { header: "Kind", cell: (x) => conceptWords((x.type as Concept[] | undefined)?.[0]) },
            { header: "Status", cell: (x) => (x.status as string) ?? "—" },
          ]} />
        </>
      )}
    </Detail>
  );
}
