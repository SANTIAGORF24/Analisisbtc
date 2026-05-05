"""API HTTP BTC + MCP (Model Context Protocol → streamable HTTP en /api/mcp)."""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from api.mcp_server import streamable_http_starlette_app
from api.predict_logic import (
    API_VERSION,
    PredictMethodAPI,
    dataset_summary_payload,
    methods_payload,
    run_predict_payload,
)
from utils.models import MethodName

API_CONSOLE_HTML = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>BTC Analytics API</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.55; color: #1a1a1a; }}
    a {{ color: #f7931a; }}
    code {{ background: #f4f4f4; padding: 0.12em 0.4em; border-radius: 4px; font-size: 0.92em; }}
    .cta {{ margin: 1.25rem 0; padding: 1rem 1.25rem; background: #fff8f0; border-radius: 8px; border: 1px solid #ffe0bf; }}
  </style>
</head>
<body>
  <h1>BTC Analytics — API</h1>
  <p>Puedes probar los endpoints desde el mismo navegador (como Postman integrado): abre Swagger, elige una ruta, <strong>Try it out</strong>, completa el cuerpo o parámetros y <strong>Execute</strong>.</p>
  <div class="cta">
    <strong><a href="/api/{API_VERSION}/docs">→ Abrir Swagger UI (probar POST /predict, GET /methods…)</a></strong>
  </div>
  <ul>
    <li><a href="/api/{API_VERSION}/docs">Swagger UI</a> — interactivo</li>
    <li><a href="/api/{API_VERSION}/redoc">ReDoc</a> — solo lectura</li>
    <li><a href="/api/{API_VERSION}/openapi.json">OpenAPI JSON</a></li>
  </ul>
  <p>Otros · <a href="/api/health"><code>/api/health</code></a> · MCP · <code>/api/mcp/</code></p>
</body>
</html>"""


class PredictBody(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "method": "arima",
                "train_days": 400,
                "horizon": 7,
            },
        },
    )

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
    description="REST público `/api/v1/*` · consola `/api/` · MCP en `/api/mcp/` · Prueba desde **Swagger**: Try it out + Execute.",
    version="1.2.1",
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


@app.get("/api", include_in_schema=False)
def api_root_redirect():
    return RedirectResponse(url="/api/", status_code=307)


@app.get("/api/", response_class=HTMLResponse, include_in_schema=False)
def api_console_index():
    return HTMLResponse(API_CONSOLE_HTML)


@app.get("/api/health")
def health_public():
    return {
        "status": "ok",
        "service": "btc-analytics",
        "mcp": "/api/mcp/",
        "docs": f"/api/{API_VERSION}/docs",
        "console": "/api/",
    }


@app.get(f"/api/{API_VERSION}/health")
def api_health():
    return dataset_summary_payload()


@app.get(f"/api/{API_VERSION}/methods")
def methods():
    return methods_payload()


def _dict_to_predict_response(d: dict) -> PredictResponse:
    return PredictResponse(
        api_version=d["api_version"],
        source_method=d["source_method"],
        internal_method=d["internal_method"],
        train_days=d["train_days"],
        horizon=d["horizon"],
        dataset_rows_available=d["dataset_rows_available"],
        train_rmse=d["train_rmse"],
        last_train_date=d["last_train_date"],
        forecast=[ForecastPoint(**x) for x in d["forecast"]],
    )


@app.post(f"/api/{API_VERSION}/predict", response_model=PredictResponse)
def predict_endpoint(body: PredictBody):
    try:
        payload = run_predict_payload(body.method, body.train_days, body.horizon)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return _dict_to_predict_response(payload)


app.mount("/api/mcp", streamable_http_starlette_app())
