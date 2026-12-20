"""Road deaths: how countries compare, and how a US state (Texas) compares to a country (France)."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from lab import census, eurostat, fars, fhwa, oecd, style, worldbank

HERE = Path(__file__).parent
YEARS = range(2015, 2024)
LATEST = YEARS[-1]
WHO_YEAR = 2019
MIN_KM_PER_PERSON = 2_000  # below this, a country's traffic data is likely incomplete
COUNTRIES = [
    "NOR",
    "SWE",
    "JPN",
    "GBR",
    "DEU",
    "ESP",
    "FRA",
    "ITA",
    "AUS",
    "CAN",
    "POL",
    "USA",
    "CHN",
    "MEX",
    "IND",
    "BRA",
    "ZAF",
]

# ONISR Bilan définitif 2023 (mainland France) — published in PDF, not via API.
# Definitions differ slightly from FARS (noted in the page and caveats):
# - alcohol: 29.8% of road deaths involved a driver over France's 0.05% legal limit (US: 0.08%).
# - speeding: 28% of presumed-responsible drivers in fatal crashes cited for speed.
# - distraction: 12% of presumed-responsible drivers cited for inattention (incl. phone).
# - phone: not broken out separately in ONISR's annual factor shares.
# - unbuckled: 22% of killed passenger-car occupants with known seatbelt use.
FRANCE_CAUSES_2023 = {
    "year": 2023,
    "alcohol": 29.8,
    "speeding": 28.0,
    "distraction": 12.0,
    "phone": None,
    "unbuckled": 22.0,
}

CAUSE_FACTORS = [
    {
        "id": "alcohol",
        "label": "Alcohol",
        "unit": "% of road deaths (driver BAC ≥ 0.08%)",
        "france_note": "France: 29.8% of deaths at a stricter 0.05% legal limit",
    },
    {
        "id": "speeding",
        "label": "Speeding",
        "unit": "% of road deaths in speeding crashes",
        "france_note": "France: 28% of at-fault drivers in fatal crashes",
    },
    {
        "id": "unbuckled",
        "label": "No seatbelt",
        "unit": "% of killed passenger-vehicle occupants (known belt use)",
        "france_note": "France: 22% of killed passenger-car occupants with known belt use",
    },
    {
        "id": "distraction",
        "label": "Any distraction",
        "unit": "% of road deaths in distraction-affected crashes",
        "france_note": "France: 12% of at-fault drivers cited for inattention",
    },
    {
        "id": "phone",
        "label": "Mobile phone",
        "unit": "% of road deaths with confirmed phone use",
        "france_note": "Not broken out separately in France; heavily undercounted in FARS",
    },
]


def per_100k(deaths: pd.Series, population: pd.Series) -> pd.Series:
    return deaths / population * 100_000


def countries() -> pd.DataFrame:
    """WHO modelled estimates: the only source that covers every country the same way."""
    who = worldbank.indicator("SH.STA.TRAF.P5", start=WHO_YEAR, end=WHO_YEAR)
    median = who["value"].median()
    picked = who[who["iso3"].isin(COUNTRIES)].sort_values("value")
    picked = picked[["iso3", "country", "year", "value"]].rename(columns={"value": "rate"})
    picked.to_csv(HERE / "data" / f"countries_{WHO_YEAR}.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 6.5))
    colors = [style.HIGHLIGHT if c in ("FRA", "USA") else style.MUTED for c in picked["iso3"]]
    ax.barh(picked["country"], picked["rate"], color=colors)
    ax.axvline(median, color=style.ACCENT, linestyle="--")
    ax.text(median + 0.3, 0.2, f"median of {len(who)} countries: {median:.1f}", color=style.ACCENT)
    for y, rate in enumerate(picked["rate"]):
        ax.text(rate + 0.2, y, f"{rate:.1f}", va="center", fontsize=9)
    ax.set_title(f"Road deaths per 100,000 people, {WHO_YEAR}")
    ax.set_xlabel("Deaths per 100,000 (WHO estimate)")
    ax.grid(axis="y", visible=False)
    style.save(fig, HERE / "charts" / "countries.png", "WHO via World Bank (SH.STA.TRAF.P5)")
    print(f"WHO {WHO_YEAR}: world median {median:.1f}")
    print(picked.to_string(index=False))
    return picked


def us_states() -> pd.DataFrame:
    deaths = fars.deaths_by_state(YEARS)
    pop = census.population(YEARS)
    us = deaths.groupby("year", as_index=False)["deaths"].sum().assign(state_fips=census.US_FIPS)
    df = pd.concat([deaths, us]).merge(pop, on=["state_fips", "year"])
    df["rate"] = per_100k(df["deaths"], df["population"])
    df = df.merge(fhwa.vmt_by_state(YEARS), on=["name", "year"], how="left")
    df["rate_km"] = df["deaths"] / df["vehicle_km"]
    return df


def france() -> pd.DataFrame:
    """Observed counts (police reports, deaths within 30 days) for metropolitan France.

    `tran_r_acci` adds overseas regions (FRY) to France only from 2017, so use the
    mainland-only `tran_sf_roadus` series and subtract FRY from the population.
    """
    period = {"sinceTimePeriod": YEARS[0], "untilTimePeriod": LATEST}
    deaths = eurostat.get(
        "tran_sf_roadus", geo="FR", unit="NR", age="TOTAL", sex="T", pers_cat="TOTAL", **period
    )
    pop = eurostat.get(
        "demo_r_pjanaggr3", geo=["FR", "FRY"], unit="NR", sex="T", age="TOTAL", **period
    )
    pop = pop.pivot(index="time", columns="geo", values="value")
    df = pd.DataFrame(
        {
            "year": list(YEARS),
            "deaths": deaths.set_index("time")["value"].reindex(YEARS).to_numpy(),
            "population": (pop["FR"] - pop["FRY"]).reindex(YEARS).to_numpy(),
        }
    )
    if df.isna().any().any():
        raise ValueError(f"Missing France data:\n{df[df.isna().any(axis=1)]}")
    df["rate"] = per_100k(df["deaths"], df["population"])
    itf = itf_countries().query("iso3 == 'FRA'").set_index("year")["per_km"]
    df["rate_km"] = itf.reindex(YEARS).to_numpy()
    return df.assign(name="France")


def itf_countries() -> pd.DataFrame:
    """ITF/OECD official counts: deaths per 100,000 people and per billion vehicle-km."""
    raw = oecd.get("OECD.ITF", "DSD_INDICATORS@DF_SAFETY", start=YEARS[0])
    raw = raw[(raw["MEASURE"] == "FATALITIES") & raw["UNIT_MEASURE"].isin(["10P5HB", "10P9VEHKM"])]
    df = raw.pivot_table(
        index=["REF_AREA", "Reference area", "TIME_PERIOD"],
        columns="UNIT_MEASURE",
        values="OBS_VALUE",
    ).reset_index()
    df.columns = ["iso3", "name", "year", "per_people", "per_km"]
    km_per_person = df["per_people"] / df["per_km"] * 10_000
    df.loc[km_per_person < MIN_KM_PER_PERSON, "per_km"] = None
    return df


def texas_vs_france(states: pd.DataFrame, fr: pd.DataFrame) -> pd.DataFrame:
    picked = states[states["name"].isin(["Texas", "United States"])]
    cols = ["name", "year", "deaths", "population", "rate", "rate_km"]
    rates = pd.concat([picked[cols], fr[cols]]).sort_values(["name", "year"])
    rates.to_csv(HERE / "data" / "rates_by_year.csv", index=False, float_format="%.2f")

    fig, ax = plt.subplots()
    for name, color in [
        ("Texas", style.HIGHLIGHT),
        ("United States", style.MUTED),
        ("France", style.ACCENT),
    ]:
        series = rates[rates["name"] == name]
        ax.plot(series["year"], series["rate"], marker="o", color=color, linewidth=2.5)
        last = series.iloc[-1]
        ax.annotate(
            f"{name} {last['rate']:.1f}",
            (last["year"], last["rate"]),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=color,
        )
    ax.set_ylim(0, None)
    ax.set_xticks(list(YEARS))
    ax.set_xlim(YEARS[0] - 0.3, LATEST + 1.8)
    ax.set_title("Road deaths per 100,000 people: Texas vs France")
    ax.set_ylabel("Deaths per 100,000 (observed counts)")
    style.save(
        fig,
        HERE / "charts" / "texas-vs-france.png",
        "NHTSA FARS, US Census Bureau, Eurostat (tran_sf_roadus, demo_r_pjanaggr3)",
    )
    print(rates.pivot(index="year", columns="name", values="rate").round(1).to_string())
    return rates


def states_vs_france(states: pd.DataFrame, fr: pd.DataFrame) -> pd.DataFrame:
    latest = states[(states["year"] == LATEST) & (states["state_fips"] != census.US_FIPS)]
    latest = latest[latest["state_fips"] <= 56].sort_values("rate")
    latest[["name", "deaths", "population", "rate", "vehicle_km", "rate_km"]].to_csv(
        HERE / "data" / f"states_{LATEST}.csv", index=False, float_format="%.2f"
    )
    fr_rate = fr.loc[fr["year"] == LATEST, "rate"].item()

    fig, ax = plt.subplots(figsize=(9, 11))
    colors = [style.HIGHLIGHT if n == "Texas" else style.MUTED for n in latest["name"]]
    ax.barh(latest["name"], latest["rate"], color=colors)
    ax.axvline(fr_rate, color=style.ACCENT, linewidth=2)
    ax.text(
        fr_rate + 0.3, len(latest) - 1, f"France {fr_rate:.1f}", color=style.ACCENT, va="center"
    )
    ax.tick_params(axis="y", labelsize=8)
    ax.margins(y=0.01)
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Road deaths per 100,000 people: US states vs France, {LATEST}")
    ax.set_xlabel("Deaths per 100,000 (observed counts)")
    style.save(
        fig, HERE / "charts" / "states-vs-france.png", "NHTSA FARS, US Census Bureau, Eurostat"
    )
    print(
        f"{LATEST}: safest state {latest.iloc[0]['name']} {latest.iloc[0]['rate']:.1f}, "
        f"worst {latest.iloc[-1]['name']} {latest.iloc[-1]['rate']:.1f}, "
        f"Texas rank {list(latest['name']).index('Texas') + 1}/{len(latest)}, "
        f"states below France: {(latest['rate'] < fr_rate).sum()}"
    )
    return latest


def per_km(states: pd.DataFrame, fr: pd.DataFrame) -> None:
    rows = pd.concat([states[states["name"].isin(["Texas", "United States"])], fr]).query(
        "year == @LATEST"
    )
    rows = rows.set_index("name").loc[["Texas", "United States", "France"]]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    palette = [style.HIGHLIGHT, style.MUTED, style.ACCENT]
    for ax, column, title in [
        (axes[0], "rate", "Per 100,000 people"),
        (axes[1], "rate_km", "Per billion vehicle-km"),
    ]:
        ax.bar(rows.index, rows[column], color=palette)
        for x, value in enumerate(rows[column]):
            ax.text(x, value + 0.2, f"{value:.1f}", ha="center", fontweight="bold")
        ax.set_title(title, fontsize=12)
        ax.grid(axis="x", visible=False)
    fig.suptitle(
        f"Road deaths, {LATEST}: the gap shrinks per kilometre driven",
        x=0.01,
        ha="left",
        fontweight="bold",
        fontsize=14,
    )
    style.save(
        fig, HERE / "charts" / "per-km.png", "NHTSA FARS, FHWA, US Census Bureau, Eurostat, ITF"
    )
    print(f"Per billion vehicle-km {LATEST}:", rows["rate_km"].round(2).to_dict())


def causes(states: pd.DataFrame) -> pd.DataFrame:
    """Contributing factors in fatal US crashes (2015–2023) plus France 2023 chart."""
    raw = fars.causes_by_state(YEARS)
    factor_cols = ["deaths", "alcohol", "speeding", "distraction", "phone", "unbuckled", "pv_known"]
    us = raw.groupby("year", as_index=False)[factor_cols].sum().assign(state_fips=census.US_FIPS)
    names = states[["state_fips", "name"]].drop_duplicates()
    df = pd.concat([raw, us], ignore_index=True).merge(names, on="state_fips")
    for col in ("alcohol", "speeding", "distraction", "phone"):
        df[f"{col}_pct"] = df[col] / df["deaths"] * 100
    df["unbuckled_pct"] = (df["unbuckled"] / df["pv_known"].replace(0, pd.NA) * 100).fillna(0.0)

    pct_cols = ["alcohol_pct", "speeding_pct", "unbuckled_pct", "distraction_pct", "phone_pct"]
    picked = df[df["name"].isin(["Texas", "United States"])].sort_values(["name", "year"])
    picked[["name", "year", "deaths", *pct_cols]].to_csv(
        HERE / "data" / "causes_by_year.csv", index=False, float_format="%.1f"
    )
    latest = df[(df["year"] == LATEST) & (df["state_fips"] <= 56)].sort_values("name")
    latest[["name", "deaths", *pct_cols]].to_csv(
        HERE / "data" / f"causes_{LATEST}.csv", index=False, float_format="%.1f"
    )

    tx = latest.loc[latest["name"] == "Texas"].iloc[0]
    us_row = latest.loc[latest["name"] == "United States"].iloc[0]
    keys = [f["id"] for f in CAUSE_FACTORS]
    labels = [f["label"] for f in CAUSE_FACTORS]
    y = range(len(keys))
    h = 0.25
    fig, ax = plt.subplots(figsize=(9, 5.2))
    tx_vals = [tx[f"{k}_pct"] for k in keys]
    us_vals = [us_row[f"{k}_pct"] for k in keys]
    fr_vals = [FRANCE_CAUSES_2023[k] or 0.0 for k in keys]
    ax.barh([i + h for i in y], tx_vals, height=h, color=style.HIGHLIGHT, label="Texas")
    ax.barh(list(y), us_vals, height=h, color=style.MUTED, label="United States")
    ax.barh(
        [i - h for i in y],
        fr_vals,
        height=h,
        color=style.ACCENT,
        label="France (ONISR)",
    )
    for i, k in enumerate(keys):
        ax.text(tx_vals[i] + 0.6, i + h, f"{tx_vals[i]:.1f}%", va="center", fontsize=8.5)
        ax.text(us_vals[i] + 0.6, i, f"{us_vals[i]:.1f}%", va="center", fontsize=8.5)
        fr_v = FRANCE_CAUSES_2023[k]
        if fr_v is not None:
            ax.text(fr_v + 0.6, i - h, f"{fr_v:.1f}%", va="center", fontsize=8.5)
        else:
            ax.text(0.6, i - h, "n/a", va="center", fontsize=8, color=style.MUTED)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Share (%) — factors overlap; see caveats for France definitions")
    ax.set_title(f"What shows up in fatal crashes, {LATEST}")
    ax.set_xlim(0, max(*tx_vals, *us_vals, *fr_vals) + 8)
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right")
    style.save(fig, HERE / "charts" / "causes.png", "NHTSA FARS 2023, ONISR Bilan 2023")
    print(f"Causes {LATEST} (TX):", {k: round(float(tx[f"{k}_pct"]), 1) for k in keys})
    return df


def page_data(states: pd.DataFrame, fr: pd.DataFrame, causes_df: pd.DataFrame) -> None:
    """Everything the interactive page (index.html) needs, in one JSON file."""

    def series(df: pd.DataFrame) -> dict:
        df = df.sort_values("year")
        return {
            "rates": df["rate"].round(2).tolist(),
            "rates_km": df["rate_km"].round(2).tolist(),
            "deaths": df["deaths"].astype(int).tolist(),
        }

    def cause_series(df: pd.DataFrame) -> dict:
        df = df.sort_values("year")
        last_row = df.iloc[-1]
        return {
            "series": {f["id"]: df[f"{f['id']}_pct"].round(1).tolist() for f in CAUSE_FACTORS},
            "counts": {f["id"]: int(round(float(last_row[f["id"]]))) for f in CAUSE_FACTORS},
        }

    def latest_value(df: pd.DataFrame, column: str) -> list | None:
        recent = df.dropna(subset=[column]).query("year >= @LATEST - 2 and year <= @LATEST")
        if recent.empty:
            return None
        row = recent.loc[recent["year"].idxmax()]
        return [int(row["year"]), round(float(row[column]), 2)]

    itf = itf_countries()
    countries_latest = []
    for (iso3, name), g in itf.groupby(["iso3", "name"]):
        people = latest_value(g, "per_people")
        if iso3 == "FRA":
            people = [LATEST, round(float(fr.loc[fr["year"] == LATEST, "rate"].item()), 2)]
        km = latest_value(g, "per_km")
        if people or km:
            countries_latest.append({"iso3": iso3, "name": name, "people": people, "km": km})

    us_states = states[(states["state_fips"] != census.US_FIPS) & (states["state_fips"] <= 56)]
    us_causes = causes_df[
        (causes_df["state_fips"] != census.US_FIPS) & (causes_df["state_fips"] <= 56)
    ]
    who = worldbank.indicator("SH.STA.TRAF.P5", start=WHO_YEAR, end=WHO_YEAR)
    data = {
        "years": list(YEARS),
        "france": series(fr),
        "us": series(states[states["state_fips"] == census.US_FIPS]),
        "states": [{"name": name, **series(g)} for name, g in us_states.groupby("name")],
        "causes": {
            "factors": CAUSE_FACTORS,
            "france": FRANCE_CAUSES_2023,
            "us": cause_series(causes_df[causes_df["state_fips"] == census.US_FIPS]),
            "states": [{"name": name, **cause_series(g)} for name, g in us_causes.groupby("name")],
        },
        "countries": countries_latest,
        "who": {
            "year": WHO_YEAR,
            "median": round(who["value"].median(), 2),
            "countries": [
                {"iso3": r.iso3, "name": r.country, "region": r.region, "rate": r.value}
                for r in who.sort_values("value").itertuples()
            ],
        },
    }
    (HERE / "data" / "page.json").write_text(json.dumps(data, separators=(",", ":")))


def main() -> None:
    style.apply()
    (HERE / "data").mkdir(exist_ok=True)
    countries()
    states = us_states()
    fr = france()
    texas_vs_france(states, fr)
    states_vs_france(states, fr)
    per_km(states, fr)
    causes_df = causes(states)
    page_data(states, fr, causes_df)


if __name__ == "__main__":
    main()
