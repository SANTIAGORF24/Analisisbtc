#!/usr/bin/env bash
set -euo pipefail

# Backend solo localhost (Railway jamás debe rutear público aquí).
export INTERNAL_API_PORT="${INTERNAL_API_PORT:-18101}"
export INTERNAL_STREAMLIT_PORT="${INTERNAL_STREAMLIT_PORT:-18102}"
# Solo nginx debe escuchar público: Railway inyecta PORT (en local puedes usar -e PORT=8080).
export PORT="${PORT:-8080}"

cd /app

envsubst '${PORT} ${INTERNAL_API_PORT} ${INTERNAL_STREAMLIT_PORT}' \
  < /deploy/nginx.template.conf > /etc/nginx/nginx.conf

nginx -t

uvicorn api.main:app --host 127.0.0.1 --port "${INTERNAL_API_PORT}" &
STREAMLIT_SERVER_HEADLESS=true \
  streamlit run app.py \
  --server.address 127.0.0.1 \
  --server.port "${INTERNAL_STREAMLIT_PORT}" \
  --server.headless true \
  --browser.gatherUsageStats false &

nginx -g "daemon off;"
