"""
BTC Analytics — Inicio  
Navegación: usa el panel lateral (←) para ir a Dashboard, Predicciones o Información.
"""

from pathlib import Path

import streamlit as st

from utils.paths import project_root
from utils.style import streamlit_page_css

ROOT = project_root(Path(__file__))

st.set_page_config(
    page_title="BTC Analytics",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(streamlit_page_css(), unsafe_allow_html=True)

col1, col2 = st.columns([1, 2])
with col1:
    st.markdown(
        """
        <div style="font-size:3rem;font-weight:800;color:#F7931A;letter-spacing:-1px;">
        ₿ BTC Analytics
        </div>
        <p style="color:#8b949e;margin-top:-0.5rem;">Análisis de datos • Predicciones • Educación</p>
        """,
        unsafe_allow_html=True,
    )
with col2:
    st.info(
        "Esta aplicación usa **pandas**, **matplotlib** y **seaborn** sobre tus datos BTC diarios "
        "(CSV o Excel en la carpeta del proyecto)."
    )

st.markdown("---")

st.markdown(
    '<span class="btc-pill">Datos detectados automáticamente</span>',
    unsafe_allow_html=True,
)
try:
    from utils.data import discover_data_file

    f = discover_data_file(ROOT)
    if f:
        st.success(f"Archivo: `{f}`")
except Exception:
    st.warning(
        "Arrastra tus datos BTC (`.csv` tipo `BTC*.csv` o `.xlsx`) a esta carpeta."
    )

st.markdown("""
### ¿Qué incluye cada sección?

1. **📋 Dataset limpio** — Tabla interactiva del CSV/Excel cargado, filtros, descarga y resumen estadístico.
2. **📊 Dashboard** — KPIs, pestañas de análisis técnico y volumen (`matplotlib` / `seaborn`).
3. **🔮 Predicciones** — Elige método (vista enfocada o comparar varios), parámetros visibles y gráficos mejorados.
4. **📚 Información** — Contexto de los modelos.
5. **🔌 API** — Documentación REST y rutas públicas (`/api/…`).
6. **🧩 MCP** — Model Context Protocol (streamable HTTP en `/api/mcp`) para clientes tipo Cursor.

**Local (solo UI):** `streamlit run app.py`  
**Local (API):** `python -m uvicorn api.main:app --reload --port 8000`  
**Producción (Railway + Docker):** ver `deploy/RAILWAY.txt` y `Dockerfile`.
""")
