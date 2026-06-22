import type { RecommendationResponse } from "../types";

interface Props {
  data: RecommendationResponse | null;
  loading: boolean;
}

CFARFeeCalculator.displayName = "CFARFeeCalculator";

export default function CFARFeeCalculator({ data, loading }: Props) {
  if (loading && !data) {
    return (
      <div className="cfar-card">
        <div className="cfar-perf-edge" />
        <p className="cfar-loading">Loading CFAR estimate...</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="cfar-card">
        <div className="cfar-perf-edge" />
        <p className="cfar-empty">
          Search a route to see your Cancel for Any Reason estimate.
        </p>
      </div>
    );
  }

  const fee = data.cfar_fee_estimate;
  const savingPct = data.expected_saving_pct || 0;

  return (
    <div className="cfar-card">
      <div className="cfar-perf-edge" />

      <div className="cfar-content">
        <div className="cfar-icon">✄</div>
        <div className="cfar-body">
          <p className="cfar-headline">
            Add Cancel for Any Reason —{" "}
            <span className="cfar-fee">${fee}</span>
          </p>
          <p className="cfar-detail">
            Covers up to {savingPct}% of fare · One-time payment · No questions
            asked
          </p>
        </div>
        <button className="cfar-cta" aria-label={`Add CFAR for $${fee}`}>
          Add ${fee}
        </button>
      </div>

      <style>{`
        .cfar-card {
          background: var(--board);
          border-radius: var(--border-radius-base);
          position: relative;
          margin-top: 4px;
        }
        .cfar-perf-edge {
          height: 12px;
          background: repeating-linear-gradient(
            90deg,
            var(--tarmac) 0px,
            var(--tarmac) 6px,
            transparent 6px,
            transparent 10px
          );
          opacity: 0.5;
        }
        .cfar-content {
          padding: 16px 24px;
          display: flex;
          align-items: center;
          gap: 16px;
        }
        .cfar-icon {
          font-size: 20px;
          color: var(--fog);
          opacity: 0.5;
          transform: rotate(-90deg);
        }
        .cfar-body {
          flex: 1;
        }
        .cfar-headline {
          font-family: var(--font-display);
          font-size: 14px;
          font-weight: 500;
          color: white;
          margin: 0;
          text-transform: uppercase;
          letter-spacing: 0.03em;
        }
        .cfar-fee {
          color: var(--flap-amber);
          font-weight: 700;
        }
        .cfar-detail {
          font-family: var(--font-body);
          font-size: 12px;
          color: var(--fog);
          margin: 4px 0 0;
        }
        .cfar-cta {
          background: transparent;
          border: 1px solid var(--flap-amber);
          color: var(--flap-amber);
          border-radius: var(--border-radius-base);
          padding: 8px 16px;
          font-family: var(--font-display);
          font-size: 12px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          cursor: pointer;
          white-space: nowrap;
          transition: background-color 120ms ease, color 120ms ease;
        }
        .cfar-cta:hover {
          background: var(--flap-amber);
          color: var(--tarmac);
        }
        .cfar-cta:focus-visible {
          outline: 2px solid var(--flap-amber);
          outline-offset: 2px;
        }
        .cfar-loading,
        .cfar-empty {
          font-family: var(--font-body);
          font-size: 13px;
          color: var(--fog);
          text-align: center;
          padding: 24px;
          margin: 0;
        }
        @media (max-width: 960px) {
          .cfar-content {
            flex-direction: column;
            text-align: center;
          }
        }
      `}</style>
    </div>
  );
}
