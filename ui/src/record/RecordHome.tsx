// SPDX-License-Identifier: Apache-2.0
/** The Record (`/ehr`, 0.10.1): what the record server holds now, read as an agent reads it —
 * patients, appointments, places and staff, as pills with counts, a search, a sorted and paged
 * table, and a way to see only the patients in the hospital now (U11). */
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { useLoadVersion } from "../context/SimContext";
import { useTitle } from "../layout/useTitle";
import { Pills, RecordFrame, RefLink } from "./Frame";
import { useHeldRun } from "./held";
import { type Column, SearchTable } from "./SearchTable";
import { useCount } from "./search";
import { type Concept, type Name, bornWords, conceptWords, personName, recordTime, sortedName } from "./words";
import type { FhirResource } from "../fhir/useFhirSearch";

type R = FhirResource & Record<string, unknown>;
type Tab = "patients" | "appointments" | "locations" | "staff";

/** Patients with a visit in progress: those in the hospital now. */
const IN_NOW = { "_has:Encounter:patient:status": "in-progress" };

export function RecordHome() {
  useTitle("Record");
  const held = useHeldRun();
  const loaded = useLoadVersion();
  const [again, setAgain] = useState(0);
  const refreshKey = loaded + again;
  // A detail page's trail leads back to its own list: `/ehr?tab=staff`.
  const [address] = useSearchParams();
  const asked = address.get("tab");
  const [tab, setTab] = useState<Tab>(asked === "appointments" || asked === "locations" || asked === "staff" ? asked : "patients");
  const [inNow, setInNow] = useState(false);
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const wait = useRef<ReturnType<typeof setTimeout>>();
  useEffect(() => () => clearTimeout(wait.current), []);
  const counts = {
    patients: useCount("Patient", {}, refreshKey),
    appointments: useCount("Appointment", {}, refreshKey),
    locations: useCount("Location", {}, refreshKey),
    staff: useCount("Practitioner", {}, refreshKey),
  };
  const now = useCount("Patient", IN_NOW, refreshKey);
  const nothing = held.runId === null && counts.patients === 0;

  const searchable = tab !== "appointments";
  const params = useMemo(() => {
    const p: Record<string, string> = tab === "patients" && inNow ? { ...IN_NOW } : {};
    // A name, or for a patient a record number (the record's identifier).
    if (searchable && search) {
      if (tab === "patients" && /^\d+$/.test(search)) p.identifier = search;
      else p["name:contains"] = search;
    }
    return p;
  }, [tab, inNow, search, searchable]);

  return (
    <RecordFrame run={held.runId} unanswered={held.unanswered}>
      <div className="viewer-page-head">
        <h2>The record, as agents read it</h2>
        <p>
          What the record server holds now, read as an agent reads it. To see the record as it was at a moment of a run, open the run and
          choose the Record lens.
        </p>
      </div>
      {nothing ? (
        <div className="viewer-missing">
          <h2>The record is empty: no run has been made on this stack</h2>
          <div className="viewer-actions"><Link className="viewer-go" to="/viewer">See the runs</Link></div>
        </div>
      ) : (
        <>
          <Pills
            label="What is in the record"
            active={tab}
            onPick={(k) => {
              setTab(k as Tab);
              setTyped("");
              setSearch("");
            }}
            pills={[
              { key: "patients", label: "Patients", count: counts.patients },
              { key: "appointments", label: "Appointments", count: counts.appointments },
              { key: "locations", label: "Locations", count: counts.locations },
              { key: "staff", label: "Staff", count: counts.staff },
            ]}
          />
          <div className="viewer-table-tools">
            {searchable ? (
              <input
                type="text"
                aria-label="Search"
                placeholder={tab === "patients" ? "Search by name or record number" : "Search by name"}
                value={typed}
                onChange={(e) => {
                  const v = e.target.value;
                  setTyped(v);
                  clearTimeout(wait.current);
                  wait.current = setTimeout(() => setSearch(v.trim()), 300);
                }}
              />
            ) : null}
            {tab === "patients" ? (
              <label>
                <input type="checkbox" checked={inNow} onChange={(e) => setInNow(e.target.checked)} /> only those in the hospital now
                {now != null ? ` (${now.toLocaleString("en-GB")})` : ""}
              </label>
            ) : null}
            <span className="viewer-push">
              <button type="button" onClick={() => { setAgain((n) => n + 1); held.refresh(); }}>Read again</button>
            </span>
          </div>
          {tab === "patients" ? (
            <SearchTable<R> key="p" type="Patient" label="Patients" params={params} sort="family,given" refreshKey={refreshKey} columns={patientColumns(held.simTime)} />
          ) : tab === "appointments" ? (
            <SearchTable<R> key="a" type="Appointment" label="Appointments" params={params} sort="-date" refreshKey={refreshKey} columns={APPOINTMENTS} />
          ) : tab === "locations" ? (
            <SearchTable<R> key="l" type="Location" label="Locations" params={params} sort="name" refreshKey={refreshKey} columns={LOCATIONS} />
          ) : (
            <SearchTable<R> key="s" type="Practitioner" label="Staff" params={params} sort="family,given" refreshKey={refreshKey} columns={STAFF} />
          )}
        </>
      )}
    </RecordFrame>
  );
}

