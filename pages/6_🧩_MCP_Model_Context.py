"""Guía MCP: predicciones y dataset vía protocolo estándar."""

import streamlit as st

from utils.public_urls import get_public_base_url
from utils.style import streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)

BASE = get_public_base_url()
MCP_URL = f"{BASE}/api/mcp"

st.markdown("### MCP (Model Context Protocol)")

st.markdown(
    f"""
Este proyecto expone un servidor **FastMCP** con transporte **streamable HTTP** bajo la misma base que la API:

- **Endpoint MCP:** `{MCP_URL}`

Las herramientas devuelven JSON (texto) alineado con la lógica de **`predict_logic`** (`btc_dataset_summary`, `btc_list_prediction_models`, `btc_predict_close_usd`).
"""
)

st.markdown("#### Rutas relacionadas")

st.markdown(
    f"""
| Uso | URL |
|-----|-----|
| REST predicciones | `{BASE}/api/v1/predict` |
| OpenAPI | [{BASE}/api/v1/openapi.json]({BASE}/api/v1/openapi.json) |
| Swagger | [{BASE}/api/v1/docs]({BASE}/api/v1/docs) |
"""
)

st.markdown("#### Ejemplo (Cursor MCP, URL remota)")

st.code(
    f"""// En la configuración MCP de Cursor, añade algo equivalente:

{{
  "mcpServers": {{
    "analisisbtc": {{
      "url": "{MCP_URL}"
    }}
  }}
}}""",
    language="json",
)

st.warning(
    f"Si el cliente exige una **URL con barra final**, usa `{MCP_URL.rstrip('/')}/`."
)

st.markdown("#### Autenticación")

st.info(
    "Por defecto esta despliegue expone REST y MCP **sin API key**. Si más adelante quieres restringir tráfico, "
    "hazlo delante del servicio (por ejemplo CDN, nginx o variables de seguridad del proveedor), no mediante `BTC_API_KEY` en esta versión del código."
)

st.caption(
    "Sin variable `PUBLIC_BASE_URL` ni secret homónimo, se usa la base configurada por defecto en `utils.public_urls` (Railway)."
)
