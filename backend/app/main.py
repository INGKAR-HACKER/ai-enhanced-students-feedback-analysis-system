import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.core.config import get_settings
from app.database.session import engine
from app.api import auth, academic, feedback, admin, surveys, analytics, ai, reports

settings = get_settings()
app = FastAPI(title="AI Enhanced Students Feedback Analysis System", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url="/api/redoc")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type", "X-CSRF-Token"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("Origin")
        if origin and origin.rstrip("/") not in settings.origins:
            return JSONResponse({"detail": "Origin is not allowed"}, status_code=403)
        if len(await request.body()) > 131072:
            return JSONResponse({"detail": "Request body is too large"}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    if settings.cookie_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(IntegrityError)
async def integrity_error(request, exc):
    return JSONResponse({"detail": "This operation conflicts with existing records. Check for duplicates or dependent records"}, status_code=409)


@app.get("/api/health", tags=["Operations"])
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"status": "unhealthy", "database": "unavailable"}, status_code=503)
    return {"status": "ok", "database": "postgresql", "ai": "configured" if settings.ai_configured else "unconfigured", "email": "configured" if settings.smtp_host else "unconfigured", "release": os.environ.get("CAMPUS_RELEASE", "development"), "revision": os.environ.get("RENDER_GIT_COMMIT")}


app.include_router(auth.router, prefix="/api")
for router in (academic.router, feedback.router, admin.router, surveys.router, analytics.router, ai.router, reports.router):
    app.include_router(router, prefix="/api")
