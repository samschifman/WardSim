// SPDX-License-Identifier: Apache-2.0
/**
 * The viewer names no kind of unit, place, role, service or device (rule 2): no code from the
 * content's vocabularies or its unit definitions appears as a string in the viewer's own code
 * (comments are not read).
 * FHIR resource types and elements may be named; test files and fixtures are not scanned.
 */
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const ROOT = join(__dirname, "../../..");
const CONTENT = join(ROOT, "content");

function files(dir: string, test: (name: string) => boolean, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) files(path, test, out);
    else if (test(name)) out.push(path);
  }
  return out;
}

function contentNames(): Set<string> {
  const names = new Set<string>();
  const yamls = [
    ...files(join(CONTENT, "vocabulary"), (n) => n.endsWith(".yaml")),
    ...files(join(CONTENT, "hospitals"), (n) => n.endsWith(".yaml")),
  ];
  for (const path of yamls) {
    for (const line of readFileSync(path, "utf-8").split("\n")) {
      const m = /^\s*(?:-\s+)?(?:code|kind|unit_definition|role|service|definition):\s*['"]?([a-z][a-z0-9-]+)['"]?\s*$/.exec(line);
      if (m) names.add(m[1]);
    }
  }
  return names;
}

/** The source with its comments taken out: block comments, and line comments that are not part
 * of an address (`http://`). */
function withoutComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
}

/** The engine's own words for how things stand (`wardsim_world.entities`): statuses of cases,
 * steps, people, places and patients. They are the engine's, not a hospital's, though a content
 * file may use the same word for something of its own. */
const ENGINE_WORDS = new Set([
  "active", "done", "departed", "in_care", "free", "held", "busy", "absent", "ready", "queued",
  "waiting", "in_progress", "cancelled", "open", "answered",
]);

/** FHIR's own codes, which rule 2 lets the viewer name: Encounter.status. */
const FHIR_CODES = new Set(["planned", "arrived", "triaged", "in-progress", "onleave", "finished", "cancelled"]);

describe("the viewer's neutrality", () => {
  it("names nothing a hospital is made of", () => {
    const names = contentNames();
    expect(names.size).toBeGreaterThan(50);
    const sources = files(__dirname, (n) => /\.(ts|tsx)$/.test(n) && !/\.test\.tsx?$/.test(n)).filter(
      (p) => !p.includes("/testing/"),
    );
    expect(sources.length).toBeGreaterThan(5);
    const found: string[] = [];
    for (const path of sources) {
      // Strings in code only: a comment may say what a mechanism is for in a hospital's words.
      const text = withoutComments(readFileSync(path, "utf-8"));
      for (const m of text.matchAll(/["'`]([a-z][a-z0-9-]+)["'`]/g)) {
        if (names.has(m[1]) && !ENGINE_WORDS.has(m[1]) && !FHIR_CODES.has(m[1])) found.push(`${path.slice(ROOT.length)}: "${m[1]}"`);
      }
    }
    expect(found).toEqual([]);
  });
});
