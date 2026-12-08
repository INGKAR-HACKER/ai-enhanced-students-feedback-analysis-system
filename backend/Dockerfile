FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM debian:bookworm-slim AS inference
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl cmake g++ make && rm -rf /var/lib/apt/lists/*
WORKDIR /build
RUN curl -fsSL https://github.com/ggml-org/llama.cpp/archive/refs/tags/b13077.tar.gz -o llama.tar.gz && tar -xzf llama.tar.gz --strip-components=1 && rm llama.tar.gz
RUN cmake -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DLLAMA_OPENSSL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF && cmake --build build --target llama-server -j2

FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt ./requirements.txt
COPY backend/requirements-builtin.txt ./requirements-builtin.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-builtin.txt && useradd --create-home campus
COPY backend/app/ai/download_builtin.py backend/app/ai/builtin_manifest.json /tmp/builtin-models/
RUN python /tmp/builtin-models/download_builtin.py /srv/models
COPY --chown=campus:campus backend/ ./backend/
COPY database/ ./database/
COPY --from=frontend /build/dist ./frontend/dist/
COPY --from=inference /build/build/bin/llama-server ./llama/llama-server
COPY --from=inference /build/LICENSE ./backend/assets/model-licenses/llama-MIT.txt
USER campus
WORKDIR /srv/backend
EXPOSE 8000
CMD ["python", "-m", "app.cloud_runtime"]
