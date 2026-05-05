"""Dashboard BTC amplio con filtros, KPIs extendidos y gráficas matplotlib/seaborn."""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

from utils.data import load_price_data
from utils.indicators import drawdown as dd_series
from utils.indicators import rsi as rsi_fn
from utils.paths import project_root
from utils.style import BTC_ACCENT, BTC_ORANGE, setup_btc_mpl_style, streamlit_page_css

st.markdown(streamlit_page_css(), unsafe_allow_html=True)

ROOT = project_root(Path(__file__))


@st.cache_data
def cached_load():
    return load_price_data(ROOT)


setup_btc_mpl_style()

try:
    df_all, src = cached_load()
except Exception as exc:
    st.error(f"No se pudieron cargar los datos: {exc}")
    st.stop()

with st.sidebar:
    st.markdown("### Filtros")
    mn, mx = df_all["date"].min().date(), df_all["date"].max().date()
    r = st.date_input("Rango de fechas", value=(mn, mx), min_value=mn, max_value=mx)
    if isinstance(r, tuple) and len(r) == 2:
        start, end = r
        mask = (df_all["date"].dt.date >= start) & (df_all["date"].dt.date <= end)
        df = df_all.loc[mask].copy()
    else:
        df = df_all.copy()
        start = df["date"].min().date()
        end = df["date"].max().date()

    bb_w = st.slider("Bandas de Bollinger (ventana)", 10, 60, 20)
    rsi_w = st.slider("RSI — ventana", 7, 28, 14)
    agg = st.selectbox(
        "Agregación de volumen mensual",
        ["Suma mensual", "Promedio mensual"],
        index=0,
    )

st.markdown("### Panel ejecutivo BTC")
st.caption(f"Dataset: `{src}` · rango **{start}** → **{end}** · **{len(df):,}** velas.")

df = df.reset_index(drop=True)
close = df["close"]

ex1 = st.expander("KPIs y pestañas de análisis", expanded=True)

