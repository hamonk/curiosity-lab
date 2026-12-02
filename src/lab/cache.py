import hashlib
import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / ".cache"
HEADERS = {"User-Agent": "Mozilla/5.0 (curiosity-lab)"}


def fetch(url: str, name: str, params: list | dict | None = None) -> Path:
    """Download `url` once into `.cache/<name>` and return the local path."""
    path = CACHE_DIR / name
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, params=params, headers=HEADERS, timeout=600)
    response.raise_for_status()
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(response.content)
    tmp.replace(path)
    return path


def key(*parts) -> str:
    """Short stable hash for building cache file names from query parameters."""
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:10]
