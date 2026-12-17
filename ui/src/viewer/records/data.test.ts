// SPDX-License-Identifier: Apache-2.0
import { renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useAsync } from "./data";

describe("a record page while time moves", () => {
  it("keeps what it showed until the next moment's has loaded, and never shows another's", async () => {
    let release: (v: string[]) => void = () => {};
    const { result, rerender } = renderHook(
      ({ key }: { key: string }) =>
        useAsync(() => (key === "x|1" ? Promise.resolve(["first"]) : new Promise<string[]>((r) => (release = r))), key, [], key.split("|")[0]),
      { initialProps: { key: "x|1" } },
    );
    await waitFor(() => expect(result.current).toEqual(["first"]));
    rerender({ key: "x|2" });
    expect(result.current).toEqual(["first"]); // not emptied while the next loads
    release(["second"]);
    await waitFor(() => expect(result.current).toEqual(["second"]));
    rerender({ key: "y|1" });
    expect(result.current).toEqual([]); // another thing's: not shown as this one's
  });
});
