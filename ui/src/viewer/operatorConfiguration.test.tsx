// SPDX-License-Identifier: Apache-2.0
/** Part 3, H64: the operator may run a manifest on a configuration chosen at run time. */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import * as api from "../api/client";
import { OperatorBar } from "./OperatorBar";

afterEach(() => vi.restoreAllMocks());

describe("choosing a configuration", () => {
  it("offers the configurations a manifest can run on, and sends the one chosen", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ runId: null, runState: "IDLE", holding: false, inFlight: 0 })),
    );
    vi.spyOn(api, "getManifests").mockResolvedValue({
      manifests: [
        { run: "plain-run", description: "", configurations: [] },
        { run: "tuned-run", description: "", configurations: ["set-one", "set-two"] },
      ],
    });
    const create = vi.spyOn(api, "createRun").mockResolvedValue({ status: "ok", runId: "r1" });
    vi.spyOn(api, "start").mockResolvedValue({ status: "ok" });
    render(
      <MemoryRouter>
        <OperatorBar />
      </MemoryRouter>,
    );
    const manifest = await screen.findByLabelText("Run manifest");
    await waitFor(() => expect(screen.getAllByRole("option").length).toBeGreaterThan(2));
    const configuration = screen.getByLabelText("Configuration") as HTMLSelectElement;
    fireEvent.change(manifest, { target: { value: "plain-run" } });
    expect(configuration.disabled).toBe(true);
    fireEvent.change(manifest, { target: { value: "tuned-run" } });
    expect(configuration.disabled).toBe(false);
    fireEvent.change(configuration, { target: { value: "set-two" } });
    fireEvent.click(screen.getByText("Create and start"));
    await waitFor(() => expect(create).toHaveBeenCalled());
    expect(create.mock.calls[0]).toEqual(["tuned-run", { configuration: "set-two" }]);
  });
});

describe("the run now going", () => {
  it("can be reset whatever its state, so a run stuck while seeding has a way out", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ runId: "run-stuck", runState: "SEEDING", holding: false, inFlight: 0 })),
    );
    vi.spyOn(api, "getManifests").mockResolvedValue({ manifests: [] });
    vi.spyOn(api, "getClock").mockRejectedValue(new Error("no answer"));
    render(
      <MemoryRouter>
        <OperatorBar />
      </MemoryRouter>,
    );
    const now = await screen.findByRole("group", { name: "The run now going" });
    expect(now).toHaveTextContent("run-stuck");
    expect(screen.getByRole("button", { name: "Reset" })).toBeInTheDocument();
  });
});
