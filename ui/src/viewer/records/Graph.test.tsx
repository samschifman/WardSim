// SPDX-License-Identifier: Apache-2.0
import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

const made: unknown[] = [];
vi.mock("vis-network/standalone", () => ({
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

import { Graph } from "./Graph";

describe("the record graph", () => {
  it("is laid out once, not again on every render or click", () => {
    const nodes = [{ id: "Patient/x", label: "x", type: "Patient", centre: true }, { id: "Encounter/e", label: "e", type: "Encounter" }];
    const edges = [{ from: "Encounter/e", to: "Patient/x" }];
    const view = render(<Graph nodes={nodes} edges={edges} selected={null} onSelect={() => {}} />);
    view.rerender(<Graph nodes={[...nodes]} edges={[...edges]} selected={null} onSelect={() => {}} />);
    view.rerender(<Graph nodes={[...nodes]} edges={[...edges]} selected="Encounter/e" onSelect={() => {}} />);
    expect(made).toHaveLength(1);
  });
});
