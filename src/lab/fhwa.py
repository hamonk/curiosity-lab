"""FHWA Highway Statistics: vehicle-miles travelled by state (table VM-2)."""

import io

import pandas as pd

from lab.cache import fetch

URL = "https://www.fhwa.dot.gov/policyinformation/statistics/{year}/vm2.cfm"
KM_PER_MILE = 1.609344
NAMES = {"Dist. of Columbia": "District of Columbia", "U.S. Total": "United States"}


def vmt_by_state(years: range | list[int]) -> pd.DataFrame:
    """Columns: name (Census spelling, incl. "United States"), year, vehicle_km (billions)."""
    frames = []
    for year in years:
        path = fetch(URL.format(year=year), f"fhwa/vm2-{year}.html")
        table = max(pd.read_html(io.StringIO(path.read_text())), key=len)
        df = pd.DataFrame({"name": table.iloc[:, 0], "miles": table.iloc[:, -1]})
        df["name"] = df["name"].str.replace(r"\s*\(\d+\)$", "", regex=True).replace(NAMES)
        df["vehicle_km"] = pd.to_numeric(df["miles"], errors="coerce") * KM_PER_MILE / 1000
        frames.append(
            df.dropna(subset=["vehicle_km"]).assign(year=year)[["name", "year", "vehicle_km"]]
        )
    return pd.concat(frames, ignore_index=True)
