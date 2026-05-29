// SPDX-License-Identifier: Apache-2.0
import { defineConfig } from "vitest/config";

// Phase 0: tooling + test config only. Plugins (React) and the dev server proxy to the
// WardSim API arrive in DEVELOPMENT_PLAN Phase 9.
export default defineConfig({
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
