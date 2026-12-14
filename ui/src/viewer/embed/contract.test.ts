// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { allowed, readMarkers, readMessage, selectionOf } from "./contract";

describe("the embedding contract", () => {
  it("lets in only the allow-list and the viewer's own origin", () => {
    expect(allowed("https://agents.example", ["https://agents.example"], "http://viewer")).toBe(true);
    expect(allowed("https://elsewhere.example", ["https://agents.example"], "http://viewer")).toBe(false);
    expect(allowed("http://viewer", [], "http://viewer")).toBe(true);
  });

  it("reads the contract's messages and ignores anything else", () => {
    expect(readMessage({ type: "seek", simTime: 3600 })).toEqual({ type: "seek", simTime: 3600, seq: undefined });
    expect(readMessage({ type: "seek" })).toBeNull();
    expect(readMessage({ type: "setRate", rate: -1 })).toBeNull();
    expect(readMessage({ type: "explode" })).toBeNull();
    expect(readMessage("seek")).toBeNull();
    expect(readMessage({ type: "select", ref: "Patient/p-1" })).toEqual({ type: "select", ref: "Patient/p-1" });
  });

  it("reads markers from a file or a message, dropping the malformed and unsafe links", () => {
    const markers = readMarkers({
      markers: [
        { id: "a", simTime: 60, kind: "decision", label: "Agent placed patient", href: "https://traces.example/1" },
        { id: "b", simTime: 120, label: "No kind", href: "javascript:alert(1)" },
        { id: 3, simTime: 1, label: "bad id" },
      ],
    });
    expect(markers).toEqual([
      { id: "a", simTime: 60, simTimeEnd: undefined, kind: "decision", label: "Agent placed patient", href: "https://traces.example/1" },
      { id: "b", simTime: 120, simTimeEnd: undefined, kind: "marker", label: "No kind", href: undefined },
    ]);
  });

  it("selects a FHIR reference as a record resource", () => {
    expect(selectionOf("Patient/p-1")).toBe("resource:Patient/p-1");
    expect(selectionOf("place:u/p-1")).toBe("place:u/p-1");
  });
});

describe("U19: messages and markers", () => {
  it("refuses numbers that are not numbers", () => {
    expect(readMessage({ type: "seek", simTime: Number.NaN })).toBeNull();
    expect(readMessage({ type: "seek", simTime: Infinity })).toBeNull();
    expect(readMessage({ type: "setRate", rate: Number.NaN })).toBeNull();
    expect(readMarkers([{ id: "a", simTime: Number.NaN, label: "x" }, { id: "b", simTime: 5, label: "y" }]).map((m) => m.id)).toEqual(["b"]);
  });
});
