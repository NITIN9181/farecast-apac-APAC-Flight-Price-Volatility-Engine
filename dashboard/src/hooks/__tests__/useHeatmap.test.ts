import { renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useHeatmap } from "./useHeatmap";
import type { HeatmapRoute } from "../types";

const mockRoutes: HeatmapRoute[] = [
  { route: "SIN-KUL", volatility_30d: 0.15 },
  { route: "HND-NRT", volatility_30d: 0.08 },
];

describe("useHeatmap", () => {
  it("fetches heatmap data on mount", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({ routes: mockRoutes }),
    } as Response);

    const { result } = renderHook(() => useHeatmap());
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.routes).toHaveLength(2);
    expect(result.current.routes[0].route).toBe("SIN-KUL");
    fetchSpy.mockRestore();
  });

  it("handles fetch error", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 503,
    } as Response);

    const { result } = renderHook(() => useHeatmap());
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.error).toBeTruthy();
    fetchSpy.mockRestore();
  });
});