function patientColumns(now: string | null): Column<R>[] {
  return [
    { header: "Name", sort: "family,given", cell: (p) => <Link to={`/ehr/patient/${encodeURIComponent(p.id ?? "")}`}>{sortedName(p.name as Name[])}</Link> },
    { header: "Record number", cell: (p) => (p.identifier as { value?: string }[] | undefined)?.[0]?.value ?? "—" },
    { header: "Born", sort: "birthdate", cell: (p) => bornWords(p.birthDate as string, now) },
    { header: "Sex", sort: "gender", cell: (p) => (p.gender as string) ?? "—" },
  ];
}

type Participant = { actor?: { reference?: string; display?: string } };
const APPOINTMENTS: Column<R>[] = [
  { header: "Starts", sort: "date", cell: (a) => <Link to={`/ehr/appointment/${encodeURIComponent(a.id ?? "")}`}>{recordTime(a.start as string)}</Link> },
  { header: "What", cell: (a) => conceptWords((a.serviceType as Concept[] | undefined)?.[0]) },
  { header: "Status", sort: "status", cell: (a) => (a.status as string) ?? "—" },
  {
    header: "Patient",
    cell: (a) => {
      const p = (a.participant as Participant[] | undefined)?.find((x) => x.actor?.reference?.startsWith("Patient/"));
      return <RefLink reference={p?.actor?.reference} display={p?.actor?.display} />;
    },
  },
];

const LOCATIONS: Column<R>[] = [
  { header: "Name", sort: "name", cell: (l) => <Link to={`/ehr/location/${encodeURIComponent(l.id ?? "")}`}>{(l.name as string) ?? l.id}</Link> },
  { header: "Kind", cell: (l) => conceptWords((l.type as Concept[] | undefined)?.[0] ?? (l.physicalType as Concept)) },
  { header: "Status", sort: "status", cell: (l) => (l.operationalStatus as { display?: string; code?: string } | undefined)?.display ?? (l.status as string) ?? "—" },
  { header: "Part of", cell: (l) => <RefLink reference={(l.partOf as { reference?: string })?.reference} display={(l.partOf as { display?: string })?.display} /> },
];

const STAFF: Column<R>[] = [
  { header: "Name", sort: "family,given", cell: (p) => <Link to={`/ehr/practitioner/${encodeURIComponent(p.id ?? "")}`}>{personName(p.name as Name[])}</Link> },
  { header: "Qualifications", cell: (p) => (p.qualification as { code?: Concept }[] | undefined)?.map((q) => conceptWords(q.code)).join(", ") || "—" },
];
