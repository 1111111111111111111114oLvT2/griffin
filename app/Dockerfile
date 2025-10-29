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

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/app

CMD ["sh", "-c", "python manage.py migrate && gunicorn griffin.wsgi --bind 0.0.0.0:8000"]
