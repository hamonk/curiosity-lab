import { beeswarm, colors, countUp, fmt, lineChart, mix, rankBars, tileMap } from "../assets/charts.js";
import { US_TILES } from "../assets/us-tiles.js";

const data = await (await fetch("data/page.json")).json();
const { years } = data;
const last = years.length - 1;
const states = Object.fromEntries(data.states.map((s) => [s.name, s]));
const $ = (id) => document.getElementById(id);
const fill = (selector, text) => document.querySelectorAll(selector).forEach((n) => (n.textContent = text));
const range = (values) => `${fmt.one(Math.min(...values))} and ${fmt.one(Math.max(...values))}`;

const METRICS = {
  people: { key: "rates", unit: "Road deaths per 100,000 people", short: "per 100,000 people", top: 5 },
  km: { key: "rates_km", unit: "Road deaths per billion vehicle-km", short: "per billion vehicle-km", top: 2.5 },
};
const params = new URLSearchParams(location.search);
let metric = METRICS[params.get("metric")] ? params.get("metric") : "people";
let selected = states[params.get("state")] ? params.get("state") : "Texas";
let yearIdx = last;

const rates = (series, m = metric) => series[METRICS[m].key];
const population = (s, i) => (s.deaths[i] / s.rates[i]) * 1e5;
const vehicleKm = (s, i) => (s.deaths[i] / s.rates_km[i]) * 1e9;
const kmPerPerson = (s, i) => vehicleKm(s, i) / population(s, i);
// Deaths that would not have happened at France's rate (per person or per km driven).
const avoidable = (s, i, m = metric) =>
  s.deaths[i] - (m === "km" ? (data.france.rates_km[i] * vehicleKm(s, i)) / 1e9 : (data.france.rates[i] * population(s, i)) / 1e5);

fill("[data-latest]", years[last]);
fill("[data-who-year]", data.who.year);

// Hero
const tx = states.Texas;
const fr = data.france;
$("hero-ratio").textContent = fmt.times(tx.rates[last] / fr.rates[last]);
countUp($("stat-tx"), tx.rates[last]);
countUp($("stat-fr"), fr.rates[last]);
countUp($("stat-lives"), Math.round(avoidable(tx, last, "people") / 10) * 10, fmt.int);
$("tx-range").textContent = range(tx.rates);
$("fr-range").textContent = range(fr.rates);

// Per km chapter
const frKmPerPerson = (fr.rates[last] / fr.rates_km[last]) * 1e4;
$("km-ratio-people").textContent = fmt.times(tx.rates[last] / fr.rates[last]);
$("km-ratio-km").textContent = fmt.times(tx.rates_km[last] / fr.rates_km[last]);
$("km-tx").textContent = fmt.int(Math.round(kmPerPerson(tx, last) / 100) * 100);
$("km-fr").textContent = fmt.int(Math.round(frKmPerPerson / 100) * 100);
$("km-rate-tx").textContent = fmt.one(tx.rates_km[last]);
$("km-rate-fr").textContent = fmt.one(fr.rates_km[last]);
const saferPerKm = data.states.filter((s) => s.rates_km[last] < fr.rates_km[last]).map((s) => s.name);
$("km-split").textContent = `At France's rate per person, Texas would have had about ${fmt.int(Math.round(avoidable(tx, last, "people") / 10) * 10)} fewer road deaths in ${years[last]}; at France's rate per kilometre driven, about ${fmt.int(Math.round(avoidable(tx, last, "km") / 10) * 10)} fewer.`;
$("km-best").textContent = saferPerKm.length
  ? `Per kilometre, ${saferPerKm.length === 1 ? saferPerKm[0] : `${saferPerKm.slice(0, -1).join(", ")} and ${saferPerKm.at(-1)}`} ${saferPerKm.length === 1 ? "has" : "have"} safer roads than France.`
  : "";

// Line chart
const picker = $("state-picker");
picker.innerHTML = data.states.map((s) => `<option>${s.name}</option>`).join("");
picker.value = selected;
picker.addEventListener("change", () => select(picker.value));

const lineSeries = () => [
  { label: selected, color: colors.red, values: rates(states[selected]), width: 3.5 },
  { label: "United States", color: colors.muted, values: rates(data.us), width: 2.5 },
  { label: "France", color: colors.teal, values: rates(fr), width: 3.5 },
];
const line = lineChart($("line-chart"), { x: years, series: lineSeries(), unit: METRICS[metric].unit });

