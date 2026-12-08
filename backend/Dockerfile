FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home campus
COPY backend/ ./backend/
COPY database/ ./database/
COPY --from=frontend /build/dist ./frontend/dist/
RUN chown -R campus:campus /srv
USER campus
WORKDIR /srv/backend
EXPOSE 8000
CMD ["python", "-m", "app.cloud_runtime"]
