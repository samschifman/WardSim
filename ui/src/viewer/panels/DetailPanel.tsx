// SPDX-License-Identifier: Apache-2.0
/** The side column (H50): whatever is selected, of whatever kind, with the trail that led there.
 * A selection the playhead has left behind says so, and offers to move the playhead to it. */
import { useEffect, useRef, useState } from "react";

import { nearestMoment, type LookupName } from "../model/history";
import { DROPPED } from "../store/address";
import { parseSelection } from "../store/selection";
import { formatClock } from "../timeline/clock";
import { PanelContext, useRecordAt, type PanelContextValue } from "./context";
import { recordId } from "../model/board";
import { designator, nameOf } from "./identity";
import {
  AgentPanel,
  DevicePanel,
  EventPanel,
  PatientPanel,
  PersonPanel,
  PlacePanel,
  RequestPanel,
  RecordWriteOf,
  ResourcePanel,
  ShiftPanel,
  TaskPanel,
  UnitPanel,
} from "./Panels";


const KINDS: Record<string, string> = {
  place: "Place",
  patient: "Patient",
  person: "Member of staff",
  device: "Device",
  request: "Request",
  unit: "Unit",
  event: "Event",
  resource: "In the record",
  agent: "Agent",
  disruption: "Disruption",
  shift: "Shift",
  task: "Task",
};

/** Where a kind of thing lives in the truth, and the lookup that finds its history. */
const LIVES: Record<string, { truth: string; lookup?: LookupName }> = {
  place: { truth: "place" },
  patient: { truth: "patient", lookup: "subjects" },
  person: { truth: "person", lookup: "people" },
  device: { truth: "equipment", lookup: "devices" },
  request: { truth: "request" },
};

function crumb(selection: string): string {
  if (selection === DROPPED) return DROPPED;
  const { kind, id } = parseSelection(selection);
  if (kind === "person") return designator(id);
  if (kind === "event" || kind === "disruption") return `${kind} ${id}`;
  if (kind === "task") return `task ${id}`;
  if (kind === "shift") return `shift of ${designator(id.split("|")[0])}`;
  return id.split("/").pop() || id;
}

/** A crumb as a person reads it (V5): a patient or member of staff by name, from the record. */
function Crumb({ selection }: { selection: string }) {
  const { kind, id } = selection === DROPPED ? { kind: "", id: "" } : parseSelection(selection);
  const address = kind === "patient" ? `Patient/${recordId(id)}` : null;
  const resource = useRecordAt(address);
  const name = address ? nameOf(resource) : null;
  if (name) return <>{name}</>;
  if (kind === "resource") return <>{id.split("/")[0]}</>;
  return <>{crumb(selection)}</>;
}

function RecordOnly({ kind, id }: { kind: string; id: string }) {
  return kind === "event" ? (
    <RecordWriteOf seq={Number(id)} />
  ) : (
    <p className="viewer-muted">
      A {kind === "request" ? "request" : "disruption"} is the hospital's own working, not part of its record. Under the Record lens it is
      not shown; the record pages show what the record says.
    </p>
  );
}

function LeftBehind({ kind, id, ctx }: { kind: string; id: string; ctx: PanelContextValue }) {
  const lives = LIVES[kind];
  const [moment, setMoment] = useState<number | null | undefined>(undefined);
  useEffect(() => {
    if (!lives?.lookup) return;
    let live = true;
    nearestMoment(ctx.source, lives.lookup, id, ctx.t).then((m) => live && setMoment(m));
    return () => {
      live = false;
    };
  }, [ctx.source, lives, id, ctx.t]);
  return (
    <div className="viewer-left-behind" role="status">
      <p>{KINDS[kind] ?? kind} {id} is not in the hospital at {formatClock(ctx.index.start, ctx.t)}.</p>
      {moment != null ? (
        <button type="button" onClick={() => ctx.seek(moment)}>Move the playhead to {formatClock(ctx.index.start, moment)}</button>
      ) : null}
    </div>
  );
}

export function DetailPanel({ selection, trail, ctx, onCrumb, onClose, home }: {
  selection: string;
  trail: string[];
  ctx: PanelContextValue;
  onCrumb: (index: number) => void;
  onClose: () => void;
  /** On a record page: the way back to whose record it is, always shown (V5). */
  home?: { label: string; go: () => void } | null;
}) {
  // Each selection starts at the top, with its trail in view (V5).
  const side = useRef<HTMLElement>(null);
  useEffect(() => {
    side.current?.scrollTo?.({ top: 0 });
  }, [selection]);
  const { kind, id } = parseSelection(selection);
  const lives = LIVES[kind];
  const gone = lives ? !ctx.state.truth[lives.truth]?.[id] : false;
  // Under the Record lens a thing is shown as its record resource: nothing from the truth.
  const asRecord: Record<string, string> = { place: "Location", unit: "Location", patient: "Patient", person: "PractitionerRole", device: "Device" };
  let body: React.ReactNode = <p>Nothing to show for {selection}.</p>;
  if (ctx.lens === "record" && asRecord[kind]) body = <ResourcePanel address={`${asRecord[kind]}/${recordId(id)}`} />;
  else if (ctx.lens === "record" && (kind === "request" || kind === "event" || kind === "disruption"))
    // Under the Record lens nothing from the truth (U12): a record write shows its resource; the
    // hospital's own working is not in the record, and says so.
    body = <RecordOnly kind={kind} id={id} />;
  else if (gone) body = <LeftBehind kind={kind} id={id} ctx={ctx} />;
  else if (kind === "place") body = <PlacePanel id={id} />;
  else if (kind === "patient") body = <PatientPanel id={id} />;
  else if (kind === "person") body = <PersonPanel id={id} />;
  else if (kind === "device") body = <DevicePanel id={id} />;
  else if (kind === "request") body = <RequestPanel id={id} />;
  else if (kind === "unit") body = <UnitPanel id={id} />;
  else if (kind === "event" || kind === "disruption") body = <EventPanel seq={Number(id)} />;
  else if (kind === "resource") body = <ResourcePanel address={id} />;
  else if (kind === "agent") body = <AgentPanel id={id} />;
  else if (kind === "task") body = <TaskPanel seq={Number(id)} />;
  else if (kind === "shift") body = <ShiftPanel id={id} />;
  return (
    <PanelContext.Provider value={ctx}>
      <aside className="viewer-side" aria-label="Detail" ref={side}>
        <div className="viewer-side-head">
          <nav className="viewer-trail" aria-label="Trail">
            {trail.map((step, i) =>
              step === DROPPED ? (
                <span key={`d${i}`} title="Earlier steps have dropped off">… › </span>
              ) : (
                <span key={`${step}-${i}`}>
                  <button type="button" className="viewer-crumb" onClick={() => onCrumb(i)}><Crumb selection={step} /></button>
                  <span className="viewer-crumb-sep" aria-hidden="true">›</span>
                </span>
              ),
            )}
            <strong className="viewer-crumb-here" aria-current="location"><Crumb selection={selection} /></strong>
            <button type="button" className="viewer-close" aria-label="Close the panel" onClick={onClose}>×</button>
          </nav>
          {home ? (
            <button type="button" className="viewer-home-link" onClick={home.go}>← {home.label}</button>
          ) : null}
          <div className={`viewer-card-kind kind-${kind}`}>{KINDS[kind] ?? kind}</div>
        </div>
        <div className="viewer-side-body">{body}</div>
      </aside>
    </PanelContext.Provider>
  );
}
