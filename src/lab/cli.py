import argparse
import html
import json
import re
import shutil
import sys

from lab import site
from lab.cache import ROOT

STORIES = ROOT / "stories"
TEMPLATE = STORIES / "_template"


def new_story(slug: str, title: str) -> None:
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        sys.exit("Slug must be lowercase words separated by dashes, e.g. road-deaths")
    if (site.SITE / slug).exists():
        sys.exit(f"'{slug}' is already used by the site (site/{slug}); pick another slug")
    target = STORIES / slug
    if target.exists():
        sys.exit(f"{target} already exists")
    shutil.copytree(TEMPLATE, target)
    for path in target.rglob("*"):
        if path.suffix in (".md", ".html"):
            safe = html.escape(title) if path.suffix == ".html" else title
            path.write_text(path.read_text().replace("{{title}}", safe).replace("{{slug}}", slug))
    meta_path = target / "story.json"
    meta = json.loads(meta_path.read_text())
    meta["title"] = title
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(f"Created {target.relative_to(ROOT)}\nRun it: uv run stories/{slug}/story.py")


def main() -> None:
    parser = argparse.ArgumentParser(prog="lab")
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="Start a new story folder from the template")
    new.add_argument("slug")
    new.add_argument("--title", help="Story title (defaults to the slug)")
    sub.add_parser("build", help="Build the static site into _site/")
    serve = sub.add_parser("serve", help="Build the site and serve it locally")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "new":
        new_story(args.slug, args.title or args.slug.replace("-", " ").capitalize())
    elif args.command == "build":
        print(f"Built {len(site.build())} stories into {site.OUT.relative_to(ROOT)}/")
    elif args.command == "serve":
        site.serve(args.port)
