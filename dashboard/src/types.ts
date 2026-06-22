export interface RecommendationResponse {
  route: string;
  departure_date: string;
  recommendation: "BUY_NOW" | "WAIT" | "WATCH";
  confidence: number;
  expected_saving_pct: number;
  cfar_fee_estimate: number;
  model_version: string;
}

export interface HeatmapRoute {
  route: string;
  volatility_30d: number;
}

export interface HeatmapResponse {
  routes: HeatmapRoute[];
}

export interface TrendPoint {
  date: string;
  price_usd: number;
}

export interface PredictedRange {
  date: string;
  low: number;
  high: number;
}

export interface TrendResponse {
  route: string;
  historical: TrendPoint[];
  predicted_range: PredictedRange[];
}

export interface SearchParams {
  origin: string;
  destination: string;
  departureDate: string;
  currentFare?: number;
}

export type Verdict = "BUY_NOW" | "WAIT" | "WATCH";

export type AsyncState<T> =
  | { status: "idle"; data: null; error: null }
  | { status: "loading"; data: null; error: null }
  | { status: "success"; data: T; error: null }
  | { status: "error"; data: null; error: string };
