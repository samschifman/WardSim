// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { appName, WARDSIM_UI_VERSION } from "./version";

describe("ui scaffolding", () => {
  it("exposes the app name", () => {
    expect(appName()).toBe("WardSim");
  });

  it("has a semver-shaped version", () => {
    expect(WARDSIM_UI_VERSION).toMatch(/^\d+\.\d+\.\d+$/);
  });
});
