#!/usr/bin/env bash
set -euo pipefail

export INTERNAL_API_PORT="${INTERNAL_API_PORT:-8000}"
export INTERNAL_STREAMLIT_PORT="${INTERNAL_STREAMLIT_PORT:-8501}"

cd /app

uvicorn api.main:app --host 127.0.0.1 --port "${INTERNAL_API_PORT}" &
STREAMLIT_SERVER_HEADLESS=true \
  streamlit run app.py \
  --server.address 127.0.0.1 \
  --server.port "${INTERNAL_STREAMLIT_PORT}" \
  --server.headless true \
  --browser.gatherUsageStats false &

envsubst '${PORT} ${INTERNAL_API_PORT} ${INTERNAL_STREAMLIT_PORT}' \
  < /deploy/nginx.template.conf > /etc/nginx/nginx.conf

exec nginx -g "daemon off;"
