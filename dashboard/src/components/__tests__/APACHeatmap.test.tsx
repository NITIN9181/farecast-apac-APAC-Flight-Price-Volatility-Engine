import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import APACHeatmap from "../APACHeatmap";

describe("APACHeatmap", () => {
  it("shows loading state", () => {
    render(
      <APACHeatmap routes={[]} loading={true} error={null} onRouteClick={vi.fn()} />
    );
    expect(screen.getByText("Loading...")).toBeInTheDocument();
  });

  it("shows error state", () => {
    render(
      <APACHeatmap
        routes={[]}
        loading={false}
        error="Failed to load"
        onRouteClick={vi.fn()}
      />
    );
    expect(screen.getByText("Failed to load")).toBeInTheDocument();
  });

  it("renders route tiles", () => {
    render(
      <APACHeatmap
        routes={[{ route: "SIN-KUL", volatility_30d: 0.15 }]}
        loading={false}
        error={null}
        onRouteClick={vi.fn()}
      />
    );
    expect(screen.getByText("SIN-KUL")).toBeInTheDocument();
    expect(screen.getByText("15.0%")).toBeInTheDocument();
  });
});
