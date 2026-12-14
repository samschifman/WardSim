// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { State } from "../model/types";
import { INVENTED_NOW, LAYOUT, inventedTruth } from "../testing/invented";
import { List } from "./Lists";
import type { ListName } from "./names";

function state(): State {
  return { seq: 10, simTime: INVENTED_NOW, truth: inventedTruth(), record: {} };
}

function draw(name: ListName, playing = false, s: State = state()) {
  const onSelect = vi.fn();
  const view = render(
    <List name={name} data={{ state: s, layout: LAYOUT, start: "2027-03-01T00:00:00Z", t: INVENTED_NOW, record: {}, recent: [], playing, onSelect }} />,
  );
  return { onSelect, view };
}

function firstColumn(): string[] {
  return within(screen.getByRole("table")).getAllByRole("row").slice(1).map((r) => r.querySelectorAll("td")[0].textContent ?? "");
}

describe("the lists", () => {
  it("lists patients, sorts a column both ways and selects without moving the playhead", () => {
    const { onSelect } = draw("patients");
    expect(screen.getAllByRole("row")).toHaveLength(4);
    fireEvent.click(screen.getByRole("button", { name: /Here for/ }));
    const ids = () => within(screen.getByRole("table")).getAllByRole("row").slice(1).map((r) => r.querySelectorAll("td")[1].textContent);
    expect(ids()).toEqual(["p/a/1", "p/a/2", "p/b/9"]);
    fireEvent.click(screen.getByRole("button", { name: /Here for/ }));
    expect(ids()).toEqual(["p/b/9", "p/a/2", "p/a/1"]);
    fireEvent.click(screen.getAllByRole("row")[1]);
    expect(onSelect).toHaveBeenCalledWith("patient:p/b/9");
  });

  it("searches and filters", () => {
    draw("staff");
    expect(firstColumn()).toHaveLength(4); // on shift, or busy past it
    fireEvent.change(screen.getByRole("textbox", { name: "Search Staff" }), { target: { value: "off shift" } });
    expect(firstColumn()).toEqual(["helper day-3"]);
    fireEvent.change(screen.getByRole("textbox", { name: "Search Staff" }), { target: { value: "absent" } });
    expect(firstColumn()).toEqual(["helper day-2"]);
  });

  it("holds still while time plays, and says it has changed", () => {
    const { view } = draw("requests", true);
    expect(firstColumn()).toHaveLength(2);
    const moved = state();
    delete (moved.truth.request as Record<string, unknown>).r2;
    view.rerender(
      <List name="requests" data={{ state: moved, layout: LAYOUT, start: null, t: INVENTED_NOW + 60, record: {}, recent: [], playing: true, onSelect: () => {} }} />,
    );
    expect(firstColumn()).toHaveLength(2);
    expect(screen.getByRole("status")).toHaveTextContent("Changed since");
    view.rerender(
      <List name="requests" data={{ state: moved, layout: LAYOUT, start: null, t: INVENTED_NOW + 60, record: {}, recent: [], playing: false, onSelect: () => {} }} />,
    );
    expect(firstColumn()).toHaveLength(1);
  });

  it("lists equipment with its filters", () => {
    draw("equipment");
    fireEvent.change(screen.getByRole("combobox", { name: "Filter Equipment" }), { target: { value: "Out of service" } });
    expect(firstColumn()).toEqual(["widget-2"]);
  });

  it("U2: keeps each list's search, filter and sort to itself, shown in the same place", () => {
    const { view } = draw("equipment");
    fireEvent.change(screen.getByRole("textbox", { name: "Search Equipment" }), { target: { value: "widget-2" } });
    view.rerender(
      <List name="staff" data={{ state: state(), layout: LAYOUT, start: null, t: INVENTED_NOW, record: {}, recent: [], playing: false, onSelect: () => {} }} />,
    );
    expect((screen.getByRole("textbox", { name: "Search Staff" }) as HTMLInputElement).value).toBe("");
  });
});

describe("after the review of part 2", () => {
  it("U18: says nothing has changed while playing when the rows are only built again", () => {
    const { view } = draw("equipment", true);
    view.rerender(
      <List name="equipment" data={{ state: state(), layout: LAYOUT, start: null, t: INVENTED_NOW, record: {}, recent: [], playing: true, onSelect: () => {} }} />,
    );
    expect(screen.queryByText(/Changed since/)).toBeNull();
  });

  it("U3: keeps the filter chosen by what it says when the options are rebuilt", () => {
    const { view } = draw("equipment");
    fireEvent.change(screen.getByRole("combobox", { name: "Filter Equipment" }), { target: { value: "Out of service" } });
    view.rerender(
      <List name="equipment" data={{ state: state(), layout: LAYOUT, start: null, t: INVENTED_NOW + 60, record: {}, recent: [], playing: false, onSelect: () => {} }} />,
    );
    expect((screen.getByRole("combobox", { name: "Filter Equipment" }) as HTMLSelectElement).value).toBe("Out of service");
  });
});

describe("found in the browser after the review fixes", () => {
  it("a list held while live that held nothing takes the rows that come", () => {
    const empty = { ...state(), truth: {} };
    const { view } = draw("equipment", true, empty);
    view.rerender(
      <List name="equipment" data={{ state: state(), layout: LAYOUT, start: null, t: INVENTED_NOW, record: {}, recent: [], playing: true, onSelect: () => {} }} />,
    );
    expect(firstColumn().length).toBeGreaterThan(0);
  });
});