function callout() {
  const s = states[selected];
  const ratio = rates(s)[last] / rates(fr)[last];
  const lead = `In ${years[last]}, <b>${selected}</b> had ${fmt.one(rates(s)[last])} road deaths ${METRICS[metric].short}`;
  const per = metric === "km" ? "France's rate per kilometre driven" : "France's rate";
  $("state-callout").innerHTML = ratio <= 1.02
    ? `${lead}, ${ratio < 0.98 ? "<b>lower than France</b>" : "about the same as France"}.`
    : `${lead}, <b>${fmt.times(ratio)}</b> France. At ${per}, about <b>${fmt.int(avoidable(s, last))}</b> of its ${fmt.int(s.deaths[last])} road deaths would not have happened.`;
}

// Map and state ranking
const low = "#f1e7d6";
const high = "#7a1f2b";
const safe = "#9fd3cf";
const ratioColor = (ratio) => (ratio < 0.98
  ? mix(safe, low, ratio)
  : mix(low, high, (ratio - 1) / (METRICS[metric].top - 1)));
$("ramp").style.background = `linear-gradient(90deg, ${safe}, ${low} 22%, ${high})`;
const rateAt = (name) => rates(states[name])[yearIdx];
const frAt = () => rates(fr)[yearIdx];

const stateTip = (name) => `<div class="tip-title">${name}, ${years[yearIdx]}</div>
  <div class="tip-row">Deaths ${METRICS[metric].short}<b>${fmt.one(rateAt(name))}</b></div>
  <div class="tip-row">Road deaths<b>${fmt.int(states[name].deaths[yearIdx])}</b></div>
  <div class="tip-row">vs France<b>${fmt.times(rateAt(name) / frAt())}</b></div>`;
const map = tileMap($("tile-map"), {
  tiles: Object.entries(US_TILES).map(([key, [abbr, row, col]]) => ({ key, abbr, row, col })),
  fill: (name) => ratioColor(rateAt(name) / frAt()),
  label: (name) => fmt.one(rateAt(name)),
  tip: stateTip,
  selected,
  onSelect: select,
});
const stateItems = () => data.states.map((s) => ({
  key: s.name, label: s.name, value: rateAt(s.name),
  color: s.name === selected ? colors.red : ratioColor(rateAt(s.name) / frAt()),
}));
const bars = rankBars($("rank-bars"), {
  items: stateItems(),
  reference: { label: "France", value: frAt() },
  selected,
  onSelect: select,
  tip: (d) => stateTip(d.key),
});

function statesSummary() {
  const sorted = [...data.states].sort((a, b) => rateAt(a.name) - rateAt(b.name));
  const below = sorted.filter((s) => rateAt(s.name) <= frAt() * 1.02);
  const worst = sorted.at(-1);
  const matched = below.length === 0 ? "no state matched"
    : below.length === 1 ? `only ${below[0].name} matched`
      : `${below.length} states matched or beat`;
  $("states-summary").textContent = `In ${years[yearIdx]}, ${matched} France's ${fmt.one(frAt())} deaths ${METRICS[metric].short}; ${worst.name} was highest at ${fmt.one(rateAt(worst.name))}, ${fmt.times(rateAt(worst.name) / frAt())} France.`;
}

const slider = $("year");
slider.max = last;
slider.value = last;
$("year-label").textContent = years[last];
slider.addEventListener("input", () => {
  yearIdx = +slider.value;
  $("year-label").textContent = years[yearIdx];
  refreshStates();
});

function refreshStates() {
  $("ramp-top").textContent = `${METRICS[metric].top}× France or more`;
  map.update({ selected });
  bars.update({ items: stateItems(), reference: { label: "France", value: frAt() }, selected });
  statesSummary();
}

// Causes chapter (FARS 2015–2023 + France ONISR 2023)
const causes = data.causes;
const causesByState = Object.fromEntries(causes.states.map((s) => [s.name, s]));
const factorMap = Object.fromEntries(causes.factors.map((f) => [f.id, f]));
const fmtPct = (v) => `${fmt.one(v)}%`;
let factor = factorMap[params.get("factor")] ? params.get("factor") : "alcohol";

