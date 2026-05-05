"""Indicadores técnicos sencillos para visualización."""

from __future__ import annotations

import numpy as np
import pandas as pd


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta.clip(upper=0)).astype(float)
    avg_g = gain.ewm(span=window, adjust=False).mean()
    avg_l = loss.ewm(span=window, adjust=False).mean()
    rs = avg_g / (avg_l + 1e-12)
    rsi_val = 100 - (100 / (1 + rs))
    return rsi_val


def drawdown(close: pd.Series) -> tuple[pd.Series, float]:
    cummax = close.cummax()
    dd = (close / cummax) - 1.0
    return dd, float(dd.min()) if dd.notna().any() else float("nan")
