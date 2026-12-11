// SPDX-License-Identifier: Apache-2.0
/** The side column (H50): whatever is selected, of whatever kind, with the trail that led there.
 * A selection the playhead has left behind says so, and offers to move the playhead to it. */
import { useEffect, useState } from "react";

import { nearestMoment, type LookupName } from "../model/history";
import { DROPPED } from "../store/address";
import { parseSelection } from "../store/selection";
import { formatClock } from "../timeline/clock";
import { PanelContext, type PanelContextValue } from "./context";
import { recordId } from "../model/board";
import { designator } from "./identity";
import {
  AgentPanel,
  DevicePanel,
  EventPanel,
  PatientPanel,
  PersonPanel,
  PlacePanel,
  RequestPanel,
  ResourcePanel,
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
  return id.split("/").pop() || id;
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

export function DetailPanel({ selection, trail, ctx, onCrumb, onClose }: {
  selection: string;
  trail: string[];
  ctx: PanelContextValue;
  onCrumb: (index: number) => void;
  onClose: () => void;
}) {
  const { kind, id } = parseSelection(selection);
  const lives = LIVES[kind];
  const gone = lives ? !ctx.state.truth[lives.truth]?.[id] : false;
  // Under the Record lens a thing is shown as its record resource: nothing from the truth.
  const asRecord: Record<string, string> = { place: "Location", unit: "Location", patient: "Patient", person: "PractitionerRole", device: "Device" };
  let body: React.ReactNode = <p>Nothing to show for {selection}.</p>;
  if (ctx.lens === "record" && asRecord[kind]) body = <ResourcePanel address={`${asRecord[kind]}/${recordId(id)}`} />;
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
  return (
    <PanelContext.Provider value={ctx}>
      <aside className="viewer-side" aria-label="Detail">
        <nav className="viewer-trail" aria-label="Trail">
          {trail.map((step, i) =>
            step === DROPPED ? (
              <span key={`d${i}`} title="Earlier steps have dropped off">… › </span>
            ) : (
              <span key={`${step}-${i}`}>
                <button type="button" className="viewer-link" onClick={() => onCrumb(i)}>{crumb(step)}</button> ›{" "}
              </span>
            ),
          )}
          <strong>{crumb(selection)}</strong>
          <button type="button" className="viewer-close" aria-label="Close the panel" onClick={onClose}>×</button>
        </nav>
        <div className="viewer-card-kind">{KINDS[kind] ?? kind}</div>
        {body}
      </aside>
    </PanelContext.Provider>
  );
}
