# Car-free running loops in Coppell

**Question:** Where can I run a 1, 2 or 3-mile loop in Coppell, TX, that ends where it starts, never repeats a stretch, and stays away from cars as much as possible?

**Interactive map:** [hamonk.github.io/curiosity-lab/coppell-running-loops](https://hamonk.github.io/curiosity-lab/coppell-running-loops/). Click where you want to start; the map lists the loops passing nearby, best first, with a GPX download.

![Best loops](charts/loops.png)

## How it works

1. Download every way tagged `highway` in and around Coppell from OpenStreetMap (Overpass API).
2. Give each stretch a cost per metre: 1 on trails and park paths, 2 on sidewalks and quiet residential streets, 4–14 on streets with traffic (by road class), plus 80 m for each road crossing. Private paths, driveways and parking aisles are skipped.
3. From starting points every 350 m across the city, go out on the cheapest route to a turnaround point and come back on the cheapest route that shares no street with the way out.
4. Keep loops within 10% of 1, 2 or 3 miles, rank them by average cost per metre, and drop near-duplicates (more than 60% shared segments).

## Caveats

- OpenStreetMap doesn't map every sidewalk. Where one is missing, a loop may follow the street it runs along.
- Check busy crossings yourself before running.

## Update after an OpenStreetMap edit

1. Fix or add the path on [openstreetmap.org](https://www.openstreetmap.org) (both ends must join existing paths).
2. On GitHub, go to **Actions → Refresh running loops → Run workflow**. It downloads fresh map data, recomputes the loops, commits them and redeploys the site (about 5 minutes).

## Reproduce locally

```sh
uv run stories/coppell-running-loops/story.py --refresh   # fresh OpenStreetMap data, about 3 minutes
uv run lab serve
```

Without `--refresh`, the script reuses the map data cached in `.cache/osm/`.
