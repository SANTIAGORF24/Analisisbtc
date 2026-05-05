"""Lógica compartida REST + MCP."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd

from utils.data import load_price_data
from utils.models import MethodName, predict_arima, predict_linear_regression, predict_random_forest
from utils.public_urls import PUBLIC_BASE_URL_FALLBACK


def production_base_url_default() -> str:
    import os

    return (
        os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
        or PUBLIC_BASE_URL_FALLBACK
    )


ROOT = Path(__file__).resolve().parent.parent

PredictMethodAPI = Literal["linear", "arima", "random_forest"]

METHOD_MAP: dict[PredictMethodAPI, MethodName] = {
    "linear": "regresión_lineal",
    "arima": "arima",
    "random_forest": "random_forest",
}

API_VERSION = "v1"


@lru_cache(maxsize=1)
def cached_df():
    return load_price_data(ROOT)[0]


def get_dataframe():
    """DataFrame cargado para API/MCP."""

    try:
        return cached_df()
    except FileNotFoundError as err:
        raise RuntimeError(str(err)) from err


def run_predict_payload(
    method: PredictMethodAPI,
    train_days: int,
    horizon: int,
) -> dict:
    """Construye respuesta igual que PredictResponse (dict JSON-serializable)."""

    df = get_dataframe()
    if train_days > len(df):
        raise ValueError("train_days mayor que datos disponibles.")
    internal = METHOD_MAP[method]
    if internal == "regresión_lineal":
        res = predict_linear_regression(df, train_days, horizon)
    elif internal == "arima":
        res = predict_arima(df, train_days, horizon)
    else:
        res = predict_random_forest(df, train_days, horizon)

    hist_last = list(res.history_dates)[-1]
    forecast = []
    for d, v in zip(res.forecast_dates, res.forecast):
        forecast.append(
            {"date": str(pd.Timestamp(d).date()), "predicted_close_usd": float(v)}
        )

    tr = float(res.train_rmse) if res.train_rmse is not None else None
    if tr is not None and (math.isnan(tr) or math.isinf(tr)):
        tr = None

    return {
        "api_version": API_VERSION,
        "source_method": method,
        "internal_method": internal,
        "train_days": train_days,
        "horizon": horizon,
        "dataset_rows_available": len(df),
        "train_rmse": tr,
        "last_train_date": str(pd.Timestamp(hist_last).date()),
        "forecast": forecast,
    }


def dataset_summary_payload() -> dict:
    df = get_dataframe()
    return {
        "status": "ok",
        "dataset_rows": len(df),
        "first_date": str(df["date"].iloc[0].date()),
        "last_date": str(df["date"].iloc[-1].date()),
    }


def methods_payload() -> dict:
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
