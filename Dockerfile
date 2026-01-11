# Multi-stage build için Dockerfile
# Stage 1: Builder - Dependencies ve model dosyalarını hazırla
FROM python:3.10-slim as builder

# Çalışma dizini
WORKDIR /app

# Sistem bağımlılıkları
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

# Python bağımlılıklarını kopyala ve yükle
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime - Final image
FROM python:3.10-slim

# Çalışma dizini
WORKDIR /app

# Sistem bağımlılıkları (runtime için minimal)
RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

# Non-root user oluştur (önce oluştur, sonra paketleri kopyala)
RUN useradd -m -u 1000 appuser

# Builder stage'den Python paketlerini appuser'a kopyala
COPY --from=builder /root/.local /home/appuser/.local

# PATH'e local Python paketlerini ekle
ENV PATH=/home/appuser/.local/bin:$PATH

# Uygulama dosyalarını kopyala
COPY flask_app.py .
COPY src/ ./src/
COPY templates/ ./templates/
COPY static/ ./static/
COPY models/ ./models/
COPY model_cache/ ./model_cache/

# Gerekli klasörleri oluştur
RUN mkdir -p templates static/css static/js logs

# Dosya sahipliğini appuser'a ver
RUN chown -R appuser:appuser /app /home/appuser/.local

# Port'u expose et
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/health')" || exit 1

# Non-root user olarak çalıştır
USER appuser

# Gunicorn config dosyasını kopyala
COPY gunicorn_config.py .

# Flask uygulamasını Gunicorn ile çalıştır (production)
# Development için: CMD ["python", "flask_app.py"]
CMD ["gunicorn", "-c", "gunicorn_config.py", "flask_app:app"]

