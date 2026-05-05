"""Tema matplotlib/seaborn estilo Bitcoin (naranja, fondos oscuros)."""

import matplotlib as mpl


BTC_ORANGE = "#F7931A"
BTC_BG = "#0d1117"
BTC_PANEL = "#161b22"
BTC_TEXT = "#e6edf3"
BTC_GRID = "#30363d"
BTC_ACCENT = "#FFD700"


def setup_btc_mpl_style() -> None:
    mpl.rcParams.update(
        {
            "figure.facecolor": BTC_PANEL,
            "axes.facecolor": BTC_PANEL,
            "axes.edgecolor": BTC_GRID,
            "axes.labelcolor": BTC_TEXT,
            "text.color": BTC_TEXT,
            "xtick.color": BTC_TEXT,
            "ytick.color": BTC_TEXT,
            "grid.color": BTC_GRID,
            "grid.alpha": 0.45,
            "legend.facecolor": BTC_BG,
            "legend.edgecolor": BTC_GRID,
            "font.family": "sans-serif",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
        }
    )


def streamlit_page_css() -> str:
    return f"""
<style>
    .main {{ background-color: {BTC_BG}; color: {BTC_TEXT}; }}
    header[data-testid="stHeader"], [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {BTC_PANEL} 0%, {BTC_BG} 100%) !important;
    }}
    [data-testid="stMarkdownContainer"] p, span {{ color: {BTC_TEXT} !important; }}
    div[data-testid="stMetricValue"] {{ color: {BTC_ORANGE} !important; }}
    div[data-testid="stMetricLabel"] {{ color: #8b949e !important; }}
    .btc-pill {{
        background: rgba(247,147,26,0.12);
        border: 1px solid {BTC_ORANGE};
        color: {BTC_ORANGE};
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.85rem;
    }}
</style>
"""
