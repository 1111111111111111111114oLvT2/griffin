FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip && pip install uv

COPY pyproject.toml ./
COPY uv.lock* ./

RUN if [ -f "uv.lock" ]; then \
    uv sync --frozen; \
    else \
    uv sync; \
    fi

COPY . .

RUN mkdir -p logs

ENV PYTHONPATH=/app
ENV DJANGO_SETTINGS_MODULE=griffin.settings

EXPOSE 8000

RUN echo '#!/bin/bash\n\
    set -e\n\
    echo "Running database migrations..."\n\
    uv run python manage.py migrate\n\
    echo "Collecting static files..."\n\
    uv run python manage.py collectstatic --noinput\n\
    echo "Starting Django application with Gunicorn..."\n\
    uv run gunicorn griffin.wsgi --bind 0.0.0.0:8000 --timeout 300 --log-file -\n\
    ' > /app/start.sh && chmod +x /app/start.sh

CMD ["/app/start.sh"]
