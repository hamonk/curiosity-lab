import json

from lab import site


def test_build_copies_site_and_published_stories(tmp_path):
    site_dir = tmp_path / "site"
    (site_dir / "assets").mkdir(parents=True)
    (site_dir / "index.html").write_text("home")
    stories = tmp_path / "stories"
    for name in ["_template", "draft", "road-deaths"]:
        (stories / name).mkdir(parents=True)
        (stories / name / "story.py").write_text("print()")
    for name in ["_template", "road-deaths"]:
        (stories / name / "index.html").write_text("page")
        (stories / name / "story.json").write_text(json.dumps({"title": name}))

    out = tmp_path / "_site"
    built = site.build(out, stories, site_dir)

    assert built == [{"slug": "road-deaths", "title": "road-deaths"}]
    assert json.loads((out / "stories.json").read_text()) == built
    assert (out / "index.html").read_text() == "home"
    assert (out / "road-deaths" / "index.html").exists()
    assert not (out / "road-deaths" / "story.py").exists()
    assert not (out / "draft").exists()
