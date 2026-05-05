"""Servidor MCP (Model Context Protocol) — transporte Streamable HTTP bajo `/api/mcp`."""

from __future__ import annotations

import asyncio
import json
from typing import Annotated, cast

from mcp.server.fastmcp import FastMCP

from api.predict_logic import (
    METHOD_MAP,
    PredictMethodAPI,
    dataset_summary_payload,
    methods_payload,
    production_base_url_default,
    run_predict_payload,
)

INSTRUCTIONS = """Herramientas del proyecto BTC Analytics (Analisisbtc).
Base pública habitual: '{base}' · REST: /api/v1/predict · OpenAPI: /api/v1/docs
MCP streamable-http: montar URL base '{base}/api/mcp' en el cliente (Cursor u otros).
Los modelos: linear (regresión temporal), arima (serie estadística), random_forest (rezagos).
"""


def create_btc_mcp() -> FastMCP:
    base = production_base_url_default()
    mcp = FastMCP(
        "analisisbtc",
        instructions=INSTRUCTIONS.format(base=base),
        website_url=base + "/",
        streamable_http_path="/",
        mount_path="/",
    )

    @mcp.tool()
    async def btc_dataset_summary() -> str:
        """Filas disponibles del CSV y primera/última fecha de cierre."""

        def _go():
            return dataset_summary_payload()

        return json.dumps(await asyncio.to_thread(_go), ensure_ascii=False)

    @mcp.tool()
    async def btc_list_prediction_models() -> str:
        """Lista ids de método: linear, arima, random_forest."""

        def _go():
            return methods_payload()

        return json.dumps(await asyncio.to_thread(_go), ensure_ascii=False)

    @mcp.tool()
    async def btc_predict_close_usd(
        method: Annotated[
            str,
            "linear | arima | random_forest",
        ],
        train_days: Annotated[int, "60–3650, ventana de entreno"] = 730,
        horizon: Annotated[int, "días proyectados adelante, 1–120"] = 14,
    ) -> str:
        """Pronóstico día a día del precio de cierre (USD proxy USDT).

        Ejecuta uno de los tres modelos con la misma lógica que la API REST."""

        mt = method.strip().lower()
        if mt not in METHOD_MAP:
            return json.dumps(
                {"error": f"Método inválido '{method}'. Usa linear, arima o random_forest."},
                ensure_ascii=False,
            )

        def _go():
            return run_predict_payload(cast(PredictMethodAPI, mt), train_days, horizon)

        try:
            return json.dumps(await asyncio.to_thread(_go), ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=False)

    return mcp


def streamable_http_starlette_app():
    return create_btc_mcp().streamable_http_app()
