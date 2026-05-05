FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    gettext-base \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY deploy/nginx.template.conf /deploy/nginx.template.conf
COPY deploy/entrypoint.sh /deploy/entrypoint.sh
RUN chmod +x /deploy/entrypoint.sh

COPY . .

# Puertos INTERNOS sólo localhost (nginx hace proxy). Evitamos 8000/8501 para que Railway
# no confunda "magic detect" uvicorn/streamlit como puerto público.
ENV PYTHONUNBUFFERED=1 \
    INTERNAL_API_PORT=18101 \
    INTERNAL_STREAMLIT_PORT=18102

CMD ["/deploy/entrypoint.sh"]
