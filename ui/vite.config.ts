// SPDX-License-Identifier: Apache-2.0
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: process.env.WARDSIM_API_TARGET ?? "http://localhost:8000", changeOrigin: true },
      "/fhir": { target: process.env.WARDSIM_API_TARGET ?? "http://localhost:8000", changeOrigin: true },
    },
  },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
    setupFiles: ["src/test-setup.ts"],
    // A test that hangs fails, instead of stalling the job.
    testTimeout: 15000,
  },
});
