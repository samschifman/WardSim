// SPDX-License-Identifier: Apache-2.0
/** A unit's day of bookings (H55): booked against what happened, side by side, with how far each
 * started and ended from its booking — numbers, not judgements. Shown in the expanded unit when the
 * unit takes bookings. */
import { useEffect, useState } from "react";

import type { ViewSource } from "../data/source";
import { type Booked, scheduleFor } from "../model/schedule";
import { formatClock } from "../timeline/clock";
import { age } from "./format";

function at(start: string | null | undefined, t: number | null): string {
  return t == null ? "" : formatClock(start, t).split(" ").pop() ?? "";
}

function offset(actual: number | null, planned: number): string {
  if (actual == null) return "";
  const d = actual - planned;
  return `${d >= 0 ? "+" : "−"}${age(Math.abs(d))}`;
}

export function Schedule({ source, unit, t, start, onSelect }: { source: ViewSource; unit: string; t: number; start: string | null | undefined; onSelect?: (s: string) => void }) {
  const day = Math.floor(t / 86400);
  const [rows, setRows] = useState<{ key: string; rows: Booked[] }>({ key: "", rows: [] });
  const key = `${unit}|${day}|${Math.floor(t / 600)}`;
  useEffect(() => {
    let live = true;
    scheduleFor(source, unit, t).then((r) => live && setRows({ key, rows: r }));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source, key]);
  if (rows.key !== key || !rows.rows.length) return null;
  return (
    <div className="viewer-block" aria-label="Booked against what happened">
      <div className="viewer-block-head">The day's bookings: booked against what happened</div>
      <table className="viewer-place-table">
        <thead>
          <tr><th>Patient</th><th>Booked</th><th>Began</th><th>Booked to end</th><th>Ended</th><th>Where</th><th>Booking</th></tr>
        </thead>
        <tbody>
          {rows.rows.map((r) => (
            <tr key={r.id}>
              <td><button type="button" className="viewer-link" onClick={() => onSelect?.(`patient:${r.subject}`)}>{r.subject.split("/").pop()}</button></td>
              <td>{at(start, r.start)}</td>
              <td>{at(start, r.began)} <span className="viewer-muted">{offset(r.began, r.start)}</span></td>
              <td>{at(start, r.end)}</td>
              <td>{at(start, r.ended)} <span className="viewer-muted">{offset(r.ended, r.end)}</span></td>
              <td>{r.place?.split("/").pop() ?? ""}</td>
              <td>{r.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
