# Curiosity Lab

Small explorations with public data. Each question becomes a **story**: one folder under [`stories/`](stories/) with a short write-up, the script that produced it, the numbers, and the charts.

| Story | Question |
| --- | --- |
| [road-deaths](stories/road-deaths/) | How does Texas compare with France on road deaths? And the US with the world? |

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run stories/road-deaths/story.py   # re-run a story
```

## Start a new story

```sh
uv run lab new coffee-prices --title "Who drinks the most coffee?"
uv run stories/coffee-prices/story.py
```

This copies [`stories/_template/`](stories/_template/) into `stories/coffee-prices/`:

```
stories/coffee-prices/
├── README.md   # the story: question, short answer, charts, findings, sources, caveats
├── story.py    # fetches data, writes data/ and charts/, prints the key numbers
├── data/       # small derived CSVs (committed)
└── charts/     # PNG charts embedded in README.md (committed)
```

Raw downloads are cached in `.cache/` (git-ignored), so re-running a story is fast and offline. Delete a file there to refresh it.

## Data helpers

Shared code lives in [`src/lab/`](src/lab/) and is importable from any story as `from lab import ...`.

| Module | Source | Good for |
| --- | --- | --- |
| `lab.worldbank` | [World Bank indicators](https://data.worldbank.org/indicator) (incl. many WHO series) | Country vs country, all countries |
| `lab.eurostat` | [Eurostat](https://ec.europa.eu/eurostat/data/database) | European countries and regions |
| `lab.census` | [US Census population estimates](https://www.census.gov/programs-surveys/popest.html) | Per-capita rates for US states |
| `lab.fars` | [NHTSA FARS](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars) | US road deaths by state |
| `lab.style` | — | Shared chart look and source line |

Add a module when a new source is used by a story; keep one-off cleaning inside the story's `story.py`.

## Checks

```sh
uv run ruff check . && uv run ruff format --check . && uv run pytest
```
