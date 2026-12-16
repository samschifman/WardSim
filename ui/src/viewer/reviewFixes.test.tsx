// SPDX-License-Identifier: Apache-2.0
/** Defects found by the reviews of part 2, in the viewer (CHANGES_NEEDED §9, §10). */
import { act, render, screen, waitFor } from "@testing-library/react";
import { useLocation } from "react-router-dom";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { LiveViewSource } from "./data/live";
import type { ViewSource } from "./data/source";
import { stateAtSeq } from "./model/reducer";
import type { FhirResource } from "./model/types";
import { fixtureSource } from "./testing/fixture";
import { formatClock } from "./timeline/clock";
import { locations } from "./data/names";
import { Viewer } from "./ViewerPage";

vi.mock("vis-network/standalone", () => ({ Network: class { on() {} destroy() {} } }));

const seen: string[] = [];
function Where() {
  const location = useLocation();
  seen.push(location.search);
  return <div data-testid="where">{location.search}</div>;
}

function open(search: string, source: ViewSource = fixtureSource()) {
  seen.length = 0;
  return render(
    <MemoryRouter initialEntries={[`/viewer/run-fixture${search}`]}>
      <Routes>
        <Route path="/viewer/:run" element={<><Viewer source={source} /><Where /></>} />
      </Routes>
    </MemoryRouter>,
  );
}

function tOf(search: string): number {
  return Number(new URLSearchParams(search).get("t"));
}

describe("U1: names as the playhead's pointers say, going back as well as forward", () => {
  it("gives the body each state points at, not the first one read", async () => {
    const source = fixtureSource();
    const index = await source.index();
    // A Location written more than once in the fixture.
    const writes = new Map<string, number[]>();
    for (const [hour] of index.hours) {
      for (const e of await source.chunk(hour)) {
        const a = e.payload?.address;
        if (e.kind === "record" && typeof a === "string" && a.startsWith("Location/")) writes.set(a, [...(writes.get(a) ?? []), e.seq]);
      }
    }
    const [address, seqs] = [...writes].find(([, s]) => s.length >= 2)!;
    const known = new Map<string, FhirResource>();
    const early = await locations(source, (await stateAtSeq(source, index, seqs[0])).record, known);
    const late = await locations(source, (await stateAtSeq(source, index, seqs[1])).record, known);
    const again = await locations(source, (await stateAtSeq(source, index, seqs[0])).record, known);
    expect(again[address]).toEqual(early[address]);
    expect(late[address]).not.toBe(early[address]);
  });
});

describe("U7, U8, U10: playing", () => {
  // The player's own clock is faked (its timer and `performance`), so time moves only when the
  // test moves it; the page's loading keeps real timers, and is waited for as a state.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval", "performance"] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves at the speed asked even when slow, and writes the address about once a second", async () => {
    open("?t=1000&clip=1000-1100&rate=1");
    await screen.findByRole("button", { name: "Pause" }); // playing: the clip started it
    act(() => {
      vi.advanceTimersByTime(2300);
    });
    const t = tOf(screen.getByTestId("where").textContent ?? "");
    expect(t).toBeGreaterThanOrEqual(1001); // not stuck at whole seconds (U7)
    expect(t).toBeLessThanOrEqual(1003);
    const moves = new Set(seen.filter((s) => s.includes("t=")).map(tOf));
    expect(moves.size).toBeLessThanOrEqual(5); // not twenty a second (U8)
  });

  it("plays on past a clip's end when started after it (U10)", async () => {
    open("?t=1200&clip=1000-1100&rate=600");
    await screen.findByRole("button", { name: "Pause" }); // playing: the clip started it
    act(() => {
      vi.advanceTimersByTime(1300);
    });
    expect(tOf(screen.getByTestId("where").textContent ?? "")).toBeGreaterThan(1200);
  });
});

describe("U6: a shared live link at a moment opens at that moment", () => {
  it("does not jump to the head", async () => {
    const disk = fixtureSource();
    const index = await disk.index();
    const live = new LiveViewSource({ disk, subscribe: () => () => {} });
    await live.start();
    const t = 2 * 3600;
    open(`?live=1&t=${t}`, live);
    await waitFor(() => expect(screen.getByLabelText("Simulated time")).toHaveTextContent(formatClock(index.start, t)));
  });
});

describe("U11: comparing two runs", () => {
  it("says so when a run cannot be opened, rather than opening for ever", async () => {
    const { Compare } = await import("./ComparePage");
    const { MemoryViewSource } = await import("./data/source");
    const good = fixtureSource();
    const bad = new MemoryViewSource("no-such-run", {});
    render(
      <MemoryRouter initialEntries={["/compare/a/b"]}>
        <Routes><Route path="/compare/:a/:b" element={<Compare a={good} b={bad} />} /></Routes>
      </MemoryRouter>,
    );
    expect(await screen.findByRole("alert")).toHaveTextContent("no-such-run");
  });
});

