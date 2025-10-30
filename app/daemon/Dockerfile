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

# Change to app directory where requirements.txt is located
WORKDIR /app/app

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/app/app
ENV DJANGO_SETTINGS_MODULE=griffin.settings

CMD ["sh", "-c", "python manage.py migrate && python -m daemon -i 300"]
