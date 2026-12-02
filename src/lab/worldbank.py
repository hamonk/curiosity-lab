"""World Bank indicators API. Find indicator codes at https://data.worldbank.org/indicator."""

import json

import pandas as pd

from lab.cache import fetch

API = "https://api.worldbank.org/v2"


def indicator(code: str, start: int | None = None, end: int | None = None) -> pd.DataFrame:
    """Indicator values for real countries only (regional aggregates dropped).

    Columns: iso3, country, region, income, year, value.
    """
    params = {"format": "json", "per_page": 20000}
    if start or end:
        params["date"] = f"{start or 1960}:{end or 2100}"
    path = fetch(
        f"{API}/country/all/indicator/{code}", f"worldbank/{code}-{start}-{end}.json", params
    )
    records = json.loads(path.read_text())[1] or []
    df = pd.DataFrame(
        {
            "iso3": r["countryiso3code"],
            "country": r["country"]["value"],
            "year": int(r["date"]),
            "value": r["value"],
        }
        for r in records
    )
    return df.merge(countries(), on="iso3").dropna(subset=["value"])


def countries() -> pd.DataFrame:
    path = fetch(f"{API}/country", "worldbank/countries.json", {"format": "json", "per_page": 400})
    records = json.loads(path.read_text())[1]
    return pd.DataFrame(
        {
            "iso3": r["id"],
            "region": r["region"]["value"].strip(),
            "income": r["incomeLevel"]["value"].strip(),
        }
        for r in records
        if r["region"]["value"] != "Aggregates"
    )
