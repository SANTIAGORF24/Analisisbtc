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

ENV PYTHONUNBUFFERED=1 \
    INTERNAL_API_PORT=8000 \
    INTERNAL_STREAMLIT_PORT=8501

CMD ["/deploy/entrypoint.sh"]
