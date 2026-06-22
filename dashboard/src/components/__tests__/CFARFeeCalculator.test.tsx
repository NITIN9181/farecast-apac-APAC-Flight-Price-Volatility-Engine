import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import CFARFeeCalculator from "../CFARFeeCalculator";

describe("CFARFeeCalculator", () => {
  it("shows loading state", () => {
    render(<CFARFeeCalculator data={null} loading={true} />);
    expect(screen.getByText("Loading CFAR estimate...")).toBeInTheDocument();
  });

  it("shows empty state when no data", () => {
    render(<CFARFeeCalculator data={null} loading={false} />);
    expect(
      screen.getByText("Search a route to see CFAR estimate")
    ).toBeInTheDocument();
  });

  it("displays CFAR fee from recommendation data", () => {
    render(
      <CFARFeeCalculator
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
      />
    );
    expect(screen.getByText("$45")).toBeInTheDocument();
  });
});
