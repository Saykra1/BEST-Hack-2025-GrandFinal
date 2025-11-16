FROM python:3.10-slim

RUN apt-get update && apt-get install -y \
    libspatialindex-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Используем существующий requirements.txt
COPY requirements.txt .

# Устанавливаем все зависимости КРОМЕ pyosmium
RUN pip install --no-cache-dir \
    shapely>=2.0.0 \
    rtree>=1.0.0 \
    fuzzywuzzy>=0.18.0 \
    python-Levenshtein>=0.21.0 \
    pandas>=2.0.0 \
    numpy>=1.24.0 \
    geopandas>=0.10.0 \
    fastapi>=0.104.0 \
    uvicorn[standard]>=0.24.0 \
    flask>=2.0.0

COPY . .

RUN mkdir -p data

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

CMD ["python", "api.py"]