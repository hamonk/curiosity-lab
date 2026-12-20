"""Walk and cycling loops in Coppell, TX across all distances, ranked by time away from traffic."""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from lab import osm, style

HERE = Path(__file__).parent
PLACE = "Coppell, Texas"
BUFFER_DEG = 0.01  # about 1 km of extra network around the city limits
MILE = 1609.344
MIN_MILES = 0.3
MAX_MILES = 12.5
SHORT_TARGETS_MI = [0.45, 0.75, 1.15, 1.65, 2.3, 3.2]
LONG_TARGETS_MI = [4.5, 6.2, 8.5, 11.5]
LONG_START_STEP = 4
START_SPACING_M = 350
TURNAROUNDS_PER_START = 8
TURNAROUND_REACH = 0.42  # network distance to the turnaround, as a share of the loop
MAX_OVERLAP = 0.6
LENGTH_BANDS = [
    (0.3, 0.75),
    (0.75, 1.25),
    (1.25, 1.75),
    (1.75, 2.5),
    (2.5, 3.5),
    (3.5, 4.5),
    (4.5, 6.0),
    (6.0, 8.0),
    (8.0, 10.0),
    (10.0, 12.5),
]
MAX_LOOPS_PER_BAND = 150

# Cost per metre: 1 on a dedicated walk/cycling path, more where you share space with cars.
CLASSES = {
    "trail": {"factor": 1.0, "label": "Walk / cycling path"},
    "sidewalk": {"factor": 2.0, "label": "Sidewalk"},
    "quiet": {"factor": 2.0, "label": "Quiet road"},
    "busy": {"factor": 6.0, "label": "Busy street"},
}
CROSSING_PENALTY_M = 80
ROAD_FACTORS = {
    "residential": ("quiet", 2.0),
    "living_street": ("quiet", 1.6),
    "service": ("quiet", 2.2),
    "unclassified": ("busy", 4.0),
    "tertiary": ("busy", 5.0),
    "tertiary_link": ("busy", 5.0),
    "secondary": ("busy", 10.0),
    "secondary_link": ("busy", 10.0),
    "primary": ("busy", 14.0),
    "primary_link": ("busy", 14.0),
}
PATHS = {"footway", "path", "cycleway", "pedestrian", "track", "bridleway"}
NO_ACCESS = {"private", "no"}
SKIPPED_SERVICE = {"driveway", "parking_aisle", "drive-through", "emergency_access"}


def classify(tags: dict) -> tuple[str, float, bool] | None:
    """(class, cost factor, is_crossing) for a way, or None if runners/cyclists shouldn't use it."""
    highway = tags.get("highway")
    if tags.get("area") == "yes" or tags.get("foot") in NO_ACCESS:
        return None
    if tags.get("access") in NO_ACCESS and tags.get("foot") not in (
        "yes",
        "designated",
        "permissive",
    ):
        return None
    if highway in PATHS:
        kind = tags.get("footway") or tags.get("path") or tags.get("cycleway")
        if kind == "crossing":
            return "sidewalk", CLASSES["sidewalk"]["factor"], True
        if kind in ("sidewalk", "traffic_island"):
            return "sidewalk", CLASSES["sidewalk"]["factor"], False
        return "trail", CLASSES["trail"]["factor"], False
    if highway == "service" and tags.get("service") in SKIPPED_SERVICE:
        return None
    if highway not in ROAD_FACTORS:
        return None
    kind, factor = ROAD_FACTORS[highway]
    if kind == "busy" and tags.get("sidewalk") in ("both", "left", "right", "yes"):
        return "sidewalk", 2.5, False
    return kind, factor, False


def metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6_371_000 * 2 * math.asin(math.sqrt(h))


