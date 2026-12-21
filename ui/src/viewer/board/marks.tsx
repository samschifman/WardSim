// SPDX-License-Identifier: Apache-2.0
/** The small marks a unit is drawn with (H49). None uses a colour that means good or bad; each
 * carries its meaning in a shape, a pattern or words as well (VIEWER_DESIGN §4.1, §13). */
import { useAcuityStep, useScoreMark, useSelected } from "../look";
import type { DeviceSquare, StaffDot } from "../model/units";
import { MANY, ageShade } from "./format";


export function Token({ subject, kind = "patient", acuity, waited, mark, onSelect }: {
  subject: string;
  /** A patient, or a place whose own work waits — a room to clean is not a patient (U13). */
  kind?: string;
  acuity: string | null;
  waited?: number;
  mark?: "elsewhere" | "transit" | null;
  onSelect?: (selection: string) => void;
}) {
  const short = subject.split("/").pop();
  const selected = useSelected(`${kind}:${subject}`);
  const step = useAcuityStep(acuity);
  const score = useScoreMark(subject);
  return (
    <button
      type="button"
      className={`viewer-token${kind === "patient" ? "" : " kind-other"}${waited != null ? " waited" : ""}${mark ? ` mark-${mark}` : ""}${selected ? " selected" : ""}`}
      aria-current={selected || undefined}
      style={waited != null ? { background: ageShade(waited) } : undefined}
      aria-label={`${kind} ${subject}${acuity ? `, acuity ${acuity}` : ""}${waited != null ? `, waiting ${Math.round(waited / 60)} min` : ""}${mark === "transit" ? ", in transit" : mark === "elsewhere" ? ", held elsewhere" : ""}${score ? `, latest score ${score.total}` : ""}`}
      title={subject}
      onClick={() => onSelect?.(`${kind}:${subject}`)}
    >
      <span className={`viewer-acuity acuity-${step}`}>{acuity ?? ""}</span>
      <span className="viewer-token-id">{short}</span>
      {score ? <span className={`viewer-score-mark ${score.shade}`} aria-hidden="true">{score.total}</span> : null}
    </button>
  );
}

export function Dots({ dots, onSelect }: { dots: StaffDot[]; onSelect?: (s: string) => void }) {
  if (dots.length > MANY) {
    const counts = new Map<string, number>();
    for (const d of dots) counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
    return <span className="viewer-bar">{[...counts].map(([s, n]) => `${n} ${s}`).join(" · ")}</span>;
  }
  return (
    <span className="viewer-dots">
      {dots.map((d) => (
        <Dot key={d.id} d={d} onSelect={onSelect} />
      ))}
    </span>
  );
}

export function Squares({ devices, onSelect }: { devices: DeviceSquare[]; onSelect?: (s: string) => void }) {
  if (devices.length > MANY) {
    const counts = new Map<string, number>();
    for (const d of devices) counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
    return <span className="viewer-bar">{[...counts].map(([s, n]) => `${n} ${s}`).join(" · ")}</span>;
  }
  return (
    <span className="viewer-squares">
      {devices.map((d) => (
        <Square key={d.id} d={d} onSelect={onSelect} />
      ))}
    </span>
  );
}

function Dot({ d, onSelect }: { d: StaffDot; onSelect?: (s: string) => void }) {
  const selected = useSelected(`person:${d.id}`);
  return (
    <button
      type="button"
      className={`viewer-dot status-${d.status}${d.late ? " late" : ""}${d.visiting ? " visiting" : ""}${selected ? " selected" : ""}`}
      aria-current={selected || undefined}
      aria-label={`${d.id}: ${d.status}${d.late ? ", past the end of their shift" : ""}${d.visiting ? ", from another unit" : ""}${d.messages ? `, ${d.messages} messages waiting` : ""}`}
      title={d.id}
      onClick={() => onSelect?.(`person:${d.id}`)}
    />
  );
}

function Square({ d, onSelect }: { d: DeviceSquare; onSelect?: (s: string) => void }) {
  const selected = useSelected(`device:${d.id}`);
  return (
    <button
      type="button"
      className={`viewer-square status-${d.status}${d.away ? " away" : ""}${selected ? " selected" : ""}`}
      aria-current={selected || undefined}
      aria-label={`${d.id}: ${d.status}${d.away ? `, away at ${d.away}` : ""}`}
      title={d.id}
      onClick={() => onSelect?.(`device:${d.id}`)}
    />
  );
}
