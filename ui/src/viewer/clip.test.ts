// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { type Clip, clipLink, readClip, readClipFile } from "./clip";

const CLIP: Clip = { format: "wardsim-clip", version: 1, run: "run-1", start: 3600, end: 7200, rate: 60, lens: "record", view: "board", selection: "patient:p/1" };

describe("a clip", () => {
  it("is a link that replays the same stretch", () => {
    const link = clipLink(CLIP, "https://w.example");
    const url = new URL(link);
    expect(url.pathname).toBe("/viewer/run-1");
    expect(readClip(url.searchParams)).toEqual({ start: 3600, end: 7200, rate: 60 });
    expect(url.searchParams.get("t")).toBe("3600");
    expect(url.searchParams.get("lens")).toBe("record");
    expect(url.searchParams.get("sel")).toBe("patient:p/1");
  });

  it("is a file that reads back the same, and refuses anything else", () => {
    expect(readClipFile(JSON.stringify(CLIP))).toEqual(CLIP);
    expect(() => readClipFile(JSON.stringify({ ...CLIP, format: "other" }))).toThrow(/not a WardSim clip/);
    expect(() => readClipFile(JSON.stringify({ ...CLIP, end: 10 }))).toThrow(/start before its end/);
  });
});