describe("U15: the record graph", () => {
  it("is laid out once, not again on every render or click", async () => {
    const made: unknown[] = [];
    vi.resetModules();
    vi.doMock("vis-network/standalone", () => ({
      Network: class {
        constructor() {
          made.push(this);
        }
        on() {}
        destroy() {}
        selectNodes() {}
        unselectAll() {}
      },
    }));
    const { Graph } = await import("./records/Graph");
    const nodes = [{ id: "Patient/x", label: "x", type: "Patient", centre: true }, { id: "Encounter/e", label: "e", type: "Encounter" }];
    const edges = [{ from: "Encounter/e", to: "Patient/x" }];
    const view = render(<Graph nodes={nodes} edges={edges} selected={null} onSelect={() => {}} />);
    view.rerender(<Graph nodes={[...nodes]} edges={[...edges]} selected={null} onSelect={() => {}} />);
    view.rerender(<Graph nodes={[...nodes]} edges={[...edges]} selected="Encounter/e" onSelect={() => {}} />);
    expect(made).toHaveLength(1);
    vi.doUnmock("vis-network/standalone");
  });
});

describe("U16: a record page while time moves", () => {
  it("keeps what it showed until the next moment's has loaded", async () => {
    const { useAsync } = await import("./records/data");
    const { renderHook } = await import("@testing-library/react");
    let release: (v: string[]) => void = () => {};
    const { result, rerender } = renderHook(
      ({ key }: { key: string }) =>
        useAsync(() => (key === "x|1" ? Promise.resolve(["first"]) : new Promise<string[]>((r) => (release = r))), key, [], key.split("|")[0]),
      { initialProps: { key: "x|1" } },
    );
    await waitFor(() => expect(result.current).toEqual(["first"]));
    rerender({ key: "x|2" });
    expect(result.current).toEqual(["first"]); // not emptied while the next loads
    release(["second"]);
    await waitFor(() => expect(result.current).toEqual(["second"]));
    rerender({ key: "y|1" });
    expect(result.current).toEqual([]); // another thing's: not shown as this one's
  });
});

describe("U12, U17: the detail panel", () => {
  it("under the Record lens shows no request from the truth", async () => {
    const source = fixtureSource();
    const index = await source.index();
    let request = "";
    for (const k of index.keys) {
      const key = await source.key(k);
      request = Object.keys(key.truth.request ?? {})[0] ?? request;
      if (request) break;
    }
    expect(request).not.toBe("");
    open(`?t=${5 * 3600}&lens=record&sel=${encodeURIComponent(`request:${request}`)}`);
    expect(await screen.findByText(/not part of its record/)).toBeTruthy();
  });

  it("shows a task selected in a staff record as the task, with the moment", async () => {
    const source = fixtureSource();
    const index = await source.index();
    let seq = 0;
    for (const [hour] of index.hours) {
      const done = (await source.chunk(hour)).find((e) => e.payload?.entityKind === "step" && (e.payload.after as { status?: string } | undefined)?.status === "done");
      if (done) {
        seq = done.seq;
        break;
      }
    }
    open(`?t=${5 * 3600}&sel=${encodeURIComponent(`task:${seq}`)}`);
    expect(await screen.findByRole("button", { name: "Move the playhead to its start" })).toBeTruthy();
  });
});

