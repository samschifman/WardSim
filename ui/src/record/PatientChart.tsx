// SPDX-License-Identifier: Apache-2.0
/** A patient's chart on the Record page (0.10.1; mock-up 5): the banner; sections as pills with
 * counts — summary, observations as a ward chart, problems, visits, tasks, notes, results,
 * procedures, appointments, and any other the record holds some of; each section a sorted, paged
 * table; an empty one says "None in the record". */
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { useLoadVersion } from "../context/SimContext";
import type { FhirResource } from "../fhir/useFhirSearch";
import { useFhirRead } from "../fhir/useFhirRead";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import { Missing } from "../layout/NotFound";
import { useTitle } from "../layout/useTitle";
import { type ChartSearch, type ChartSection, chartSections, entryOf } from "./entries";
import { Banner, Pills, RecordFrame, RefLink } from "./Frame";
import { useHeldRun, useRunLayout } from "./held";
import { ObservationChart } from "./ObservationChart";
import { SearchTable } from "./SearchTable";
import { searchRecord, useCounts } from "./search";
import { type Name, bornWords, personName, recordTime } from "./words";

type R = FhirResource & Record<string, unknown>;

/** The rows of a section's table: when, what, status, and a detail. */
const COLUMNS = (search: ChartSearch) => [
  { header: "When", sort: search.sort === "_lastUpdated" ? undefined : search.sort, cell: (r: R) => recordTime(entryOf(r).when) },
  { header: "What", cell: (r: R) => entryOf(r).what },
  { header: "Status", cell: (r: R) => entryOf(r).status || "—" },
  { header: "Detail", cell: (r: R) => entryOf(r).detail },
];

/** The newest few of a section, across its searches, newest first. */
function useNewest(section: ChartSection, n: number, refreshKey: number): { rows: R[] | null } {
  const key = JSON.stringify(section.searches);
  const [found, setFound] = useState<{ key: string; rows: R[] } | null>(null);
  useEffect(() => {
    let live = true;
    const searches = JSON.parse(key) as ChartSearch[];
    Promise.all(
      searches.map((s) => searchRecord<R>(s.type, { ...s.params, _sort: s.sort === "_lastUpdated" ? "-_lastUpdated" : `-${s.sort}`, _count: String(n) }).then((r) => r.entries).catch(() => [] as R[])),
    ).then((lists) => live && setFound({ key, rows: lists.flat() }));
    return () => {
      live = false;
    };
  }, [key, n, refreshKey]);
  return { rows: found?.key === key ? found.rows : null };
}

export function PatientChart() {
  const { id = "" } = useParams<{ id: string }>();
  const refreshKey = useLoadVersion();
  const held = useHeldRun();
  const layout = useRunLayout(held.runId);
  const { data: patient, loading, error } = useFhirRead<R>("Patient", id, refreshKey);
  const name = patient ? personName(patient.name as Name[]) : null;
  useTitle(name, "Record");
  const sections = chartSections(id);
  const counts = useCounts(Object.fromEntries(sections.map((s) => [s.key, s.searches])), refreshKey);
  const [active, setActive] = useState("summary");
  const shown = sections.filter((s) => !s.onlyIfAny || (counts[s.key] ?? 0) > 0);
  const parts = [<Link key="p" to="/ehr">Patients</Link>, <b key="n">{name ?? id}</b>];

  if (error || (!loading && !patient))
    return (
      <RecordFrame run={held.runId} unanswered={held.unanswered} parts={parts}>
        <Missing title={<>The record holds no patient <span className="viewer-muted">{id}</span></>} detail={error ? error.message : undefined}>
          <Link className="viewer-go" to="/ehr">See the patients</Link>
        </Missing>
      </RecordFrame>
    );
  return (
    <RecordFrame run={held.runId} unanswered={held.unanswered} parts={parts}>
      {patient ? <PatientBanner patient={patient} now={held.simTime} refreshKey={refreshKey} /> : <p className="viewer-none">…</p>}
      <Pills
        active={active}
        onPick={setActive}
        pills={[{ key: "summary", label: "Summary" }, ...shown.map((s) => ({ key: s.key, label: s.label, count: counts[s.key] }))]}
      />
      {active === "summary" ? (
        <div className="viewer-sections">
          <ObservationChart patientId={id} layout={layout} sets={5} refreshKey={refreshKey} onAll={() => setActive("observations")} />
          {shown.filter((s) => s.key !== "observations").map((s) => (
            <SummaryCard key={s.key} section={s} count={counts[s.key] ?? null} refreshKey={refreshKey} onAll={() => setActive(s.key)} />
          ))}
        </div>
      ) : active === "observations" ? (
        <>
          <ObservationChart patientId={id} layout={layout} sets={10} refreshKey={refreshKey} />
          <SearchTable<R> type="Observation" label="Every bedside observation" params={sections[0].searches[0].params} sort="-date" refreshKey={refreshKey} columns={COLUMNS(sections[0].searches[0])} />
        </>
      ) : (
        sections
          .filter((s) => s.key === active)
          .flatMap((s) => s.searches)
          .map((search) => (
            <SearchTable<R>
              key={`${active}-${search.type}`}
              type={search.type}
              label={search.type}
              params={search.params}
              sort={search.sort === "_lastUpdated" ? "-_lastUpdated" : `-${search.sort}`}
              refreshKey={refreshKey}
              columns={COLUMNS(search)}
            />
          ))
      )}
    </RecordFrame>
  );
}

