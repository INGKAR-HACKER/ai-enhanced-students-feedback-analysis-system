FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home campus
COPY backend/ ./backend/
COPY database/ ./database/
RUN chown -R campus:campus /srv
USER campus
WORKDIR /srv/backend
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && python -m app.database.bootstrap && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
