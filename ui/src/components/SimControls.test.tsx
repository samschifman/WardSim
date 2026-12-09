// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { RunState } from "../types";
import { ControlButtons } from "./ControlButtons";

function renderButtons(state: RunState) {
  return render(
    <MantineProvider>
      <ControlButtons state={state} />
    </MantineProvider>,
  );
}

describe("ControlButtons", () => {
  it("enables Start once a run has been created", () => {
    renderButtons("SEEDING");
    expect(screen.getByRole("button", { name: "Start" })).not.toBeDisabled();
  });

  it("disables Start when there is no run", () => {
    renderButtons("IDLE");
    expect(screen.getByRole("button", { name: "Start" })).toBeDisabled();
  });

  it("enables Pause when RUNNING", () => {
    renderButtons("RUNNING");
    expect(screen.getByRole("button", { name: "Pause" })).not.toBeDisabled();
  });

  it("enables Resume when PAUSED", () => {
    renderButtons("PAUSED");
    expect(screen.getByRole("button", { name: "Resume" })).not.toBeDisabled();
  });

  it("has no Step button: the clock cannot be stepped", () => {
    renderButtons("PAUSED");
    expect(screen.queryByRole("button", { name: "Step" })).toBeNull();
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
    renderButtons("IDLE");
    expect(screen.getByRole("button", { name: "Clear All" })).not.toBeDisabled();
  });
});
