# Curiosity Lab

Small explorations with public data. Each question becomes a **story**: one folder under [`stories/`](stories/) with an interactive page, a short write-up, the script that produced the numbers, and the charts.

**Site:** [hamonk.github.io/curiosity-lab](https://hamonk.github.io/curiosity-lab/), deployed by GitHub Actions on every push to `main`.

| Story | Question |
| --- | --- |
| [road-deaths](stories/road-deaths/) ([interactive](https://hamonk.github.io/curiosity-lab/road-deaths/)) | How does Texas compare with France on road deaths, per person and per km driven? And with other countries? |
| [coppell-running-loops](stories/coppell-running-loops/) ([map](https://hamonk.github.io/curiosity-lab/coppell-running-loops/)) | Where can I walk, run or bike a loop in Coppell, TX, filtered by length and path vs. road share? |
| [ubi](stories/ubi/) ([interactive](https://hamonk.github.io/curiosity-lab/ubi/)) | Universal Basic Income: what do 12 trials (incl. Europe), 44 years of Alaska dividends, and 38 OECD budgets actually show? |

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run stories/road-deaths/story.py   # re-run a story
uv run lab serve                      # build the site and open http://localhost:8000
```

## Start a new story

```sh
uv run lab new coffee-prices --title "Who drinks the most coffee?"
uv run stories/coffee-prices/story.py
```

This copies [`stories/_template/`](stories/_template/) into `stories/coffee-prices/`:

```
stories/coffee-prices/
├── index.html  # the interactive page (plain HTML + JS, no build step)
├── page.js     # loads data/*.json and draws the charts with site/assets/charts.js
├── story.json  # title, question and key number for the home page card
├── README.md   # the story in Markdown: question, short answer, charts, sources, caveats
├── story.py    # fetches data, writes data/ and charts/, prints the key numbers
├── data/       # small derived CSV + JSON (committed)
└── charts/     # static PNG charts for README.md and link previews (committed)
```

Shared page styles and chart helpers (line chart, ranked bars, US tile map, beeswarm, tooltips) live in [`site/assets/`](site/assets/). `uv run lab build` copies `site/` and every story that has an `index.html` into `_site/` and writes the home page's `stories.json`.

Raw downloads are cached in `.cache/` (git-ignored), so re-running a story is fast and offline. Delete a file there to refresh it.

## Data helpers

Shared code lives in [`src/lab/`](src/lab/) and is importable from any story as `from lab import ...`.

| Module | Source | Good for |
| --- | --- | --- |
| `lab.worldbank` | [World Bank indicators](https://data.worldbank.org/indicator) (incl. many WHO series) | Country vs country, all countries |
| `lab.eurostat` | [Eurostat](https://ec.europa.eu/eurostat/data/database) | European countries and regions |
| `lab.census` | [US Census population estimates](https://www.census.gov/programs-surveys/popest.html) | Per-capita rates for US states |
| `lab.oecd` | [OECD / ITF data explorer](https://data-explorer.oecd.org/) | Transport, safety, economy indicators for OECD+ countries |
| `lab.fhwa` | [FHWA Highway Statistics](https://www.fhwa.dot.gov/policyinformation/statistics.cfm) | Vehicle-km driven by US state |
| `lab.osm` | [OpenStreetMap](https://www.openstreetmap.org/) via Overpass and Nominatim | Streets, paths, places and boundaries |
| `lab.fars` | [NHTSA FARS](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars) | US road deaths by state |
| `lab.style` | — | Shared chart look and source line |

Add a module when a new source is used by a story; keep one-off cleaning inside the story's `story.py`.

## Checks

```sh
uv run ruff check . && uv run ruff format --check . && uv run pytest
```
