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

# Debug: List files to see what was copied
RUN echo "=== FILES IN /app ===" && ls -la

# Debug: Check if requirements.txt exists
RUN echo "=== CHECKING requirements.txt ===" && \
    if [ -f requirements.txt ]; then \
    echo "requirements.txt found"; \
    head -5 requirements.txt; \
    else \
    echo "requirements.txt NOT found"; \
    echo "Available files:"; \
    find . -name "*.txt" -o -name "*.toml" | head -10; \
    fi

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/app

CMD ["sh", "-c", "python manage.py migrate && gunicorn griffin.wsgi --bind 0.0.0.0:8000"]
