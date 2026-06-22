import { useCallback } from "react";
import type { HeatmapRoute } from "../types";
import { volatilityToColor } from "../utils";

interface Props {
  routes: HeatmapRoute[];
  loading: boolean;
  error: string | null;
  onRouteClick: (route: string) => void;
}

APACHeatmap.displayName = "APACHeatmap";

export default function APACHeatmap({
  routes,
  loading,
  error,
  onRouteClick,
}: Props) {
  const handleClick = useCallback(
    (route: string) => {
      onRouteClick(route);
    },
    [onRouteClick]
  );

  if (loading && routes.length === 0) {
    return (
      <div className="heatmap">
        <div className="heatmap-header">APAC ROUTE VOLATILITY</div>
        <p className="heatmap-empty">Loading...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="heatmap">
        <div className="heatmap-header">APAC ROUTE VOLATILITY</div>
        <p className="heatmap-empty" style={{ color: "var(--beacon-coral)" }}>
          {error}
        </p>
      </div>
    );
  }

  if (routes.length === 0) {
    return (
      <div className="heatmap">
        <div className="heatmap-header">APAC ROUTE VOLATILITY</div>
        <p className="heatmap-empty">No route data yet.</p>
      </div>
    );
  }

  return (
    <div className="heatmap">
      <div className="heatmap-header">APAC ROUTE VOLATILITY</div>

      <div className="heatmap-grid">
        {routes.map((r) => {
          const bgColor = volatilityToColor(r.volatility_30d);
          return (
            <button
              key={r.route}
              className="heatmap-tile"
              style={{ backgroundColor: bgColor }}
              onClick={() => handleClick(r.route)}
              title={`${r.route} — ${(r.volatility_30d * 100).toFixed(1)}% volatility`}
              aria-label={`${r.route}, ${(r.volatility_30d * 100).toFixed(1)}% volatility. Click to search this route.`}
            >
              <span className="heatmap-route">{r.route}</span>
              <span className="heatmap-value">
                {(r.volatility_30d * 100).toFixed(1)}%
              </span>
            </button>
          );
        })}
      </div>

      <style>{`
        .heatmap {
          background: var(--board);
          border-radius: var(--border-radius-base);
          padding: 16px;
          border-bottom: 1px solid rgba(139, 149, 161, 0.2);
        }
        .heatmap-header {
          font-family: var(--font-display);
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.06em;
          color: var(--fog);
          text-transform: uppercase;
          margin-bottom: 12px;
        }
        .heatmap-grid {
          display: grid;
          grid-template-columns: repeat(5, 1fr);
          gap: 6px;
        }
        .heatmap-tile {
          border: none;
          border-radius: var(--border-radius-base);
          padding: 10px 6px;
          cursor: pointer;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 2px;
          transition: opacity 120ms ease;
          color: white;
          font-family: var(--font-body);
          text-align: center;
        }
        .heatmap-tile:hover {
          opacity: 0.8;
        }
        .heatmap-tile:focus-visible {
          outline: 2px solid var(--flap-amber);
          outline-offset: 2px;
        }
        .heatmap-route {
          font-family: var(--font-display);
          font-size: 11px;
          font-weight: 500;
          letter-spacing: 0.02em;
          text-transform: uppercase;
        }
        .heatmap-value {
          font-family: var(--font-display);
          font-size: 10px;
          opacity: 0.8;
        }
        .heatmap-empty {
          font-family: var(--font-body);
          font-size: 13px;
          color: var(--fog);
          text-align: center;
          padding: 24px 0;
          margin: 0;
        }
        @media (max-width: 960px) {
          .heatmap-grid {
            grid-template-columns: repeat(3, 1fr);
          }
        }
        @media (max-width: 480px) {
          .heatmap-grid {
            grid-template-columns: repeat(2, 1fr);
          }
          .heatmap-value {
            display: none;
          }
        }
      `}</style>
    </div>
  );
}
