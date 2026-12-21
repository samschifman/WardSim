// SPDX-License-Identifier: Apache-2.0
/** A patient's story (D2), from invented entries: scores shaded by the layout's rule, notes, Tasks
 * with who wrote them, attendances, and episodes under the Truth lens only. */
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { FhirResource, Layout, LogEntry } from "../model/types";
import { StoryView } from "./Story";
import { storyOf } from "./storyModel";

const layout: Layout = {
  board: [], strips: [], devices: [],
  chart: [{ section: "orders", label: "Asked for", resources: ["Task"] }, { section: "notes", label: "Said", resources: ["DocumentReference"] }],
  scores: [{ score: "tally-a", label: "Tally A", codes: [{ system: "http://example.org/c", code: "T-1" }] }],
  calls: [{ unit: "north-1", score: "tally-a", review: 4, call: 9 }],
};

let seq = 0;
function write(t: number, actor: string, body: Record<string, unknown>, kind = "record"): { entry: LogEntry; body: FhirResource } {
  seq += 1;
  const b = { id: `x${seq}`, ...body } as FhirResource;
  return { entry: { seq, simTime: t, kind, actor, payload: { address: `${b.resourceType}/${b.id}` } }, body: b };
}
const tally = (t: number, n: number) => write(t, "north-1/carer/day-1", { resourceType: "Observation", code: { coding: [{ system: "http://example.org/c", code: "T-1" }] }, valueInteger: n });

const writes = [
  tally(100, 2),
  tally(200, 5),
  write(250, "north-1/carer/day-1", { resourceType: "DocumentReference", description: "Not right today" }),
  write(260, "an-outside-system", { resourceType: "Task", status: "requested", code: { text: "Look at them" } }, "agent.write"),
  tally(300, 10),
  write(320, "", { resourceType: "Encounter", status: "finished", type: [{ text: "A visit" }], period: { start: "2027-03-01T00:05:20Z", end: "2027-03-01T00:05:20Z" } }),
  // A past visit copied in at the start: written finished, by nobody who came.
  write(10, "", { resourceType: "Encounter", status: "finished", type: [{ text: "Last year" }], period: { start: "2026-01-01T00:00:00Z", end: "2026-01-02T00:00:00Z" } }),
  write(330, "", { resourceType: "Encounter", status: "in-progress", type: [{ text: "A stay" }] }),
];
const history: LogEntry[] = [{ seq: 99, simTime: 150, kind: "truth", payload: { event: "episode_began", episode: "slow-slide" } }];

describe("a patient's story", () => {
  it("shades each score by the layout's rule, and says who took it", () => {
    const story = storyOf({ writes, history, layout, lens: "record" });
    expect(story.scores.map((s) => [s.total, s.shade])).toEqual([[2, null], [5, "score-review"], [10, "score-call"]]);
    expect(story.scores[0].who).toBe("carer day-1");
    expect(story.scoreLabel).toBe("Tally A");
  });

  it("marks a note, a Task with the identity that wrote it, and an attendance, but not a stay or a past visit", () => {
    const story = storyOf({ writes, history, layout, lens: "record" });
    expect(story.marks.map((m) => [m.lane, m.words, m.who])).toEqual([
      ["note", "Not right today", "carer day-1"],
      ["task", "Look at them · requested", "an-outside-system"],
      ["attendance", "A visit", "the hospital"],
    ]);
    expect(story.lanes.task).toBe("Asked for");
  });

  it("shows the start of an episode under the Truth lens only", () => {
    expect(storyOf({ writes, history, layout, lens: "truth" }).marks.some((m) => m.lane === "episode")).toBe(true);
    expect(storyOf({ writes, history, layout, lens: "record" }).marks.some((m) => m.lane === "episode")).toBe(false);
  });

  it("moves the playhead to a mark that is chosen, and says it in words for a clip", () => {
    const onSeek = vi.fn();
    render(<StoryView story={storyOf({ writes, history, layout, lens: "truth" })} from={100} to={400} start="2027-03-01T00:00:00Z" onSeek={onSeek} />);
    expect(screen.getByRole("list")).toHaveTextContent("Not right today");
    fireEvent.click(screen.getAllByRole("button", { name: "1 Mar 00:04" })[0]);
    expect(onSeek).toHaveBeenCalledWith(250);
  });
});
