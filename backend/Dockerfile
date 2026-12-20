FROM python:3.12-slim
WORKDIR /app
# libglib is needed by OpenCV (headless) on slim images.
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
COPY core /app/core
COPY backend /app/backend
# [onnx] adds ONNX Runtime for the recognition models (mounted at runtime, never baked in).
RUN pip install --no-cache-dir "./core[onnx]" ./backend
ENV MODEL_DIR=/models MEDIA_DIR=/media
EXPOSE 8000
# Apply migrations, then start the API.
CMD ["sh", "-c", "alembic -c backend/alembic.ini upgrade head && exec uvicorn gate_api.main:app --host 0.0.0.0 --port 8000"]
