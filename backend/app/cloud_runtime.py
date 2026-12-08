"""Run the complete application on a cloud host, without any Mac dependency."""
import os
import signal
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path


def configure_environment():
    origin = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if origin:
        os.environ.setdefault("FRONTEND_URL", origin)
        os.environ.setdefault("ALLOWED_ORIGINS", origin)
    os.environ.setdefault("APP_ENV", "production")
    os.environ.setdefault("COOKIE_SECURE", "true")


def main():
    configure_environment()
    root = Path(__file__).resolve().parents[2]
    from app.core.config import get_settings
    from app.frontend import attach_frontend

    settings = get_settings()
    if settings.app_env != "production":
        raise SystemExit("Cloud hosting requires APP_ENV=production")
    dist = root / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Frontend build is missing from the deployment image")
    from sqlalchemy.engine import make_url
    from urllib.parse import urlsplit
    if make_url(settings.database_url).host in (None, "localhost", "127.0.0.1", "::1"):
        raise SystemExit("Set DATABASE_URL to the managed cloud PostgreSQL database")
    if settings.ai_configured and settings.ai_provider == "ollama":
        if urlsplit(settings.ollama_url).hostname in (None, "localhost", "127.0.0.1", "::1"):
            raise SystemExit("Cloud AI requires a remote Ollama endpoint or a cloud provider key")
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root / "backend", check=True)
    subprocess.run([sys.executable, "-m", "app.database.bootstrap"], cwd=root / "backend", check=True)
    if os.environ.get("INITIALIZE_SYNTHETIC_DEMO", "").lower() == "true":
        from sqlalchemy import select
        from app.database.session import SessionLocal
        from app.models.entities import User
        with SessionLocal() as db:
            empty = db.scalar(select(User.id).limit(1)) is None
        if empty:
            # Deliberate sample-data provisioning before the public server starts.
            # The seed still refuses production mode and nonempty databases.
            seed_env = dict(os.environ, APP_ENV="development")
            subprocess.run([sys.executable, "-m", "app.database.seed"], cwd=root / "backend", env=seed_env, check=True)
    from app.main import app
    import uvicorn

    attach_frontend(app, dist)

    class CloudServer(uvicorn.Server):
        @contextmanager
        def capture_signals(self):
            yield

    server = CloudServer(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000"))))
    worker = None
    if settings.ai_configured:
        worker = subprocess.Popen([sys.executable, "-m", "app.ai.worker"], cwd=root / "backend", env=os.environ.copy())

    def stop(signum, frame):
        server.should_exit = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        server.run()
    finally:
        if worker:
            worker.terminate()
            try:
                worker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()


if __name__ == "__main__":
    main()
