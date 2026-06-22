from __future__ import annotations

import logging
import os
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("farecast-api")
from google.cloud import bigquery
from pydantic import BaseModel

from api.cache import get as cache_get
from api.cache import set as cache_set
from api.cfar_table import cfar_risk_multiplier
from api.constants import (
    BQ_DATASET,
    CONFIDENCE_THRESHOLD,
    PREDICTION_FRESHNESS_HOURS,
)
from api.recommendation import map_to_recommendation

app = FastAPI(title="farecast-apac API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_project() -> str:
    project = os.environ.get("GCP_PROJECT") or os.environ.get("DBT_GCP_PROJECT") or ""
    if not project:
        logger.warning("GCP_PROJECT environment variable not set")
    return project


def _bq() -> bigquery.Client:
    project = _get_project()
    if not project:
        raise HTTPException(status_code=500, detail="GCP_PROJECT not configured")
    logger.debug("Initializing BigQuery client for project %s", project)
    return bigquery.Client(project=project)


# ---------------------------------------------------------------------------
# Response models (SPEC.md §7)
# ---------------------------------------------------------------------------


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class RecommendationResponse(BaseModel):
    route: str
    departure_date: str
    recommendation: str
    confidence: float
    expected_saving_pct: int
    cfar_fee_estimate: int
    model_version: str


class HeatmapRoute(BaseModel):
    route: str
    volatility_30d: float


class HeatmapResponse(BaseModel):
    routes: list[HeatmapRoute]


class TrendPoint(BaseModel):
    date: str
    price_usd: float


class PredictedRange(BaseModel):
    date: str
    low: float
    high: float


class TrendResponse(BaseModel):
    route: str
    historical: list[TrendPoint]
    predicted_range: list[PredictedRange]


class HealthResponse(BaseModel):
    status: str
    predictions_freshness: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _check_freshness(client: bigquery.Client) -> str | None:
    cache_key = "predictions_freshness"
    cached = cache_get(cache_key)
    if cached:
        return cached

    sql = (
        "SELECT MAX(prediction_date) as latest "
        f"FROM `{client.project}.{BQ_DATASET}.bqml_predictions`"
    )
    for row in client.query(sql).result():
        latest: date | None = row.latest
        if latest is None:
            return None
        age_hours = (datetime.now(timezone.utc).date() - latest).days * 24
        if age_hours > PREDICTION_FRESHNESS_HOURS:
            return None
        iso = latest.isoformat()
        cache_set(cache_key, iso)
        return iso
    return None


def _get_volatility(client: bigquery.Client, route: str) -> float | None:
    sql = (
        "SELECT volatility_30d "
        f"FROM `{client.project}.{BQ_DATASET}.route_volatility_30d` "
        "WHERE route = @route"
    )
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("route", "STRING", route)]
    )
    for row in client.query(sql, job_config=job_config).result():
        return row.volatility_30d
    return None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health():
    client = _bq()
    freshness = _check_freshness(client)
    if freshness is None:
        return HealthResponse(status="degraded", predictions_freshness="")
    return HealthResponse(status="ok", predictions_freshness=freshness)


