import json

import pytest

from lab import cli


@pytest.fixture
def stories(tmp_path, monkeypatch):
    stories = tmp_path / "stories"
    template = stories / "_template"
    template.mkdir(parents=True)
    (template / "README.md").write_text("# {{title}}\nuv run stories/{{slug}}/story.py")
    (template / "index.html").write_text("<title>{{title}}</title>")
    (template / "story.json").write_text('{"title": "", "question": "?"}')
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "STORIES", stories)
    monkeypatch.setattr(cli, "TEMPLATE", template)
    return stories


def test_new_story_copies_template(stories):
    cli.new_story("coffee-prices", 'Coffee "prices" <2024>')

    story = stories / "coffee-prices"
    assert (story / "README.md").read_text() == (
        '# Coffee "prices" <2024>\nuv run stories/coffee-prices/story.py'
    )
    assert (story / "index.html").read_text() == (
        "<title>Coffee &quot;prices&quot; &lt;2024&gt;</title>"
    )
    assert json.loads((story / "story.json").read_text()) == {
        "title": 'Coffee "prices" <2024>',
        "question": "?",
    }


def test_new_story_rejects_bad_slug(stories):
    with pytest.raises(SystemExit):
        cli.new_story("Bad Slug", "x")


def test_new_story_rejects_slug_used_by_site(stories, tmp_path, monkeypatch):
    (tmp_path / "site" / "assets").mkdir(parents=True)
    monkeypatch.setattr(cli.site, "SITE", tmp_path / "site")
    with pytest.raises(SystemExit):
        cli.new_story("assets", "x")