with ex1:
    r1 = st.columns(6)
    last_close = float(close.iloc[-1]) if len(df) else float("nan")
    ret_rng = (
        float((close.iloc[-1] / close.iloc[0] - 1) * 100) if len(close) > 1 else float("nan")
    )
    ret_arr = df["ret"].dropna()
    vol_ann = float(ret_arr.std() * np.sqrt(365) * 100) if len(ret_arr) > 5 else float("nan")
    ath_rng = float(close.max()) if len(close) else float("nan")
    _, max_dd_pct = dd_series(close) if len(close) > 10 else (pd.Series(), float("nan"))
    rsi_last = rsi_fn(close, window=rsi_w).iloc[-1] if len(close) > rsi_w + 3 else float("nan")

    r1[0].metric("Cierre último", f"${last_close:,.2f}" if np.isfinite(last_close) else "—")
    r1[1].metric(
        "Rendimiento período %",
        f"{ret_rng:+.2f}%" if np.isfinite(ret_rng) else "—",
    )
    r1[2].metric("Vol. anualizada %", f"{vol_ann:.1f}%" if np.isfinite(vol_ann) else "—")
    r1[3].metric(
        "Máximo en rango ($)",
        f"${ath_rng:,.0f}" if np.isfinite(ath_rng) else "—",
    )
    r1[4].metric(
        "Max drawdown %",
        f"{max_dd_pct * 100:.1f}%"
        if max_dd_pct is not None and np.isfinite(max_dd_pct)
        else "—",
    )
    r1[5].metric("RSI (último)", f"{rsi_last:.1f}" if np.isfinite(rsi_last) else "—")

    tab_pri, tab_tec, tab_est = st.tabs(
        ["Precio y volumen", "Técnico (BB + RSI + drawdown)", "Estacionalidad y correlación"]
    )

    dates = pd.to_datetime(df["date"])

    with tab_pri:

        sma21 = close.rolling(21).mean()
        sma55 = close.rolling(55).mean()

        fig, axes = plt.subplots(
            2,
            1,
            figsize=(13.8, 7.2),
            sharex=True,
            gridspec_kw={"height_ratios": [2.8, 1], "hspace": 0.07},
        )
        axp, axv = axes
        sns.lineplot(x=dates, y=close, ax=axp, linewidth=1.4, label="Cierre", color=BTC_ORANGE)
        sns.lineplot(
            x=dates,
            y=sma21,
            ax=axp,
            linewidth=1.0,
            label="SMA 21",
            color=BTC_ACCENT,
            alpha=0.9,
        )
        sns.lineplot(
            x=dates,
            y=sma55,
            ax=axp,
            linewidth=1.0,
            label="SMA 55",
            color="#7ee787",
            alpha=0.85,
        )
        axp.fill_between(
            mdates.date2num(dates),
            df["low"],
            df["high"],
            alpha=0.12,
            color="#8b949e",
            label="Rango high–low",
        )
        axp.set_ylabel("Precio ($)")
        axp.set_title("Precio, medias móviles y rango diario")
        axp.legend(ncol=2, fontsize=8, loc="upper left", framealpha=0.92)

        axv.bar(
            mdates.date2num(dates),
            df["volume"],
            width=0.78,
            color="#30363d",
            align="center",
        )
        axv.set_ylabel("Volumen (BTC)")
        axv.set_title("Volumen diario")
        axv.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        plt.setp(axv.xaxis.get_majorticklabels(), rotation=28, ha="right")
        sns.despine(fig=fig, left=False, bottom=False)
        fig.tight_layout()
        st.pyplot(fig, clear_figure=True)
        plt.close(fig)

    with tab_tec:
        mid = close.rolling(bb_w).mean()
        std = close.rolling(bb_w).std()
        upper = mid + 2 * std
        lower = mid - 2 * std
        rsi_line = rsi_fn(close, window=rsi_w)
        dd, _ = dd_series(close)

        fig2, axes2 = plt.subplots(
            3,
            1,
            figsize=(13.8, 8.4),
            sharex=True,
            gridspec_kw={"height_ratios": [2.2, 0.9, 0.9], "hspace": 0.06},
        )
        a0, a1, a2 = axes2
        xd = mdates.date2num(dates)
        a0.fill_between(xd, lower, upper, alpha=0.22, color="#8b949e", label="Bollinger ±2σ")
        sns.lineplot(x=dates, y=close, ax=a0, color=BTC_ORANGE, lw=1.35, label="Cierre")
        sns.lineplot(x=dates, y=mid, ax=a0, color=BTC_ACCENT, lw=1.0, label=f"Media {bb_w}d")
        a0.set_ylabel("Precio ($)")
        a0.set_title(f"Bandas de Bollinger (ventana {bb_w})")
        a0.legend(loc="upper left", fontsize=8, ncol=2, framealpha=0.92)

        sns.lineplot(x=dates, y=rsi_line, ax=a1, color="#d2a8ff", lw=1.1)
        a1.axhline(70, color="#ff7b72", ls="--", lw=0.9, alpha=0.85)
        a1.axhline(30, color="#56d364", ls="--", lw=0.9, alpha=0.85)
        a1.set_ylabel(f"RSI({rsi_w})")
        a1.set_ylim(0, 100)
        a1.set_title("RSI (oscilador)")

        sns.lineplot(x=dates, y=dd * 100, ax=a2, color="#ff9bce", lw=1.0)
        a2.set_ylabel("Drawdown %")
        a2.set_title("Drawdown desde máximo acumulado del rango")
        a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        plt.setp(a2.xaxis.get_majorticklabels(), rotation=28, ha="right")
        sns.despine(fig=fig2)
        fig2.tight_layout()
        st.pyplot(fig2, clear_figure=True)
        plt.close(fig2)

    with tab_est:
        g1, g2 = st.columns(2)
        dow = pd.Categorical(
            df["date"].dt.day_name(),
            categories=[
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ],
            ordered=True,
        )
        dd_sub = pd.DataFrame({"dow": dow, "ret_pct": df["ret"] * 100}).dropna()
        fy, ay = plt.subplots(figsize=(7.05, 3.95))
        sns.boxplot(
            data=dd_sub,
            x="dow",
            y="ret_pct",
            ax=ay,
            color=BTC_ORANGE,
            linewidth=0.6,
            fliersize=1.8,
            order=list(dd_sub["dow"].dtype.categories),
        )
        ay.set_xticklabels(ay.get_xticklabels(), rotation=42, ha="right")
        ay.set_title("Distribución retorno diario (%) × día semana (`seaborn`)")
        ay.set_xlabel("")
        sns.despine(ax=ay)
        fy.tight_layout()
        with g1:
            st.pyplot(fy, clear_figure=True)
        plt.close(fy)

        num = df[["open", "high", "low", "close", "volume"]].corr()
        fs, asn = plt.subplots(figsize=(6.45, 4.25))
        sns.heatmap(
            num,
            annot=True,
            fmt=".2f",
            cmap="magma",
            ax=asn,
            linewidths=0.55,
            linecolor="#21262d",
            vmin=-1,
            vmax=1,
            annot_kws={"size": 8},
        )
        asn.set_title("Matriz correlación OHLCV")
        fs.tight_layout()
        with g2:
            st.pyplot(fs, clear_figure=True)
        plt.close(fs)

        fz, az = plt.subplots(figsize=(12.9, 3.95))
        ret_pct = df["ret"].dropna() * 100
        sns.histplot(ret_pct, kde=True, bins=62, ax=az, color=BTC_ORANGE, alpha=0.78, edgecolor="none")
        az.axvline(0, color="#8b949e", lw=1, ls="-")
        az.set_title("Histograma retornos % + KDE (`seaborn`)")
        az.set_xlabel("Retorno %")
        fz.tight_layout()
        st.pyplot(fz, clear_figure=True)
        plt.close(fz)

monthly_base = df.set_index(pd.DatetimeIndex(df["date"]))["volume"]

st.subheader("Volumen agregado (matplotlib)")
fv, ax_vol = plt.subplots(figsize=(13, 4.05))

if agg == "Suma mensual":
    s = monthly_base.resample("ME").sum()
    title = "Suma mensual de volumen (BTC)"
else:
    s = monthly_base.resample("ME").mean()
    title = "Promedio mensual de volumen (BTC)"

ax_vol.bar(range(len(s)), s.values.astype(float), color=BTC_ORANGE, alpha=0.88, edgecolor="none")

step = max(1, len(s) // 14)
lbls = [d.strftime("%Y-%m") for d in s.index]
ax_vol.set_xticks(range(0, len(s), step))
ax_vol.set_xticklabels([lbls[i] for i in range(0, len(s), step)], rotation=40, ha="right")
ax_vol.set_title(title)
ax_vol.set_xlabel("Mes")
sns.despine(ax=ax_vol)
fv.tight_layout()
st.pyplot(fv, clear_figure=True)
plt.close(fv)

st.caption("Visualización con matplotlib + seaborn · solo fines educativos.")
