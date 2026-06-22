import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import VerdictCard from "../VerdictCard";

describe("VerdictCard", () => {
  it("shows loading state", () => {
    render(<VerdictCard data={null} loading={true} error={null} stale={false} />);
    expect(screen.getByText("Checking fares...")).toBeInTheDocument();
  });

  it("shows error state", () => {
    render(
      <VerdictCard data={null} loading={false} error="API Error" stale={false} />
    );
    expect(screen.getByText("API Error")).toBeInTheDocument();
  });

  it("shows BUY_NOW verdict with confidence", () => {
    render(
      <VerdictCard
        data={{
          route: "SIN-KUL",
          departure_date: "2026-07-15",
          recommendation: "BUY_NOW",
          confidence: 0.82,
          expected_saving_pct: 12,
          cfar_fee_estimate: 45,
          model_version: "v1",
        }}
        loading={false}
        error={null}
        stale={false}
      />
    );
    expect(screen.getByText("82% confident")).toBeInTheDocument();
  });
});