def inside(point: tuple[float, float], ring: list[list[float]]) -> bool:
    lat, lon = point
    hit = False
    for (x1, y1), (x2, y2) in pairwise(ring):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def load_network(refresh: bool = False) -> tuple[nx.Graph, dict, list]:
    city = osm.place(PLACE)
    south, north, west, east = map(float, city["boundingbox"])
    bbox = f"{south - BUFFER_DEG},{west - BUFFER_DEG},{north + BUFFER_DEG},{east + BUFFER_DEG}"
    query = f'[out:json][timeout:180];way["highway"]({bbox});out body;>;out skel qt;'
    data = osm.overpass(query, refresh=refresh)
    print(f"OpenStreetMap data as of {data.get('osm3s', {}).get('timestamp_osm_base', 'unknown')}")
    coords = {e["id"]: (e["lat"], e["lon"]) for e in data["elements"] if e["type"] == "node"}
    graph = nx.Graph()
    for way in (e for e in data["elements"] if e["type"] == "way"):
        tags = way.get("tags", {})
        found = classify(tags)
        if not found:
            continue
        kind, factor, crossing = found
        for i, (a, b) in enumerate(pairwise(way["nodes"])):
            length = metres(coords[a], coords[b])
            cost = length * factor + (CROSSING_PENALTY_M if crossing and i == 0 else 0)
            if graph.has_edge(a, b) and graph[a][b]["cost"] <= cost:
                continue
            graph.add_edge(
                a,
                b,
                length=length,
                cost=cost,
                kind=kind,
                crossing=crossing and i == 0,
                name=tags.get("name"),
            )
    graph = graph.subgraph(max(nx.connected_components(graph), key=len)).copy()
    ring = city["geojson"]["coordinates"][0]
    return graph, coords, ring


def contract(graph: nx.Graph) -> nx.Graph:
    """Merge chains of degree-2 nodes into single edges that remember their node chain."""
    junctions = {n for n in graph if graph.degree(n) != 2}
    out = nx.Graph()
    done = set()

    def add(chain: list[int]) -> None:
        a, b = chain[0], chain[-1]
        if a == b:
            return
        if out.has_edge(a, b):
            if len(chain) == 2:  # keep the direct edge, split the longer chain already there
                existing = out[a][b]["chain"]
                out.remove_edge(a, b)
                add(chain)
                add(existing)
                return
            mid = len(chain) // 2
            add(chain[: mid + 1])
            add(chain[mid:])
            return
        attrs = {
            "chain": chain,
            "length": 0.0,
            "cost": 0.0,
            "crossings": 0,
            "kinds": {},
            "names": {},
        }
        for u, v in pairwise(chain):
            e = graph[u][v]
            attrs["length"] += e["length"]
            attrs["cost"] += e["cost"]
            attrs["crossings"] += e["crossing"]
            attrs["kinds"][e["kind"]] = attrs["kinds"].get(e["kind"], 0) + e["length"]
            if e["name"]:
                attrs["names"][e["name"]] = attrs["names"].get(e["name"], 0) + e["length"]
        out.add_edge(a, b, **attrs)

    for start in junctions:
        for nxt in graph.neighbors(start):
            if (start, nxt) in done:
                continue
            chain = [start, nxt]
            while chain[-1] not in junctions:
                prev, cur = chain[-2], chain[-1]
                chain.append(next(n for n in graph.neighbors(cur) if n != prev))
            for u, v in pairwise(chain):
                done.update({(u, v), (v, u)})
            add(chain)
    return out


def start_nodes(net: nx.Graph, coords: dict, ring: list) -> list[int]:
    lats = [p[1] for p in ring]
    lons = [p[0] for p in ring]
    dlat = START_SPACING_M / 111_320
    dlon = dlat / math.cos(math.radians(sum(lats) / len(lats)))
    junctions = [n for n in net if net.degree(n) >= 3]
    starts = set()
    lat = min(lats)
    while lat <= max(lats):
        lon = min(lons)
        while lon <= max(lons):
            if inside((lat, lon), ring):
                best = min(
                    junctions,
                    key=lambda n: (coords[n][0] - lat) ** 2 + ((coords[n][1] - lon) * 0.84) ** 2,
                )
                if metres(coords[best], (lat, lon)) < START_SPACING_M / 2:
                    starts.add(best)
            lon += dlon
        lat += dlat
    return sorted(starts)


