// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { fixtureSource } from "../testing/fixture";
import { Viewer } from "../ViewerPage";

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

const BUSY = 3 * 3600 + 25 * 60;

describe("selection and the detail panel", () => {
  it("shows the thing clicked, follows a link to the patient, and the trail leads back", async () => {
    open(`?t=${BUSY}`);
    const held = await screen.findAllByLabelText(/held by/);
    fireEvent.click(held[0]);
    const panel = await screen.findByRole("complementary", { name: "Detail" });
    expect(within(panel).getByText("Place")).toBeInTheDocument();
    const card = await within(panel).findByLabelText(/^patient /);
    expect(within(card).getByText("Patient")).toBeInTheDocument();
    await waitFor(() => expect(card).toHaveTextContent("not registered yet"));
    fireEvent.click(within(card).getByText("Open the patient"));
    await waitFor(() => expect(within(panel).getAllByText("Patient")[0]).toBeInTheDocument());
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("trail=place:"));
    expect(within(panel).getByText("Their activity up to the playhead")).toBeInTheDocument();
    const trail = within(panel).getByRole("navigation", { name: "Trail" });
    fireEvent.click(within(trail).getAllByRole("button")[0]);
    await waitFor(() => expect(within(panel).getByText("Place")).toBeInTheDocument());
    expect(screen.getByTestId("where")).not.toHaveTextContent("trail=");
  });

  it("says when the playhead has left a selection behind, and moves to it", async () => {
    open(`?t=0&sel=patient:fixture-pop/walk-in/0`); // before they have come
    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent("is not in the hospital");
    const move = await within(status).findByRole("button");
    fireEvent.click(move);
    await waitFor(() => expect(screen.getByTestId("where")).not.toHaveTextContent("t=0&"));
    await waitFor(() => expect(screen.getByRole("complementary", { name: "Detail" })).toHaveTextContent("Not registered yet"));
  });

  it("selects a cell from the keyboard", async () => {
    const user = userEvent.setup();
    open(`?t=${BUSY}`);
    await screen.findAllByLabelText(/: (free|held by)/);
    const cell = document.querySelector<HTMLButtonElement>(".viewer-cell")!;
    cell.focus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("sel=place:"));
  });
});
