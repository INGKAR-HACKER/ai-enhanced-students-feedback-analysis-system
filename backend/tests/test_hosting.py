from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.cloud_runtime import configure_environment
from app.core.config import Settings
from app.frontend import attach_frontend


@pytest.mark.parametrize("scheme", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_managed_postgres_urls_use_installed_driver(scheme):
    settings = Settings(_env_file=None, database_url=scheme + "user:password@cloud-db/demo?sslmode=require")
    assert settings.database_url == "postgresql+psycopg://user:password@cloud-db/demo?sslmode=require"


def test_render_origin_uses_https_and_respects_custom_domains(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://demo.onrender.com/")
    for key in ("FRONTEND_URL", "ALLOWED_ORIGINS", "APP_ENV", "COOKIE_SECURE"):
        # Track keys even when absent so configure_environment's new values
        # are removed after this test instead of leaking secure cookies to HTTP tests.
        monkeypatch.setenv(key, "test-placeholder")
        monkeypatch.delenv(key, raising=False)
    configure_environment()
    settings = Settings(_env_file=None)
    assert settings.frontend_url == "https://demo.onrender.com"
    assert settings.origins == ["https://demo.onrender.com"]
    assert settings.app_env == "production"
    assert settings.cookie_secure
    monkeypatch.setenv("FRONTEND_URL", "https://campus.example.edu")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://campus.example.edu")
    configure_environment()
    assert Settings(_env_file=None).frontend_url == "https://campus.example.edu"


def test_spa_routes_and_assets_cannot_expose_files_or_hide_api_errors(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>Campus Insight</h1>")
    (dist / "assets").mkdir()
    (dist / "assets" / "app.js").write_text("console.log('campus')")
    secret = tmp_path / "private.txt"
    secret.write_text("must remain private")
    (dist / "assets" / "linked.txt").symlink_to(secret)
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    attach_frontend(app, dist)
    with TestClient(app) as client:
        assert client.get("/app/dashboard").text == "<h1>Campus Insight</h1>"
        assert client.get("/assets/app.js").text == "console.log('campus')"
        assert client.get("/api/health").json() == {"status": "ok"}
        for path in ("/api/missing", "/api", "/assets/missing.js", "/%2e%2e/private.txt", "/assets/linked.txt"):
            response = client.get(path)
            assert response.status_code == 404
            assert "must remain private" not in response.text
