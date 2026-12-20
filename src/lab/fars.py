"""NHTSA Fatality Analysis Reporting System: every fatal US road crash since 1975.

Docs: https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars
"""

import zipfile

import pandas as pd

from lab.cache import fetch

URL = "https://static.nhtsa.gov/nhtsa/downloads/FARS/{year}/National/FARS{year}NationalCSV.zip"

_SPEEDING_CODES = {2, 3, 4, 5}
_NON_DISTRACT_CODES = {0, 16, 95, 96, 99}
_PHONE_CODES = {5, 6, 15}


def _read_table(
    archive: zipfile.ZipFile, table: str, columns: list[str] | None = None
) -> pd.DataFrame:
    target = f"{table.lower()}.csv"
    member = next(n for n in archive.namelist() if n.lower().split("/")[-1] == target)
    with archive.open(member) as f:
        df = pd.read_csv(
            f,
            usecols=None if columns is None else lambda c: _clean(c) in columns,
            encoding="latin-1",
            low_memory=False,
        )
    return df.rename(columns=_clean)


def accidents(year: int, columns: list[str] | None = None) -> pd.DataFrame:
    """The `accident` table (one row per fatal crash) for a year."""
    path = fetch(URL.format(year=year), f"fars/FARS{year}NationalCSV.zip")
    with zipfile.ZipFile(path) as archive:
        return _read_table(archive, "accident", columns)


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


def causes_by_state(years: range | list[int]) -> pd.DataFrame:
    """Fatalities by contributing factor per state and year (factors overlap).

    Columns: state_fips, year, deaths, alcohol, speeding, distraction, phone, unbuckled, pv_known.
    - alcohol: NHTSA multiple-imputation driver BAC >= 0.08 g/dL (MIDRVACC A1..A10 >= 8).
    - speeding: crashes with any vehicle SPEEDREL in {2, 3, 4, 5}.
    - distraction: crashes with any driver distraction code outside {0, 16, 95, 96, 99}.
    - phone: crashes with any driver mobile-phone distraction code {5, 6, 15}.
    - unbuckled / pv_known: passenger-vehicle occupants killed (BODY_TYP 1..49, PER_TYP 1..2)
      with no restraint (REST_USE 7 in 2015-2016, 20 from 2017) out of those with known belt use.
    """
    frames = []
    for year in years:
        path = fetch(URL.format(year=year), f"fars/FARS{year}NationalCSV.zip")
        with zipfile.ZipFile(path) as archive:
            acc = _read_table(archive, "accident", ["STATE", "ST_CASE", "FATALS"])
            veh = _read_table(archive, "vehicle", ["ST_CASE", "SPEEDREL"])
            dist = _read_table(archive, "distract")
            midrv = _read_table(archive, "midrvacc")
            per = _read_table(
                archive, "person", ["STATE", "INJ_SEV", "PER_TYP", "BODY_TYP", "REST_USE"]
            )

        imp_cols = [f"A{i}" for i in range(1, 11)]
        alc_share = (midrv[imp_cols] >= 8).mean(axis=1)
        alc_by_case = pd.Series(alc_share.to_numpy(), index=midrv["ST_CASE"])

        dcol = "DRDISTRACT" if "DRDISTRACT" in dist.columns else "MDRDSTRD"
        speed_cases = set(veh.loc[veh["SPEEDREL"].isin(_SPEEDING_CODES), "ST_CASE"])
        dist_cases = set(dist.loc[~dist[dcol].isin(_NON_DISTRACT_CODES), "ST_CASE"])
        phone_cases = set(dist.loc[dist[dcol].isin(_PHONE_CODES), "ST_CASE"])

        acc["alcohol"] = acc["FATALS"] * acc["ST_CASE"].map(alc_by_case).fillna(0.0)
        acc["speeding"] = acc["FATALS"].where(acc["ST_CASE"].isin(speed_cases), 0)
        acc["distraction"] = acc["FATALS"].where(acc["ST_CASE"].isin(dist_cases), 0)
        acc["phone"] = acc["FATALS"].where(acc["ST_CASE"].isin(phone_cases), 0)

        by_state = acc.groupby("STATE", as_index=False)[
            ["FATALS", "alcohol", "speeding", "distraction", "phone"]
        ].sum()

        pv = per[
            (per["INJ_SEV"] == 4) & (per["PER_TYP"].isin([1, 2])) & (per["BODY_TYP"].between(1, 49))
        ]
        unb_codes = {0, 7} if year <= 2016 else {20}
        known = pv[~pv["REST_USE"].isin([98, 99])]
        belt = (
            pd.DataFrame(
                {
                    "STATE": known["STATE"],
                    "unbuckled": known["REST_USE"].isin(unb_codes).astype(int),
                    "pv_known": 1,
                }
            )
            .groupby("STATE", as_index=False)[["unbuckled", "pv_known"]]
            .sum()
        )

        merged = by_state.merge(belt, on="STATE", how="left").fillna(0)
        merged[["unbuckled", "pv_known"]] = merged[["unbuckled", "pv_known"]].astype(int)
        frames.append(
            merged.rename(columns={"STATE": "state_fips", "FATALS": "deaths"}).assign(year=year)
        )

    cols = [
        "state_fips",
        "year",
        "deaths",
        "alcohol",
        "speeding",
        "distraction",
        "phone",
        "unbuckled",
        "pv_known",
    ]
    return pd.concat(frames, ignore_index=True)[cols]
