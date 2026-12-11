// SPDX-License-Identifier: Apache-2.0
/** The committed fixture bundle (engine/wardsim_kernel/tests/fixtures/view-bundle), for tests. */
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";

import { MemoryViewSource } from "../data/source";

export const FIXTURE = join(__dirname, "../../../../engine/wardsim_kernel/tests/fixtures/view-bundle");

function walk(dir: string, into: Record<string, unknown>, root: string): void {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, into, root);
    else if (name.endsWith(".json")) into[relative(root, path)] = JSON.parse(readFileSync(path, "utf-8"));
  }
}

export function fixtureFiles(): Record<string, unknown> {
  const files: Record<string, unknown> = {};
  walk(join(FIXTURE, "view"), files, join(FIXTURE, "view"));
  return files;
}

export function fixtureSource(): MemoryViewSource {
  return new MemoryViewSource("run-fixture", fixtureFiles());
}

export function expectedStates(): Record<string, { truth: unknown; record: Record<string, unknown> }> {
  return JSON.parse(readFileSync(join(FIXTURE, "expected-states.json"), "utf-8"));
}
