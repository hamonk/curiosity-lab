"""NHTSA Fatality Analysis Reporting System: every fatal US road crash since 1975.

Docs: https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars
"""

import zipfile

import pandas as pd

from lab.cache import fetch

URL = "https://static.nhtsa.gov/nhtsa/downloads/FARS/{year}/National/FARS{year}NationalCSV.zip"


def accidents(year: int, columns: list[str] | None = None) -> pd.DataFrame:
    """The `accident` table (one row per fatal crash) for a year."""
    path = fetch(URL.format(year=year), f"fars/FARS{year}NationalCSV.zip")
    with zipfile.ZipFile(path) as archive:
        member = next(n for n in archive.namelist() if n.lower().endswith("accident.csv"))
        with archive.open(member) as f:
            df = pd.read_csv(
                f,
                usecols=None if columns is None else lambda c: _clean(c) in columns,
                encoding="latin-1",
                low_memory=False,
            )
    return df.rename(columns=_clean)


def _clean(column: str) -> str:
    """Some years start with a UTF-8 byte-order mark, read as latin-1 characters."""
    return column.removeprefix("\xef\xbb\xbf").upper()


def deaths_by_state(years: range | list[int]) -> pd.DataFrame:
    """Road deaths per state and year. Columns: state_fips, year, deaths."""
    frames = []
    for year in years:
        df = accidents(year, ["STATE", "FATALS"])
        df = df.groupby("STATE", as_index=False)["FATALS"].sum()
        frames.append(
            df.rename(columns={"STATE": "state_fips", "FATALS": "deaths"}).assign(year=year)
        )
    return pd.concat(frames, ignore_index=True)[["state_fips", "year", "deaths"]]
