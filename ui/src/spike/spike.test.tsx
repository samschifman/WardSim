// SPDX-License-Identifier: Apache-2.0
import { MedplumClient } from "@medplum/core";
import { describe, expect, it } from "vitest";

describe("Medplum adapter spike", () => {
  it("constructs MedplumClient with WardSim proxy config", () => {
    const client = new MedplumClient({
      baseUrl: "http://localhost:5173",
      fhirUrlPath: "/fhir/",
    });
    expect(client).toBeDefined();
    expect(client.getBaseUrl()).toBe("http://localhost:5173/");
  });
});
