// SPDX-License-Identifier: Apache-2.0
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "./App";

describe("App", () => {
  it("opens on the viewer", async () => {
    render(<App />);
    expect(await screen.findByText("Runs to watch")).toBeInTheDocument();
    expect(screen.getByText("WardSim")).toBeInTheDocument();
  });

  it("links to the record as agents read it", async () => {
    render(<App />);
    expect(await screen.findByRole("link", { name: "The record, as agents read it" })).toHaveAttribute("href", "/ehr");
  });
});
