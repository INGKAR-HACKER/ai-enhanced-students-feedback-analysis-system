"""Serve the built SPA alongside the API, with contained filesystem access."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def attach_frontend(app: FastAPI, directory: Path):
    dist = directory.resolve()
    if not (dist / "index.html").is_file():
        raise RuntimeError("The frontend must be built before serving the complete website")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "API route not found")
        file = (dist / path).resolve()
        if not file.is_relative_to(dist):
            raise HTTPException(404, "File not found")
        if file.is_file():
            return FileResponse(file)
        if path.startswith("assets/"):
            raise HTTPException(404, "Asset not found")
        return FileResponse(dist / "index.html")
