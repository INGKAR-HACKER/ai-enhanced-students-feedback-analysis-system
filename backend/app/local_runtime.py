"""Serve the built frontend and API on one local origin with a managed AI worker."""
import os
import argparse
import signal
import time
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys

from dotenv import dotenv_values


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser()
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--public-origin", help="HTTPS origin of an explicitly shared demo tunnel")
    parser.add_argument("--port", type=int, default=5174)
    parser.add_argument("--no-worker", action="store_true", help="Use the worker managed by the local launcher")
    parser.add_argument("--env-file", type=Path, help="Isolated settings file for a public demonstration")
    args = parser.parse_args()
    if args.public_origin:
        if not args.env_file:
            parser.error("Public demos require --env-file pointing to isolated demonstration settings")
        from urllib.parse import urlsplit
        endpoint = urlsplit(args.public_origin)
        if endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.path or endpoint.query or endpoint.fragment:
            parser.error("--public-origin must be an HTTPS origin without credentials or a path")
    pid_file = root / (".public-runtime.pid" if args.public_origin else ".local-runtime.pid")
    if pid_file.exists():
        pid = int(pid_file.read_text())
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pid_file.unlink(missing_ok=True)
        else:
            if not args.restart:
                raise SystemExit("Campus Insight is already running at http://127.0.0.1:5174/login")
            os.kill(pid, signal.SIGTERM)
            for _ in range(100):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    pid_file.unlink(missing_ok=True)
                    break
                time.sleep(0.1)
            if pid_file.exists():
                raise SystemExit("The previous server is still stopping. Try again shortly.")
    os.environ.update({key: value for key, value in dotenv_values(args.env_file or root / ".env").items() if value is not None})
    origin = args.public_origin or f"http://127.0.0.1:{args.port}"
    origins = {x.strip() for x in os.environ.get("ALLOWED_ORIGINS", "").split(",") if x.strip()}
    os.environ.update(FRONTEND_URL=origin, ALLOWED_ORIGINS=",".join(sorted(origins | {origin})))
    if args.public_origin:
        os.environ.update(APP_ENV="production", COOKIE_SECURE="true", ALLOWED_ORIGINS=origin)
    from app.main import app
    from app.core.config import get_settings
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    import uvicorn

    if not args.public_origin and get_settings().app_env != "development":
        raise SystemExit("The local launcher requires APP_ENV=development")
    if get_settings().ai_provider == "ollama" and get_settings().ai_enabled:
        import httpx
        settings = get_settings()
        try:
            httpx.get(settings.ollama_url.rstrip("/") + "/api/version", timeout=2, trust_env=False).raise_for_status()
        except httpx.HTTPError:
            import shutil
            from urllib.parse import urlparse
            endpoint = urlparse(settings.ollama_url)
            if endpoint.hostname not in ("127.0.0.1", "localhost") or endpoint.port not in (None, 11434):
                raise SystemExit("Start the configured Ollama service before opening the site")
            bundle = root.parents[1] / "work" / "tools" / "ollama" / "ollama"
            executable = str(bundle) if bundle.is_file() else shutil.which("ollama")
            if not executable:
                raise SystemExit("Install Ollama and pull the configured model first")
            ollama_env = dict(os.environ, OLLAMA_NO_CLOUD="1", OLLAMA_HOST="127.0.0.1:11434", OLLAMA_NUM_PARALLEL="1", OLLAMA_MAX_LOADED_MODELS="1")
            if bundle.is_file():
                ollama_env["OLLAMA_MODELS"] = str(root.parents[1] / "work" / "ollama-models")
            log = (root / "backend" / "ollama-local.log").open("ab")
            with log:
                process = subprocess.Popen([executable, "serve"], env=ollama_env, stdout=log, stderr=log, start_new_session=True)
            for _ in range(60):
                if process.poll() is not None:
                    raise SystemExit("Ollama could not start. Check backend/ollama-local.log")
                try:
                    httpx.get(settings.ollama_url.rstrip("/") + "/api/version", timeout=2, trust_env=False).raise_for_status()
                    break
                except httpx.HTTPError:
                    time.sleep(1)
            else:
                raise SystemExit("Ollama has not become ready. Check backend/ollama-local.log")
    dist = (root / "frontend" / "dist").resolve()
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the frontend first using npm run build")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "API route not found")
        file = (dist / path).resolve()
        if not file.is_relative_to(dist):
            raise HTTPException(404, "File not found")
        return FileResponse(file if file.is_file() else dist / "index.html")

    class LocalServer(uvicorn.Server):
        @contextmanager
        def capture_signals(self):
            yield

    server = LocalServer(uvicorn.Config(app, host="127.0.0.1", port=args.port))

    def stop(signum, frame):
        server.should_exit = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    worker = None if args.no_worker else subprocess.Popen([sys.executable, "-m", "app.ai.worker"], cwd=root / "backend", env=os.environ.copy(), start_new_session=True)
    pid_file.write_text(str(os.getpid()))
    try:
        print(f"Open {origin}/login. Keep this terminal open.", flush=True)
        server.run()
    finally:
        if worker:
            worker.terminate()
            try:
                worker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
        pid_file.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
