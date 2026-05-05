"""Explicación de métodos de predicción con gráficas illustrativas (matplotlib / seaborn)."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from utils.data import load_price_data
from utils.models import backtest_last_n
from utils.paths import project_root
from utils.style import setup_btc_mpl_style, streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)
setup_btc_mpl_style()

ROOT = project_root(Path(__file__))

st.markdown("""
## ¿Por qué tres métodos distintos?

Cada método asume algo distinto sobre el **precio de cierre** del BTC. Ninguno “conoce” el futuro: solo
aporta diferentes formas matemáticas de extrapolar desde el pasado cercano — **matplotlib** dibuja los
diagramas conceptualmente y **seaborn** permite resumir métricas con estética más rica cuando comparamos
errores.
""")

cols = st.columns(3)

with cols[0]:
    st.subheader("1. Regresión lineal temporal")
    st.markdown("""
Interpreta cada día cómo un punto **\(t, \text{precio}\)** y dibuja la recta de mínimo error cuadrado.
    """)
    st.markdown("""
**Pros:** rápido, muy fácil de explicar, captura pendiente global dentro de la ventana.
**Contras:** el BTC tiene cambios abruptos que una recta no modela bien; extrapola líneas cuando el mercado
suele ser irregular.
""")
    st.markdown("**Cuándo usarla:** curso introductorio, baseline simple, períodos muy cortos o tendencias muy claras.")

with cols[1]:
    st.subheader("2. ARIMA estadístico")
    st.markdown("""
**ARIMA** modela autocorrelación y cambios relativos día a día; es un modelo clásico de series no estacionarias.
    """)
    st.markdown("""
**Pros:** formulación estadística sólida, popular en forecasting académico.
**Contras:** supuestos de estacionariedad difíciles en BTC; muy sensible al orden seleccionado; volatilidad
extrema genera grandes errores.
""")
    st.markdown(
        "**Cuándo usarlo:** benchmarking frente al ML supervisado cuando quieres un modelo paramétrico interpretable "
        "histórico (no causal externo)."
    )

with cols[2]:
    st.subheader("3. Random Forest (rezagos)")
    st.markdown(
        """
**Random Forest** usa como entradas los precios retardados \(\text{t-1} \ldots \text{t-k}\) y un bosque
de árboles para capturar no linealidades.
"""
    )
    st.markdown("""
**Pros:** capta relaciones NO lineales, flexible con comportamiento tipo “clusters” locales.
**Contras:** riesgo de sobreajuste; las predicciones multi-paso pueden difuminarse; no modela causalidad macro.
""")
    st.markdown(
        "**Cuándo usarlo:** explorar mejoras relativas contra modelos más simples, siempre midiendo errores fuera-de-muestra."
    )


st.markdown("---")
st.subheader("¿Cuál es «más acertado»?")

st.markdown("""
Depende casi exclusivamente del **historial disponible**, de la ventana temporal y del **horizonte** de pronóstico.
En práctica académica/medida de errores (**RMSE** y **MAPE** en últimos \(N\) días no vistos) alguno sobresale pero
eso **NO** garantiza mejor desempeño mañana. Usa siempre una validación tipo *hold-out* (como en la pestaña
de predicciones) y recuerda: el BTC tiene colas pesadas y rupturas repentinas (**black swans** tecnológicas o regulatorias).
""")

try:
    df_demo, src = load_price_data(ROOT)
except Exception:
    df_demo = None
    src = None

if df_demo is not None and len(df_demo) > 400:
    st.markdown("##### Comparación rápida en datos reales (`matplotlib` + `seaborn`)")

    tr = min(540, len(df_demo) // 3)
    te = max(7, min(30, len(df_demo) - tr - 1))
    labels = {
        "regresión_lineal": "Lineal",
        "arima": "ARIMA",
        "random_forest": "Forest",
    }

    bt = []
    for m in labels:
        rmse_, mape_ = backtest_last_n(df_demo, m, tr, te)
        bt.append({"Método": labels[m], "RMSE": rmse_, "MAPE_%": mape_})

    dfb = pd.DataFrame(bt)
    st.caption(
        f"Venta de ejemplo: últimos `{tr}` días entrenamiento + `{te}` días ocultos. Fuente `{src}`."
    )

    fig, ax = plt.subplots(figsize=(7.9, 3.95))
    sns.barplot(data=dfb, x="Método", y="RMSE", ax=ax, palette="inferno")
    ax.set_title(f"Ejemplo RMSE USD (solo ilustrativo, no optimizado)")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=15, ha="right")
    sns.despine(ax=ax)
    fig.tight_layout()
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)

    st.success(
        "**Resumen intuitivo:** un modelo muy lineal penaliza grandes giros repentinos del BTC (común). "
        "ARIMA suele amortiguar mejor oscilaciones suaves repetitivas cuando el período coincide. Forest "
        "puede mejorar errores cuando existen patrones locales no-lineales dentro de rezagos pero sin "
        "garantías futuras fuera-de-muestra."
    )

else:
    st.warning("Sin datos suficientes para ejemplo automático: coloca BTC*.csv/.xlsx en la carpeta del proyecto.")