function PatientBanner({ patient, now, refreshKey }: { patient: R; now: string | null; refreshKey: number }) {
  // Where they are now: their visit in progress, and where it last put them.
  const { data } = useFhirSearchParams<R>("Encounter", { patient: `Patient/${patient.id}`, status: "in-progress", _sort: "-date", _count: "1" }, refreshKey);
  const visit = data[0];
  const place = (visit?.location as { location?: { reference?: string; display?: string } }[] | undefined)?.slice(-1)[0]?.location;
  const since = (visit?.period as { start?: string } | undefined)?.start;
  const number = (patient.identifier as { value?: string }[] | undefined)?.[0]?.value;
  return (
    <Banner kind="Patient" who={personName(patient.name as Name[])}>
      <span className="viewer-banner-facts">
        {[number, patient.birthDate ? `born ${bornWords(patient.birthDate as string, now)}` : null, patient.gender as string].filter(Boolean).join(" · ")}
      </span>
      {visit ? (
        <span className="viewer-muted">
          in the hospital{place ? <> at <RefLink reference={place.reference} display={place.display} /></> : null}
          {since ? ` since ${recordTime(since)}` : ""}
        </span>
      ) : (
        <span className="viewer-muted">no visit in progress</span>
      )}
    </Banner>
  );
}

function SummaryCard({ section, count, refreshKey, onAll }: { section: ChartSection; count: number | null; refreshKey: number; onAll: () => void }) {
  const newest = useNewest(section, 5, refreshKey);
  const rows = (newest.rows ?? [])
    .map((r) => ({ r, e: entryOf(r) }))
    .sort((x, y) => (y.e.when ?? "").localeCompare(x.e.when ?? ""))
    .slice(0, 5);
  return (
    <section className="viewer-section" aria-label={section.label}>
      <h3>
        {section.label}
        <span>{count != null && count > rows.length ? <button type="button" className="viewer-link" onClick={onAll}>all {count}</button> : count ?? ""}</span>
      </h3>
      {newest.rows === null ? (
        <p className="viewer-none">…</p>
      ) : rows.length === 0 ? (
        <p className="viewer-none">None in the record</p>
      ) : (
        <ul>
          {rows.map(({ r, e }) => (
            <li key={`${r.resourceType}/${r.id}`}>
              {e.when ? <span className="viewer-time">{recordTime(e.when)}</span> : null}
              {e.when ? " · " : ""}
              {e.what}
              {e.status ? <span className="viewer-muted"> · {e.status}</span> : null}
              {e.detail ? <> · {e.detail}</> : null}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
