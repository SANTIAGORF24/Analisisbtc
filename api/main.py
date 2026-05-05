"""API HTTP de predicciones BTC (regresión lineal, ARIMA, Random Forest)."""

from __future__ import annotations

import math
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from utils.data import load_price_data
from utils.models import MethodName, predict_arima, predict_linear_regression, predict_random_forest

API_VERSION = "v1"
ROOT = Path(__file__).resolve().parent.parent

PredictMethodAPI = Literal["linear", "arima", "random_forest"]

METHOD_MAP: dict[PredictMethodAPI, MethodName] = {
    "linear": "regresión_lineal",
    "arima": "arima",
    "random_forest": "random_forest",
}


@lru_cache(maxsize=1)
def _load_df_once():
    return load_price_data(ROOT)[0]


def get_dataframe():
    try:
        return _load_df_once()
    except FileNotFoundError as err:
        raise HTTPException(status_code=503, detail=str(err)) from err


def optional_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected = os.getenv("BTC_API_KEY", "").strip()
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="Header X-API-Key incorrecto.")


class PredictBody(BaseModel):
    method: PredictMethodAPI = Field(..., description="linear | arima | random_forest")
    train_days: int = Field(ge=60, le=3650, default=730)
    horizon: int = Field(ge=1, le=120, default=14)


class ForecastPoint(BaseModel):
    date: str
    predicted_close_usd: float


class PredictResponse(BaseModel):
    api_version: str
    source_method: PredictMethodAPI
    internal_method: MethodName
    train_days: int
    horizon: int
    dataset_rows_available: int
    train_rmse: float | None
    last_train_date: str
    forecast: list[ForecastPoint]


app = FastAPI(
    title="BTC Analytics Prediction API",
    description="Predicciones de cierre usando los mismos modelos que la app Streamlit.",
    version="1.1.0",
    docs_url=f"/api/{API_VERSION}/docs",
    openapi_url=f"/api/{API_VERSION}/openapi.json",
    redoc_url=f"/api/{API_VERSION}/redoc",
)


_origins_raw = os.getenv("CORS_ALLOW_ORIGINS", "*").strip()
_origins = ["*"] if _origins_raw == "*" else [o.strip() for o in _origins_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_public():
    return {"status": "ok", "service": "btc-analytics"}


@app.get(f"/api/{API_VERSION}/health")
def api_health(_: None = Depends(optional_api_key)):
    df = get_dataframe()
    return {
        "status": "ok",
        "dataset_rows": len(df),
        "first_date": str(df["date"].iloc[0].date()),
        "last_date": str(df["date"].iloc[-1].date()),
    }


@app.get(f"/api/{API_VERSION}/methods")
def methods(_: None = Depends(optional_api_key)):
    return {
        "methods": [
            {
                "id": "linear",
                "description": "Regresión lineal sobre índice temporal en ventana.",
            },
            {"id": "arima", "description": "ARIMA sobre serie de cierres."},
            {
                "id": "random_forest",
                "description": "Random Forest con rezagos y predicción recursiva.",
            },
        ]
    }


def _predict(body: PredictBody) -> PredictResponse:
    df = get_dataframe()
    if body.train_days > len(df):
        raise HTTPException(400, "train_days mayor que datos disponibles.")

    internal = METHOD_MAP[body.method]
    try:
        if internal == "regresión_lineal":
            res = predict_linear_regression(df, body.train_days, body.horizon)
        elif internal == "arima":
            res = predict_arima(df, body.train_days, body.horizon)
        else:
            res = predict_random_forest(df, body.train_days, body.horizon)
    except Exception as exc:
        raise HTTPException(500, f"Error interno modelo: {exc}") from exc

    hist_last = list(res.history_dates)[-1]

    pts: list[ForecastPoint] = []
    for d, v in zip(res.forecast_dates, res.forecast):
        pts.append(
            ForecastPoint(
                date=str(pd.Timestamp(d).date()),
                predicted_close_usd=float(v),
            )
        )

    tr = float(res.train_rmse) if res.train_rmse is not None else None
    if tr is not None and (math.isnan(tr) or math.isinf(tr)):
        tr = None

    return PredictResponse(
        api_version=API_VERSION,
        source_method=body.method,
        internal_method=internal,
        train_days=body.train_days,
        horizon=body.horizon,
        dataset_rows_available=len(df),
        train_rmse=tr,
        last_train_date=str(pd.Timestamp(hist_last).date()),
        forecast=pts,
    )


@app.post(f"/api/{API_VERSION}/predict", response_model=PredictResponse)
def predict_endpoint(body: PredictBody, _: None = Depends(optional_api_key)):
    return _predict(body)
