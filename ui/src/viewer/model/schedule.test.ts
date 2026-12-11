// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { bookedAgainstActual } from "./schedule";
import type { LogEntry } from "./types";

let seq = 0;
const truth = (kind: string, id: string, after: Record<string, unknown>, at = 0): LogEntry => ({
  seq: ++seq,
  simTime: at,
  kind: "truth",
  payload: { entityKind: kind, entityId: id, after },
});

describe("booked against what happened", () => {
  it("pairs each booking of the day with the step that used its kind of place", () => {
    const day = 86400;
    const entries = [
      truth("booking", "b/1", { unit: "u", subject: "p/1", status: "started", start: day + 7.5 * 3600, duration: 9600, place: "room" }),
      truth("booking", "b/2", { unit: "u", subject: "p/2", status: "cancelled", start: day + 10 * 3600, duration: 9600, place: "room" }),
      truth("booking", "b/3", { unit: "u", subject: "p/3", status: "booked", start: 2 * day + 7.5 * 3600, duration: 9600, place: "room" }),
      truth("case", "c/1", { booking: "b/1" }),
      truth("place", "u/room-2", { place_kind: "room" }),
      truth("place", "u/bay-1", { place_kind: "bay" }),
      truth("step", "c/1/ready", { unit: "u", case: "c/1", place: "u/bay-1", started: day + 6 * 3600, finished: day + 7 * 3600 }),
      truth("step", "c/1/op", { unit: "u", case: "c/1", place: "u/room-2", started: day + 7.7 * 3600, finished: day + 10.4 * 3600 }),
    ];
    const rows = bookedAgainstActual(entries, "u", day);
    expect(rows.map((r) => r.id)).toEqual(["b/1", "b/2"]);
    expect(rows[0]).toMatchObject({ began: day + 7.7 * 3600, ended: day + 10.4 * 3600, place: "u/room-2", end: day + 7.5 * 3600 + 9600 });
    expect(rows[1]).toMatchObject({ status: "cancelled", began: null });
  });
});
