import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PredictedRange, TrendPoint } from "../types";

interface Props {
  historical: TrendPoint[];
  predictedRange: PredictedRange[];
  loading: boolean;
  error: string | null;
}

interface ChartPoint {
  date: string;
  price: number | null;
  predictedLow: number | null;
  predictedHigh: number | null;
}

function mergeData(
  historical: TrendPoint[],
  predictedRange: PredictedRange[]
): ChartPoint[] {
  const map = new Map<string, ChartPoint>();

  for (const h of historical) {
    map.set(h.date, {
      date: h.date,
      price: h.price_usd,
      predictedLow: null,
      predictedHigh: null,
    });
  }

  for (const p of predictedRange) {
    const existing = map.get(p.date);
    if (existing) {
      existing.predictedLow = p.low;
      existing.predictedHigh = p.high;
    } else {
      map.set(p.date, {
        date: p.date,
        price: null,
        predictedLow: p.low,
        predictedHigh: p.high,
      });
    }
  }

  return Array.from(map.values()).sort(
    (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
  );
}

PriceTrendChart.displayName = "PriceTrendChart";

export default function PriceTrendChart({
  historical,
  predictedRange,
  loading,
  error,
}: Props) {
  if (loading && historical.length === 0) {
    return (
      <div className="trend-chart">
        <div className="trend-header">PRICE TREND</div>
        <p className="trend-empty">Loading...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="trend-chart">
        <div className="trend-header">PRICE TREND</div>
        <p className="trend-empty" style={{ color: "var(--beacon-coral)" }}>
          {error}
        </p>
      </div>
    );
  }

  if (historical.length === 0) {
    return (
      <div className="trend-chart">
        <div className="trend-header">PRICE TREND</div>
        <p className="trend-empty">
          Not enough fare history for this route yet.
        </p>
      </div>
    );
  }

  const data = mergeData(historical, predictedRange);
  const hasPredicted = predictedRange.length > 0;

  return (
    <div className="trend-chart">
      <div className="trend-header">
        PRICE TREND
        {hasPredicted && <span className="trend-badge">+30d predicted</span>}
      </div>

      <ResponsiveContainer width="100%" height={220}>
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 0 }}>
          <defs>
            <linearGradient id="predictedFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--flap-amber)" stopOpacity={0.15} />
              <stop offset="100%" stopColor="var(--flap-amber)" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid
            strokeDasharray="2 2"
            stroke="rgba(139,149,161,0.15)"
            vertical={false}
          />
          <XAxis
            dataKey="date"
            tick={{ fill: "var(--fog)", fontSize: 10, fontFamily: "IBM Plex Mono" }}
            tickFormatter={(v: string) => v.slice(5)}
            axisLine={{ stroke: "rgba(139,149,161,0.2)" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: "var(--fog)", fontSize: 10, fontFamily: "IBM Plex Mono" }}
            tickFormatter={(v: number) => `$${v}`}
            axisLine={false}
            tickLine={false}
            width={48}
          />
          <Tooltip
            contentStyle={{
              background: "var(--board)",
              border: "1px solid rgba(139,149,161,0.3)",
              borderRadius: "var(--border-radius-base)",
              fontSize: 12,
              fontFamily: "IBM Plex Mono",
            }}
            labelStyle={{ color: "var(--flap-amber)" }}
          />
          {hasPredicted && (
            <>
              <Area
                type="monotone"
                dataKey="predictedHigh"
                stroke="var(--flap-amber)"
                strokeWidth={1}
                fill="none"
                dot={false}
                activeDot={false}
              />
              <Area
                type="monotone"
                dataKey="predictedLow"
                stroke="var(--flap-amber)"
                strokeWidth={1}
                fill="url(#predictedFill)"
                dot={false}
                activeDot={false}
              />
            </>
          )}
          <Area
            type="monotone"
            dataKey="price"
            stroke="var(--fog)"
            strokeWidth={2}
            fill="none"
            dot={false}
            activeDot={{ r: 3, fill: "var(--fog)" }}
          />
        </AreaChart>
      </ResponsiveContainer>

      <style>{`
        .trend-chart {
          background: var(--board);
          border-radius: var(--border-radius-base);
          padding: 16px 16px 8px;
          border-bottom: 1px solid rgba(139, 149, 161, 0.2);
        }
        .trend-header {
          font-family: var(--font-display);
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.06em;
          color: var(--fog);
          text-transform: uppercase;
          margin-bottom: 8px;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .trend-badge {
          font-family: var(--font-body);
          font-size: 10px;
          color: var(--flap-amber);
          background: rgba(242, 169, 59, 0.12);
          padding: 2px 6px;
          border-radius: var(--border-radius-base);
        }
        .trend-empty {
          font-family: var(--font-body);
          font-size: 13px;
          color: var(--fog);
          text-align: center;
          padding: 40px 0;
          margin: 0;
        }
      `}</style>
    </div>
  );
}
