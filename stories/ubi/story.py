"""Universal Basic Income: what real-world trials, Alaska's dividend, and OECD fiscal math show."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab import cache, oecd, style, worldbank

HERE = Path(__file__).parent
DATA_DIR = HERE / "data"
CHARTS_DIR = HERE / "charts"

ALASKA_PFD_URL = "https://pfd.alaska.gov/Division-Info/summary-of-dividend-applications-payments"
FRED_CPI_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL"

# Peer-reviewed / official evaluations of major UBI & unconditional cash transfer programs.
# employment_pp: percentage-point change in employment (or equivalent labor supply effect)
# for primary / overall sample; positive = more work, negative = less work.
# income_share_pct: approximate transfer size as % of recipients' baseline or local median income.
TRIALS = [
    {
        "id": "germany",
        "name": "Germany Pilotprojekt (DEU)",
        "country": "Germany",
        "region": "Europe",
        "years": "2021–2024",
        "type": "RCT",
        "design": "Unconditional",
        "monthly_usd": 1300,
        "income_share_pct": 65.0,
        "income_basis": "~65% of recipients' median net baseline (€1,100–€2,600/mo)",
        "duration_months": 36,
        "participants": 1687,
        "treated": 107,
        "employment_pp": -0.3,
        "outcome_metric": "Overall employment (pp; n.s.)",
        "short_label": "-0.3 pp (emp., n.s.)",
        "hours_pct": -3.3,
        "wellbeing": (
            "Saved ~1/3 of payments (2× control); significant gains in mental health & "
            "life satisfaction"
        ),
        "headline": (
            "€1,200/mo unconditional for 3 yrs: -0.3 pp employment (SE 2.5) and -1.3 hrs/wk "
            "(p=0.19); neither statistically significant"
        ),
        "source": (
            "Bernhard, Bohmann, Fiedler, Kasy, Schupp & Schwerter (2025), DIW Berlin DP 2123"
        ),
        "url": "https://www.diw.de/documents/publikationen/73/diw_01.c.960424.de/dp2123.pdf",
    },
    {
        "id": "openresearch",
        "name": "OpenResearch (US)",
        "country": "United States",
        "region": "North America",
        "years": "2020–2023",
        "type": "RCT",
        "design": "Unconditional",
        "monthly_usd": 1000,
        "income_share_pct": 40.0,
        "income_basis": "~40% of recipients' ~$29.9k/yr baseline household income",
        "duration_months": 36,
        "participants": 3000,
        "treated": 1000,
        "employment_pp": -2.0,
        "outcome_metric": "Overall employment (pp)",
        "short_label": "-2.0 pp (overall emp.)",
        "hours_pct": -3.9,
        "wellbeing": (
            "Early drop in stress & food insecurity; faded by year 2–3; no clinical health change"
        ),
        "headline": (
            "Hours fell 1.3/wk (-3.9%), individual earnings -$1,500/yr, total income +$10,500/yr"
        ),
        "source": "Vivalt, Rhodes, Bartik, Broockman & Miller (2024), NBER WP 32719",
        "url": "https://www.nber.org/papers/w32719",
    },
    {
        "id": "finland",
        "name": "Finland Basic Income (FIN)",
        "country": "Finland",
        "region": "Europe",
        "years": "2017–2018",
        "type": "RCT",
        "design": "Unconditional",
        "monthly_usd": 630,
        "income_share_pct": 30.0,
        "income_basis": "€560/mo (~30% of Finnish median net income)",
        "duration_months": 24,
        "participants": 7000,
        "treated": 2000,
        "employment_pp": 1.7,
        "outcome_metric": "Days worked/yr (+6 days ≈ +1.7 pp)",
        "short_label": "+1.7 pp eq. (+6 days/yr)",
        "hours_pct": 1.6,
        "wellbeing": "Life satisfaction +0.55 (0–10); high mental stress fell from 25% to 17%",
        "headline": (
            "+6 employment days in year 2 (small positive); sharp gains in mental wellbeing & trust"
        ),
        "source": "Kangas et al. (2020), Kela / Finnish Ministry of Social Affairs and Health",
        "url": "https://julkaisut.valtioneuvosto.fi/handle/10024/162219",
    },
    {
        "id": "netherlands",
        "name": "Netherlands 6-City Trust (NLD)",
        "country": "Netherlands",
        "region": "Europe",
        "years": "2017–2019",
        "type": "RCT",
        "design": "Obligation waiver",
        "monthly_usd": 1120,
        "income_share_pct": None,
        "income_basis": (
            "Waived work obligations on existing ~€1,000/mo social assistance (no new cash added)"
        ),
        "duration_months": 20,
        "participants": 4500,
        "treated": 1500,
        "employment_pp": 0.0,
        "outcome_metric": "Job-finding rate (no sig. effect)",
        "short_label": "0.0 pp (job-finding)",
        "hours_pct": 0.0,
        "wellbeing": (
            "Lifting job-search obligations across 6 cities (Utrecht, Groningen, Tilburg, etc.) "
            "raised permanent contracts for lower-educated claimants in Utrecht"
        ),
        "headline": (
            "No statistically significant drop in job-finding rate across all 6 municipalities "
            "when work obligations were removed"
        ),
        "source": "CPB Netherlands Bureau for Economic Policy Analysis (2020)",
        "url": (
            "https://www.cpb.nl/en/"
            "evaluation-experiments-for-social-assistance-benefit-recipients-effects-on-the-job-finding-rate"
        ),
    },
    {
        "id": "barcelona",
        "name": "Barcelona B-MINCOME (ESP)",
        "country": "Spain",
        "region": "Europe",
        "years": "2017–2019",
        "type": "NIT RCT",
        "design": "Means-tested / phase-out",
        "monthly_usd": 540,
        "income_share_pct": 45.0,
        "income_basis": "Avg €463/mo (up to €1,500/mo; ~45% of Besòs household income)",
        "duration_months": 24,
        "participants": 1524,
        "treated": 1000,
        "employment_pp": -13.0,
        "outcome_metric": "Labor market participation (pp)",
        "short_label": "-13.0 pp (labor partic.)",
        "hours_pct": None,
        "wellbeing": (
            "Severe material deprivation fell -8 pp; sharp drops in food insecurity & arrears; "
            "life satisfaction & sleep quality rose"
        ),
        "headline": (
            "Labor participation fell -13.0 pp — benefits were recalculated quarterly against "
            "household income (high effective phase-out)"
        ),
        "source": "Todeschini & Sabes-Figuera (2019), Ivàlua / Barcelona City Council",
        "url": (
            "https://ivalua.cat/sites/default/files/2021-02/"
            "Informe%20Avaluaci%C3%B3%20Impacte%20BMincome_0.pdf"
        ),
    },
    {
        "id": "stockton",
        "name": "Stockton SEED (US)",
        "country": "United States",
        "region": "North America",
        "years": "2019–2021",
        "type": "RCT",
        "design": "Unconditional",
        "monthly_usd": 500,
        "income_share_pct": 25.0,
        "income_basis": "$500/mo (~25% of baseline income in low-income tracts)",
        "duration_months": 24,
        "participants": 325,
        "treated": 125,
        "employment_pp": 7.0,
        "outcome_metric": "Full-time employment (pp)",
        "short_label": "+7.0 pp (full-time emp.)",
        "hours_pct": None,
        "wellbeing": (
            "Psychological distress (K10) improved significantly (d = -0.35); "
            "income volatility fell"
        ),
        "headline": "Full-time employment rose +12 pp vs +5 pp control (net +7 pp) after 1 year",
        "source": "West & Castro (2023), Journal of Urban Health",
        "url": "https://doi.org/10.1007/s11524-023-00723-0",
    },
    {
        "id": "kenya",
        "name": "Kenya GiveDirectly (KEN)",
        "country": "Kenya",
        "region": "Global South",
        "years": "2017–2029",
        "type": "RCT",
        "design": "Unconditional",
        "monthly_usd": 22.5,
        "income_share_pct": 20.0,
        "income_basis": "~$0.75/day (~15–25% of local adult income in rural Kenya)",
        "duration_months": 144,
        "participants": 23000,
        "treated": 4966,
        "employment_pp": 0.0,
        "hours_pct": 0.0,
        "outcome_metric": "Total hours worked",
        "short_label": "0.0 (total hours)",
        "wellbeing": "Strong gains in food security, mental health & non-farm business revenue",
        "headline": (
            "Total hours unchanged; workers shifted from casual wage labor to own enterprises"
        ),
        "source": "Banerjee, Faye, Krueger, Niehaus & Suri (2023), Kenya UBI Study",
        "url": "https://www.givedirectly.org/2023-ubi-results/",
    },
    {
        "id": "alaska",
        "name": "Alaska PFD (US)",
        "country": "United States",
        "region": "North America",
        "years": "1982–present",
        "type": "Universal",
        "design": "Unconditional",
        "monthly_usd": 174,
        "income_share_pct": 3.5,
        "income_basis": "~$174/mo real avg (~3–4% of median Alaskan household income)",
        "duration_months": 528,
        "participants": 650000,
        "treated": 650000,
        "employment_pp": 0.0,
        "hours_pct": 0.0,
        "outcome_metric": "Aggregate employment-to-pop (pp)",
        "short_label": "0.0 pp (overall emp.)",
        "wellbeing": "Poverty reduced ~20% in rural Native households; broad public support",
        "headline": (
            "Zero drop in aggregate employment (+1.8 pp part-time), but the payout is too small "
            "to test a living-wage UBI"
        ),
        "source": "Jones & Marinescu (2022), AEJ: Economic Policy",
        "url": "https://doi.org/10.1257/pol.20190299",
    },
    {
        "id": "iran",
        "name": "Iran Cash Transfer (IRN)",
        "country": "Iran",
        "region": "Global South",
        "years": "2011–2016",
        "type": "Universal",
        "design": "Unconditional",
        "monthly_usd": 45,
        "income_share_pct": 28.0,
        "income_basis": "~28% of median household income at 2011 launch",
        "duration_months": 60,
        "participants": 70000000,
        "treated": 70000000,
        "employment_pp": 0.0,
        "hours_pct": 0.5,
        "outcome_metric": "Overall labor supply",
        "short_label": "0.0 (labor supply)",
        "wellbeing": (
            "Replaced fuel subsidies (~28% of median household income at launch); "
            "cut extreme poverty"
        ),
        "headline": (
            "No drop in overall labor supply; women & self-employed slightly increased hours"
        ),
        "source": "Salehi-Isfahani & Mostafavi-Dehzooei (2018), J. Development Economics",
        "url": "https://doi.org/10.1016/j.jdeveco.2018.08.005",
    },
    {
        "id": "cherokee",
        "name": "Cherokee Dividend (US)",
        "country": "United States",
        "region": "North America",
        "years": "1996–present",
        "type": "Universal",
        "design": "Unconditional",
        "monthly_usd": 375,
        "income_share_pct": 18.0,
        "income_basis": "~$4k–$12k/yr per person (~18% of local median income; lifelong)",
        "duration_months": 360,
        "participants": 16000,
        "treated": 16000,
        "employment_pp": 0.0,
        "hours_pct": 0.0,
        "outcome_metric": "Parental employment (pp)",
        "short_label": "0.0 pp (parental emp.)",
        "wellbeing": "Poorest children gained +1 yr of schooling; youth arrests fell 22%",
        "headline": (
            "No drop in parental employment; lasting gains in children's education & mental health"
        ),
        "source": "Akee, Copeland, Keeler, Angold & Costello (2010), AEJ: Applied Economics",
        "url": "https://doi.org/10.1257/app.2.1.86",
    },
    {
        "id": "mincome",
        "name": "Manitoba Mincome (CAN)",
        "country": "Canada",
        "region": "North America",
        "years": "1974–1979",
        "type": "NIT / Saturation",
        "design": "Means-tested / phase-out",
        "monthly_usd": 480,
        "income_share_pct": 50.0,
        "income_basis": "Income floor ~50% of local median with 35–75% phase-out",
        "duration_months": 48,
        "participants": 1300,
        "treated": 1000,
        "employment_pp": -1.0,
        "hours_pct": -1.0,
        "outcome_metric": "Primary-earner hours (%)",
        "short_label": "-1.0% (primary hours)",
        "wellbeing": (
            "Hospitalizations fell 8.5% (mental health & accidents); high-school completion rose"
        ),
        "headline": (
            "Primary earner hours fell ~1% (-3% married women); teenagers stayed in school longer"
        ),
        "source": "Forget (2011), Canadian Public Policy; Hum & Simpson (1993)",
        "url": "https://doi.org/10.3138/cpp.37.3.283",
    },
    {
        "id": "simedime",
        "name": "US SIME/DIME (NIT)",
        "country": "United States",
        "region": "North America",
        "years": "1970–1978",
        "type": "NIT RCT",
        "design": "Means-tested / phase-out",
        "monthly_usd": 650,
        "income_share_pct": 80.0,
        "income_basis": "100–140% of US poverty line with 50–70% phase-out tax",
        "duration_months": 48,
        "participants": 4800,
        "treated": 2800,
        "employment_pp": -4.5,
        "hours_pct": -5.0,
        "outcome_metric": "Husbands' labor hours (%)",
        "short_label": "-4.5% (husbands' hours)",
        "wellbeing": (
            "Negative Income Tax with 50–70% phase-out rate; youth shifted time into education"
        ),
        "headline": (
            "Husbands' hours fell ~5% (wives ~17–20%), driven partly by high phase-out tax rates"
        ),
        "source": "Robins (1985), Journal of Human Resources",
        "url": "https://doi.org/10.2307/145685",
    },
]


def _parse_money(val: object) -> float | None:
    if pd.isna(val):
        return None
    s = re.sub(r"[^0-9.]", "", str(val))
    return float(s) if s else None


def _parse_int(val: object) -> int | None:
    if pd.isna(val):
        return None
    s = re.sub(r"[^0-9]", "", str(val))
    return int(s) if s else None


def fetch_cpi() -> pd.Series:
    """Annual average US CPI-U from FRED (CPIAUCSL), indexed by year."""
    path = cache.fetch(FRED_CPI_URL, "fred/CPIAUCSL.csv")
    df = pd.read_csv(path)
    df["year"] = pd.to_datetime(df["observation_date"]).dt.year
    df["CPIAUCSL"] = pd.to_numeric(df["CPIAUCSL"], errors="coerce")
    return df.dropna(subset=["CPIAUCSL"]).groupby("year")["CPIAUCSL"].mean()


def fetch_alaska_pfd() -> pd.DataFrame:
    """Official Alaska Permanent Fund Dividend table (1982–present), nominal and constant USD."""
    path = cache.fetch(ALASKA_PFD_URL, "alaska/pfd_summary.html")
    raw = pd.read_html(io.StringIO(path.read_text()))[0]
    raw.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in raw.iloc[0]]
    raw = raw.iloc[1:].copy()
    raw = raw[raw["Dividend Year"].astype(str).str.fullmatch(r"\d{4}")].copy()

    df = pd.DataFrame(
        {
            "year": raw["Dividend Year"].astype(int),
            "population": raw["State Population"].map(_parse_int),
            "paid_count": raw["Applications Paid"].map(_parse_int),
            "nominal_usd": raw["Dividend Amount"].map(_parse_money),
            "total_disbursed_usd": raw["Total Disbursed Amount"].map(_parse_money),
        }
    ).sort_values("year")

    cpi = fetch_cpi()
    base_year = int(min(df["year"].max(), cpi.index.max()))
    base_cpi = float(cpi.loc[base_year])
    df["cpi"] = df["year"].map(cpi)
    df["real_usd"] = (df["nominal_usd"] * (base_cpi / df["cpi"])).round(2)
    df["real_monthly_usd"] = (df["real_usd"] / 12.0).round(2)
    df["base_year"] = base_year
    return df.reset_index(drop=True)


def fetch_oecd_fiscal() -> pd.DataFrame:
    """Combine OECD SOCX, OECD Revenue Statistics, and World Bank macro + quintiles."""
    socx_raw = oecd.get(
        "OECD.ELS.SPD",
        "DSD_SOCX_AGG@DF_SOCX_AGG",
        selection=".A.SOCX.PT_B1GQ.ES10.C+K+_T._T+TP01._Z",
        start=2018,
    ).dropna(subset=["OBS_VALUE"])

    # Latest year per (country, spending_type, programme_type)
    socx_latest = (
        socx_raw.sort_values("TIME_PERIOD")
        .groupby(["REF_AREA", "Reference area", "SPENDING_TYPE", "PROGRAMME_TYPE"], as_index=False)
        .last()
    )
    socx_latest["key"] = socx_latest["SPENDING_TYPE"] + "_" + socx_latest["PROGRAMME_TYPE"]
    socx_piv = socx_latest.pivot_table(
        index=["REF_AREA", "Reference area"], columns="key", values="OBS_VALUE"
    ).reset_index()
    socx_years = (
        socx_latest[socx_latest["key"] == "_T__T"].set_index("REF_AREA")["TIME_PERIOD"].to_dict()
    )
    socx_piv = socx_piv.rename(
        columns={
            "REF_AREA": "iso3",
            "Reference area": "name",
            "_T__T": "social_total_gdp",
            "C__T": "social_cash_gdp",
            "K__T": "social_kind_gdp",
            "C_TP01": "social_pensions_gdp",
        }
    )
    socx_piv["socx_year"] = socx_piv["iso3"].map(socx_years)
    socx_piv["social_non_pension_cash_gdp"] = (
        socx_piv["social_cash_gdp"] - socx_piv["social_pensions_gdp"]
    ).clip(lower=0)

    # OECD total tax revenue (% of GDP)
    tax_raw = oecd.get(
        "OECD.CTP.TPS",
        "DSD_REV_COMP_OECD@DF_RSOECD",
        selection=".TAX_REV.S13._T._T.PT_B1GQ.A",
        start=2019,
    ).dropna(subset=["OBS_VALUE"])
    tax_latest = (
        tax_raw.sort_values("TIME_PERIOD")
        .groupby("REF_AREA", as_index=False)
        .last()[["REF_AREA", "TIME_PERIOD", "OBS_VALUE"]]
        .rename(columns={"REF_AREA": "iso3", "TIME_PERIOD": "tax_year", "OBS_VALUE": "tax_gdp"})
    )

    # World Bank macro + demographics + income quintiles
    def wb_latest(code: str, col: str, start: int = 2018) -> pd.DataFrame:
        w = worldbank.indicator(code, start=start, end=2025)
        return (
            w.sort_values("year")
            .groupby("iso3", as_index=False)
            .last()[["iso3", "value", "year"]]
            .rename(columns={"value": col, "year": f"{col}_year"})
        )

    wb_gdp = wb_latest("NY.GDP.MKTP.CD", "gdp_usd", 2020)
    wb_ppp = wb_latest("NY.GDP.PCAP.PP.CD", "gdp_pcap_ppp", 2020)
    wb_pop = wb_latest("SP.POP.TOTL", "population", 2020)
    wb_u15 = wb_latest("SP.POP.0014.TO.ZS", "pct_under_15", 2020)
    q_codes = [
        ("SI.DST.FRST.20", "q1"),
        ("SI.DST.02ND.20", "q2"),
        ("SI.DST.03RD.20", "q3"),
        ("SI.DST.04TH.20", "q4"),
        ("SI.DST.05TH.20", "q5"),
    ]
    wb_quintiles = None
    for code, col in q_codes:
        part = wb_latest(code, col, 2015)[["iso3", col]]
        wb_quintiles = part if wb_quintiles is None else wb_quintiles.merge(part, on="iso3")

    df = (
        socx_piv.merge(tax_latest, on="iso3", how="inner")
        .merge(wb_gdp[["iso3", "gdp_usd", "gdp_usd_year"]], on="iso3", how="inner")
        .merge(wb_ppp[["iso3", "gdp_pcap_ppp"]], on="iso3", how="inner")
        .merge(wb_pop[["iso3", "population"]], on="iso3", how="inner")
        .merge(wb_u15[["iso3", "pct_under_15"]], on="iso3", how="inner")
        .merge(wb_quintiles, on="iso3", how="left")
    )

    df = df.dropna(
        subset=[
            "social_total_gdp",
            "social_cash_gdp",
            "social_pensions_gdp",
            "tax_gdp",
            "gdp_usd",
            "population",
        ]
    ).copy()

    # Exact adult (15+) share and GDP per capita
    df["adult_share"] = 1.0 - df["pct_under_15"] / 100.0
    df["adults_15plus"] = df["population"] * df["adult_share"]
    df["gdp_pcap_usd"] = df["gdp_usd"] / df["population"]

    # Benchmark UBI: 25% of GDP per capita (PPP-comparable poverty-floor UBI) for all age 15+
    # Cost as % of GDP = 0.25 * adult_share * 100
    df["ubi_25pct_gdp_cost"] = 25.0 * df["adult_share"]
    # Also compute a fixed $1,000/month ($12,000/yr) UBI for age 15+ as % of nominal GDP
    df["ubi_1000mo_gdp_cost"] = (df["adults_15plus"] * 12_000.0) / df["gdp_usd"] * 100.0

    # Net redistribution share under flat-tax financing: sum of (20 - q_i) for quintiles < 20%
    def net_share(row: pd.Series) -> float | None:
        qs = [row["q1"], row["q2"], row["q3"], row["q4"], row["q5"]]
        if any(pd.isna(x) for x in qs):
            return None
        return round(sum(max(0.0, 20.0 - x) for x in qs), 2)

    df["net_redistribution_pct"] = df.apply(net_share, axis=1)

    # Clean country display names
    clean_names = {
        "Türkiye": "Turkey",
        "Slovak Republic": "Slovakia",
        "Korea": "South Korea",
    }
    df["name"] = df["name"].replace(clean_names)
    return df.sort_values("social_total_gdp", ascending=False).reset_index(drop=True)


def plot_alaska_pfd(alaska: pd.DataFrame) -> None:
    base_year = int(alaska["base_year"].iloc[0])
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    ax.plot(
        alaska["year"],
        alaska["real_usd"],
        color=style.ACCENT,
        linewidth=2.6,
        label=f"Inflation-adjusted ({base_year} dollars)",
    )
    ax.plot(
        alaska["year"],
        alaska["nominal_usd"],
        color=style.MUTED,
        linewidth=1.8,
        linestyle="--",
        label="Nominal dollars",
    )
    avg_real = alaska["real_usd"].mean()
    ax.axhline(avg_real, color=style.HIGHLIGHT, linestyle=":", linewidth=1.6)
    ax.text(
        alaska["year"].min() + 0.5,
        avg_real + 130,
        f"44-year real average: \\${avg_real:,.0f}/yr (\\${avg_real / 12:,.0f}/mo)",
        color=style.HIGHLIGHT,
        fontsize=9.5,
        fontweight="bold",
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 1.5},
    )
    peak = alaska.loc[alaska["real_usd"].idxmax()]
    ax.annotate(
        f"{int(peak['year'])} peak: \\${peak['real_usd']:,.0f}",
        xy=(peak["year"], peak["real_usd"]),
        xytext=(peak["year"] - 11, peak["real_usd"] - 220),
        arrowprops={"arrowstyle": "->", "color": style.ACCENT, "lw": 1.2},
        fontsize=9,
        color=style.ACCENT,
        fontweight="bold",
    )
    ax.set_ylim(0, 4150)
    yr_min, yr_max = int(alaska["year"].min()), int(alaska["year"].max())
    ax.set_title(f"Alaska Permanent Fund Dividend per person, {yr_min}–{yr_max}")
    ax.set_ylabel(f"Annual dividend per resident (USD, {base_year} constant)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend(frameon=False, loc="upper right")
    style.save(
        fig,
        CHARTS_DIR / "alaska-pfd.png",
        "Alaska Dept. of Revenue (PFD Division) & FRED CPIAUCSL",
    )


def plot_trials() -> None:
    df = pd.DataFrame(TRIALS).sort_values("employment_pp")
    fig, ax = plt.subplots(figsize=(9.8, 6.2))
    bar_colors = [
        style.HIGHLIGHT if v < -0.5 else (style.ACCENT if v > 0.5 else "#8a847a")
        for v in df["employment_pp"]
    ]
    ax.barh(df["name"], df["employment_pp"], color=bar_colors, height=0.62)
    ax.axvline(0, color="#1f1d1a", linewidth=1.2)
    for y, (_, row) in enumerate(df.iterrows()):
        v = row["employment_pp"]
        tx = v + 0.35 if v >= 0 else 0.35
        ax.text(
            tx,
            y,
            row["short_label"],
            va="center",
            ha="left",
            fontsize=8.3,
            fontweight="bold",
            color=style.HIGHLIGHT if v < -0.5 else (style.ACCENT if v > 0.5 else "#5c574f"),
        )
    ax.set_xlim(-14.5, 13.5)
    ax.set_title("Work & employment effects across 12 major UBI studies")
    ax.set_xlabel("Reported labor effect (percentage points or % hours, by study outcome)")
    ax.grid(axis="y", visible=False)
    style.save(
        fig,
        CHARTS_DIR / "trials-employment.png",
        "Peer-reviewed & official evaluations (DIW Berlin, Ivàlua, CPB, Kela, NBER, AEJ, JUH, JDE)",
    )


def plot_size_vs_work() -> None:
    df = pd.DataFrame(TRIALS)
    df = df[df["income_share_pct"].notna()].copy()
    fig, ax = plt.subplots(figsize=(9.6, 5.6))
    ax.axvspan(0, 10, color="#e8e2d7", alpha=0.55, zorder=0)
    ax.text(
        5.0,
        7.8,
        "Small dividend\n(<10% of income)",
        ha="center",
        va="top",
        fontsize=8.2,
        color="#6e685f",
        style="italic",
    )
    ax.axhline(0, color="#1f1d1a", linewidth=1.1, zorder=1)

    for design, color in [
        ("Unconditional", style.ACCENT),
        ("Means-tested / phase-out", style.HIGHLIGHT),
    ]:
        sub = df[df["design"] == design]
        ax.scatter(
            sub["income_share_pct"],
            sub["employment_pp"],
            s=95,
            color=color,
            edgecolors="white",
            linewidths=1.2,
            zorder=4,
            label=design,
        )

    offsets = {
        "alaska": (-1.5, 1.3, "left"),
        "cherokee": (-0.6, -1.6, "center"),
        "kenya": (1.2, 1.1, "left"),
        "stockton": (1.6, 0.2, "left"),
        "iran": (0.8, -1.6, "left"),
        "finland": (1.6, 0.4, "left"),
        "openresearch": (-1.6, -1.0, "right"),
        "netherlands": (1.6, 0.9, "left"),
        "germany": (1.6, 0.5, "left"),
        "mincome": (1.6, -1.1, "left"),
        "barcelona": (1.8, 0.2, "left"),
        "simedime": (-1.8, 0.3, "right"),
    }
    short_names = {
        "alaska": "Alaska (3.5%)",
        "cherokee": "Cherokee",
        "kenya": "Kenya",
        "stockton": "Stockton",
        "iran": "Iran",
        "finland": "Finland",
        "openresearch": "OpenResearch",
        "netherlands": "Netherlands",
        "germany": "Germany (€1,200/mo)",
        "mincome": "Mincome",
        "barcelona": "Barcelona B-MINCOME",
        "simedime": "US SIME/DIME",
    }
    for _, row in df.iterrows():
        dx, dy, ha = offsets[row["id"]]
        ax.text(
            row["income_share_pct"] + dx,
            row["employment_pp"] + dy,
            short_names[row["id"]],
            fontsize=8.3,
            ha=ha,
            va="center",
            color="#2b2824",
            fontweight="bold" if row["region"] == "Europe" or row["id"] == "alaska" else "normal",
            zorder=5,
        )

    ax.set_xlim(0, 90)
    ax.set_ylim(-15.5, 9.2)
    ax.set_title("Does a bigger payout make people quit work? Design matters more than size")
    ax.set_xlabel("Transfer size (% of recipients' baseline or local median income)")
    ax.set_ylabel("Reported labor effect (pp or % hours)")
    ax.legend(frameon=False, loc="lower left")
    style.save(
        fig,
        CHARTS_DIR / "trials-size-vs-work.png",
        "11 cash-transfer UBI evaluations "
        "(Netherlands omitted: waived obligations on existing aid)",
    )


def plot_fiscal_comparison(fiscal: pd.DataFrame) -> None:
    picks = [
        "USA",
        "FRA",
        "FIN",
        "DEU",
        "GBR",
        "SWE",
        "DNK",
        "NOR",
        "CAN",
        "AUS",
        "JPN",
        "KOR",
        "MEX",
    ]
    sub = fiscal[fiscal["iso3"].isin(picks)].sort_values("social_cash_gdp").copy()

    fig, ax = plt.subplots(figsize=(9.5, 6.0))
    y = np.arange(len(sub))
    ax.barh(
        y,
        sub["social_pensions_gdp"],
        color="#c8bfb0",
        height=0.62,
        label="Existing public pensions (% GDP)",
    )
    ax.barh(
        y,
        sub["social_non_pension_cash_gdp"],
        left=sub["social_pensions_gdp"],
        color=style.ACCENT,
        height=0.62,
        label="Existing non-pension cash transfers (% GDP)",
    )
    ax.scatter(
        sub["ubi_25pct_gdp_cost"],
        y,
        color=style.HIGHLIGHT,
        s=70,
        zorder=5,
        label="Cost of adult UBI at 25% of GDP/capita (% GDP)",
    )
    for idx, (_, row) in enumerate(sub.iterrows()):
        ax.text(
            row["ubi_25pct_gdp_cost"] + 0.5,
            idx,
            f"{row['ubi_25pct_gdp_cost']:.1f}%",
            va="center",
            fontsize=8.5,
            color=style.HIGHLIGHT,
            fontweight="bold",
        )
    ax.set_yticks(y, sub["name"])
    ax.set_xlim(0, 26.5)
    ax.set_title("Existing public cash transfers vs. a poverty-floor UBI (% of GDP)", pad=28)
    ax.set_xlabel("Percent of GDP")
    ax.grid(axis="y", visible=False)
    ax.legend(
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(-0.01, 1.07),
        ncol=2,
        fontsize=8.8,
    )
    style.save(
        fig,
        CHARTS_DIR / "fiscal-oecd.png",
        "OECD Social Expenditure Database (SOCX) & World Bank population age structure",
    )


def plot_quintiles(fiscal: pd.DataFrame) -> None:
    usa = fiscal[fiscal["iso3"] == "USA"].iloc[0]
    fra = fiscal[fiscal["iso3"] == "FRA"].iloc[0]
    labels = [
        "Bottom 20%\n(Q1)",
        "2nd 20%\n(Q2)",
        "Middle 20%\n(Q3)",
        "4th 20%\n(Q4)",
        "Top 20%\n(Q5)",
    ]
    us_net = [20.0 - usa[f"q{i}"] for i in range(1, 6)]
    fr_net = [20.0 - fra[f"q{i}"] for i in range(1, 6)]

    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    ax.bar(x - w / 2, us_net, width=w, color=style.HIGHLIGHT, label="United States")
    ax.bar(x + w / 2, fr_net, width=w, color=style.ACCENT, label="France")
    ax.axhline(0, color="#1f1d1a", linewidth=1.1)
    for i, (u, f) in enumerate(zip(us_net, fr_net, strict=True)):
        ax.text(
            i - w / 2,
            u + (0.8 if u >= 0 else -1.8),
            f"{u:+.1f}%",
            ha="center",
            fontsize=8.5,
            color=style.HIGHLIGHT,
            fontweight="bold",
        )
        ax.text(
            i + w / 2,
            f + (0.8 if f >= 0 else -1.8),
            f"{f:+.1f}%",
            ha="center",
            fontsize=8.5,
            color=style.ACCENT,
            fontweight="bold",
        )
    ax.set_xticks(x, labels)
    ax.set_ylim(-32, 20)
    ax.set_title("Net UBI transfer by income quintile (flat-tax funded)")
    ax.set_ylabel("Net transfer (% of total UBI pool)")
    ax.legend(frameon=False, loc="lower left")
    style.save(
        fig,
        CHARTS_DIR / "quintiles-net.png",
        "World Bank income quintile shares (SI.DST.FRST.20–SI.DST.05TH.20)",
    )


def write_outputs(alaska: pd.DataFrame, fiscal: pd.DataFrame) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    alaska.to_csv(DATA_DIR / "alaska_pfd.csv", index=False)
    fiscal.to_csv(DATA_DIR / "oecd_fiscal.csv", index=False)
    pd.DataFrame(TRIALS).to_csv(DATA_DIR / "ubi_trials.csv", index=False)

    countries_json = []
    for _, r in fiscal.iterrows():
        quintiles = (
            [round(float(r[f"q{i}"]), 2) for i in range(1, 6)] if pd.notna(r["q1"]) else None
        )
        countries_json.append(
            {
                "iso3": r["iso3"],
                "name": r["name"],
                "population": int(round(r["population"])),
                "adult_share": round(float(r["adult_share"]), 4),
                "gdp_usd": round(float(r["gdp_usd"]), 0),
                "gdp_year": int(r["gdp_usd_year"]),
                "gdp_pcap_usd": round(float(r["gdp_pcap_usd"]), 0),
                "gdp_pcap_ppp": round(float(r["gdp_pcap_ppp"]), 0),
                "social_total_gdp": round(float(r["social_total_gdp"]), 2),
                "social_cash_gdp": round(float(r["social_cash_gdp"]), 2),
                "social_kind_gdp": round(float(r["social_kind_gdp"]), 2)
                if pd.notna(r["social_kind_gdp"])
                else None,
                "social_pensions_gdp": round(float(r["social_pensions_gdp"]), 2),
                "social_non_pension_cash_gdp": round(float(r["social_non_pension_cash_gdp"]), 2),
                "socx_year": int(r["socx_year"]),
                "tax_gdp": round(float(r["tax_gdp"]), 2),
                "tax_year": int(r["tax_year"]),
                "quintiles": quintiles,
                "net_redistribution_pct": float(r["net_redistribution_pct"])
                if pd.notna(r["net_redistribution_pct"])
                else None,
            }
        )

    page = {
        "alaska": {
            "base_year": int(alaska["base_year"].iloc[0]),
            "years": alaska["year"].astype(int).tolist(),
            "nominal": alaska["nominal_usd"].round(2).tolist(),
            "real": alaska["real_usd"].round(2).tolist(),
            "paid_count": alaska["paid_count"].astype(int).tolist(),
            "total_disbursed_billions": round(float(alaska["total_disbursed_usd"].sum()) / 1e9, 2),
            "avg_real_annual": round(float(alaska["real_usd"].mean()), 0),
            "avg_real_monthly": round(float(alaska["real_monthly_usd"].mean()), 0),
        },
        "trials": TRIALS,
        "countries": countries_json,
    }
    (DATA_DIR / "page.json").write_text(json.dumps(page, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    style.apply()
    alaska = fetch_alaska_pfd()
    fiscal = fetch_oecd_fiscal()
    write_outputs(alaska, fiscal)
    plot_alaska_pfd(alaska)
    plot_trials()
    plot_size_vs_work()
    plot_fiscal_comparison(fiscal)
    plot_quintiles(fiscal)

    usa = fiscal[fiscal["iso3"] == "USA"].iloc[0]
    fra = fiscal[fiscal["iso3"] == "FRA"].iloc[0]
    print(
        f"Alaska PFD ({int(alaska['year'].min())}–{int(alaska['year'].max())}): "
        f"${alaska['total_disbursed_usd'].sum() / 1e9:.2f}B total, "
        f"real avg ${alaska['real_usd'].mean():,.0f}/yr "
        f"(${alaska['real_monthly_usd'].mean():,.0f}/mo)"
    )
    print(f"OECD countries matched: {len(fiscal)}")
    print(
        f"USA: GDP ${usa['gdp_usd'] / 1e12:.2f}T ({int(usa['gdp_usd_year'])}), "
        f"social cash {usa['social_cash_gdp']:.2f}% GDP "
        f"(pensions {usa['social_pensions_gdp']:.2f}%, "
        f"non-pension {usa['social_non_pension_cash_gdp']:.2f}%), "
        f"$1k/mo 15+ UBI = {usa['ubi_1000mo_gdp_cost']:.1f}% GDP, "
        f"flat-tax net redistribution = {usa['net_redistribution_pct']:.1f}% of gross"
    )
    print(
        f"France: GDP ${fra['gdp_usd'] / 1e12:.2f}T ({int(fra['gdp_usd_year'])}), "
        f"social cash {fra['social_cash_gdp']:.2f}% GDP "
        f"(pensions {fra['social_pensions_gdp']:.2f}%, "
        f"non-pension {fra['social_non_pension_cash_gdp']:.2f}%), "
        f"flat-tax net redistribution = {fra['net_redistribution_pct']:.1f}% of gross"
    )


if __name__ == "__main__":
    main()