describe("after the review of R1 (§12)", () => {
  it("R1-8: a run from a snapshot opens at its start, and never asks for a key before it", async () => {
    const { fixtureFiles } = await import("./testing/fixture");
    const { MemoryViewSource } = await import("./data/source");
    const files = fixtureFiles();
    const index = files["index.json"] as { keys: number[]; span: Record<string, number> };
    const begin = 3;
    const snapshot: Record<string, unknown> = {};
    for (const [path, body] of Object.entries(files)) {
      const m = /^keys\/(\d+)\.json$/.exec(path);
      if (!m || Number(m[1]) >= begin) snapshot[path] = body;
    }
    snapshot["index.json"] = {
      ...index,
      keys: index.keys.filter((k) => k >= begin),
      span: { ...index.span, simStart: begin * 3600 },
    };
    const source = new MemoryViewSource("run-fixture", snapshot);
    const asked: number[] = [];
    const key = source.key.bind(source);
    source.key = (hour: number) => {
      asked.push(hour);
      return key(hour);
    };
    open("", source);
    await screen.findByLabelText("Simulated time");
    await waitFor(() => expect(asked.length).toBeGreaterThan(0));
    expect(asked.every((h) => h >= begin)).toBe(true);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(Number((screen.getByLabelText("Playhead") as HTMLInputElement).min)).toBe(begin * 3600);
  });

  it("R1-13: a read that failed once is read again, and the page puts itself right", async () => {
    const source = fixtureSource();
    const index = source.index.bind(source);
    let failures = 1;
    source.index = () => (failures-- > 0 ? Promise.reject(new Error("the server hiccupped")) : index());
    open("", source);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("hiccupped");
    screen.getByRole("button", { name: "Try again" }).click();
    await screen.findByLabelText("Simulated time");
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("after the review of R2", () => {
  it("R2-5: comparing two runs from a snapshot plays from their start, not from zero", async () => {
    const { Compare } = await import("./ComparePage");
    const { fixtureFiles } = await import("./testing/fixture");
    const { MemoryViewSource } = await import("./data/source");
    const begin = 3;
    const snapshotOf = (name: string) => {
      const files = fixtureFiles();
      const index = files["index.json"] as { keys: number[]; span: Record<string, number> };
      const kept: Record<string, unknown> = {};
      for (const [path, body] of Object.entries(files)) {
        const m = /^keys\/(\d+)\.json$/.exec(path);
        if (!m || Number(m[1]) >= begin) kept[path] = body;
      }
      kept["index.json"] = { ...index, keys: index.keys.filter((k) => k >= begin), span: { ...index.span, simStart: begin * 3600 } };
      return new MemoryViewSource(name, kept);
    };
    render(
      <MemoryRouter initialEntries={["/compare/a/b"]}>
        <Routes><Route path="/compare/:a/:b" element={<Compare a={snapshotOf("run-a")} b={snapshotOf("run-b")} />} /></Routes>
      </MemoryRouter>,
    );
    const playhead = (await screen.findByLabelText("Playhead")) as HTMLInputElement;
    screen.getByRole("button", { name: "Play" }).click();
    await waitFor(() => expect(Number(playhead.value)).toBeGreaterThan(begin * 3600), { timeout: 2000 });
  });
});

describe("V1-V5: Sam's notes on the viewer", () => {
  it("V2: the pressed view and lens, and the selected place, say so", async () => {
    const { container } = open("?t=36000");
    await screen.findByLabelText("Simulated time");
    expect(screen.getByRole("button", { name: "Board" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByRole("button", { name: "Truth" }).getAttribute("aria-pressed")).toBe("true");
    const cell = await waitFor(() => {
      const found = container.querySelector<HTMLButtonElement>(".viewer-cell");
      if (!found) throw new Error("no cell yet");
      return found;
    });
    cell.click();
    await waitFor(() => expect(container.querySelector(".viewer-cell.selected")).not.toBeNull());
    expect(container.querySelectorAll(".viewer-cell.selected")).toHaveLength(1);
    expect(container.querySelector(".viewer-cell.selected")?.getAttribute("aria-current")).toBe("true");
  });

  it("V2: the selected row of a list is marked", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const mid = Math.floor(index.span.simEnd / 2);
    const { container } = open(`?t=${mid}&view=patients`, source);
    const row = await waitFor(() => {
      const found = container.querySelector<HTMLTableRowElement>(".viewer-list-table tbody tr");
      if (!found) throw new Error("no row yet");
      return found;
    });
    row.click();
    await waitFor(() => expect(container.querySelectorAll("tr.selected")).toHaveLength(1));
    expect(container.querySelector("tr.selected")?.getAttribute("aria-selected")).toBe("true");
  });

  it("V1: an acuity takes its step of the ramp from the vocabulary's order", async () => {
    const { acuityStep } = await import("./look");
    expect(acuityStep(["1", "2", "3", "4", "5"], "1")).toBe(1);
    expect(acuityStep(["1", "2", "3", "4", "5"], "5")).toBe(5);
    expect(acuityStep(["high", "low"], "low")).toBe(2);
    expect(acuityStep(["1", "2", "3", "4", "5", "6", "7", "8", "9"], "9")).toBe(5);
    expect(acuityStep(["1", "2"], "unknown")).toBe(0);
  });

  it("V4, V5: the patient's actions come before their lists, and the record page keeps a trail home", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const { stateAtTime } = await import("./model/reducer");
    const mid = Math.floor(index.span.simEnd / 2);
    const someone = (await stateAtTime(source, index, mid)).truth.patient;
    const id = Object.keys(someone ?? {})[0];
    const sel = encodeURIComponent(`patient:${id}`);
    const { container } = open(`?t=${mid}&sel=${sel}&rec=${sel}`, source);
    const side = await screen.findByRole("complementary", { name: "Detail" });
    await waitFor(() => expect(side.querySelector(".viewer-actions")).not.toBeNull());
    const actions = side.querySelector(".viewer-actions");
    const lists = [...side.querySelectorAll("h5")];
    expect(actions).not.toBeNull();
    for (const h of lists) expect(actions!.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // Two picks on the record page: the trail grows from the patient, and the way home stays.
    const rows = () => [...container.querySelectorAll<HTMLTableRowElement>(".viewer-record-list tbody tr")];
    await waitFor(() => expect(rows().length).toBeGreaterThan(1));
    rows()[0].click();
    await waitFor(() => expect(screen.getByRole("button", { name: /Back to the patient/ })).toBeTruthy());
    rows()[1].click();
    await waitFor(() => expect(screen.getByRole("navigation", { name: "Trail" }).querySelectorAll(".viewer-crumb")).toHaveLength(2));
    expect(screen.getByRole("button", { name: /Back to the patient/ })).toBeTruthy();
  });
});
