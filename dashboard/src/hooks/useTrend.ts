import { useEffect, useState } from "react";
import API_BASE from "../constants";
import type { TrendPoint, PredictedRange } from "../types";

interface UseTrendReturn {
  historical: TrendPoint[];
  predictedRange: PredictedRange[];
  loading: boolean;
  error: string | null;
}

export function useTrend(route: string | null): UseTrendReturn {
  const [historical, setHistorical] = useState<TrendPoint[]>([]);
  const [predictedRange, setPredictedRange] = useState<PredictedRange[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!route) {
      setHistorical([]);
      setPredictedRange([]);
      setLoading(false);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    fetch(`${API_BASE}/v1/routes/${encodeURIComponent(route)}/trend`)
      .then((res) => {
        if (!res.ok) throw new Error(`Trend fetch failed (${res.status})`);
        return res.json() as Promise<{
          route: string;
          historical: TrendPoint[];
          predicted_range: PredictedRange[];
        }>;
      })
      .then((json) => {
        if (!cancelled) {
          setHistorical(json.historical);
          setPredictedRange(json.predicted_range);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Unknown error");
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [route]);

  return { historical, predictedRange, loading, error };
}
