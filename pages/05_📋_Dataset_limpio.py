"""Explora el dataset limpio (CSV/XLSX) cargado por el proyecto."""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from utils.data import load_price_data
from utils.paths import project_root
from utils.style import BTC_ORANGE, setup_btc_mpl_style, streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)
setup_btc_mpl_style()

ROOT = project_root(Path(__file__))


@st.cache_data
def cached_load():
    return load_price_data(ROOT)


try:
    df_all, src = cached_load()
except Exception as exc:
    st.error(f"No se pudieron cargar los datos: {exc}")
    st.stop()

st.markdown("### Dataset limpio")
st.success(f"Fuente **`{src.name}`** — **{len(df_all):,}** registros.")

with st.sidebar:
    show_derived = st.toggle("Mostrar columnas derivadas (`ret`, `log_vol`)", value=True)

base_cols = ["date", "open", "high", "low", "close", "volume"]
extras = ["ret", "log_vol"]
shown = base_cols + ([c for c in extras if c in df_all.columns] if show_derived else [])

c1, c2, c3 = st.columns([1.4, 1, 1])
with c1:
    search = st.text_input("Filtro de texto en filas visibles", "").strip()
with c2:
    head_n = st.number_input(
        "Filas a mostrar (desde orden elegido)",
        min_value=20,
        max_value=min(3500, len(df_all)),
        value=min(500, len(df_all)),
    )
with c3:
    newest_first = st.toggle("Orden descendente por fecha", value=True)

df_view = df_all[shown].copy()
if newest_first:
    df_view = df_view.iloc[::-1].reset_index(drop=True)

head_df = df_view.head(int(head_n)).copy()

if search:
    m = (
        head_df.astype(str).apply(lambda s: s.str.contains(search, case=False, na=False)).any(axis=1)
    )
    head_df = head_df.loc[m].reset_index(drop=True)

disp = head_df.copy()
disp["date"] = pd.to_datetime(disp["date"]).dt.strftime("%Y-%m-%d")
for col in ["open", "high", "low", "close", "volume"]:
    if col in disp.columns:
        disp[col] = pd.to_numeric(disp[col], errors="coerce").round(4)
if "ret" in disp.columns:
    disp["ret"] = pd.to_numeric(disp["ret"], errors="coerce").round(6)
if "log_vol" in disp.columns:
    disp["log_vol"] = pd.to_numeric(disp["log_vol"], errors="coerce").round(4)

st.markdown("#### Tabla")
st.dataframe(disp, use_container_width=True, height=480)

st.download_button(
    "Descargar CSV (esta vista)",
    data=disp.to_csv(index=False).encode("utf-8"),
    file_name="btc_dataset_vista.csv",
    mime="text/csv",
)

gx, axm = plt.subplots(figsize=(12.4, 3.95))
dts = pd.to_datetime(df_all["date"])
sns.lineplot(x=dts, y=df_all["close"], ax=axm, color=BTC_ORANGE, linewidth=1.15, label="Cierre")
axm.set_title("Serie completa cargada · cierre (referencia rápida)")
axm.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
sns.despine(ax=axm)
gx.tight_layout()
st.pyplot(gx, clear_figure=True)
plt.close(gx)

st.markdown("##### Estadísticas resumidas")

num_sum = df_all[["open", "high", "low", "close", "volume"]].describe().T.round(4)
st.dataframe(num_sum, use_container_width=True)

st.caption("Los datos siguen tu archivo limpio; `ret` y `log_vol` se derivan en memoria.")
