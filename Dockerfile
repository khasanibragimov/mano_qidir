FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models \
    DATA_DIR=/app/data

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl \
    && rm -rf /var/lib/apt/lists/*

# Python paketlari. torch'ning CPU versiyasi avval o'rnatiladi: CUDA kutubxonalari yuklanmaydi
COPY requirements/base.txt requirements/production.txt /app/requirements/
RUN pip install --no-cache-dir "$(grep '^torch==' /app/requirements/base.txt)" \
        --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r /app/requirements/production.txt

# Modellar image ichiga yuklanadi, ishga tushgandan keyin internet kerak emas
ARG EMBEDDING_MODEL=intfloat/multilingual-e5-base
ARG RERANKER_MODEL=BAAI/bge-reranker-v2-m3
ENV EMBEDDING_MODEL=$EMBEDDING_MODEL RERANKER_MODEL=$RERANKER_MODEL
COPY src/apps/search/model_files.py /tmp/model_files.py
RUN python /tmp/model_files.py
ENV HF_HUB_OFFLINE=1

WORKDIR /app/src
COPY src /app/src
RUN python manage.py collectstatic --noinput -v0
