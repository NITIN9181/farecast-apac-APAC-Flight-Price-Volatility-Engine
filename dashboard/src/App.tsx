import { useCallback, useState } from "react";
import APACHeatmap from "./components/APACHeatmap";
import CFARFeeCalculator from "./components/CFARFeeCalculator";
import ErrorBoundary from "./components/ErrorBoundary";
import PriceTrendChart from "./components/PriceTrendChart";
import RouteSearchBar from "./components/RouteSearchBar";
import VerdictCard from "./components/VerdictCard";
import { useHeatmap } from "./hooks/useHeatmap";
import { useRecommendation } from "./hooks/useRecommendation";
import { useTrend } from "./hooks/useTrend";
import type { SearchParams } from "./types";

export default function App() {
  const [searchParams, setSearchParams] = useState<SearchParams | null>(null);
  const [routeOverride, setRouteOverride] = useState<string | null>(null);
  const {
    data: recommendation,
    loading: recLoading,
    error: recError,
    stale,
    search,
  } = useRecommendation();

  const { routes, loading: heatLoading, error: heatError } = useHeatmap();

  const activeRoute = routeOverride || recommendation?.route || null;
  const { historical, predictedRange, loading: trendLoading } =
    useTrend(activeRoute);

  const handleSearch = useCallback(
    (params: SearchParams) => {
      setSearchParams(params);
      setRouteOverride(null);
      search(params);
    },
    [search]
  );

  const handleHeatmapClick = useCallback(
    (route: string) => {
      const parts = route.split("-");
      if (parts.length === 2) {
        setRouteOverride(route);
        const future = new Date();
        future.setDate(future.getDate() + 30);
        const depDate = future.toISOString().split("T")[0];

        const params: SearchParams = {
          origin: parts[0],
          destination: parts[1],
          departureDate: searchParams?.departureDate || depDate,
        };
        setSearchParams(params);
        search(params);
      }
    },
    [search, searchParams]
  );

  return (
    <div className="app">
      <RouteSearchBar
        onSearch={handleSearch}
        loading={recLoading}
        initialRoute={routeOverride || undefined}
      />

      <div className="app-grid">
        <div className="app-left">
          <ErrorBoundary>
            <VerdictCard
              data={recommendation}
              loading={recLoading}
              error={recError}
              stale={stale}
            />
          </ErrorBoundary>
        </div>
        <div className="app-right">
          <ErrorBoundary>
            <PriceTrendChart
              historical={historical}
              predictedRange={predictedRange}
              loading={trendLoading}
              error={null}
            />
          </ErrorBoundary>
          <ErrorBoundary>
            <APACHeatmap
              routes={routes}
              loading={heatLoading}
              error={heatError}
              onRouteClick={handleHeatmapClick}
            />
          </ErrorBoundary>
        </div>
      </div>

      <ErrorBoundary>
        <CFARFeeCalculator data={recommendation} loading={recLoading} />
      </ErrorBoundary>

      <style>{`
        .app {
          max-width: 1100px;
          margin: 0 auto;
          padding: 24px 16px;
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        .app-grid {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px;
        }
        .app-left {
          display: flex;
          flex-direction: column;
        }
        .app-right {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        @media (max-width: 960px) {
          .app-grid {
            grid-template-columns: 1fr;
          }
        }
        @media (max-width: 480px) {
          .app {
            padding: 16px 8px;
          }
        }
      `}</style>
    </div>
  );
}
