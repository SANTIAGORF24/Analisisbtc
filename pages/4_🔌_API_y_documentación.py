"""Documentación de la API REST (mismos modelos que Streamlit).

En Railway: el tráfico público llega solo a **nginx** en `$PORT`; la API está en `/api/*`.
Puertos como 18101/18102 solo existen dentro del contenedor (`127.0.0.1`).
"""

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


ROOT = _base_url() or "(configura PUBLIC_BASE_URL o secrets)"

st.markdown("### API de predicciones")

st.markdown(
    f"""
Las mismas rutas están detrás del mismo dominio que el dashboard:

| Ruta | Qué devuelve |
|------|----------------|
| `GET /` | App Streamlit (UI) |
| `GET /api/health` | Estado simple (sin clave API) |
| `GET /api/v1/health` | Estado + rangos del dataset (**con clave** si existe `BTC_API_KEY`) |
| `GET /api/v1/methods` | Lista de métodos `linear`, `arima`, `random_forest` |
| `POST /api/v1/predict` | Body JSON → pronóstico día a día |
| `GET /api/v1/docs` | Swagger (interactivo) |
| `GET /api/v1/openapi.json` | Esquema OpenAPI |

**Base URL recomendada (ejemplos abajo):** `{ROOT}`
"""
)


st.warning(
    "**Railway (502):** si en *Networking → Public* aparece algo como **8000 (uvicorn)**, ese **no** debe ser el puerto público. "
    "El tráfico HTTP debe llegar solo a **nginx** en la variable **`PORT`** que Railway asigna al servicio (no a los puertos internos 18101/18102). "
    "Edita el dominio → *Custom port* y usa **`PORT`** / la referencia a esa variable cuando el panel lo permita. "
    "Detalle en **`deploy/RAILWAY.txt`**."
)



st.info(
    "**Auth:** Si defines **`BTC_API_KEY`** en Railway, las rutas bajo **`/api/v1/*`** requieren cabecera **`X-API-Key`**. "
    "`GET /api/health` sigue siendo público."
)

tabs = st.tabs(["Health", "Métodos", "POST predict", "OpenAPI"])

with tabs[0]:
    ex = ROOT if ROOT.startswith("http") else ""
    cmds = ""
    if ex:
        cmds = f"curl -s {ex}/api/health\ncurl -s {ex}/api/v1/health\n# Si BTC_API_KEY está activa:\n# curl -s -H 'X-API-Key: TU_CLAVE' {ex}/api/v1/health"
    else:
        cmds = "# Define PUBLIC_BASE_URL (Railway) o prueba nginx local con Docker.\n# Solo uvicorn sin nginx (desarrollo):\n# uvicorn api.main:app --host 127.0.0.1 --port 8000"
    st.code(cmds.strip(), language="bash")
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
st.caption(
    "Dev local rápido (sin Docker/nginx): desde la carpeta del proyecto ejecuta · "
    "`python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000` · "
    "las rutas serán iguales bajo http://127.0.0.1:8000"
)
