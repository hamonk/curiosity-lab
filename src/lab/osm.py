"""OpenStreetMap: Overpass API queries (tries several mirrors) and Nominatim place lookups."""

import json

import requests

from lab.cache import CACHE_DIR, HEADERS, fetch, key

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
NOMINATIM = "https://nominatim.openstreetmap.org/search"


def overpass(query: str, refresh: bool = False) -> dict:
    """Run an Overpass QL query (cached unless `refresh`) and return the JSON response."""
    path = CACHE_DIR / "osm" / f"overpass-{key(query)}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text())
    error = None
    for url in OVERPASS_MIRRORS:
        try:
            response = requests.post(url, data={"data": query}, headers=HEADERS, timeout=(15, 300))
            response.raise_for_status()
            data = response.json()
            if "error" in data.get("remark", ""):  # e.g. a timeout after a partial answer
                raise ValueError(f"Overpass error from {url}: {data['remark']}")
        except (requests.RequestException, ValueError) as exc:
            error = exc
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return data
    raise error


def place(query: str) -> dict:
    """First Nominatim match for `query`, with its boundary polygon as GeoJSON."""
    params = {"q": query, "format": "json", "polygon_geojson": 1, "limit": 1}
    return json.loads(fetch(NOMINATIM, f"osm/nominatim-{key(query)}.json", params).read_text())[0]
