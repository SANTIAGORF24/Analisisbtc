"""Predicciones — elige método(es), parámetros claros y vistas enriquecidas."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

from utils.data import load_price_data
from utils.models import (
    ForecastResult,
    MethodName,
    backtest_last_n,
    predict_arima,
    predict_linear_regression,
    predict_random_forest,
)
from utils.paths import project_root
from utils.style import BTC_ACCENT, BTC_ORANGE, setup_btc_mpl_style, streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)
ROOT = project_root(Path(__file__))

METHOD_LABELS = {
    "regresión_lineal": "Regresión lineal",
    "arima": "ARIMA",
    "random_forest": "Random Forest (rezagos)",
}
METHOD_ORDER: list[MethodName] = ["regresión_lineal", "arima", "random_forest"]

st.session_state.setdefault("_pred_cache", None)
st.session_state.setdefault("_pred_params", None)


@st.cache_data
def cached_load():
    return load_price_data(ROOT)


setup_btc_mpl_style()

try:
    df_all, _src = cached_load()
except Exception as exc:
    st.error(f"No se pudieron cargar los datos: {exc}")
    st.stop()


def _run_single(m: MethodName, train_days: int, horizon: int) -> tuple[ForecastResult | None, str | None]:
    try:
        if m == "regresión_lineal":
            return predict_linear_regression(df_all, train_days, horizon), None
        if m == "arima":
            return predict_arima(df_all, train_days, horizon), None
        return predict_random_forest(df_all, train_days, horizon), None
    except Exception as exc:
        return None, str(exc)


st.markdown(
    """
