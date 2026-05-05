"""Carga de datos BTC desde CSV limpio (o Excel si existe en la carpeta)."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {"open", "high", "low", "close", "volume"}

COL_ALIASES = {
    "open_time": "date",
    "fecha": "date",
}


def discover_data_file(root: Path) -> Path | None:
    csvs = sorted(root.glob("BTC*.csv"))
    if csvs:
        return csvs[0]
    xlsx = sorted(root.glob("*.xlsx")) + sorted(root.glob("*.xls"))
    if xlsx:
        return xlsx[0]
    return None


def load_price_data(project_root: Path) -> Tuple[pd.DataFrame, Path]:
    path = discover_data_file(project_root)
    if path is None:
        raise FileNotFoundError(
            "No se encontró BTC*.csv ni .xlsx en la carpeta del proyecto."
        )
    if path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    for raw, canon in COL_ALIASES.items():
        if raw in df.columns and canon not in df.columns:
            df = df.rename(columns={raw: canon})

    if "date" not in df.columns:
        for c in ["open_time", "time"]:
            if c in df.columns:
                df = df.rename(columns={c: "date"})
                break
        if "date" not in df.columns:
            df = df.rename(columns={df.columns[0]: "date"})

    need = REQUIRED_COLUMNS.union({"date"})
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas en los datos: {sorted(missing)}")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    numeric = ["open", "high", "low", "close", "volume"]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    df = df.dropna(subset=["close", "date"]).reset_index(drop=True)
    df["ret"] = df["close"].pct_change()
    df["log_vol"] = np.log1p(df["volume"].clip(lower=0) + 1e-12)

    return df, path.resolve()
