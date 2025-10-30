FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    libgmp-dev \
    gcc \
    build-essential \
    postgresql-client \
    postgresql-server-dev-all \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY . .

WORKDIR /app/app

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN mkdir -p logs

ENV PYTHONPATH=/app/app
ENV DJANGO_SETTINGS_MODULE=griffin.settings

RUN python manage.py collectstatic --noinput

CMD ["sh", "-c", "python manage.py migrate && python -m daemon -i ${DAEMON_INTERVAL:-300}"]
