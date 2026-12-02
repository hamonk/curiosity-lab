import pytest

from lab import cli


def test_new_story_copies_template(tmp_path, monkeypatch):
    stories = tmp_path / "stories"
    (stories / "_template").mkdir(parents=True)
    (stories / "_template" / "README.md").write_text(
        "# {{title}}\nuv run stories/{{slug}}/story.py"
    )
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "STORIES", stories)
    monkeypatch.setattr(cli, "TEMPLATE", stories / "_template")

    cli.new_story("coffee-prices", "Coffee prices")

    readme = (stories / "coffee-prices" / "README.md").read_text()
    assert readme == "# Coffee prices\nuv run stories/coffee-prices/story.py"


def test_new_story_rejects_bad_slug():
    with pytest.raises(SystemExit):
        cli.new_story("Bad Slug", "x")
