"""Documentación de la API REST (mismos modelos que Streamlit).

En Railway: el tráfico público llega solo a **nginx** en `$PORT`; la API está en `/api/*`.
Puertos como 18101/18102 solo existen dentro del contenedor (`127.0.0.1`).
"""

import streamlit as st

from utils.public_urls import get_public_base_url
from utils.style import streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)

ROOT = get_public_base_url()

st.markdown("### API de predicciones")

st.markdown(
    f"""
Las mismas rutas están detrás del mismo dominio que el dashboard:

| Ruta | Qué devuelve |
|------|----------------|
| `GET /` | App Streamlit (UI) |
| `GET /api/` | **Consola** en HTML: enlaces directos al **Swagger** (probar ejecutando desde el navegador) |
| `GET /api/health` | Estado rápido (incluye `docs`, `console`, `mcp`) |
| `GET /api/v1/health` | Estado + rangos del dataset (público) |
| `GET /api/v1/methods` | Lista de métodos `linear`, `arima`, `random_forest` |
| `POST /api/v1/predict` | Body JSON → pronóstico día a día (público) |
| `GET /api/v1/docs` | **Swagger**: *Try it out* → cuerpo variables → **Execute** → ves la respuesta |
| `GET /api/v1/openapi.json` | Esquema OpenAPI |
| `POST /api/mcp/*` | **MCP** (streamable HTTP; mismos modelos vía herramientas) |

Ver también la página lateral **«MCP Model Context Protocol»**.

**Base URL recomendada (ejemplos abajo):** `{ROOT}`
"""
)


st.warning(
    "**Railway:** el HTTP público va al **`PORT`** que Railway define solo (nginx lo usa). Si el dominio quedó configurado manualmente contra **uvicorn / 8000**, "
    "borra y **genera otro dominio público** o quita el puerto manual para que use la detección correcta (`deploy/RAILWAY.txt`)."
)

st.info(
    f"**Uso público:** `/api/v1/*` y el MCP en `/api/mcp/` no piden **API key** por ahora. "
    f'Para probar como Swagger en el mismo sitio: abre la **[consola /api/]({ROOT + "/api/" if ROOT.startswith("http") else "https://tu-dominio/api/"})**, '
    f"pulsa **Swagger UI** → elige endpoint → **Try it out** → completa JSON → **Execute**."
)

tabs = st.tabs(["Probar (Swagger)", "Health", "Métodos", "POST curl", "OpenAPI"])

with tabs[0]:
    bu_console = ROOT + "/api/" if ROOT.startswith("http") else "https://TU_DOMINIO/api/"
    bu_swagger = ROOT + "/api/v1/docs" if ROOT.startswith("http") else "https://TU_DOMINIO/api/v1/docs"
    st.markdown(
        f"""
Pasos rápidos en el mismo dominio donde corre la API:

1. **[Abrir `{bu_console}`]({bu_console})** — página corta con enlace destacado al Swagger interactivo.
2. **[Abrir Swagger directo]({bu_swagger})** — elige `POST /api/v1/predict` (o cualquier otro método).
3. Pulsa **Try it out**, edita `method`, `train_days`, `horizon`, **Execute**, y revisa **Response body**.
"""
    )

with tabs[1]:
    ex = ROOT if ROOT.startswith("http") else ""
    cmds = ""
    if ex:
        cmds = f"curl -s {ex}/api/health\ncurl -s {ex}/api/v1/health"
    else:
        cmds = "# Define PUBLIC_BASE_URL (Railway) o prueba nginx local con Docker.\n# Solo uvicorn sin nginx (desarrollo):\n# uvicorn api.main:app --host 127.0.0.1 --port 8000"
    st.code(cmds.strip(), language="bash")
    st.caption("`/api/` y `/api/v1/*` son públicos (sin cabeceras de autorización obligatorias).")

with tabs[2]:
    cmd = (
        f"curl -s {ROOT if ROOT.startswith('http') else 'https://TU_DOMINIO'}/api/v1/methods"
    )
    st.code(cmd, language="bash")
    st.markdown(
        "**Respuesta esperada (`200`):** objeto JSON `{ \"methods\": [ { \"id\", \"description\" }, ... ] }`."
    )

with tabs[3]:
    st.markdown("""
**Cuerpo JSON (`POST /api/v1/predict`):**

| Campo | Tipo | Notas |
|-------|------|--------|
| `method` | string | `"linear"` · `"arima"` · `"random_forest"` |
| `train_days` | entero | 60 … 3650, ventana de entrenamiento |
| `horizon` | entero | 1 … 120 días proyectados |

**Respuesta (`200`):** `train_rmse`, `last_train_date`, array `forecast` con `date` y `predicted_close_usd`.
""")
    bu = ROOT if ROOT.startswith("http") else "https://TU_DOMINIO"
    payload = '{"method":"arima","train_days":400,"horizon":7}'
    st.code(
        f'curl -s -X POST "{bu}/api/v1/predict" \\\\\n'
        f'  -H "Content-Type: application/json" \\\\\n'
        f"  -d '{payload}'",
        language="bash",
    )

with tabs[4]:
    bu_sw = ROOT if ROOT.startswith("http") else "https://TU_DOMINIO"
    st.markdown(f"- Consola rápida: **{bu_sw}/api/** · Swagger: **{bu_sw}/api/v1/docs**")
    st.markdown(f"- OpenAPI JSON: **{bu_sw}/api/v1/openapi.json**")

st.markdown("---")
st.caption(
    "Dev local rápido (sin Docker/nginx): desde la carpeta del proyecto ejecuta · "
    "`python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000` · "
    "las rutas serán iguales bajo http://127.0.0.1:8000"
)
