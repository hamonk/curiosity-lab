# Universal Basic Income: what does the real data show?

**Interactive page:** [hamonk.github.io/curiosity-lab/ubi/](https://hamonk.github.io/curiosity-lab/ubi/)

## Question

What does the empirical record actually show about Universal Basic Income — on employment, wellbeing, fiscal cost, and who wins or pays?

## Short answer

1. **Unconditional cash barely dents work — even at 30–65% of income.** Across 12 landmark evaluations — including four major European trials (Germany's €1,200/mo Pilotprojekt Grundeinkommen, Finland, the Netherlands 6-city trust experiments, and Barcelona B-MINCOME) — the median labor effect is **0.0 percentage points**. Large work drops show up only in *means-tested* programs with steep phase-outs (Barcelona B-MINCOME: **-13.0 pp**; 1970s US SIME/DIME: **-4.5%** husbands' hours).
2. **Design matters more than payout size.** Plotting transfer size (% of recipients' baseline or local median income) against labor effects shows why Alaska (~3.5% of household income) is too small to settle the debate on its own — yet substantial unconditional transfers (20%–65% of income in Kenya, Stockton, Iran, Finland, OpenResearch, the Netherlands, and Germany) still cluster tightly around zero.
3. **Caveat on Alaska's lifelong dividend.** Alaska's Permanent Fund Dividend has paid **$31.9 billion** across 44 years (1982–2025) with zero aggregate employment drop, but averaged **$2,092/year ($174/month)** in 2025 dollars (~3–4% of household income) — proving administrative durability, not how households respond to a living-wage UBI.
4. **Replacing existing welfare does not come close to paying for it.** In OECD budgets, most public cash spending is old-age pensions. Non-pension cash transfers are only **1.2% of GDP in the US** and **5.3% in France**, whereas a $1,000/month UBI for everyone age 15+ costs **11.1% of US GDP** (~$3.40T/year).
5. **Net redistribution is much smaller than gross cost.** Under a flat-tax-funded UBI, the bottom 60% of US households come out net ahead, and only **29.8% of the gross budget** (22.2% in France) actually transfers from net payers to net winners.

## Charts

![Work & employment effects across 12 major UBI studies](charts/trials-employment.png)

![Transfer size vs. labor effect across 12 UBI evaluations](charts/trials-size-vs-work.png)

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
- **UBI & cash-transfer trials:** Bohmann, Schupp et al. (2025, DIW Berlin DP 2123), Vivalt et al. (2024, NBER WP 32719), Kangas et al. (2020, Kela), CPB Netherlands (2020), Todeschini & Sabes-Figuera (2019, Ivàlua / Barcelona B-MINCOME), West & Castro (2023, *JUH*), Banerjee, Faye, Krueger, Niehaus & Suri (2023, Kenya UBI Study), Jones & Marinescu (2022, *AEJ: Economic Policy*), Salehi-Isfahani & Mostafavi-Dehzooei (2018, *JDE*), Akee et al. (2010, *AEJ: Applied Economics*), Forget (2011, *Canadian Public Policy*), Robins (1985, *JHR*)

## Caveats

- World Bank demographic data splits at age 15 (`SP.POP.0014.TO.ZS`), so "Age 15+" slightly overstates the 18+ adult population (~3–4 pp). The interactive page includes toggles for "Everyone" and "15+ full, kids half".
- Temporary trials cannot capture long-run general-equilibrium effects on prices, wages, or tax distortions.
- The quintile chart models a flat income tax covering 100% of gross UBI cost without cutting existing programs; progressive taxation shifts more of the net burden to the top quintile.
