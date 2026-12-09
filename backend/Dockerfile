FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LD_LIBRARY_PATH=/srv/llama OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./requirements.txt
COPY backend/requirements-builtin.txt ./requirements-builtin.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-builtin.txt && useradd --create-home campus
COPY backend/app/ai/download_builtin.py backend/app/ai/builtin_manifest.json backend/app/ai/builtin_runtime.json /tmp/builtin-models/
RUN python /tmp/builtin-models/download_builtin.py /srv/models --runtime-directory /srv/llama
COPY --chown=campus:campus backend/ ./backend/
COPY database/ ./database/
COPY --from=frontend /build/dist ./frontend/dist/
USER campus
WORKDIR /srv/backend
EXPOSE 8000
CMD ["python", "-m", "app.cloud_runtime"]
