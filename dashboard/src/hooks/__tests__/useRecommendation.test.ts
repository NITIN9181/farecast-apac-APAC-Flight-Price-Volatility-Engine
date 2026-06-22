import { renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useRecommendation } from "./useRecommendation";
import type { RecommendationResponse, SearchParams } from "../types";

const mockResponse: RecommendationResponse = {
  route: "SIN-KUL",
  departure_date: "2026-07-15",
  recommendation: "BUY_NOW",
  confidence: 0.82,
  expected_saving_pct: 12,
  cfar_fee_estimate: 45,
  model_version: "v1",
};

describe("useRecommendation", () => {
  it("returns initial idle state", () => {
    const { result } = renderHook(() => useRecommendation());
    expect(result.current.loading).toBe(false);
    expect(result.current.data).toBeNull();
    expect(result.current.error).toBeNull();
  });

  it("fetches recommendation on search", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => mockResponse,
    } as Response);

    const { result } = renderHook(() => useRecommendation());
    const params: SearchParams = {
      origin: "SIN",
      destination: "KUL",
      departureDate: "2026-07-15",
    };
    result.current.search(params);
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.data?.recommendation).toBe("BUY_NOW");
    fetchSpy.mockRestore();
  });

  it("handles fetch error", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockRejectedValue(
      new Error("Network error")
    );

    const { result } = renderHook(() => useRecommendation());
    const params: SearchParams = {
      origin: "SIN",
      destination: "KUL",
      departureDate: "2026-07-15",
    };
    result.current.search(params);
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.error).toBe("Network error");
    fetchSpy.mockRestore();
  });
});
