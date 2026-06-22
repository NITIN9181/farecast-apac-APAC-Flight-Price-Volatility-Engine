import { useCallback, useEffect, useRef, useState } from "react";
import API_BASE from "../constants";
import type { RecommendationResponse, SearchParams } from "../types";

interface UseRecommendationReturn {
  data: RecommendationResponse | null;
  loading: boolean;
  error: string | null;
  stale: boolean;
  search: (params: SearchParams) => void;
}

export function useRecommendation(): UseRecommendationReturn {
  const [data, setData] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [stale, setStale] = useState(false);
  const controllerRef = useRef<AbortController | null>(null);

  const search = useCallback(async (params: SearchParams) => {
    if (controllerRef.current) {
      controllerRef.current.abort();
    }
    const controller = new AbortController();
    controllerRef.current = controller;

    setLoading(true);
    setError(null);
    setStale(false);

    try {
      const q = new URLSearchParams({
        origin: params.origin,
        destination: params.destination,
        departure_date: params.departureDate,
      });
      if (params.currentFare !== undefined) {
        q.set("current_fare", String(params.currentFare));
      }

      const res = await fetch(`${API_BASE}/v1/recommendation?${q}`, {
        signal: controller.signal,
      });

      if (res.status === 503) {
        setStale(true);
      }

      if (!res.ok) {
        const body = await res.json().catch(() => null);
        const msg =
          body?.detail?.error?.message ||
          body?.error?.message ||
          `Request failed (${res.status})`;
        throw new Error(msg);
      }

      const json: RecommendationResponse = await res.json();
      if (!controller.signal.aborted) {
        setData(json);
      }
    } catch (err: unknown) {
      if (err instanceof Error && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    return () => {
      if (controllerRef.current) {
        controllerRef.current.abort();
      }
    };
  }, []);

  return { data, loading, error, stale, search };
}
