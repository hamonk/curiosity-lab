"""Car-free running loops in Coppell, TX: 1, 2 and 3 mile loops that end where they start."""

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
TARGET_MILES = [1, 2, 3]
TOLERANCE = 0.10
START_SPACING_M = 350
TURNAROUNDS_PER_START = 8
TURNAROUND_REACH = (0.36, 0.46)  # network distance to the turnaround, as a share of the loop
MAX_OVERLAP = 0.6
MAX_LOOPS_PER_DISTANCE = 200

# Cost per metre: 1 on a trail, more where you share space with cars.
CLASSES = {
    "trail": {"factor": 1.0, "label": "Trail or park path"},
    "sidewalk": {"factor": 2.0, "label": "Sidewalk"},
    "quiet": {"factor": 2.0, "label": "Quiet street"},
    "busy": {"factor": 6.0, "label": "Street with traffic"},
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
    """(class, cost factor, is_crossing) for a way, or None if runners can't or shouldn't use it."""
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
        if kind == "sidewalk":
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


def loops_from(net: nx.Graph, coords: dict, start: int, target: float) -> list[list[int]]:
    """Loops made of two node-disjoint cheap paths between `start` and a turnaround point."""
    near = nx.single_source_dijkstra_path_length(net, start, cutoff=0.5 * target, weight="length")
    turnarounds = {}
    for node, dist in near.items():
        if dist < 0.3 * target:
            continue
        dy = coords[node][0] - coords[start][0]
        dx = (coords[node][1] - coords[start][1]) * 0.84
        octant = int((math.degrees(math.atan2(dy, dx)) + 180) // (360 / TURNAROUNDS_PER_START))
        for reach in TURNAROUND_REACH:
            slot = (octant, reach)
            if slot not in turnarounds or abs(dist - reach * target) < abs(
                near[turnarounds[slot]] - reach * target
            ):
                turnarounds[slot] = node
    _, cheapest = nx.single_source_dijkstra(net, start, weight="cost")
    loops = []
    for turn in set(turnarounds.values()):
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
    for u, v in pairwise(loop):
        e = net[u][v]
        chain = e["chain"] if e["chain"][0] == u else e["chain"][::-1]
        points.extend(coords[n] for n in (chain if not points else chain[1:]))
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
        "points": simplify(points, 4),
        "edges": frozenset(tuple(sorted(p)) for p in pairwise(loop)),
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


def best_loops(net: nx.Graph, coords: dict, starts: list[int], miles: int) -> list[dict]:
    target = miles * MILE
    candidates = []
    for start in starts:
        for loop in loops_from(net, coords, start, target):
            info = describe(net, coords, loop)
            if abs(info["length"] - target) <= TOLERANCE * target:
                candidates.append(info)
    candidates.sort(key=lambda c: c["score"])
    kept: list[dict] = []
    for c in candidates:
        if all(
            len(c["edges"] & k["edges"]) / len(c["edges"] | k["edges"]) < MAX_OVERLAP for k in kept
        ):
            kept.append(c)
        if len(kept) == MAX_LOOPS_PER_DISTANCE:
            break
    print(
        f"{miles} mi: {len(candidates)} candidate loops, kept {len(kept)}; "
        f"best trail share {kept[0]['mix']['trail']:.0%}"
    )
    return kept


def network_layer(graph: nx.Graph, coords: dict) -> dict:
    """Trail polylines for the map overlay (the base map already shows the streets)."""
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


def chart(graph: nx.Graph, coords: dict, loops: dict[int, list[dict]]) -> None:
    style.apply()
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = {"trail": "#2a9d8f", "sidewalk": "#c9c3b6", "quiet": "#d8d2c5", "busy": "#e9a3a3"}
    for kind in ["busy", "quiet", "sidewalk", "trail"]:
        for u, v, e in graph.edges(data=True):
            if e["kind"] == kind:
                (y1, x1), (y2, x2) = coords[u], coords[v]
                ax.plot([x1, x2], [y1, y2], color=colors[kind], lw=1.6 if kind == "trail" else 0.6)
    for miles, color in zip(TARGET_MILES, ["#e09f3e", "#d1495b", "#30638e"], strict=True):
        best = loops[miles][0]
        ys, xs = zip(*best["points"], strict=True)
        ax.plot(xs, ys, color="white", lw=6, zorder=5)
        ax.plot(xs, ys, color=color, lw=3, zorder=6, label=f"Best {miles}-mile loop")
    ax.set_aspect(1 / math.cos(math.radians(32.96)))
    ax.axis("off")
    ax.legend(loc="lower left", frameon=False)
    ax.set_title("Car-free running loops in Coppell, TX")
    style.save(fig, HERE / "charts" / "loops.png", "OpenStreetMap contributors")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="download fresh OpenStreetMap data")
    graph, coords, ring = load_network(refresh=parser.parse_args().refresh)
    net = contract(graph)
    starts = start_nodes(net, coords, ring)
    print(f"Network: {net.number_of_edges()} segments, {len(starts)} starting points")
    loops = {miles: best_loops(net, coords, starts, miles) for miles in TARGET_MILES}
    out = {
        "classes": {k: v["label"] for k, v in CLASSES.items()},
        "center": [sum(p[1] for p in ring) / len(ring), sum(p[0] for p in ring) / len(ring)],
        "boundary": [[round(p[1], 5), round(p[0], 5)] for p in ring],
        "network": network_layer(graph, coords),
        "loops": [
            {
                "id": f"{miles}-{i}",
                "miles": miles,
                "length_m": round(info["length"]),
                "score": round(info["score"], 3),
                "mix": info["mix"],
                "crossings": info["crossings"],
                "names": info["names"],
                "points": [[round(a, 5), round(b, 5)] for a, b in info["points"]],
            }
            for miles in TARGET_MILES
            for i, info in enumerate(loops[miles])
        ],
    }
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data" / "loops.json").write_text(json.dumps(out, separators=(",", ":")))
    chart(graph, coords, loops)


if __name__ == "__main__":
    main()
