"""Eurostat dissemination API (JSON-stat). Browse datasets at https://ec.europa.eu/eurostat/data/database."""

import json

import pandas as pd

from lab.cache import fetch, key

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"


def get(dataset: str, **filters: str | int | list) -> pd.DataFrame:
    """Return a dataset as a long DataFrame: one column per dimension plus `value`.

    Example: get("tran_r_acci", geo=["FR", "DE"], unit="NR", victim="KIL")
    """
    params = [("format", "JSON"), ("lang", "EN")]
    for dim, values in filters.items():
        for value in values if isinstance(values, list) else [values]:
            params.append((dim, str(value)))
    path = fetch(API.format(dataset=dataset), f"eurostat/{dataset}-{key(params)}.json", params)
    return parse_jsonstat(json.loads(path.read_text()))


def parse_jsonstat(data: dict) -> pd.DataFrame:
    dims = data["id"]
    sizes = data["size"]
    codes = []
    for dim in dims:
        index = data["dimension"][dim]["category"]["index"]
        codes.append(index if isinstance(index, list) else sorted(index, key=index.get))
    rows = []
    for flat, value in data["value"].items():
        position = int(flat)
        coords = []
        for size in reversed(sizes):
            coords.append(position % size)
            position //= size
        coords.reverse()
        row = {dim: codes[i][coords[i]] for i, dim in enumerate(dims)}
        row["value"] = value
        rows.append(row)
    df = pd.DataFrame(rows, columns=[*dims, "value"])
    if "time" in df and df["time"].str.fullmatch(r"\d{4}").all():
        df["time"] = df["time"].astype(int)
    return df
