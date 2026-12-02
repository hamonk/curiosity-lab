"""US Census Bureau population estimates (July 1) for states and the nation."""

import pandas as pd

from lab.cache import fetch

BASE = "https://www2.census.gov/programs-surveys/popest/datasets"
VINTAGES = {
    range(2010, 2020): f"{BASE}/2010-2019/national/totals/nst-est2019-alldata.csv",
    range(2020, 2025): f"{BASE}/2020-2024/state/totals/NST-EST2024-ALLDATA.csv",
}
US_FIPS = 0


def population(years: range | list[int]) -> pd.DataFrame:
    """Columns: state_fips (0 = United States), name, year, population. Includes DC and PR."""
    frames = []
    for vintage_years, url in VINTAGES.items():
        wanted = [y for y in years if y in vintage_years]
        if not wanted:
            continue
        raw = pd.read_csv(fetch(url, "census/" + url.rsplit("/", 1)[1]), encoding="latin-1")
        raw = raw[raw["SUMLEV"].isin([10, 40])]
        long = raw.melt(
            id_vars=["STATE", "NAME"],
            value_vars=[f"POPESTIMATE{y}" for y in wanted],
            var_name="year",
            value_name="population",
        )
        long["year"] = long["year"].str[-4:].astype(int)
        frames.append(long.rename(columns={"STATE": "state_fips", "NAME": "name"}))
    missing = set(years) - set().union(*(set(r) for r in VINTAGES))
    if missing:
        raise ValueError(f"No Census vintage configured for {sorted(missing)}")
    return pd.concat(frames, ignore_index=True)
