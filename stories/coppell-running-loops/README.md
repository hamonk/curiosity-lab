# Walk & cycling loops in Coppell

**Question:** Where can I walk, run or bike a loop in Coppell, TX, that ends where it starts, never repeats a stretch, and fits my preferred distance and mix of walk/cycling paths vs. roads and busy streets?

**Interactive map:** [hamonk.github.io/curiosity-lab/coppell-running-loops](https://hamonk.github.io/curiosity-lab/coppell-running-loops/). Click where you want to start (or switch to All Coppell), filter by length and walk/cycling path vs. road and busy-street share, and download a GPX file.

![Best loops](charts/loops.png)

## How it works

1. Download every way tagged `highway` in and around Coppell from OpenStreetMap (Overpass API).
2. Give each stretch a cost per metre: 1 on dedicated walk and cycling paths, 2 on sidewalks and quiet residential roads, 4–14 on busy streets with traffic (by road class), plus 80 m for each road crossing. Private paths, driveways and parking aisles are skipped.
3. Extract all elementary 100%-path cycles from the trail subgraph, then from starting points every 350 m across the city search turnaround distances from 0.45 to 11.5 miles using two node-disjoint cheapest paths.
4. Keep loops from 0.3 to 12.5 miles across 10 length bands, rank them by average cost per metre, and drop near-duplicates (more than 60% shared segments).

## Caveats

- OpenStreetMap doesn't map every sidewalk. Where one is missing, a loop may follow the street it runs along.
- Check busy crossings yourself before heading out.

## Update after an OpenStreetMap edit

1. Fix or add the path on [openstreetmap.org](https://www.openstreetmap.org) (both ends must join existing paths).
2. On GitHub, go to **Actions → Refresh running loops → Run workflow**. It downloads fresh map data, recomputes the loops, commits them and redeploys the site (about 5 minutes).

## Reproduce locally

```sh
uv run stories/coppell-running-loops/story.py --refresh   # fresh OpenStreetMap data, about 2–3 minutes
uv run lab serve
```

Without `--refresh`, the script reuses the map data cached in `.cache/osm/`.
