import argparse
import re
import shutil
import sys

from lab.cache import ROOT

STORIES = ROOT / "stories"
TEMPLATE = STORIES / "_template"


def new_story(slug: str, title: str) -> None:
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        sys.exit("Slug must be lowercase words separated by dashes, e.g. road-deaths")
    target = STORIES / slug
    if target.exists():
        sys.exit(f"{target} already exists")
    shutil.copytree(TEMPLATE, target)
    for path in target.rglob("*"):
        if path.is_file():
            path.write_text(path.read_text().replace("{{title}}", title).replace("{{slug}}", slug))
    print(f"Created {target.relative_to(ROOT)}\nRun it: uv run stories/{slug}/story.py")


def main() -> None:
    parser = argparse.ArgumentParser(prog="lab")
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="Start a new story folder from the template")
    new.add_argument("slug")
    new.add_argument("--title", help="Story title (defaults to the slug)")
    args = parser.parse_args()
    if args.command == "new":
        new_story(args.slug, args.title or args.slug.replace("-", " ").capitalize())
