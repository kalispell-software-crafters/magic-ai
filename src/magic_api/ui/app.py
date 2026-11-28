"""UI server (default port 8000): serves the single-page card search UI.

The page calls the backend API directly. `/config.json` tells it where the
backend is, so the URL lives only in config.yaml.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from magic_api import __version__
from magic_api.utils.config import service_url

UI_DIR = Path(__file__).parent

app = FastAPI(title="Magic API UI", version=__version__)


class ClientConfig(BaseModel):
    backend_url: str


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(UI_DIR / "index.html", media_type="text/html")


@app.get("/app.js", include_in_schema=False)
def script() -> FileResponse:
    return FileResponse(UI_DIR / "app.js", media_type="application/javascript")


@app.get("/config.json", response_model=ClientConfig, summary="Browser runtime config")
def client_config() -> ClientConfig:
    """Where the page should send API calls (the `backend` section of config.yaml)."""
    return ClientConfig(backend_url=service_url("backend"))