def trail_cycles(graph: nx.Graph, coords: dict) -> list[dict]:
    """Elementary 100%-path loops from the dedicated walk/cycling path subgraph."""
    trail_edges = [(u, v) for u, v, d in graph.edges(data=True) if d["kind"] == "trail"]
    tg = graph.edge_subgraph(trail_edges)
    found = []
    for cyc in nx.cycle_basis(tg):
        ring_nodes = [*cyc, cyc[0]]
        length = cost = crossings = 0.0
        names: dict[str, float] = {}
        base_edges: set[tuple[int, int]] = set()
        for u, v in pairwise(ring_nodes):
            e = tg[u][v]
            length += e["length"]
            cost += e["cost"]
            crossings += e["crossing"]
            if e["name"]:
                names[e["name"]] = names.get(e["name"], 0) + e["length"]
            base_edges.add((u, v) if u < v else (v, u))
        miles = length / MILE
        if MIN_MILES <= miles <= MAX_MILES:
            found.append(
                {
                    "length": length,
                    "score": cost / length,
                    "mix": {k: (1.0 if k == "trail" else 0.0) for k in CLASSES},
                    "crossings": int(crossings),
                    "names": [n for n, _ in sorted(names.items(), key=lambda kv: -kv[1])[:4]],
                    "points": simplify([coords[n] for n in ring_nodes], 5),
                    "edges": frozenset(base_edges),
                }
            )
    return found


