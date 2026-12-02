"""Builds the static site (GitHub Pages): site/ plus every story folder that has an index.html."""

import functools
import http.server
import json
import shutil
from pathlib import Path

from lab.cache import ROOT

SITE = ROOT / "site"
STORIES = ROOT / "stories"
OUT = ROOT / "_site"


def build(out: Path = OUT, stories_dir: Path = STORIES, site_dir: Path = SITE) -> list[dict]:
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(site_dir, out)
    stories = []
    for story in sorted(stories_dir.iterdir()):
        if story.name.startswith(("_", ".")) or not (story / "index.html").exists():
            continue
        meta = json.loads((story / "story.json").read_text())
        shutil.copytree(
            story, out / story.name, ignore=shutil.ignore_patterns("*.py", "__pycache__")
        )
        stories.append({"slug": story.name, **meta})
    (out / "stories.json").write_text(json.dumps(stories, indent=2))
    return stories


def serve(port: int = 8000) -> None:
    stories = build()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)
    print(f"Built {len(stories)} stories. Serving http://localhost:{port} (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("", port), handler).serve_forever()
