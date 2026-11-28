"""Loads config.yaml, applies environment overrides, and exposes it.

    from magic_api.utils.config import get, service_url
    get("backend", "port")      # 8001
    service_url("backend")      # "http://127.0.0.1:8001"
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PACKAGE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PACKAGE_DIR.parents[1]  # <repo>/src/magic_api -> <repo>
DEFAULT_CONFIG_PATH = PACKAGE_DIR / "config.yaml"


def _coerce(raw: str, default: Any) -> Any:
    """Convert an env string to the type of the YAML default."""
    if isinstance(default, bool):
        return raw.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(default, int):
        return int(raw)
    if isinstance(default, list):
        return [item.strip() for item in raw.split(",") if item.strip()]
    return raw


@lru_cache
def get_config() -> dict[str, dict[str, Any]]:
    """Parse the YAML once, then apply MAGIC_<SECTION>_<KEY> overrides."""
    path = Path(os.environ.get("MAGIC_API_CONFIG") or DEFAULT_CONFIG_PATH)
    with path.open() as fp:
        config = yaml.safe_load(fp)
    for section, values in config.items():
        for key, default in values.items():
            raw = os.environ.get(f"MAGIC_{section}_{key}".upper())
            if raw is not None:
                values[key] = _coerce(raw, default)
    return config


def get(section: str, key: str) -> Any:
    return get_config()[section][key]


def service_url(section: str) -> str:
    """Base URL a browser or other service uses to reach `ui` or `backend`."""
    host = get(section, "host")
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    return f"http://{host}:{get(section, 'port')}"


def resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def database_path() -> Path:
    """Filesystem path of the sqlite file named by database.url."""
    url = get("database", "url")
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        raise ValueError(f"Only sqlite:/// URLs are supported, got {url!r}")
    return resolve_path(url[len(prefix):])
