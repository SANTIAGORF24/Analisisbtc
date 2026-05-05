"""Documentación de la API REST de predicciones (mismos modelos que la app)."""

import os

import streamlit as st

from utils.style import streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)


def _base_url() -> str:
    u = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if u:
        return u
    try:
        return str(st.secrets["PUBLIC_BASE_URL"]).strip().rstrip("/")
    except Exception:
        return ""


ROOT = _base_url() or "(local) http://localhost:8501"

st.markdown("### 🔌 API pública de predicciones")

st.markdown(
    f"""
Los mismos tres modelos (**lineal temporal**, **ARIMA**, **Random Forest con rezagos**) están expuestos vía HTTP.
En **Railway** (Docker nginx) sirves **dashboard en `/`** y **API en `/api/`**.

**Raíz efectiva configurada aquí:** `{ROOT}`  

Si despliegas, define la variable **`PUBLIC_BASE_URL`** (y opcional **`BTC_API_KEY`**) para que los ejemplos de esta página coincidan con tu dominio.
"""
)


st.info(
    "**Autenticación opcional:** si defines `BTC_API_KEY` en el servidor (Railway Variables), todas las rutas "
    "bajo `/api/v1/` exigen cabecera `X-API-Key`. Si está vacío, las rutas siguen públicas."
)

tabs = st.tabs(["Health", "Métodos", "POST predict", "OpenAPI"])

with tabs[0]:
    ex = ROOT if ROOT.startswith("http") else ""
    cmd = (
        f"curl -s {ex}/api/health\n"
        f"curl -s {ex}/api/v1/health"
        if ex
        else "# En local con solo Streamlit ejecutándose esta URL no lleva FastAPI;\n"
        "# usa Railway o `uvicorn api.main:app --port 8000` y pon PUBLIC_BASE_URL."
    )
    st.code(cmd, language="bash")
    st.caption("`GET /api/health` no requiere clave.")

with tabs[1]:
    cmd = (
        f"curl -s {ROOT if ROOT.startswith('http') else 'https://TU_DOMINIO'}/api/v1/methods"
    )
    st.code(cmd, language="bash")
    st.markdown(
        "**Respuesta esperada (`200`):** objeto JSON `{ \"methods\": [ { \"id\", \"description\" }, ... ] }`."
    )

with tabs[2]:
    st.markdown("""
**Cuerpo JSON (`POST /api/v1/predict`):**

| Campo | Tipo | Notas |
|-------|------|--------|
| `method` | string | `"linear"` · `"arima"` · `"random_forest"` |
| `train_days` | entero | 60 … 3650, ventana de entrenamiento |
| `horizon` | entero | 1 … 120 días proyectados |

**Respuesta (`200`):** `train_rmse`, `last_train_date`, array `forecast` con `date` y `predicted_close_usd`.

Si envías **`X-API-Key`**, debe coincidir con `BTC_API_KEY` del servidor cuando está configurada.
""")
    bu = ROOT if ROOT.startswith("http") else "https://TU_DOMINIO"
    payload = '{"method":"arima","train_days":400,"horizon":7}'
    st.code(
        f'curl -s -X POST "{bu}/api/v1/predict" \\\\\n'
        f'  -H "Content-Type: application/json" \\\\\n'
        f"  -d '{payload}'",
        language="bash",
    )

with tabs[3]:
    bu_sw = ROOT if ROOT.startswith("http") else "https://TU_DOMINIO"
    st.markdown(f"- Swagger interactivo: **{bu_sw}/api/v1/docs**")
    st.markdown(f"- OpenAPI JSON: **{bu_sw}/api/v1/openapi.json**")

st.markdown("---")
st.caption("Desarrollo local API: desde la carpeta del proyecto · `python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000`")
