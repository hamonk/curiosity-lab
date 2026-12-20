import importlib.util
from pathlib import Path

import networkx as nx

STORY_PATH = Path(__file__).parent.parent / "stories" / "coppell-running-loops" / "story.py"
spec = importlib.util.spec_from_file_location("coppell_loops_story", STORY_PATH)
assert spec and spec.loader
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)


def test_classify_paths_and_roads():
    assert story.classify({"highway": "cycleway"}) == ("trail", 1.0, False)
    assert story.classify({"highway": "path", "bicycle": "designated"}) == ("trail", 1.0, False)
    assert story.classify({"highway": "footway"}) == ("trail", 1.0, False)
    assert story.classify({"highway": "footway", "footway": "sidewalk"}) == ("sidewalk", 2.0, False)
    assert story.classify({"highway": "footway", "footway": "traffic_island"}) == (
        "sidewalk",
        2.0,
        False,
    )
    assert story.classify({"highway": "footway", "footway": "crossing"}) == ("sidewalk", 2.0, True)
    assert story.classify({"highway": "residential"}) == ("quiet", 2.0, False)
    assert story.classify({"highway": "secondary"}) == ("busy", 10.0, False)
    assert story.classify({"highway": "secondary", "sidewalk": "both"}) == ("sidewalk", 2.5, False)
    assert story.classify({"highway": "footway", "access": "private"}) is None
    assert story.classify({"highway": "service", "service": "parking_aisle"}) is None


def test_trail_cycles_finds_pure_path_loop():
    g = nx.Graph()
    coords = {
        0: (32.95, -97.00),
        1: (32.95, -96.995),
        2: (32.955, -96.995),
        3: (32.955, -97.00),
        4: (32.96, -97.00),
    }
    for u, v in [(0, 1), (1, 2), (2, 3), (3, 0)]:
        length = story.metres(coords[u], coords[v])
        g.add_edge(
            u, v, length=length, cost=length, kind="trail", crossing=False, name="Park Trail"
        )
    # Add a non-trail edge attached to the loop
    road_len = story.metres(coords[3], coords[4])
    g.add_edge(3, 4, length=road_len, cost=road_len * 2, kind="quiet", crossing=False, name="Main")

    cycles = story.trail_cycles(g, coords)
    assert len(cycles) == 1
    assert cycles[0]["mix"]["trail"] == 1.0
    assert cycles[0]["mix"]["busy"] == 0.0
    assert cycles[0]["names"] == ["Park Trail"]


def test_overlap_jaccard():
    a = frozenset({(1, 2), (2, 3), (3, 4)})
    b = frozenset({(2, 3), (3, 4), (4, 5)})
    assert story.overlap(a, b) == 0.5