def loops_from(net: nx.Graph, coords: dict, start: int, targets_mi: list[float]) -> list[list[int]]:
    """Loops made of two node-disjoint cheap paths between `start` and turnaround points."""
    max_reach = 0.5 * max(targets_mi) * MILE
    min_reach = 0.32 * min(targets_mi) * MILE
    near = nx.single_source_dijkstra_path_length(net, start, cutoff=max_reach, weight="length")
    turnarounds: dict[tuple[float, int], int] = {}
    for node, dist in near.items():
        if dist < min_reach:
            continue
        dy = coords[node][0] - coords[start][0]
        dx = (coords[node][1] - coords[start][1]) * 0.84
        octant = int((math.degrees(math.atan2(dy, dx)) + 180) // (360 / TURNAROUNDS_PER_START))
        for target_mi in targets_mi:
            target = target_mi * MILE
            if not (0.32 * target <= dist <= 0.50 * target):
                continue
            slot = (target_mi, octant)
            if slot not in turnarounds or abs(dist - TURNAROUND_REACH * target) < abs(
                near[turnarounds[slot]] - TURNAROUND_REACH * target
            ):
                turnarounds[slot] = node
    unique_turns = set(turnarounds.values())
    if not unique_turns:
        return []
    _, cheapest = nx.single_source_dijkstra(net, start, weight="cost")
    loops = []
    for turn in unique_turns:
        if turn not in cheapest:
            continue
        out_path = cheapest[turn]
        blocked = set(out_path[1:-1])
        view = nx.restricted_view(
            net, blocked, [(out_path[0], out_path[1])] if len(out_path) == 2 else []
        )
        try:
            _, back = nx.bidirectional_dijkstra(view, start, turn, weight="cost")
        except nx.NetworkXNoPath:
            continue
        loops.append(out_path + back[::-1][1:])
    return loops


def describe(net: nx.Graph, coords: dict, loop: list[int]) -> dict:
    length = cost = crossings = 0.0
    kinds: dict[str, float] = {}
    names: dict[str, float] = {}
    points: list[tuple[float, float]] = []
    base_edges: set[tuple[int, int]] = set()
    for u, v in pairwise(loop):
        e = net[u][v]
        chain = e["chain"] if e["chain"][0] == u else e["chain"][::-1]
        points.extend(coords[n] for n in (chain if not points else chain[1:]))
        for a, b in pairwise(chain):
            base_edges.add((a, b) if a < b else (b, a))
        length += e["length"]
        cost += e["cost"]
        crossings += e["crossings"]
        for k, m in e["kinds"].items():
            kinds[k] = kinds.get(k, 0) + m
        for k, m in e["names"].items():
            names[k] = names.get(k, 0) + m
    return {
        "length": length,
        "score": cost / length,
        "mix": {k: round(kinds.get(k, 0) / length, 3) for k in CLASSES},
        "crossings": int(crossings),
        "names": [n for n, _ in sorted(names.items(), key=lambda kv: -kv[1])[:4]],
        "points": simplify(points, 5),
        "edges": frozenset(base_edges),
    }


def simplify(points: list[tuple[float, float]], tolerance_m: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker on lat/lon, tolerance in metres (fine at city scale)."""
    if len(points) < 3:
        return points
    scale = (111_320, 111_320 * math.cos(math.radians(points[0][0])))
    xy = [(p[0] * scale[0], p[1] * scale[1]) for p in points]
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        i, j = stack.pop()
        (y1, x1), (y2, x2) = xy[i], xy[j]
        norm = math.hypot(x2 - x1, y2 - y1)
        best, far = 0.0, None
        for k in range(i + 1, j):
            y0, x0 = xy[k]
            if norm < 1e-6:  # closed ring: measure from the shared endpoint
                d = math.hypot(x0 - x1, y0 - y1)
            else:
                d = abs((x2 - x1) * (y1 - y0) - (x1 - x0) * (y2 - y1)) / norm
            if d > best:
                best, far = d, k
        if far is not None and best > tolerance_m:
            keep[far] = True
            stack += [(i, far), (far, j)]
    return [p for p, k in zip(points, keep, strict=True) if k]


def overlap(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b)


def find_all_loops(graph: nx.Graph, net: nx.Graph, coords: dict, starts: list[int]) -> list[dict]:
    candidates = trail_cycles(graph, coords)
    print(f"Pure path cycles: {len(candidates)}")
    long_starts = set(starts[::LONG_START_STEP])
    for start in starts:
        targets = SHORT_TARGETS_MI + (LONG_TARGETS_MI if start in long_starts else [])
        for loop in loops_from(net, coords, start, targets):
            info = describe(net, coords, loop)
            miles = info["length"] / MILE
            if MIN_MILES <= miles <= MAX_MILES:
                candidates.append(info)
    kept_all: list[dict] = []
    prev_band: list[dict] = []
    for idx, (lo, hi) in enumerate(LENGTH_BANDS):
        last = idx == len(LENGTH_BANDS) - 1
        band_c = [
            c
            for c in candidates
            if lo <= c["length"] / MILE
            and (c["length"] / MILE <= hi if last else c["length"] / MILE < hi)
        ]
        band_c.sort(key=lambda c: c["score"])
        kept: list[dict] = []
        for c in band_c:
            if all(overlap(c["edges"], k["edges"]) < MAX_OVERLAP for k in kept) and all(
                overlap(c["edges"], k["edges"]) < MAX_OVERLAP for k in prev_band
            ):
                kept.append(c)
            if len(kept) == MAX_LOOPS_PER_BAND:
                break
        best_trail = max((k["mix"]["trail"] for k in kept), default=0.0)
        print(
            f"{lo:4.2f}–{hi:4.2f} mi: {len(band_c):4d} candidates, kept {len(kept):3d}; "
            f"best path share {best_trail:.0%}"
        )
        kept_all.extend(kept)
        prev_band = kept
    print(f"Total loops kept: {len(kept_all)}")
    return kept_all


def network_layer(graph: nx.Graph, coords: dict) -> dict:
    """Walk/cycling path polylines for the map overlay (the base map already shows the streets)."""
    lines: dict[str, list] = {"trail": []}
    seen = set()
    for u, v, e in graph.edges(data=True):
        if (u, v) in seen or e["kind"] not in lines:
            continue
        line = [u, v]
        seen.add((u, v))
        while True:
            tail = line[-1]
            nxt = [
                n
                for n in graph.neighbors(tail)
                if n != line[-2]
                and graph[tail][n]["kind"] == e["kind"]
                and (tail, n) not in seen
                and (n, tail) not in seen
                and graph.degree(tail) == 2
            ]
            if not nxt:
                break
            seen.add((tail, nxt[0]))
            line.append(nxt[0])
        pts = simplify([coords[n] for n in line], 3)
        lines[e["kind"]].append([[round(a, 5), round(b, 5)] for a, b in pts])
    return lines


def chart(graph: nx.Graph, coords: dict, loops: list[dict]) -> None:
    style.apply()
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = {"trail": "#2a9d8f", "sidewalk": "#c9c3b6", "quiet": "#d8d2c5", "busy": "#e9a3a3"}
    for kind in ["busy", "quiet", "sidewalk", "trail"]:
        for u, v, e in graph.edges(data=True):
            if e["kind"] == kind:
                (y1, x1), (y2, x2) = coords[u], coords[v]
                ax.plot([x1, x2], [y1, y2], color=colors[kind], lw=1.6 if kind == "trail" else 0.6)
    highlights = [
        ("~1 mi", 0.85, 1.25, "#e09f3e"),
        ("~5K", 2.8, 3.4, "#d1495b"),
        ("~10K", 5.5, 7.0, "#30638e"),
    ]
    for label, lo, hi, color in highlights:
        matches = [c for c in loops if lo <= c["length"] / MILE <= hi]
        if not matches:
            continue
        best = min(matches, key=lambda c: c["score"])
        ys, xs = zip(*best["points"], strict=True)
        ax.plot(xs, ys, color="white", lw=6, zorder=5)
        desc = (
            f"Best {label} loop ({best['length'] / MILE:.2f} mi, {best['mix']['trail']:.0%} path)"
        )
        ax.plot(xs, ys, color=color, lw=3, zorder=6, label=desc)
    ax.set_aspect(1 / math.cos(math.radians(32.96)))
    ax.axis("off")
    ax.legend(loc="lower left", frameon=False)
    ax.set_title("Walk & cycling loops in Coppell, TX")
    style.save(fig, HERE / "charts" / "loops.png", "OpenStreetMap contributors")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="download fresh OpenStreetMap data")
    graph, coords, ring = load_network(refresh=parser.parse_args().refresh)
    net = contract(graph)
    starts = start_nodes(net, coords, ring)
    print(f"Network: {net.number_of_edges()} segments, {len(starts)} starting points")
    loops = find_all_loops(graph, net, coords, starts)
    lengths_mi = [info["length"] / MILE for info in loops]
    out = {
        "classes": {k: v["label"] for k, v in CLASSES.items()},
        "center": [sum(p[1] for p in ring) / len(ring), sum(p[0] for p in ring) / len(ring)],
        "boundary": [[round(p[1], 5), round(p[0], 5)] for p in ring],
        "network": network_layer(graph, coords),
        "bounds": {
            "min_miles": math.floor(min(lengths_mi) * 10) / 10,
            "max_miles": math.ceil(max(lengths_mi) * 10) / 10,
        },
        "loops": [
            {
                "id": f"loop-{i}",
                "length_m": round(info["length"]),
                "score": round(info["score"], 3),
                "mix": info["mix"],
                "crossings": info["crossings"],
                "names": info["names"],
                "points": [[round(a, 5), round(b, 5)] for a, b in info["points"]],
            }
            for i, info in enumerate(loops)
        ],
    }
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data" / "loops.json").write_text(json.dumps(out, separators=(",", ":")))
    chart(graph, coords, loops)


if __name__ == "__main__":
    main()
