"""URL pública por defecto (documentación) y lectura desde env/secrets."""

import os


PUBLIC_BASE_URL_FALLBACK = "https://analisisbtc-production.up.railway.app"


def get_public_base_url() -> str:
    u = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if u:
        return u
    try:
        import streamlit as st

        return str(st.secrets["PUBLIC_BASE_URL"]).strip().rstrip("/")
    except Exception:
        pass
    return PUBLIC_BASE_URL_FALLBACK.rstrip("/")
