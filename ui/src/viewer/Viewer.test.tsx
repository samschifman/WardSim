// SPDX-License-Identifier: Apache-2.0
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useEffect } from "react";
import { MemoryRouter, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { boardModel } from "./model/board";
import { recordBodies, stateAtTime } from "./model/reducer";
import { fixtureSource } from "./testing/fixture";
import { formatClock } from "./timeline/clock";
import { Viewer } from "./ViewerPage";

const back: { go: (() => void) | null } = { go: null };

function Where() {
  const location = useLocation();
  const navigate = useNavigate();
  useEffect(() => {
    back.go = () => navigate(-1);
  }, [navigate]);
  return <div data-testid="where">{location.search}</div>;
}

function open(search: string) {
  const source = fixtureSource();
  render(
    <MemoryRouter initialEntries={[`/viewer/run-fixture${search}`]}>
      <Routes>
        <Route
          path="/viewer/:run"
          element={
            <>
              <Viewer source={source} />
              <Where />
            </>
          }
        />
      </Routes>
    </MemoryRouter>,
  );
  return source;
}

async function heldAt(t: number): Promise<number> {
  const source = fixtureSource();
  const index = await source.index();
  const layout = (await source.layout())!;
  const state = await stateAtTime(source, index, t);
  const panels = boardModel(layout, state.truth, await recordBodies(source, state.record));
  return panels.flatMap((p) => p.kinds.flatMap((k) => k.places)).filter((c) => c.status === "held").length;
}

describe("the viewer", () => {
  it("opens a link at the moment it was copied", async () => {
    const t = 3 * 3600 + 25 * 60;
    open(`?t=${t}`);
    const index = await fixtureSource().index();
    expect(await screen.findByLabelText("Simulated time")).toHaveTextContent(formatClock(index.start, t));
    const held = await heldAt(t);
    await waitFor(() => expect(screen.getAllByLabelText(/held by/)).toHaveLength(held));
    expect(screen.getByText(/seed 3/)).toBeInTheDocument();
  });

  it("moves the playhead and Back returns to where it was", async () => {
    open("?t=3600");
    await screen.findByLabelText("Simulated time");
    fireEvent.click(screen.getByLabelText("Forward an hour"));
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("t=7200"));
    fireEvent.keyDown(window, { key: "ArrowRight" });
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("t=7260"));
    act(() => back.go!());
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("t=7200"));
  });

  it("says which view and lens are pressed", async () => {
    open("?t=36000");
    await screen.findByLabelText("Simulated time");
    expect(screen.getByRole("button", { name: "Board" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByRole("button", { name: "Truth" }).getAttribute("aria-pressed")).toBe("true");
  });

  it("reads again what failed once, and the page puts itself right", async () => {
    const source = fixtureSource();
    const index = source.index.bind(source);
    let failures = 1;
    source.index = () => (failures-- > 0 ? Promise.reject(new Error("the server hiccupped")) : index());
    render(
      <MemoryRouter initialEntries={["/viewer/run-fixture"]}>
        <Routes><Route path="/viewer/:run" element={<Viewer source={source} />} /></Routes>
      </MemoryRouter>,
    );
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("hiccupped");
    screen.getByRole("button", { name: "Try again" }).click();
    await screen.findByLabelText("Simulated time");
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("watching live", () => {
  it("keeps live, embed and markers in the address when the playhead moves", async () => {
    const source = fixtureSource();
    render(
      <MemoryRouter initialEntries={["/viewer/run-fixture?t=3600&live=1&embed=1&markers=m.json"]}>
        <Routes>
          <Route path="/viewer/:run" element={<><Viewer source={source} /><Where /></>} />
        </Routes>
      </MemoryRouter>,
    );
    await screen.findByLabelText("Simulated time");
    fireEvent.click(screen.getByLabelText("Forward an hour"));
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("t=7200"));
    expect(screen.getByTestId("where")).toHaveTextContent("live=1");
    expect(screen.getByTestId("where")).toHaveTextContent("embed=1");
    expect(screen.getByTestId("where")).toHaveTextContent("markers=m.json");
  });
});

describe("the bar every page has (0.10.1)", () => {
  it("leads from a run to the run list and to the Record", async () => {
    open("");
    const bar = await screen.findByRole("navigation", { name: "WardSim" });
    expect(screen.getByRole("link", { name: "WardSim" })).toHaveAttribute("href", "/viewer");
    expect(bar.querySelector('a[href="/viewer"]')).toHaveTextContent("Runs");
    expect(bar.querySelector('a[href="/ehr"]')).toHaveTextContent("Record");
  });

  it("is not drawn when the viewer is embedded", async () => {
    open("?embed=1");
    await screen.findByLabelText("Simulated time");
    expect(screen.queryByRole("navigation", { name: "WardSim" })).toBeNull();
    expect(screen.queryByRole("link", { name: "WardSim" })).toBeNull();
  });
});
