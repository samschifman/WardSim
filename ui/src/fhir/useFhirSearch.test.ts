// SPDX-License-Identifier: Apache-2.0
import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useFhirSearch } from "./useFhirSearch";

function mockFetch(body: unknown, status = 200) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  });
}

describe("useFhirSearch", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", mockFetch({ entry: [] }));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches the correct URL", async () => {
    const bundle = {
      entry: [{ resource: { resourceType: "Patient", id: "1" } }],
    };
    vi.stubGlobal("fetch", mockFetch(bundle));

    const { result } = renderHook(() => useFhirSearch("Patient"));
    await waitFor(() => expect(result.current.loading).toBe(false));

    expect(fetch).toHaveBeenCalledWith("/fhir/Patient", expect.objectContaining({ signal: expect.any(AbortSignal) }));
    expect(result.current.data).toHaveLength(1);
    expect(result.current.data[0].id).toBe("1");
  });

  it("appends query params", async () => {
    vi.stubGlobal("fetch", mockFetch({ entry: [] }));
    const { result } = renderHook(() =>
      useFhirSearch("Appointment", "_count=10"),
    );
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetch).toHaveBeenCalledWith("/fhir/Appointment?_count=10", expect.objectContaining({ signal: expect.any(AbortSignal) }));
  });

  it("handles empty bundles", async () => {
    vi.stubGlobal("fetch", mockFetch({}));
    const { result } = renderHook(() => useFhirSearch("Device"));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.data).toEqual([]);
  });

  it("sets error on failure", async () => {
    vi.stubGlobal("fetch", mockFetch(null, 500));
    const { result } = renderHook(() => useFhirSearch("Patient"));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.error).toBeTruthy();
  });
});