const usCauses = causes.us;
const txCauses = causesByState.Texas;
$("causes-lede").textContent = `almost half of killed passenger-vehicle occupants with known belt use were unbuckled (${fmtPct(usCauses.series.unbuckled[last])}, more than double France's ${fmtPct(causes.france.unbuckled)} for passenger cars), nearly a third of road deaths involve an alcohol-impaired driver (${fmtPct(usCauses.series.alcohol[last])}, and ${fmtPct(txCauses.series.alcohol[last])} in Texas), and ${fmtPct(usCauses.series.speeding[last])} involve speeding.`;
$("causes-dist-us").textContent = fmtPct(usCauses.series.distraction[last]);
$("causes-phone-us").textContent = fmtPct(usCauses.series.phone[last]);

const causeToggle = $("cause-toggle");
causeToggle.innerHTML = causes.factors
  .map((f) => `<button data-factor="${f.id}" aria-pressed="${f.id === factor}">${f.label}</button>`)
  .join("");

const causeLineSeries = () => [
  { label: selected, color: colors.red, values: causesByState[selected].series[factor], width: 3.5 },
  { label: "United States", color: colors.muted, values: usCauses.series[factor], width: 2.5 },
];
const causeLine = lineChart($("cause-line"), {
  x: years,
  series: causeLineSeries(),
  unit: factorMap[factor].unit,
  format: fmtPct,
});

const causeRef = () => {
  const v = causes.france[factor];
  return v === null ? null : { label: "France", value: v };
};
const causeItems = () => {
  const vals = causes.states.map((s) => s.series[factor][last]);
  const hi = Math.max(...vals, 1);
  return causes.states.map((s) => {
    const value = s.series[factor][last];
    return {
      key: s.name,
      label: s.name,
      value,
      count: s.counts[factor],
      color: s.name === selected ? colors.red : mix(low, high, value / hi),
    };
  });
};
const causeTip = (d) => `<div class="tip-title">${d.label}, ${years[last]}</div>
  <div class="tip-row">${factorMap[factor].label}<b>${fmtPct(d.value)}</b></div>
  <div class="tip-row">Deaths<b>${fmt.int(d.count)}</b></div>`;
const causeBars = rankBars($("cause-bars"), {
  items: causeItems(),
  reference: causeRef(),
  selected,
  format: fmtPct,
  onSelect: select,
  tip: causeTip,
});

const causeCards = new Map();
for (const f of causes.factors) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "stat red cause-card";
  btn.dataset.factor = f.id;
  btn.innerHTML = `<div class="value"></div><div class="label"></div><div class="sub"></div>`;
  btn.addEventListener("click", () => setFactor(f.id));
  $("cause-cards").appendChild(btn);
  causeCards.set(f.id, btn);
}

function renderCauseCards() {
  const s = causesByState[selected];
  for (const f of causes.factors) {
    const btn = causeCards.get(f.id);
    const sv = s.series[f.id][last];
    const uv = usCauses.series[f.id][last];
    const fv = causes.france[f.id];
    const frText = fv === null ? "n/a" : fmtPct(fv);
    btn.setAttribute("aria-pressed", String(f.id === factor));
    btn.querySelector(".value").textContent = fmtPct(sv);
    btn.querySelector(".label").innerHTML = `${f.label} in <b>${selected}</b> (${fmt.int(s.counts[f.id])} deaths, ${years[last]})`;
    btn.querySelector(".sub").innerHTML = `<span>US <b>${fmtPct(uv)}</b></span><span>France <b class="t-teal">${frText}</b></span>`;
  }
}

function refreshCauses() {
  const f = factorMap[factor];
  const s = causesByState[selected];
  const sv = s.series[factor][last];
  const uv = usCauses.series[factor][last];
  $("cause-callout").innerHTML = `In ${years[last]}, <b>${f.label.toLowerCase()}</b> showed up in <b>${fmtPct(sv)}</b> of ${selected}'s ${factor === "unbuckled" ? "killed car occupants with known belt use" : "road deaths"} (${fmt.int(s.counts[factor])} deaths), vs <b>${fmtPct(uv)}</b> for the US. ${f.france_note}.`;
  causeToggle.querySelectorAll("[data-factor]").forEach((b) =>
    b.setAttribute("aria-pressed", b.dataset.factor === factor)
  );
  renderCauseCards();
  causeLine.update(causeLineSeries(), f.unit);
  causeBars.update({ items: causeItems(), reference: causeRef(), selected });
}

function setFactor(next) {
  factor = next;
  refreshCauses();
  saveUrl();
}
causeToggle.querySelectorAll("[data-factor]").forEach((b) =>
  b.addEventListener("click", () => setFactor(b.dataset.factor))
);

