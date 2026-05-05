#!/usr/bin/env bash
set -euo pipefail

export INTERNAL_API_PORT="${INTERNAL_API_PORT:-18101}"
export INTERNAL_STREAMLIT_PORT="${INTERNAL_STREAMLIT_PORT:-18102}"
# Railway define PORT; debe ser donde escucha nginx (no uses 8000 en el dashboard).
export PORT="${PORT:-8080}"

cd /app

envsubst '${PORT} ${INTERNAL_API_PORT} ${INTERNAL_STREAMLIT_PORT}' \
  < /deploy/nginx.template.conf > /etc/nginx/nginx.conf

uvicorn api.main:app --host 127.0.0.1 --port "${INTERNAL_API_PORT}" &
STREAMLIT_SERVER_HEADLESS=true \
  streamlit run app.py \
  --server.address 127.0.0.1 \
  --server.port "${INTERNAL_STREAMLIT_PORT}" \
  --server.headless true \
  --browser.gatherUsageStats false &

# Sin `exec nginx`: así bash sigue vivo y mantiene uvicorn/streamlit como hijos.
nginx -g "daemon off;"
