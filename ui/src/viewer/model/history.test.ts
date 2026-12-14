// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { fixtureSource } from "../testing/fixture";
import { historyOf, nearestMoment, shardOf } from "./history";
import { sha256Hex } from "./sha256";

describe("a thing's history from the lookups", () => {
  it("hashes as SHA-256 does", () => {
    expect(sha256Hex("")).toBe("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
    expect(sha256Hex("abc")).toBe("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    expect(sha256Hex("x".repeat(100))).toHaveLength(64);
  });

  it("reads one patient's entries from their shard and the chunks it lists", async () => {
    const source = fixtureSource();
    const entries = await historyOf(source, "subjects", "fixture-pop/walk-in/0");
    expect(entries.length).toBeGreaterThan(3);
    expect(entries.every((e) => (e.payload.involves as { subject?: string }).subject === "fixture-pop/walk-in/0")).toBe(true);
    expect(shardOf("fixture-pop/walk-in/0")).toMatch(/^[0-9a-f]{2}$/);
    expect(await nearestMoment(source, "subjects", "fixture-pop/walk-in/0", 0)).toBe(entries[0].simTime);
  });
});
