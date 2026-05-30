// SPDX-License-Identifier: Apache-2.0
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "./App";

describe("App", () => {
  it("renders the dashboard heading", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
  });

  it("renders WardSim in the header", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: "WardSim" })).toBeInTheDocument();
  });

  it("renders navigation links", () => {
    render(<App />);
    expect(screen.getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Scheduling" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "EHR" })).toBeInTheDocument();
  });
});