@app.get(
    "/v1/recommendation",
    response_model=RecommendationResponse,
    responses={404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def get_recommendation(
    origin: str = Query(min_length=3, max_length=3),
    destination: str = Query(min_length=3, max_length=3),
    departure_date: str = Query(),
    current_fare: float | None = Query(default=None),
):
    route = f"{origin.upper()}-{destination.upper()}"

    try:
        dep_date = date.fromisoformat(departure_date)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid date format (use YYYY-MM-DD)")

    client = _bq()

    freshness = _check_freshness(client)
    if freshness is None:
        logger.warning("Predictions stale or unavailable for route=%s", route)
        raise HTTPException(
            status_code=503,
            detail={
                "error": {
                    "code": "PREDICTIONS_STALE",
                    "message": "Prediction data is stale or unavailable",
                }
            },
        )

    cache_key = f"recommendation:{route}:{departure_date}"
    cached = cache_get(cache_key)
    if cached:
        return cached

    sql = (
        "SELECT predicted_class, confidence, model_version, prediction_date "
        f"FROM `{client.project}.{BQ_DATASET}.bqml_predictions` "
        "WHERE route = @route AND departure_date = @departure_date "
        "ORDER BY confidence DESC LIMIT 1"
    )
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("route", "STRING", route),
            bigquery.ScalarQueryParameter("departure_date", "DATE", departure_date),
        ]
    )
    rows = list(client.query(sql, job_config=job_config).result())

    if not rows:
        logger.info("No predictions for route=%s date=%s", route, departure_date)
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "ROUTE_NOT_FOUND",
                    "message": f"No predictions found for route {route} on {departure_date}",
                }
            },
        )

    row = rows[0]
    predicted_class: str = row.predicted_class
    confidence: float = float(row.confidence)
    model_version: str = row.model_version

    recommendation = map_to_recommendation(predicted_class, confidence)

    dtd = (dep_date - date.today()).days
    multiplier = cfar_risk_multiplier(confidence, max(dtd, 1))

    fare = current_fare or 300
    cfar_fee = round(fare * multiplier)

    vol = _get_volatility(client, route)
    if recommendation == "WAIT" and vol:
        expected_saving = min(round(vol * 100 * 0.8), 25)
    else:
        expected_saving = 0

    result = RecommendationResponse(
        route=route,
        departure_date=departure_date,
        recommendation=recommendation,
        confidence=round(confidence, 2),
        expected_saving_pct=expected_saving,
        cfar_fee_estimate=cfar_fee,
        model_version=model_version,
    )

    cache_set(cache_key, result)
    return result


@app.get(
    "/v1/routes/heatmap",
    response_model=HeatmapResponse,
)
def get_heatmap():
    client = _bq()
    cache_key = "heatmap"
    cached = cache_get(cache_key)
    if cached:
        return cached

    sql = (
        "SELECT route, volatility_30d "
        f"FROM `{client.project}.{BQ_DATASET}.route_volatility_30d` "
        "ORDER BY volatility_30d DESC"
    )
    routes = []
    for row in client.query(sql).result():
        routes.append(HeatmapRoute(route=row.route, volatility_30d=round(float(row.volatility_30d), 4)))

    result = HeatmapResponse(routes=routes)
    cache_set(cache_key, result)
    return result


@app.get(
    "/v1/routes/{route}/trend",
    response_model=TrendResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_trend(route: str):
    client = _bq()
    cache_key = f"trend:{route}"
    cached = cache_get(cache_key)
    if cached:
        return cached

    hist_sql = (
        "SELECT date, price_usd "
        f"FROM `{client.project}.{BQ_DATASET}.route_price_history` "
        "WHERE route = @route ORDER BY date"
    )
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("route", "STRING", route)]
    )
    hist_rows = list(client.query(hist_sql, job_config=job_config).result())

    if not hist_rows:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "ROUTE_NOT_FOUND",
                    "message": f"No historical data found for route {route}",
                }
            },
        )

    historical = [
        TrendPoint(date=row.date.isoformat(), price_usd=round(float(row.price_usd), 2))
        for row in hist_rows
    ]

    vol = _get_volatility(client, route) or 0.05
    latest_price = hist_rows[-1].price_usd

    pred_sql = (
        "SELECT departure_date, predicted_class, confidence "
        f"FROM `{client.project}.{BQ_DATASET}.bqml_predictions` "
        "WHERE route = @route ORDER BY departure_date"
    )
    pred_rows = list(client.query(pred_sql, job_config=job_config).result())

    predicted_range = []
    for row in pred_rows:
        half_band = float(latest_price) * vol
        predicted_range.append(
            PredictedRange(
                date=row.departure_date.isoformat(),
                low=round(float(latest_price) - half_band, 2),
                high=round(float(latest_price) + half_band, 2),
            )
        )

    result = TrendResponse(route=route, historical=historical, predicted_range=predicted_range)
    cache_set(cache_key, result)
    return result
