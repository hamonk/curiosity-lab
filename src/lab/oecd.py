"""OECD data explorer (SDMX), incl. ITF transport statistics. Browse at https://data-explorer.oecd.org."""

import io

import pandas as pd

from lab.cache import fetch, key

API = "https://sdmx.oecd.org/public/rest/data/{agency},{dataflow},{version}/{selection}"


def get(
    agency: str,
    dataflow: str,
    selection: str = "all",
    version: str = "1.0",
    start: int | None = None,
) -> pd.DataFrame:
    """Return a dataflow as a DataFrame with SDMX code columns plus their labels.

    Example: get("OECD.ITF", "DSD_INDICATORS@DF_SAFETY", start=2015)
    """
    params = {"dimensionAtObservation": "AllDimensions", "format": "csvfilewithlabels"}
    if start:
        params["startPeriod"] = start
    url = API.format(agency=agency, dataflow=dataflow, version=version, selection=selection)
    path = fetch(url, f"oecd/{dataflow}-{key(selection, version, start)}.csv", params)
    df = pd.read_csv(io.StringIO(path.read_text()))
    return df
