// SPDX-License-Identifier: Apache-2.0
/** The small marks a unit is drawn with (H49). None uses a colour that means good or bad; each
 * carries its meaning in a shape, a pattern or words as well (VIEWER_DESIGN §4.1, §13). */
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
  return (
    <button
      type="button"
      className={`viewer-token${mark ? ` mark-${mark}` : ""}`}
      style={waited != null ? { background: ageShade(waited) } : undefined}
      aria-label={`${kind} ${subject}${acuity ? `, acuity ${acuity}` : ""}${waited != null ? `, waiting ${Math.round(waited / 60)} min` : ""}${mark === "transit" ? ", in transit" : mark === "elsewhere" ? ", held elsewhere" : ""}`}
      title={subject}
      onClick={() => onSelect?.(`${kind}:${subject}`)}
    >
      {acuity ? <span className="viewer-acuity">{acuity}</span> : null}
      <span className="viewer-token-id">{short}</span>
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
        <button
          type="button"
          key={d.id}
          className={`viewer-dot status-${d.status}${d.late ? " late" : ""}${d.visiting ? " visiting" : ""}`}
          aria-label={`${d.id}: ${d.status}${d.late ? ", past the end of their shift" : ""}${d.visiting ? ", from another unit" : ""}${d.messages ? `, ${d.messages} messages waiting` : ""}`}
          title={d.id}
          onClick={() => onSelect?.(`person:${d.id}`)}
        />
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
        <button
          type="button"
          key={d.id}
          className={`viewer-square status-${d.status}${d.away ? " away" : ""}`}
          aria-label={`${d.id}: ${d.status}${d.away ? `, away at ${d.away}` : ""}`}
          title={d.id}
          onClick={() => onSelect?.(`device:${d.id}`)}
        />
      ))}
    </span>
  );
}