### Predicciones inteligentes · elige el modelo
Aquí eliges **una vista principal** (radio) y, si quieres, **marcas varios modelos** para comparar.
"""
)

with st.container(border=True):
    st.markdown("#### 1) ¿Cómo trabajar?")

    col_a, col_b = st.columns([1.1, 1.0])
    with col_a:
        vista = st.radio(
            "Tipo de vista",
            options=["enfocado", "comparar"],
            horizontal=True,
            format_func=lambda x: "Un solo método (gráfico grande)"
            if x == "enfocado"
            else "Comparar los modelos marcados",
            help="Enfocado muestra un método con más detalle; comparar coloca varios paneles.",
        )
        metodo_principal: MethodName | None = None
        seleccion_comparar: list[MethodName] = []
        if vista == "enfocado":
            metodo_principal = st.selectbox(
                "Método de predicción",
                METHOD_ORDER,
                format_func=lambda x: METHOD_LABELS[x],
                key="metodo_uno",
            )
        else:
            seleccion_comparar = st.multiselect(
                "Selecciona uno o más métodos (aparecen en fila)",
                METHOD_ORDER,
                default=METHOD_ORDER,
                format_func=lambda x: METHOD_LABELS[x],
                help="Marca solo los que quieras ver juntos.",
                key="multi_mod",
            )

    with col_b:
        mx_train = max(90, len(df_all) - 25)
        train_days = st.slider(
            "Días de entrenamiento",
            90,
            min(365 * 10, mx_train),
            min(730, max(91, mx_train // 2)),
            help="Últimos N días antes de proyectar.",
            key="train_d",
        )
        horizon = st.slider("Horizonte de predicción (días)", 1, 90, 21, key="horiz")

    ejecutar = st.button("Calcular predicción", type="primary", use_container_width=True)

if ejecutar:
    if vista == "comparar" and not seleccion_comparar:
        st.warning("Selecciona al menos un método en modo comparar.")
    else:
        with st.spinner("Entrenando…"):
            outs: dict[str, Any] = {}
            errs: dict[str, str] = {}
            to_run = [metodo_principal] if vista == "enfocado" and metodo_principal else seleccion_comparar
            for m in to_run:
                res, err = _run_single(m, train_days, horizon)
                if err:
                    errs[m] = err
                elif res is not None:
                    outs[m] = res
            order_ok = [m for m in to_run if m in outs]
        st.session_state["_pred_cache"] = outs
        st.session_state["_pred_params"] = {
            "vista": vista,
            "train_days": train_days,
            "horizon": horizon,
            "errors": errs,
            "order": order_ok,
        }
        if errs:
            for k, msg in errs.items():
                st.warning(f"{METHOD_LABELS[k]} omitido: {msg}")

cache = st.session_state["_pred_cache"]
meta = st.session_state["_pred_params"]

if not cache or not meta:
    st.info(
        "Configura arriba tu **método**, **días de entrenamiento** y **horizonte**, luego pulsa **Calcular predicción**."
    )
else:
    train_days = int(meta["train_days"])
    horizon = int(meta["horizon"])

    st.markdown("##### 2) Resultados")
    rk1, rk2, rk3 = st.columns(3)
    rk1.metric("Entrenamiento", f"{train_days} días")
    rk2.metric("Proyección", f"+{horizon} días")
    rk3.metric("Modelos listos", len(cache))

    keys = meta.get("order")
    if not keys:
        keys = list(cache.keys())
    lista = [(k, cache[k]) for k in keys if k in cache]

    def _plot_detailed(res: ForecastResult, title: str) -> None:
        fig, ax = plt.subplots(figsize=(13.2, 5.85))
        h = pd.to_datetime(pd.Series(list(res.history_dates)))
        hf = pd.to_datetime(pd.Series(list(res.forecast_dates)))
        ax.plot(h, res.history_close, color=BTC_ORANGE, lw=1.55, label="Historial (cierre)")
        ax.plot(
            hf,
            res.forecast,
            color=BTC_ACCENT,
            lw=2.45,
            linestyle="--",
            marker="o",
            markersize=4,
            label=f"Pronóstico ({len(hf)} pts)",
        )
        xd = mdates.date2num(pd.to_datetime(hf))
        ax.fill_between(xd, res.forecast * 0.982, res.forecast * 1.018, alpha=0.12, color=BTC_ORANGE)
        ax.axvline(h.iloc[-1], color="#8b949e", ls=":", lw=1.1, label="Último entreno")
        hist_last = list(res.history_dates)[-1]
        ax.set_title(f"{title}\nÚltimo día entreno · {pd.Timestamp(hist_last).strftime('%Y-%m-%d')}")
        ax.legend(loc="upper left", framealpha=0.93, ncol=2)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=32, ha="right")
        sns.despine(ax=ax)
        fig.tight_layout()
        st.pyplot(fig, clear_figure=True)
        plt.close(fig)

    if meta["vista"] == "enfocado" and lista:
        mk, res = lista[0]
        _plot_detailed(res, METHOD_LABELS[mk])

        df_tab = pd.DataFrame(
            {
                "fecha": [pd.Timestamp(x).strftime("%Y-%m-%d") for x in res.forecast_dates],
                "usd_predicho": np.round(res.forecast, 2),
            }
        )
        t1, t2 = st.columns([1.2, 1])
        with t1:
            st.dataframe(df_tab, use_container_width=True, hide_index=True)
        with t2:
            st.metric("RMSE(train) aprox.", "—" if res.train_rmse is None else f"${res.train_rmse:,.0f}")

    elif meta["vista"] == "comparar" and lista:
        n = len(lista)
        fig, axes = plt.subplots(1, n, figsize=(max(15, n * 5.4), 5.15))
        axes = np.atleast_1d(axes)
        for ax, (mk, res) in zip(axes.flatten(), lista):
            h = pd.to_datetime(pd.Series(list(res.history_dates)))
            hf = pd.to_datetime(pd.Series(list(res.forecast_dates)))
            ax.plot(h, res.history_close, color=BTC_ORANGE, lw=1.05)
            ax.plot(hf, res.forecast, color=BTC_ACCENT, lw=2.0, linestyle="--", marker=".", label="Predicho")
            tr = res.train_rmse
            trs = "—" if tr is None or (isinstance(tr, float) and np.isnan(tr)) else f"${tr:,.0f}"
            ax.set_title(f"{METHOD_LABELS[mk]}\nRMSE(train) {trs}")
            ax.legend(fontsize=8, loc="upper left")
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=38, ha="right")
            sns.despine(ax=ax)
        fig.suptitle(
            f"Comparativa · {train_days} días entreno → +{horizon} proyectados",
            y=1.04,
            fontsize=14,
        )
        fig.tight_layout()
        st.pyplot(fig, clear_figure=True)
        plt.close(fig)

        st.markdown("###### Tablas rápidas por modelo")
        for mk, res in lista:
            with st.expander(METHOD_LABELS[mk], expanded=False):
                st.dataframe(
                    pd.DataFrame(
                        {
                            "fecha": [pd.Timestamp(x).strftime("%Y-%m-%d") for x in res.forecast_dates],
                            "usd": np.round(res.forecast, 2),
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


st.markdown("---")
with st.expander("Backtesting (RMSE / MAPE) en ventana oculta", expanded=False):

    c1, c2 = st.columns(2)
    mx_bt_train = max(120, len(df_all) - 32)
    with c1:
        bt_train = st.number_input(
            "Días entreno (backtest)",
            120,
            min(mx_bt_train, len(df_all) - 8),
            min(540, max(120, mx_bt_train - 100)),
            key="bt_tr2",
        )
    with c2:
        mx_test_lim = max(7, len(df_all) - bt_train - 1)
        bt_test = st.number_input(
            "Hold-out (días)",
            7,
            min(220, mx_test_lim),
            min(30, mx_test_lim),
            key="bt_te2",
        )

    bt_rows = []
    for m in METHOD_ORDER:
        rmse_, mape_ = backtest_last_n(df_all, m, int(bt_train), int(bt_test))
        bt_rows.append({"Método": METHOD_LABELS[m], "RMSE": rmse_, "MAPE_%": mape_})

    dfb = pd.DataFrame(bt_rows)
    fg2, axes2 = plt.subplots(1, 2, figsize=(11.5, 3.75))
    sns.barplot(data=dfb, x="Método", y="RMSE", ax=axes2[0], palette=["#FFD700", "#F7931A", "#ffa64d"])
    axes2[0].tick_params(axis="x", rotation=22)
    sns.barplot(data=dfb, x="Método", y="MAPE_%", ax=axes2[1], palette=["#2d333b", "#3d444e", "#4d5662"])
    axes2[1].tick_params(axis="x", rotation=22)
    fg2.tight_layout()
    st.pyplot(fg2, clear_figure=True)
    plt.close(fg2)
    st.dataframe(dfb.round(4), use_container_width=True, hide_index=True)

st.caption("matplotlib + seaborn · material educativo.")