// Countries (ITF official counts) with US states mixed in
function countryItems() {
  const items = data.countries.filter((c) => c[metric]).map((c) => ({
    key: c.iso3, label: c.name, value: c[metric][1], year: c[metric][0],
    color: c.iso3 === "FRA" ? colors.teal : c.iso3 === "USA" ? colors.ink : colors.faint,
  }));
  const names = [...new Set(["Texas", selected])];
  for (const name of names) {
    items.push({ key: `US-${name}`, label: `${name} (US)`, value: rates(states[name])[last], year: years[last], color: colors.red });
  }
  return items;
}
const countryTip = (d) => `<div class="tip-title">${d.label}</div>
  <div class="tip-row">Deaths ${METRICS[metric].short}<b>${fmt.one(d.value)}</b></div>
  <div class="tip-row">Year<b>${d.year}</b></div>`;
const countryBars = rankBars($("country-bars"), { items: countryItems(), selected: `US-${selected}`, tip: countryTip });

function countriesSummary() {
  const items = countryItems().filter((d) => !d.key.startsWith("US-") || d.key === "US-Texas");
  const sorted = [...items].sort((a, b) => b.value - a.value);
  const rank = sorted.findIndex((d) => d.key === "US-Texas") + 1;
  const countries = items.filter((d) => !d.key.startsWith("US-") && d.key !== "USA");
  const worse = countries.filter((d) => d.value > rates(tx)[last]).map((d) => d.label);
  $("countries-count").textContent = countries.length;
  $("countries-summary").textContent = worse.length
    ? `Counted ${METRICS[metric].short}, Texas would rank #${rank} of ${items.length}. Only ${worse.length} of the ${countries.length} countries are worse: ${worse.join(", ")}.`
    : `Counted ${METRICS[metric].short}, Texas would rank #${rank} of ${items.length}: worse than all ${countries.length} countries and the US average.`;
}

function select(name) {
  selected = name;
  picker.value = name;
  line.update(lineSeries());
  refreshStates();
  refreshCauses();
  countryBars.update({ items: countryItems(), selected: `US-${name}` });
  callout();
  saveUrl();
}

function setMetric(next) {
  metric = next;
  document.querySelectorAll("[data-metric]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.metric === metric));
  line.update(lineSeries(), METRICS[metric].unit);
  refreshStates();
  countryBars.update({ items: countryItems() });
  callout();
  countriesSummary();
  saveUrl();
}
document.querySelectorAll("[data-metric]").forEach((b) => b.addEventListener("click", () => setMetric(b.dataset.metric)));

function saveUrl() {
  const url = new URL(location.href);
  url.searchParams.set("state", selected);
  url.searchParams.set("metric", metric);
  url.searchParams.set("factor", factor);
  history.replaceState(null, "", url);
}

setMetric(metric);
refreshCauses();

// World (WHO estimates)
const who = data.who;
const median = (list) => {
  const v = list.map((c) => c.rate).sort((a, b) => a - b);
  return v[Math.floor(v.length / 2)];
};
const byRegion = (region) => who.countries.filter((c) => c.region === region);
const groups = [...new Set(who.countries.map((c) => c.region))].sort((a, b) => median(byRegion(b)) - median(byRegion(a)));
const usa = who.countries.find((c) => c.iso3 === "USA");
const fra = who.countries.find((c) => c.iso3 === "FRA");
$("world-ratio").textContent = fmt.times(usa.rate / fra.rate);
const base = { USA: colors.red, FRA: colors.teal };
const swarm = beeswarm($("world"), {
  points: who.countries.map((c) => ({ key: c.iso3, label: c.name, group: c.region, value: c.rate })),
  groups,
  reference: { label: "World median", value: who.median },
  highlight: base,
  unit: "Road deaths per 100,000 people (WHO estimate)",
});
$("country-list").innerHTML = who.countries.map((c) => `<option value="${c.name}">`).join("");
$("country-search").addEventListener("input", (e) => {
  const q = e.target.value.trim().toLowerCase();
  const hit = (q && who.countries.find((c) => c.name.toLowerCase() === q))
    || (q.length > 2 && who.countries.find((c) => c.name.toLowerCase().startsWith(q)));
  swarm.mark(hit && !base[hit.iso3] ? { [hit.iso3]: colors.amber } : {});
});
