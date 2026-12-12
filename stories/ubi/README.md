# Universal Basic Income: what does the real data show?

**Interactive page:** [hamonk.github.io/curiosity-lab/ubi/](https://hamonk.github.io/curiosity-lab/ubi/)

## Question

What does the empirical record actually show about Universal Basic Income — on employment, wellbeing, fiscal cost, and who wins or pays?

## Short answer

1. **People do not stop working.** Across 9 landmark evaluations (US, Finland, Kenya, Canada, Iran, Alaska), the median aggregate employment effect is **0.0 percentage points**. The largest modern US trial (OpenResearch, $1,000/mo for 3 years) found a modest **-2.0 pp** employment dip (-1.3 hours/week); Finland (+1.7 pp) and Stockton (+7.0 pp) saw gains.
2. **The world's only lifelong UBI is small and volatile.** Alaska's Permanent Fund Dividend has paid **$31.9 billion** across 44 years (1982–2025) with zero aggregate employment drop, but averaged **$2,092/year ($174/month)** in 2025 dollars — far short of a living wage.
3. **Replacing existing welfare does not come close to paying for it.** In OECD budgets, most public cash spending is old-age pensions. Non-pension cash transfers are only **1.2% of GDP in the US** and **5.3% in France**, whereas a $1,000/month UBI for everyone age 15+ costs **11.1% of US GDP** (~$3.40T/year).
4. **Net redistribution is much smaller than gross cost.** Under a flat-tax-funded UBI, the bottom 60% of US households come out net ahead, and only **29.8% of the gross budget** (22.2% in France) actually transfers from net payers to net winners.

## Charts

![Employment effect across 9 major UBI & guaranteed-income studies](charts/trials-employment.png)

![Alaska Permanent Fund Dividend per person, 1982–2025](charts/alaska-pfd.png)

![Existing public cash transfers vs. a poverty-floor UBI (% of GDP)](charts/fiscal-oecd.png)

![Net UBI transfer by income quintile (flat-tax funded)](charts/quintiles-net.png)

## Re-run

```sh
uv run stories/ubi/story.py
```

## Sources

- **Alaska Permanent Fund Dividend (1982–2025):** [Alaska Dept. of Revenue, PFD Division](https://pfd.alaska.gov/Division-Info/summary-of-dividend-applications-payments)
- **US CPI-U inflation adjustment:** [FRED / BLS (`CPIAUCSL`)](https://fred.stlouisfed.org/series/CPIAUCSL)
- **OECD Public Social Spending (SOCX):** [OECD Data Explorer](https://data-explorer.oecd.org/) (`OECD.ELS.SPD`, `DSD_SOCX_AGG@DF_SOCX_AGG`)
- **OECD Total Tax Revenue (% GDP):** [OECD Revenue Statistics](https://data-explorer.oecd.org/) (`OECD.CTP.TPS`, `DSD_REV_COMP_OECD@DF_RSOECD`)
- **GDP, population, age structure, and income quintiles:** [World Bank Open Data](https://data.worldbank.org/indicator) (`NY.GDP.MKTP.CD`, `NY.GDP.PCAP.PP.CD`, `SP.POP.TOTL`, `SP.POP.0014.TO.ZS`, `SI.DST.FRST.20`–`SI.DST.05TH.20`)
- **UBI & cash-transfer trials:** Vivalt et al. (2024, NBER WP 32719), Kangas et al. (2020, Kela), West & Castro (2023, *JUH*), Banerjee, Faye, Krueger, Niehaus & Suri (2023, Kenya UBI Study), Jones & Marinescu (2022, *AEJ: Economic Policy*), Salehi-Isfahani & Mostafavi-Dehzooei (2018, *JDE*), Akee et al. (2010, *AEJ: Applied Economics*), Forget (2011, *Canadian Public Policy*), Robins (1985, *JHR*)

## Caveats

- World Bank demographic data splits at age 15 (`SP.POP.0014.TO.ZS`), so "Age 15+" slightly overstates the 18+ adult population (~3–4 pp). The interactive page includes toggles for "Everyone" and "15+ full, kids half".
- Temporary trials cannot capture long-run general-equilibrium effects on prices, wages, or tax distortions.
- The quintile chart models a flat income tax covering 100% of gross UBI cost without cutting existing programs; progressive taxation shifts more of the net burden to the top quintile.
