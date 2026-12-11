// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { hospitalLine, unitModels } from "../model/units";
import { INVENTED_NOW, LAYOUT, inventedTruth } from "../testing/invented";
import { Board } from "./Board";
import { ageShade } from "./format";

function draw(size: "tile" | "panel", expanded: string | null = null) {
  const truth = inventedTruth();
  const onSelect = vi.fn();
  const onExpand = vi.fn();
  render(
    <Board
      units={unitModels(LAYOUT, truth, {}, INVENTED_NOW)}
      layout={LAYOUT}
      truth={truth}
      line={hospitalLine(truth, INVENTED_NOW)}
      size={size}
      expanded={expanded}
      onSelect={onSelect}
      onExpand={onExpand}
    />,
  );
  return { onSelect, onExpand };
}

describe("the board", () => {
  it("draws an invented hospital's units as panels, with every mark it has", () => {
    const { onSelect } = draw("panel");
    const alpha = screen.getByRole("region", { name: "alpha-1" });
    expect(within(alpha).getByLabelText(/nook-1: held by p\/a\/1, 1 devices/)).toBeInTheDocument();
    expect(within(alpha).getByLabelText(/nook-2: free, not staffed/)).toBeInTheDocument();
    expect(within(alpha).getByText(/1 of 2 rostered, 1 absent/)).toBeInTheDocument();
    expect(within(alpha).getByLabelText(/day-3: busy, past the end of their shift/)).toBeInTheDocument();
    expect(within(alpha).getByText(/guessing \(stand-in\) 1/)).toBeInTheDocument();
    fireEvent.click(within(alpha).getByLabelText(/patient p\/a\/2, acuity 4, waiting 90 min/));
    expect(onSelect).toHaveBeenCalledWith("patient:p/a/2");
    const beta = screen.getByRole("region", { name: "beta-1" });
    expect(within(beta).getByText(/Held elsewhere for a place here · 1/)).toBeInTheDocument();
    expect(screen.getByLabelText("The hospital")).toHaveTextContent("3 in the building");
    expect(within(alpha).getByRole("generic", { name: "On their way here" })).toHaveTextContent("p/b/9".split("/").pop()!);
    expect(within(beta).getByRole("generic", { name: "Left in the last hour" })).toBeInTheDocument();
  });

  it("lists in the legend only what is on screen", () => {
    draw("panel");
    const legend = screen.getByLabelText("Legend");
    expect(legend).toHaveTextContent("nobody has room for one more patient");
    expect(legend).toHaveTextContent("past the end of their shift");
    expect(legend).toHaveTextContent("on their way here");
  });

  it("draws tiles, and one unit expanded with its places as rows", () => {
    const { onExpand } = draw("tile");
    const alpha = screen.getByRole("region", { name: "alpha-1" });
    expect(within(alpha).getByRole("img", { name: "1 of 2 places in use" })).toBeInTheDocument();
    expect(within(alpha).getByText("fewer than rostered: helper")).toBeInTheDocument();
    fireEvent.click(within(alpha).getByText("Expand"));
    expect(onExpand).toHaveBeenCalledWith("alpha-1");
  });

  it("expands one unit into its own tracking board", () => {
    draw("panel", "alpha-1");
    expect(screen.queryByRole("region", { name: "beta-1" })).toBeNull();
    expect(screen.getByRole("table", { name: "Nooks · 1/2" })).toBeInTheDocument();
    expect(screen.getByText("What patients here are waiting on")).toBeInTheDocument();
    expect(screen.getByText("Show all units")).toBeInTheDocument();
  });

  it("shades a wait by its age with no threshold", () => {
    const shades = [0, 1800, 3600, 7200, 14400, 21600].map(ageShade);
    expect(new Set(shades).size).toBe(shades.length);
    expect(ageShade(30000)).toBe(ageShade(21600));
  });
});
