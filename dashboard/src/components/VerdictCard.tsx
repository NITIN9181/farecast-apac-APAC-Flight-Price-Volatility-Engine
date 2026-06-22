import { useEffect, useRef, useState } from "react";
import type { RecommendationResponse } from "../types";

type Verdict = "BUY_NOW" | "WAIT" | "WATCH";

interface Props {
  data: RecommendationResponse | null;
  loading: boolean;
  error: string | null;
  stale: boolean;
}

const VERDICT_COLORS: Record<Verdict, string> = {
  BUY_NOW: "var(--beacon-coral)",
  WAIT: "var(--runway-teal)",
  WATCH: "var(--fog)",
};

VerdictCard.displayName = "VerdictCard";

function cycleVerdict(
  target: Verdict,
  onChar: (char: string) => void,
  onDone: () => void
) {
  const chars = target === "BUY_NOW" ? "BN" : target === "WAIT" ? "WT" : "WH";
  const steps = 6;
  let i = 0;
  const interval = setInterval(() => {
    if (i < steps - 1) {
      onChar(chars[i % 2]);
      i++;
    } else {
      clearInterval(interval);
      onDone();
    }
  }, 100);
}

export default function VerdictCard({ data, loading, error, stale }: Props) {
  const [displayVerdict, setDisplayVerdict] = useState<Verdict | null>(null);
  const [flapChar, setFlapChar] = useState<string | null>(null);
  const [animating, setAnimating] = useState(false);
  const prevRecommendation = useRef<string | null>(null);

  useEffect(() => {
    if (data && data.recommendation !== prevRecommendation.current) {
      prevRecommendation.current = data.recommendation;
      const target = data.recommendation as Verdict;

      const prefersReduced = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
      ).matches;

      if (prefersReduced) {
        setDisplayVerdict(target);
        return;
      }

      setAnimating(true);
      cycleVerdict(
        target,
        (char) => setFlapChar(char),
        () => {
          setDisplayVerdict(target);
          setFlapChar(null);
          setAnimating(false);
        }
      );
    }
  }, [data]);

  const verdict = displayVerdict || (data?.recommendation as Verdict) || null;
  const color = verdict ? VERDICT_COLORS[verdict] : "var(--flap-amber)";

  return (
    <div
      className="verdict-card"
      role="region"
      aria-live="polite"
      aria-label="Price recommendation"
    >
      {loading && !data && (
        <div className="verdict-loading">
          <span className="flap-char" aria-hidden="true">
            —
          </span>
          <p className="verdict-sub">Checking fares...</p>
        </div>
      )}

      {error && (
        <p className="verdict-error" role="alert">
          {error}
        </p>
      )}

      {verdict && !loading && (
        <>
          <div className="verdict-row">
            <span
              className="verdict-word"
              style={{ color }}
            >
              {animating && flapChar ? (
                <span className="flap-char">{flapChar}</span>
              ) : (
                verdict.replace("_", " ")
              )}
            </span>
          </div>

          {data && (
            <>
              <div
                className="confidence-meter"
                role="meter"
                aria-valuenow={Math.round(data.confidence * 100)}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={`${Math.round(data.confidence * 100)}% confidence`}
              >
                {Array.from({ length: 10 }).map((_, i) => (
                  <span
                    key={i}
                    className="confidence-flap"
                    style={{
                      backgroundColor:
                        i / 10 < data.confidence
                          ? color
                          : "var(--fog)",
                      opacity: i / 10 < data.confidence ? 1 : 0.2,
                    }}
                  />
                ))}
              </div>

              <div className="verdict-details">
                <span className="verdict-detail-text">
                  {Math.round(data.confidence * 100)}% confidence
                </span>
                {data.expected_saving_pct > 0 && (
                  <span className="verdict-detail-text">
                    Save ~{data.expected_saving_pct}%
                  </span>
                )}
                <span className="verdict-detail-text">
                  CFAR fee est. ${data.cfar_fee_estimate}
                </span>
              </div>

              {data.confidence < 0.65 && (
                <p className="low-confidence-note">
                  Not enough signal yet on this route — check back closer to
                  departure.
                </p>
              )}
            </>
          )}

          {stale && (
            <p className="stale-note">
              Data from an earlier snapshot — still useful, but check fresh
              sources before booking.
            </p>
          )}
        </>
      )}

      <style>{`
        .verdict-card {
          background: var(--board);
          border-radius: var(--border-radius-base);
          padding: 24px;
          border-bottom: 1px solid rgba(139, 149, 161, 0.2);
        }
        .verdict-loading {
          text-align: center;
        }
        .flap-char {
          font-family: var(--font-display);
          font-size: 48px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          color: var(--flap-amber);
        }
        .verdict-sub {
          font-family: var(--font-body);
          font-size: 14px;
          color: var(--fog);
          margin: 8px 0 0;
        }
        .verdict-error {
          font-family: var(--font-body);
          font-size: 14px;
          color: var(--beacon-coral);
          margin: 0;
        }
        .verdict-row {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 16px;
          margin-bottom: 16px;
        }
        .verdict-word {
          font-family: var(--font-display);
          font-size: 32px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          transition: color 120ms ease;
        }
        .confidence-meter {
          display: flex;
          gap: 4px;
          justify-content: center;
          margin-bottom: 16px;
        }
        .confidence-flap {
          width: 16px;
          height: 4px;
          border-radius: var(--border-radius-base);
          transition: background-color 120ms ease;
        }
        .verdict-details {
          display: flex;
          gap: 16px;
          justify-content: center;
          flex-wrap: wrap;
          margin-bottom: 8px;
        }
        .verdict-detail-text {
          font-family: var(--font-display);
          font-size: 13px;
          color: var(--fog);
          text-transform: uppercase;
          letter-spacing: 0.03em;
        }
        .low-confidence-note {
          font-family: var(--font-body);
          font-size: 13px;
          color: var(--fog);
          text-align: center;
          margin: 12px 0 0;
          max-width: 360px;
          margin-left: auto;
          margin-right: auto;
        }
        .stale-note {
          font-family: var(--font-body);
          font-size: 12px;
          color: var(--fog);
          text-align: center;
          margin: 8px 0 0;
        }
        @media (max-width: 960px) {
          .verdict-word {
            font-size: 22px;
          }
          .flap-char {
            font-size: 36px;
          }
        }
        @media (prefers-reduced-motion: reduce) {
          .verdict-word {
            transition: none;
          }
        }
      `}</style>
    </div>
  );
}
