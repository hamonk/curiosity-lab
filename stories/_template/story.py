"""Fetch the data for this story, then write data/ (CSV + JSON for the page) and charts/."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

from lab import style, worldbank

HERE = Path(__file__).parent


def main() -> None:
    style.apply()
    df = worldbank.indicator("SP.POP.TOTL", start=2023, end=2023)
    top = df.nlargest(10, "value")
    top.to_csv(HERE / "data" / "main.csv", index=False)
    rows = [{"label": r.country, "value": round(r.value / 1e6, 1)} for r in top.itertuples()]
    (HERE / "data" / "main.json").write_text(json.dumps(rows))

    fig, ax = plt.subplots()
    ax.barh(top["country"], top["value"] / 1e6, color=style.ACCENT)
    ax.invert_yaxis()
    ax.set_title("Replace me: most populous countries, 2023")
    ax.set_xlabel("Population (millions)")
    style.save(fig, HERE / "charts" / "main.png", "World Bank (SP.POP.TOTL)")
    print(top[["country", "value"]].to_string(index=False))


if __name__ == "__main__":
    (HERE / "data").mkdir(exist_ok=True)
    main()
