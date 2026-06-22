import { useEffect, useState } from "react";
import API_BASE from "../constants";
import type { HeatmapRoute } from "../types";

interface UseHeatmapReturn {
  routes: HeatmapRoute[];
  loading: boolean;
  error: string | null;
}

export function useHeatmap(): UseHeatmapReturn {
  const [routes, setRoutes] = useState<HeatmapRoute[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    fetch(`${API_BASE}/v1/routes/heatmap`)
      .then((res) => {
        if (!res.ok) throw new Error(`Heatmap fetch failed (${res.status})`);
        return res.json() as Promise<{ routes: HeatmapRoute[] }>;
      })
      .then((json) => {
        if (!cancelled) {
          setRoutes(json.routes);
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
  }, []);

  return { routes, loading, error };
}
