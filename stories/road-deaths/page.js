import { beeswarm, colors, countUp, fmt, lineChart, mix, rankBars, tileMap } from "../assets/charts.js";
import { US_TILES } from "../assets/us-tiles.js";

const data = await (await fetch("data/page.json")).json();
const { years } = data;
const last = years.length - 1;
const states = Object.fromEntries(data.states.map((s) => [s.name, s]));
const population = (s, i) => (s.deaths[i] / s.rates[i]) * 1e5;
const range = (values) => `${fmt.one(Math.min(...values))} and ${fmt.one(Math.max(...values))}`;
const $ = (id) => document.getElementById(id);
const fill = (selector, text) => document.querySelectorAll(selector).forEach((n) => (n.textContent = text));

fill("[data-latest]", years[last]);
fill("[data-who-year]", data.who.year);

// Hero
const tx = states.Texas;
const frRate = data.france.rates[last];
const txGap = tx.deaths[last] - (frRate * population(tx, last)) / 1e5;
$("hero-ratio").textContent = fmt.times(tx.rates[last] / frRate);
countUp($("stat-tx"), tx.rates[last]);
countUp($("stat-fr"), frRate);
countUp($("stat-lives"), Math.round(txGap / 10) * 10, fmt.int);
$("tx-range").textContent = range(tx.rates);
$("fr-range").textContent = range(data.france.rates);

// State vs France line chart
const params = new URLSearchParams(location.search);
let selected = states[params.get("state")] ? params.get("state") : "Texas";
let yearIdx = last;

const picker = $("state-picker");
picker.innerHTML = data.states.map((s) => `<option>${s.name}</option>`).join("");
picker.value = selected;
picker.addEventListener("change", () => select(picker.value));

const seriesFor = (name) => [
  { label: name, color: colors.red, values: states[name].rates, width: 3.5 },
  { label: "United States", color: colors.muted, values: data.us.rates, width: 2.5 },
  { label: "France", color: colors.teal, values: data.france.rates, width: 3.5 },
];
const line = lineChart($("line-chart"), { x: years, series: seriesFor(selected), unit: "Road deaths per 100,000 people" });

function callout() {
  const s = states[selected];
  const ratio = s.rates[last] / frRate;
  const gap = s.deaths[last] - (frRate * population(s, last)) / 1e5;
  $("state-callout").innerHTML = ratio <= 1.02
    ? `In ${years[last]}, <b>${selected}</b> had ${fmt.one(s.rates[last])} road deaths per 100,000 people, about the same as France.`
    : `In ${years[last]}, <b>${selected}</b> had ${fmt.one(s.rates[last])} road deaths per 100,000 people, <b>${fmt.times(ratio)}</b> France's rate. At France's rate, about <b>${fmt.int(gap)}</b> of its ${fmt.int(s.deaths[last])} road deaths would not have happened.`;
}

// Map and ranking
const low = "#f1e7d6";
const high = "#7a1f2b";
const ratioColor = (ratio) => mix(low, high, (ratio - 1) / 4);
$("ramp").style.background = `linear-gradient(90deg, ${low}, ${ratioColor(3)}, ${high})`;
const rateAt = (name) => states[name].rates[yearIdx];
const frAt = () => data.france.rates[yearIdx];

const tiles = Object.entries(US_TILES).map(([key, [abbr, row, col]]) => ({ key, abbr, row, col }));
const stateTip = (name) => {
  const ratio = rateAt(name) / frAt();
  return `<div class="tip-title">${name}, ${years[yearIdx]}</div>
    <div class="tip-row">Deaths per 100k<b>${fmt.one(rateAt(name))}</b></div>
    <div class="tip-row">Road deaths<b>${fmt.int(states[name].deaths[yearIdx])}</b></div>
    <div class="tip-row">vs France<b>${fmt.times(ratio)}</b></div>`;
};
const map = tileMap($("tile-map"), {
  tiles,
  fill: (name) => ratioColor(rateAt(name) / frAt()),
  label: (name) => fmt.one(rateAt(name)),
  tip: stateTip,
  selected,
  onSelect: select,
});
const barItems = () => data.states.map((s) => ({
  key: s.name, label: s.name, value: s.rates[yearIdx],
  color: s.name === selected ? colors.red : ratioColor(s.rates[yearIdx] / frAt()),
}));
const bars = rankBars($("rank-bars"), {
  items: barItems(),
  reference: { label: "France", value: frAt() },
  selected,
  onSelect: select,
  tip: (d) => stateTip(d.key),
});

function statesSummary() {
  const rates = data.states.map((s) => s.rates[yearIdx]);
  const below = rates.filter((r) => r <= frAt() * 1.02).length;
  const sorted = [...data.states].sort((a, b) => a.rates[yearIdx] - b.rates[yearIdx]);
  const best = sorted[0];
  const worst = sorted[sorted.length - 1];
  $("states-summary").textContent = `In ${years[yearIdx]}, ${below ? `only ${below === 1 ? best.name : `${below} states`} matched` : "no state matched"} France's ${fmt.one(frAt())}; ${worst.name} was highest at ${fmt.one(worst.rates[yearIdx])}, ${fmt.times(worst.rates[yearIdx] / frAt())} France.`;
}

const slider = $("year");
slider.max = last;
slider.value = last;
$("year-label").textContent = years[last];
slider.addEventListener("input", () => {
  yearIdx = +slider.value;
  $("year-label").textContent = years[yearIdx];
  map.update({});
  bars.update({ items: barItems(), reference: { label: "France", value: frAt() } });
  statesSummary();
});

function select(name) {
  selected = name;
  picker.value = name;
  line.update(seriesFor(name));
  map.update({ selected: name });
  bars.update({ items: barItems(), selected: name });
  callout();
  const url = new URL(location.href);
  url.searchParams.set("state", name);
  history.replaceState(null, "", url);
}

callout();
statesSummary();

// World
const who = data.who;
const groups = [...new Set(who.countries.map((c) => c.region))].sort(
  (a, b) => median(who.countries.filter((c) => c.region === b)) - median(who.countries.filter((c) => c.region === a)),
);
function median(list) {
  const v = list.map((c) => c.rate).sort((a, b) => a - b);
  return v[Math.floor(v.length / 2)];
}
const usa = who.countries.find((c) => c.iso3 === "USA");
const fra = who.countries.find((c) => c.iso3 === "FRA");
$("world-ratio").textContent = `${fmt.times(usa.rate / fra.rate)}`;
const base = { USA: colors.red, FRA: colors.teal };
const swarm = beeswarm($("world"), {
  points: who.countries.map((c) => ({ key: c.iso3, label: c.name, group: c.region, value: c.rate })),
  groups,
  reference: { label: "World median", value: who.median },
  highlight: base,
  unit: "Road deaths per 100,000 people",
});
$("country-list").innerHTML = who.countries.map((c) => `<option value="${c.name}">`).join("");
$("country-search").addEventListener("input", (e) => {
  const q = e.target.value.trim().toLowerCase();
  const hit = q && who.countries.find((c) => c.name.toLowerCase() === q)
    || (q.length > 2 && who.countries.find((c) => c.name.toLowerCase().startsWith(q)));
  swarm.mark(hit && !base[hit.iso3] ? { [hit.iso3]: colors.amber } : {});
});
