import { useState } from "react";
import type { SearchParams } from "../types";

interface Props {
  onSearch: (params: SearchParams) => void;
  loading: boolean;
  initialRoute?: string;
}

RouteSearchBar.displayName = "RouteSearchBar";

export default function RouteSearchBar({ onSearch, loading, initialRoute }: Props) {
  const [origin, setOrigin] = useState(() => initialRoute?.split("-")[0] || "");
  const [destination, setDestination] = useState(
    () => initialRoute?.split("-")[1] || ""
  );
  const [departureDate, setDepartureDate] = useState("");
  const [currentFare, setCurrentFare] = useState("");

  const iataRegex = /^[A-Z]{3}$/;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const originClean = origin.toUpperCase().trim();
    const destClean = destination.toUpperCase().trim();
    if (!iataRegex.test(originClean) || !iataRegex.test(destClean) || !departureDate) return;
    onSearch({
      origin: originClean,
      destination: destClean,
      departureDate,
      currentFare: currentFare ? Number(currentFare) : undefined,
    });
  };

  const today = new Date().toISOString().split("T")[0];

  return (
    <form className="route-search-bar" onSubmit={handleSubmit} role="search">
      <span className="search-label">FARECAST APAC</span>
      <div className="search-inputs">
        <input
          type="text"
          className="search-input"
          placeholder="SIN"
          maxLength={3}
          value={origin}
          onChange={(e) => setOrigin(e.target.value.toUpperCase())}
          aria-label="Origin airport code"
        />
        <span className="search-arrow">→</span>
        <input
          type="text"
          className="search-input"
          placeholder="SYD"
          maxLength={3}
          value={destination}
          onChange={(e) => setDestination(e.target.value.toUpperCase())}
          aria-label="Destination airport code"
        />
        <input
          type="date"
          className="search-input search-date"
          value={departureDate}
          min={today}
          onChange={(e) => setDepartureDate(e.target.value)}
          aria-label="Departure date"
        />
        <input
          type="number"
          className="search-input search-fare"
          placeholder="Fare $"
          value={currentFare}
          min={0}
          onChange={(e) => setCurrentFare(e.target.value)}
          aria-label="Current fare in USD"
        />
        <button
          type="submit"
          className="search-submit"
          disabled={loading || !origin || !destination || !departureDate}
        >
          {loading ? "..." : "Check fare"}
        </button>
        {(origin || destination || departureDate) && (
          <button
            type="button"
            className="search-clear"
            onClick={() => {
              setOrigin("");
              setDestination("");
              setDepartureDate("");
              setCurrentFare("");
            }}
            aria-label="Clear search"
          >
            ✕
          </button>
        )}
      </div>

      <style>{`
        .route-search-bar {
          display: flex;
          align-items: center;
          gap: 16px;
          padding: 16px 24px;
          background: var(--board);
          border-radius: var(--border-radius-base);
          border-bottom: 1px solid rgba(139, 149, 161, 0.2);
          flex-wrap: wrap;
        }
        .search-label {
          font-family: var(--font-display);
          font-size: 14px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          color: var(--flap-amber);
          white-space: nowrap;
        }
        .search-inputs {
          display: flex;
          align-items: center;
          gap: 8px;
          flex-wrap: wrap;
          flex: 1;
        }
        .search-input {
          background: var(--tarmac);
          border: 1px solid rgba(139, 149, 161, 0.3);
          border-radius: var(--border-radius-base);
          padding: 8px 12px;
          font-family: var(--font-display);
          font-size: 14px;
          color: white;
          outline: none;
          width: 64px;
          text-transform: uppercase;
        }
        .search-input:focus {
          border-color: var(--flap-amber);
          box-shadow: 0 0 0 2px var(--flap-amber);
        }
        .search-date {
          width: 140px;
          text-transform: none;
        }
        .search-fare {
          width: 80px;
          text-transform: none;
        }
        .search-arrow {
          color: var(--fog);
          font-family: var(--font-body);
          font-size: 16px;
        }
        .search-submit {
          background: var(--flap-amber);
          color: var(--tarmac);
          border: none;
          border-radius: var(--border-radius-base);
          padding: 8px 20px;
          font-family: var(--font-display);
          font-size: 13px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          cursor: pointer;
          transition: opacity 120ms ease;
        }
        .search-submit:hover:not(:disabled) {
          opacity: 0.85;
        }
        .search-submit:disabled {
          opacity: 0.4;
          cursor: not-allowed;
        }
        .search-clear {
          background: transparent;
          border: 1px solid rgba(139, 149, 161, 0.3);
          border-radius: var(--border-radius-base);
          color: var(--fog);
          padding: 8px 12px;
          cursor: pointer;
          font-size: 14px;
          transition: color 120ms ease, border-color 120ms ease;
        }
        .search-clear:hover {
          color: white;
          border-color: var(--fog);
        }
        .search-clear:focus-visible {
          outline: 2px solid var(--flap-amber);
          outline-offset: 2px;
        }
        .search-submit:focus-visible {
          outline: 2px solid var(--flap-amber);
          outline-offset: 2px;
        }
        @media (max-width: 960px) {
          .route-search-bar {
            flex-direction: column;
            align-items: stretch;
          }
          .search-inputs {
            justify-content: stretch;
          }
          .search-input {
            flex: 1;
          }
        }
      `}</style>
    </form>
  );
}
