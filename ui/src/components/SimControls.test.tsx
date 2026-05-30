// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { RunState } from "../types";
import { ControlButtons } from "./ControlButtons";

function renderButtons(state: RunState, scenarioLoaded = true) {
  return render(
    <MantineProvider>
      <ControlButtons state={state} scenarioLoaded={scenarioLoaded} />
    </MantineProvider>,
  );
}

describe("ControlButtons", () => {
  it("enables Start when IDLE with scenario loaded", () => {
    renderButtons("IDLE", true);
    expect(screen.getByRole("button", { name: "Start" })).not.toBeDisabled();
  });

  it("disables Start when IDLE without scenario loaded", () => {
    renderButtons("IDLE", false);
    expect(screen.getByRole("button", { name: "Start" })).toBeDisabled();
  });

  it("enables Pause when RUNNING", () => {
    renderButtons("RUNNING");
    expect(screen.getByRole("button", { name: "Pause" })).not.toBeDisabled();
  });

  it("enables Resume and Step when PAUSED", () => {
    renderButtons("PAUSED");
    expect(screen.getByRole("button", { name: "Resume" })).not.toBeDisabled();
    expect(screen.getByRole("button", { name: "Step" })).not.toBeDisabled();
  });

  it("enables Stop when RUNNING", () => {
    renderButtons("RUNNING");
    expect(screen.getByRole("button", { name: "Stop" })).not.toBeDisabled();
  });

  it("enables Reset when not IDLE", () => {
    renderButtons("RUNNING");
    expect(screen.getByRole("button", { name: "Reset" })).not.toBeDisabled();
  });

  it("disables Reset when IDLE", () => {
    renderButtons("IDLE");
    expect(screen.getByRole("button", { name: "Reset" })).toBeDisabled();
  });

  it("disables Start when RUNNING", () => {
    renderButtons("RUNNING");
    expect(screen.getByRole("button", { name: "Start" })).toBeDisabled();
  });

  it("disables Pause when PAUSED", () => {
    renderButtons("PAUSED");
    expect(screen.getByRole("button", { name: "Pause" })).toBeDisabled();
  });

  it("always enables Clear All", () => {
    renderButtons("IDLE", false);
    expect(screen.getByRole("button", { name: "Clear All" })).not.toBeDisabled();
  });
});
