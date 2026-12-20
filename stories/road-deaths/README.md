# Road deaths: Texas vs France, and the US vs the world

**Question:** How dangerous are the roads in the US compared with other rich countries, and how does a single state like Texas compare with a whole country like France?

**Short answer:** In 2023, Texas had 14.0 road deaths per 100,000 people, almost 3 times metropolitan France's 4.8. Only Massachusetts (4.8) gets as low as France. Per kilometre driven the gap shrinks to 1.7× (8.9 vs 5.2 deaths per billion vehicle-km), because Texans drive about 15,700 km each per year against 9,100 in France.

**Interactive version:** [hamonk.github.io/curiosity-lab/road-deaths](https://hamonk.github.io/curiosity-lab/road-deaths/)

![Texas vs France, 2015-2023](charts/texas-vs-france.png)

## What the data says

- **Texas vs France:** the gap held all of 2015–2023: Texas between 12.5 and 15.2 per 100,000, France between 3.9 and 5.4.
- **Covid years:** France fell to 3.9 in 2020 (lockdowns, less driving), while Texas *rose* to 13.3 and peaked at 15.2 in 2021. The US as a whole followed Texas.
- **Texas vs other states:** Texas ranks 19th deadliest of 50 states + DC. Mississippi is worst at 24.9, five times France.
- **Per kilometre:** Texas 8.9, US 7.9, France 5.2 deaths per billion vehicle-km. Massachusetts (3.5), Minnesota, New Jersey and Utah are safer than France per km driven; Mississippi is worst at 11.1.
- **Among countries (ITF official counts):** per person, Texas is worse than all 46 countries in the ITF data, including the US. Per km, 4 of 28 countries are worse (Chile, Azerbaijan, Latvia, Croatia).
- **US vs the world:** in the WHO's 2019 estimates the US (12.7) is below the median of 183 countries (15.3), but 2–6 times higher than Western Europe, Japan, Canada and Australia (2.1–5.3).

- **Crash causes (2023):** in Texas, alcohol-impaired drivers (BAC ≥ 0.08%) are involved in 39.0% of road deaths (US: 30.2%; France: 29.8% at a stricter 0.05% limit), speeding in 34.6% (US: 29.0%; France: 28% of at-fault drivers), and 48.9% of killed passenger-vehicle occupants with known belt use were unbuckled (US: 49.3%; France: 22% for passenger cars). Distraction is recorded in 9.4% of Texas deaths (US: 8.0%) and mobile phone use in 1.0%, though phone use is heavily undercounted in police reports.

![Crash causes, 2023](charts/causes.png)

![US states vs France, 2023](charts/states-vs-france.png)

![Per km](charts/per-km.png)

![Countries, 2019](charts/countries.png)

## Data

| Source | What | Years |
| --- | --- | --- |
| [NHTSA FARS](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars) | Every fatal crash on US public roads, deaths within 30 days, and contributing factors | 2015–2023 |
| [ONISR Bilan 2023](https://www.onisr.securite-routiere.gouv.fr/etat-de-linsecurite-routiere/bilans-annuels-de-la-securite-routiere/bilan-2023-de-la-securite-routiere) | Mainland France fatal-crash factor shares (alcohol, speeding, inattention, seatbelt) | 2023 |
| [US Census Bureau](https://www.census.gov/programs-surveys/popest.html) | State and US population, July 1 estimates | 2015–2023 |
| [Eurostat `tran_sf_roadus`](https://ec.europa.eu/eurostat/databrowser/view/tran_sf_roadus/default/table) | People killed in road accidents, metropolitan France | 2015–2023 |
| [Eurostat `demo_r_pjanaggr3`](https://ec.europa.eu/eurostat/databrowser/view/demo_r_pjanaggr3/default/table) | Population on January 1, France minus overseas regions | 2015–2023 |
| [FHWA Highway Statistics VM-2](https://www.fhwa.dot.gov/policyinformation/statistics.cfm) | Vehicle-miles travelled by state | 2015–2023 |
| [ITF/OECD transport safety indicators](https://data-explorer.oecd.org/) | Deaths per 100,000 people and per billion vehicle-km by country | 2015–2024 |
| [WHO via World Bank `SH.STA.TRAF.P5`](https://data.worldbank.org/indicator/SH.STA.TRAF.P5) | Modelled road death rate per 100,000, all countries | 2019 (latest published) |

Computed numbers are in [`data/`](data/).

## Caveats

- **Counts vs estimates:** the Texas/US/France rates are official counts. The country chart uses WHO *modelled estimates*, which correct for under-reporting; they are comparable across countries but not exactly equal to official counts (WHO France 2019: 5.1, Eurostat count: 5.0; WHO US: 12.7, FARS: 11.1).
- **Per kilometre:** vehicle-km counts all vehicles, and countries measure traffic differently. Countries whose figures imply under 2,000 km driven per person per year are dropped from the per-km view (their traffic data looks incomplete). France's per-km rate comes from ITF.
- **France scope:** the rates cover metropolitan France only, for both deaths and population. Eurostat's regional series (`tran_r_acci`) adds the overseas regions to France only from 2017, so it would break the trend.

## Reproduce

```sh
uv run stories/road-deaths/story.py
```

Then `uv run lab serve` to see the interactive page. The first run downloads about 300 MB of FARS files into `.cache/` (not committed); later runs are offline.
