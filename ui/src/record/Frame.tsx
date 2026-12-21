// SPDX-License-Identifier: Apache-2.0
/** The frame of every Record page (0.10.1, decision 435): the one bar, saying whose record it is
 * and where in it the page is, and the page below in the viewer's look. No side bar, no second
 * header. */
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Trail, TopBar } from "../layout/TopBar";
import { useSimContext } from "../context/SimContext";
import "../viewer/viewer.css";

export function RecordFrame({ run, unanswered = false, parts = [], children }: {
  /** The run whose record the server holds: null if none, undefined while it is read. */
  run: string | null | undefined;
  /** The engine did not say which run it holds. */
  unanswered?: boolean;
  /** Where in the record this page is, after "Record of <run>": every part but the last a link. */
  parts?: ReactNode[];
  children: ReactNode;
}) {
  const head =
    run === undefined ? (
      <span>{unanswered ? "Record (the engine did not say whose)" : "Record"}</span>
    ) : run === null ? (
      <span>Record: no run's record is held</span>
    ) : (
      <span>
        Record of <Link to={`/viewer/${encodeURIComponent(run)}`}>{run}</Link>
      </span>
    );
  return (
    <div className="viewer viewer-page">
      <TopBar current="record" trail={<Trail parts={[head, ...parts]} />} />
      <main className="viewer-stage">
        <div className="viewer-page-column">
          <Reachable />
          {children}
        </div>
      </main>
    </div>
  );
}

/** Whether the API and its event stream can be reached, said only when they cannot. */
function Reachable() {
  const { apiHealthy, connected } = useSimContext();
  if (apiHealthy && connected) return null;
  return (
    <div className="viewer-lens-line" role="status">
      {!apiHealthy ? "The API cannot be reached: check that the WardSim services are running." : "The event stream is disconnected; reconnecting…"}
    </div>
  );
}

/** A link to a resource's own Record page, where it has one. */
const PAGES: Record<string, string> = {
  Patient: "/ehr/patient",
  Appointment: "/ehr/appointment",
  Practitioner: "/ehr/practitioner",
  Location: "/ehr/location",
  Organization: "/ehr/organization",
};

export function RefLink({ reference, display }: { reference?: string | null; display?: string | null }) {
  if (!reference) return <>{display ?? "—"}</>;
  const parts = reference.split("/");
  const type = parts.length >= 2 ? parts[parts.length - 2] : "";
  const id = parts[parts.length - 1];
  const base = PAGES[type];
  const label = display || id;
  return base ? <Link to={`${base}/${encodeURIComponent(id)}`}>{label}</Link> : <>{label}</>;
}

/** The banner at the head of a record: what kind it is, who, and the facts. */
export function Banner({ kind, who, children }: { kind: string; who: ReactNode; children?: ReactNode }) {
  return (
    <div className="viewer-banner">
      <span className={`viewer-card-kind kind-${kind.toLowerCase()}`}>{kind}</span>
      <span className="viewer-banner-who">{who}</span>
      {children}
    </div>
  );
}

/** Pills with counts, as the viewer's record view has them: one is chosen. */
export function Pills({ pills, active, onPick, label = "Sections" }: {
  pills: { key: string; label: string; count?: number | null }[];
  active: string;
  onPick: (key: string) => void;
  label?: string;
}) {
  return (
    <div className="viewer-pills" role="tablist" aria-label={label}>
      {pills.map((p) => (
        <button key={p.key} type="button" role="tab" aria-selected={active === p.key} onClick={() => onPick(p.key)}>
          {p.label}
          {p.count != null ? <span className="viewer-count">{p.count.toLocaleString("en-GB")}</span> : null}
        </button>
      ))}
    </div>
  );
}
