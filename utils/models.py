"""Tres métodos de predicción sobre precios de cierre."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Literal, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.arima.model import ARIMA


MethodName = Literal["regresión_lineal", "arima", "random_forest"]


@dataclass
class ForecastResult:
    method: MethodName
    history_dates: Sequence[pd.Timestamp]
    history_close: np.ndarray
    forecast_dates: Sequence[pd.Timestamp]
    forecast: np.ndarray
    train_rmse: float | None


def _rmse(actual: np.ndarray, pred: np.ndarray) -> float:
    mask = ~(np.isnan(actual) | np.isnan(pred))
    if mask.sum() == 0:
        return float("nan")
    err = actual[mask] - pred[mask]
    return float(np.sqrt(np.mean(err**2)))


def _daily_future(last_date: pd.Timestamp, steps: int) -> List[pd.Timestamp]:
    """Velas diarias BTC: siguiente día calendario (24/7)."""
    base = pd.Timestamp(last_date).normalize()
    return [base + pd.Timedelta(days=i + 1) for i in range(steps)]


def predict_linear_regression(
    df: pd.DataFrame,
    train_days: int,
    horizon: int,
) -> ForecastResult:
    use = df.tail(train_days).copy()
    t = np.arange(len(use)).reshape(-1, 1).astype(float)
    y = use["close"].values.astype(float)
    model = LinearRegression()
    model.fit(t, y)
    fitted = model.predict(t)
    next_idx = np.arange(len(use), len(use) + horizon).reshape(-1, 1).astype(float)
    fc = model.predict(next_idx)

    fd = _daily_future(use["date"].iloc[-1], horizon)
    return ForecastResult(
        method="regresión_lineal",
        history_dates=use["date"].tolist(),
        history_close=y,
        forecast_dates=fd,
        forecast=fc,
        train_rmse=_rmse(y, fitted),
    )


def predict_arima(
    df: pd.DataFrame,
    train_days: int,
    horizon: int,
    order: Tuple[int, int, int] = (2, 1, 2),
) -> ForecastResult:
    use = df.tail(train_days).copy()
    y = use["close"].values.astype(float)
    try:
        fit = ARIMA(y, order=order).fit()
        fitted = fit.fittedvalues
        fc = fit.forecast(steps=horizon)
    except Exception:
        order2 = (1, 1, 1)
        fit = ARIMA(y, order=order2).fit()
        fitted = fit.fittedvalues
        fc = fit.forecast(steps=horizon)

    fd = _daily_future(use["date"].iloc[-1], horizon)
    return ForecastResult(
        method="arima",
        history_dates=use["date"].tolist(),
        history_close=y,
        forecast_dates=fd,
        forecast=np.asarray(fc, dtype=float).ravel(),
        train_rmse=_rmse(y[1:], fitted[1:]) if len(y) > 1 else None,
    )


def predict_random_forest(
    df: pd.DataFrame,
    train_days: int,
    horizon: int,
    lags: int = 10,
) -> ForecastResult:
    use = df.tail(train_days + lags + 5).copy()
    close = use["close"].values.astype(float)
    if len(close) < lags + horizon + 20:
        use = df.copy()
        close = use["close"].values.astype(float)

    X: List[List[float]] = []
    y: List[float] = []
    for i in range(lags, len(close)):
        X.append(close[i - lags : i].tolist())
        y.append(close[i])

    Xa = np.asarray(X, dtype=float)
    ya = np.asarray(y, dtype=float)
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(Xa, ya)
    fitted = model.predict(Xa)

    walk = close[-lags:].copy().tolist()
    preds: List[float] = []
    for _ in range(horizon):
        nxt = float(model.predict(np.asarray([walk[-lags:]], dtype=float))[0])
        preds.append(nxt)
        walk.append(nxt)

    hist_slice = use.iloc[-train_days:]
    fd = _daily_future(hist_slice["date"].iloc[-1], horizon)
    return ForecastResult(
        method="random_forest",
        history_dates=hist_slice["date"].tolist(),
        history_close=hist_slice["close"].values.astype(float),
        forecast_dates=fd,
        forecast=np.asarray(preds, dtype=float),
        train_rmse=_rmse(ya, fitted),
    )


def backtest_last_n(
    df: pd.DataFrame,
    method: MethodName,
    train_days: int,
    test_days: int,
) -> Tuple[float, float]:
    """RMSE y MAPE en última ventana: entrena solo con train, compara contra test."""

    subset = df.tail(train_days + test_days).reset_index(drop=True)
    train_only = subset.iloc[:train_days].copy()
    test = subset.iloc[train_days : train_days + test_days]
    horizon = len(test)

    if method == "regresión_lineal":
        res = predict_linear_regression(
            train_only, train_days=len(train_only), horizon=horizon
        )
        actual = test["close"].values.astype(float)
        pred = res.forecast[:horizon]
    elif method == "arima":
        res = predict_arima(train_only, train_days=len(train_only), horizon=horizon)
        actual = test["close"].values.astype(float)
        pred = res.forecast[:horizon]
    else:
        res = predict_random_forest(
            train_only, train_days=len(train_only), horizon=horizon
        )
        actual = test["close"].values.astype(float)
        pred = res.forecast[:horizon]

    err = actual - pred
    rmse = float(np.sqrt(np.mean(err**2)))
    denom = np.where(np.abs(actual) < 1e-12, np.nan, np.abs(actual))
    mape = float(np.nanmean(np.abs(err) / denom)) * 100
    return rmse, mape
