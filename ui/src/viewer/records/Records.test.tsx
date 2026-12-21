// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { MemoryViewSource } from "../data/source";
import { fixtureFiles, fixtureSource } from "../testing/fixture";
import { Viewer } from "../ViewerPage";

// jsdom has no canvas: the graph library is replaced by a stand-in that records what it was given.
const drawn: { nodes: { id: string }[] }[] = [];
vi.mock("vis-network/standalone", () => ({
  Network: class {
    constructor(_box: unknown, data: { nodes: { id: string }[] }) {
      drawn.push(data);
    }
    on() {}
    destroy() {}
  },
}));

function Where() {
  return <div data-testid="where">{decodeURIComponent(useLocation().search)}</div>;
}

function open(search: string) {
  render(
    <MemoryRouter initialEntries={[`/viewer/run-fixture${search}`]}>
      <Routes>
        <Route path="/viewer/:run" element={<><Viewer source={fixtureSource()} /><Where /></>} />
      </Routes>
    </MemoryRouter>,
  );
}

const LATE = 5 * 3600 + 50 * 60;

describe("record pages", () => {
  it("opens a patient's record from their panel, draws it, and Back returns where it came from", async () => {
    open(`?t=${LATE}&view=patients&sel=patient:fixture-pop/walk-in/0`);
    const panel = await screen.findByRole("complementary", { name: "Detail" });
    fireEvent.click(await within(panel).findByRole("button", { name: "Open their record in this run" }));
    const page = await screen.findByRole("region", { name: "Patient record" });
    const sections = within(page).getByRole("tablist", { name: "Sections" });
    // Their story opens first (D2); the resources and their graph are under All.
    expect(within(sections).getAllByRole("tab")[0]).toHaveTextContent("Their story");
    fireEvent.click(within(sections).getByRole("tab", { name: /All/ }));
    await waitFor(() => expect(within(sections).getByRole("tab", { name: /All/ })).toHaveTextContent(/All [1-9]/));
    expect(within(sections).getByRole("tab", { name: /Writes/ })).toBeInTheDocument();
    await waitFor(() => expect(drawn.some((d) => d.nodes.some((n) => n.id.startsWith("Patient/")))).toBe(true));
    expect(screen.getByRole("button", { name: "Patients" })).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(within(page).getByRole("button", { name: /Back to the Patients/ }));
    await waitFor(() => expect(screen.queryByRole("region", { name: "Patient record" })).toBeNull());
    expect(screen.getByTestId("where")).toHaveTextContent("view=patients");
    expect(screen.getByTestId("where")).toHaveTextContent("sel=patient:fixture-pop/walk-in/0");
  });

  it("shows only what the record holds of a person under the Record lens", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const key = await source.key(index.keys[index.keys.length - 1]);
    const person = Object.keys(key.truth.person)[0];
    open(`?t=${LATE}&lens=record&rec=person:${person}`);
    const page = await screen.findByRole("region", { name: "Staff record" });
    const tabs = within(within(page).getByRole("tablist")).getAllByRole("tab");
    expect(tabs.map((t) => t.textContent?.replace(/\d+/g, "").trim())).toEqual(["In the record"]);
  });

  it("opens a person's, a device's and a unit's record with their sections", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const key = await source.key(index.keys[index.keys.length - 1]);
    const person = Object.keys(key.truth.person)[0];
    const device = Object.keys(key.truth.equipment)[0];
    const unit = String(Object.values(key.truth.place)[0].unit);
    for (const [rec, name, first] of [
      [`person:${person}`, "Staff record", "Schedule"],
      [`device:${device}`, "Device record", "History"],
      [`unit:${unit}`, "Unit record", "Places in use over the run"],
    ]) {
      const { unmount } = render(
        <MemoryRouter initialEntries={[`/viewer/run-fixture?t=${LATE}&rec=${rec}`]}>
          <Routes><Route path="/viewer/:run" element={<Viewer source={fixtureSource()} />} /></Routes>
        </MemoryRouter>,
      );
      const page = await screen.findByRole("region", { name });
      expect(within(page).getAllByRole("tab")[0]).toHaveTextContent(first);
      unmount();
    }
  });

  it("keeps a trail home as records are opened from a record page", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const { stateAtTime } = await import("../model/reducer");
    const mid = Math.floor(index.span.simEnd / 2);
    const someone = (await stateAtTime(source, index, mid)).truth.patient;
    const sel = encodeURIComponent(`patient:${Object.keys(someone ?? {})[0]}`);
    open(`?t=${mid}&sel=${sel}&rec=${sel}`);
    fireEvent.click(await screen.findByRole("tab", { name: /^All/ }));
    const rows = () => [...document.querySelectorAll<HTMLTableRowElement>(".viewer-record-list tbody tr")];
    await waitFor(() => expect(rows().length).toBeGreaterThan(1));
    rows()[0].click();
    await waitFor(() => expect(screen.getByRole("button", { name: /Back to the patient/ })).toBeTruthy());
    rows()[1].click();
    await waitFor(() => expect(within(screen.getByRole("navigation", { name: "Trail" })).getAllByRole("button")).toHaveLength(2)); // the trail grew from the patient
    expect(screen.getByRole("button", { name: /Back to the patient/ })).toBeTruthy();
  });
});

describe("a patient's record while it is read (CHANGES_NEEDED 30.15)", () => {
  it("says it is reading, not that the patient is not registered", async () => {
    // A source whose history never arrives: the page must not say the patient is not registered.
    class Slow extends MemoryViewSource {
      lookup(): Promise<Record<string, number[]>> {
        return new Promise(() => undefined);
      }
    }
    const files = fixtureFiles();
    const sel = encodeURIComponent("patient:fixture-pop/walk-in/0");
    render(
      <MemoryRouter initialEntries={[`/viewer/run-fixture?t=${LATE}&rec=${sel}`]}>
        <Routes><Route path="/viewer/:run" element={<Viewer source={new Slow("run-fixture", files)} />} /></Routes>
      </MemoryRouter>,
    );
    const page = await screen.findByRole("region", { name: "Patient record" });
    expect(page).toHaveTextContent("Reading their record…");
    expect(page).not.toHaveTextContent("Not registered yet");
  });
});
