// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { ageAt, designator, deviceName, patientIdentity } from "./identity";

describe("identity, from the record", () => {
  it("reads a patient's name, birth date with age, sex and record number", () => {
    const resource = {
      resourceType: "Patient",
      id: "p",
      name: [{ family: "Okafor", given: ["Amara"] }],
      birthDate: "1950-03-02",
      gender: "female",
      identifier: [{ type: { coding: [{ code: "MR" }] }, value: "MRN-1234" }],
    };
    expect(patientIdentity(resource, new Date("2027-03-01T10:00:00Z"))).toEqual({
      name: "Amara Okafor",
      birthDate: "1950-03-02",
      age: 76,
      recordNumber: "MRN-1234",
      sex: "female",
    });
  });

  it("has nothing to say of a patient whose registration is not written yet", () => {
    expect(patientIdentity({ resourceType: "Patient", id: "p", active: true }, new Date())).toBeNull();
    expect(patientIdentity(null, new Date())).toBeNull();
  });

  it("counts age in whole years at the simulated moment", () => {
    expect(ageAt("2000-06-15", new Date("2027-06-14T00:00:00Z"))).toBe(26);
    expect(ageAt("2000-06-15", new Date("2027-06-15T00:00:00Z"))).toBe(27);
  });

  it("names a device and gives a person their designator", () => {
    expect(deviceName({ resourceType: "Device", id: "d", deviceName: [{ name: "Pump 3" }] })).toBe("Pump 3");
    expect(designator("u-1/some-role/day-4")).toBe("some-role day-4");
  });
});
