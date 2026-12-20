const data = await (await fetch("data/loops.json")).json();

const COLORS = { trail: "#2a9d8f", sidewalk: "#8fa7b8", quiet: "#d9b26f", busy: "#d1495b" };
const MILE = 1609.344;
const PAGE_SIZE = 20;
const $ = (id) => document.getElementById(id);
const esc = (text) => String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const params = new URLSearchParams(location.search);

const MIN_BOUND = data.bounds?.min_miles ?? 0.3;
const MAX_BOUND = data.bounds?.max_miles ?? 12.5;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const round1 = (v) => Math.round(v * 10) / 10;

// Backwards-compatible support for old ?miles=1|2|3 links.
const legacyMiles = +params.get("miles");
const hasLegacy = !params.has("min") && !params.has("max") && [1, 2, 3].includes(legacyMiles);

let minLen = hasLegacy ? round1(legacyMiles * 0.9) : clamp(params.has("min") ? +params.get("min") : MIN_BOUND, MIN_BOUND, MAX_BOUND);
let maxLen = hasLegacy ? round1(legacyMiles * 1.1) : clamp(params.has("max") ? +params.get("max") : MAX_BOUND, MIN_BOUND, MAX_BOUND);
if (minLen > maxLen) [minLen, maxLen] = [maxLen, minLen];

let minPath = clamp(params.has("minPath") ? +params.get("minPath") : 0, 0, 100);
let maxBusy = clamp(params.has("maxBusy") ? +params.get("maxBusy") : 100, 0, 100);
let maxRoad = clamp(params.has("maxRoad") ? +params.get("maxRoad") : 100, 0, 100);
let sortBy = ["score", "trail", "roads", "short", "long"].includes(params.get("sort")) ? params.get("sort") : "score";
let activeId = params.get("loop");
let shown = PAGE_SIZE;

// Precompute miles and road share for fast client-side filtering.
const byId = new Map();
for (const l of data.loops) {
  l.miles = l.length_m / MILE;
  l.pathPct = l.mix.trail * 100;
  l.busyPct = l.mix.busy * 100;
  l.roadPct = (l.mix.quiet + l.mix.busy) * 100;
  byId.set(l.id, l);
}

// Configure range bounds from data.
for (const el of [$("len-min"), $("len-max")]) {
  el.min = MIN_BOUND;
  el.max = MAX_BOUND;
}
const firstPreset = document.querySelector("#len-presets button:first-child");
const lastPreset = document.querySelector("#len-presets button:last-child");
if (firstPreset) { firstPreset.dataset.min = MIN_BOUND; firstPreset.dataset.max = MAX_BOUND; }
if (lastPreset) { lastPreset.dataset.max = MAX_BOUND; }

const map = L.map("map", { zoomControl: true, scrollWheelZoom: true }).setView(data.center, 13);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  maxZoom: 19,
}).addTo(map);

// Canvas renderer with generous hit tolerance makes 1,400+ clickable loops fast and easy to tap.
const canvasRenderer = L.canvas({ padding: 0.5, tolerance: 8 });

L.polyline(data.boundary, { color: "#1f1d1a", weight: 1.5, dashArray: "4 6", opacity: 0.45, interactive: false }).addTo(map);
L.polyline(data.network.trail, { color: COLORS.trail, weight: 2.5, opacity: 0.35, interactive: false }).addTo(map);

$("legend").innerHTML = [
  `<span><i style="background:#1f1d1a"></i>Selected loop</span>`,
  `<span><i style="background:#1b8a7a"></i>70%+ path</span>`,
  `<span><i style="background:#d48f2a"></i>40–69% path</span>`,
  `<span><i style="background:#c85a68"></i>&lt;40% path</span>`,
].join("");
$("mix-legend").innerHTML = Object.entries(data.classes)
  .map(([kind, label]) => `<span><i style="background:${COLORS[kind]}"></i>${label}</span>`)
  .join("");

const allLoopsLayer = L.layerGroup().addTo(map);
const previewLayer = L.layerGroup().addTo(map);
const selectedLayer = L.layerGroup().addTo(map);

function loopColor(l) {
  if (l.pathPct >= 70) return "#1b8a7a";
  if (l.pathPct >= 40) return "#d48f2a";
  return "#c85a68";
}

function filteredLoops() {
  const eps = 1e-6;
  return data.loops.filter((l) =>
    l.miles >= minLen - eps &&
    l.miles <= maxLen + eps &&
    l.pathPct >= minPath - eps &&
    l.busyPct <= maxBusy + eps &&
    l.roadPct <= maxRoad + eps
  );
}

function sortLoops(list) {
  const cmp = {
    score: (a, b) => a.score - b.score || b.pathPct - a.pathPct,
    trail: (a, b) => b.pathPct - a.pathPct || a.roadPct - b.roadPct || a.score - b.score,
    roads: (a, b) => a.roadPct - b.roadPct || a.busyPct - b.busyPct || b.pathPct - a.pathPct,
    short: (a, b) => a.length_m - b.length_m || a.score - b.score,
    long: (a, b) => b.length_m - a.length_m || a.score - b.score,
  }[sortBy];
  return list.sort(cmp);
}

function syncControls() {
  $("len-min").value = minLen;
  $("len-max").value = maxLen;
  $("len-readout").textContent = `${minLen.toFixed(1)} – ${maxLen.toFixed(1)} mi`;
  const span = MAX_BOUND - MIN_BOUND || 1;
  $("len-fill").style.left = `${((minLen - MIN_BOUND) / span) * 100}%`;
  $("len-fill").style.width = `${((maxLen - minLen) / span) * 100}%`;

  document.querySelectorAll("#len-presets button").forEach((b) => {
    const match = Math.abs(+b.dataset.min - minLen) < 0.05 && Math.abs(+b.dataset.max - maxLen) < 0.05;
    b.setAttribute("aria-pressed", match);
  });

  $("min-path").value = minPath;
  $("min-path-val").textContent = minPath === 0 ? "Any" : `≥ ${minPath}%`;
  $("max-busy").value = maxBusy;
  $("max-busy-val").textContent = maxBusy === 100 ? "Any" : maxBusy === 0 ? "0% (none)" : `≤ ${maxBusy}%`;
  $("max-road").value = maxRoad;
  $("max-road-val").textContent = maxRoad === 100 ? "Any" : maxRoad === 0 ? "0% (none)" : `≤ ${maxRoad}%`;
  $("sort").value = sortBy;

  const dirty = minLen > MIN_BOUND + 0.05 || maxLen < MAX_BOUND - 0.05 || minPath > 0 || maxBusy < 100 || maxRoad < 100 || sortBy !== "score";
  $("reset-filters").hidden = !dirty;
}

let loopClicked = false;

function drawAllLoops(list) {
  allLoopsLayer.clearLayers();
  const n = list.length;
  const opacity = n > 400 ? 0.16 : n > 120 ? 0.28 : n > 30 ? 0.48 : 0.72;
  const weight = n > 400 ? 2.2 : n > 120 ? 2.8 : 3.4;
  // Draw best-ranked loops last so overlapping trails prioritize the top loop on click.
  for (let i = n - 1; i >= 0; i--) {
    const l = list[i];
    const line = L.polyline(l.points, {
      renderer: canvasRenderer,
      color: loopColor(l),
      weight,
      opacity,
    });
    line.on("click", (e) => {
      L.DomEvent.stopPropagation(e);
      loopClicked = true;
      selectLoop(l.id, { scrollCard: true });
    });
    line.on("mouseover", () => preview(l.id));
    line.on("mouseout", () => previewLayer.clearLayers());
    line.bindTooltip(`${l.miles.toFixed(2)} mi · ${Math.round(l.pathPct)}% path`, {
      sticky: true,
      className: "loop-tip",
      offset: [10, 0],
    });
    line.addTo(allLoopsLayer);
  }
}

function renderDetail(loop) {
  const box = $("loop-detail");
  if (!loop) {
    box.hidden = true;
    box.innerHTML = "";
    return;
  }
  const pct = (k) => Math.round(loop.mix[k] * 100);
  const mix = Object.keys(COLORS).map((k) => `<span style="width:${loop.mix[k] * 100}%;background:${COLORS[k]}"></span>`).join("");
  const via = loop.names.length ? `Via ${loop.names.slice(0, 4).map(esc).join(", ")}` : "Unnamed paths and streets";
  box.hidden = false;
  box.innerHTML = `
    <div class="detail-head">
      <span class="detail-dist">${loop.miles.toFixed(2)} mi</span>
      <span class="detail-path">${pct("trail")}% path</span>
      <button class="detail-close" id="detail-close" type="button" aria-label="Close details">&times;</button>
    </div>
    <div class="mixbar">${mix}</div>
    <div class="detail-grid">
      <span>Walk/cycle path: <b>${pct("trail")}%</b></span>
      <span>Sidewalk: <b>${pct("sidewalk")}%</b></span>
      <span>Quiet roads: <b>${pct("quiet")}%</b></span>
      <span>Busy streets: <b>${pct("busy")}%</b></span>
      <span>All roads: <b>${Math.round(loop.roadPct)}%</b></span>
      <span>Road crossings: <b>${loop.crossings}</b></span>
    </div>
    <div class="detail-via">${via}</div>
    <div class="detail-actions">
      <button type="button" id="detail-gpx">Download GPX</button>
      <button type="button" class="detail-fit" id="detail-fit">Zoom to loop</button>
    </div>`;
  $("detail-close").addEventListener("click", () => {
    activeId = null;
    drawSelected();
    renderDetail(null);
    document.querySelectorAll(".loop-card.active").forEach((el) => el.classList.remove("active"));
    saveUrl();
  });
  $("detail-gpx").addEventListener("click", () => downloadGpx(loop.id));
  $("detail-fit").addEventListener("click", () => fit(loop));
}

function drawSelected() {
  selectedLayer.clearLayers();
  const loop = byId.get(activeId);
  if (!loop) return;
  L.polyline(loop.points, { color: "#fff", weight: 9, opacity: 0.95, interactive: false }).addTo(selectedLayer);
  L.polyline(loop.points, { color: "#1f1d1a", weight: 5, opacity: 0.95, interactive: false }).addTo(selectedLayer);
  L.marker(loop.points[0], {
    icon: L.divIcon({ className: "", html: '<div class="finish-pin"></div>', iconSize: [14, 14], iconAnchor: [7, 7] }),
    title: "Loop start / finish",
    interactive: false,
  }).addTo(selectedLayer);
}

function selectLoop(id, { fitMap = false, scrollCard = false } = {}) {
  activeId = id;
  if (scrollCard) {
    const idx = currentList.findIndex((l) => l.id === id);
    if (idx >= shown) {
      shown = Math.ceil((idx + 1) / PAGE_SIZE) * PAGE_SIZE;
      renderList(currentList);
    }
  }
  document.querySelectorAll(".loop-card").forEach((el) => el.classList.toggle("active", el.dataset.id === activeId));
  const activeCard = document.querySelector(`.loop-card[data-id="${activeId}"]`);
  if (scrollCard && activeCard) {
    const side = document.querySelector(".map-side");
    if (side && side.scrollHeight > side.clientHeight + 1) {
      const top = activeCard.offsetTop - side.offsetTop - (side.clientHeight - activeCard.offsetHeight) / 2;
      side.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
    }
  }
  previewLayer.clearLayers();
  drawSelected();
  renderDetail(byId.get(activeId));
  if (fitMap) fit(byId.get(activeId));
  saveUrl();
}

let currentList = [];

function renderList(list) {
  const visible = list.slice(0, shown);
  $("loops").innerHTML = visible.map((l) => {
    const pct = (k) => Math.round(l.mix[k] * 100);
    const roadPct = Math.round(l.roadPct);
    const busyPct = pct("busy");
    const mix = Object.keys(COLORS).map((k) => `<span style="width:${l.mix[k] * 100}%;background:${COLORS[k]}"></span>`).join("");
    const via = l.names.length ? `Via ${l.names.slice(0, 3).map(esc).join(", ")}` : "Unnamed paths and streets";
    return `<li class="loop-card${l.id === activeId ? " active" : ""}" data-id="${l.id}" tabindex="0">
      <div class="top"><span class="dist">${l.miles.toFixed(2)} mi</span><span class="free">${pct("trail")}% path</span></div>
      <div class="mixbar">${mix}</div>
      <div class="meta">${roadPct}% roads (${busyPct}% busy) · ${l.crossings} crossing${l.crossings === 1 ? "" : "s"}<br>${via}</div>
      <div class="actions"><button data-gpx="${l.id}">Download GPX</button></div>
    </li>`;
  }).join("");

  const remaining = list.length - visible.length;
  $("show-more").hidden = remaining <= 0;
  if (remaining > 0) {
    $("show-more").textContent = `Show more (${remaining} left)`;
  }

  for (const card of document.querySelectorAll(".loop-card")) {
    card.addEventListener("click", (e) => {
      if (e.target.dataset.gpx) return downloadGpx(e.target.dataset.gpx);
      selectLoop(card.dataset.id, { fitMap: true });
    });
    card.addEventListener("keydown", (e) => e.key === "Enter" && card.click());
    card.addEventListener("mouseenter", () => preview(card.dataset.id));
    card.addEventListener("mouseleave", () => previewLayer.clearLayers());
  }
}

function render() {
  syncControls();
  const list = sortLoops(filteredLoops());
  currentList = list;

  $("near-summary").innerHTML = list.length
    ? `<b>${list.length}</b> loop${list.length === 1 ? "" : "s"} shown on the map. Click any loop for details.`
    : "No loops match these filters. Try widening the length or path/road sliders.";

  if (activeId) {
    const activeIdx = list.findIndex((l) => l.id === activeId);
    if (activeIdx >= shown) {
      shown = Math.ceil((activeIdx + 1) / PAGE_SIZE) * PAGE_SIZE;
    } else if (activeIdx === -1) {
      activeId = null;
    }
  }

  drawAllLoops(list);
  renderList(list);
  drawSelected();
  renderDetail(byId.get(activeId));
  saveUrl();
}

function preview(id) {
  previewLayer.clearLayers();
  if (id === activeId) return;
  const loop = byId.get(id);
  if (!loop) return;
  L.polyline(loop.points, { color: "#e09f3e", weight: 4.5, opacity: 0.95, interactive: false }).addTo(previewLayer);
}

function fit(loop) {
  if (loop) map.fitBounds(L.latLngBounds(loop.points), { padding: [48, 48], maxZoom: 16 });
}

function fitBoundary() {
  map.fitBounds(L.latLngBounds(data.boundary), { padding: [20, 20] });
}

function downloadGpx(id) {
  const loop = byId.get(id);
  if (!loop) return;
  const name = `Coppell ${loop.miles.toFixed(2)} mi loop`;
  const trkpts = loop.points.map(([lat, lon]) => `<trkpt lat="${lat}" lon="${lon}"></trkpt>`).join("");
  const gpx = `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Curiosity Lab" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>${name}</name><trkseg>${trkpts}</trkseg></trk></gpx>`;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([gpx], { type: "application/gpx+xml" }));
  a.download = `coppell-loop-${id}.gpx`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function saveUrl() {
  const url = new URL(location.href);
  for (const old of ["miles", "lat", "lon", "scope"]) url.searchParams.delete(old);
  url.searchParams.set("min", minLen.toFixed(1));
  url.searchParams.set("max", maxLen.toFixed(1));
  if (minPath > 0) url.searchParams.set("minPath", minPath); else url.searchParams.delete("minPath");
  if (maxBusy < 100) url.searchParams.set("maxBusy", maxBusy); else url.searchParams.delete("maxBusy");
  if (maxRoad < 100) url.searchParams.set("maxRoad", maxRoad); else url.searchParams.delete("maxRoad");
  if (sortBy !== "score") url.searchParams.set("sort", sortBy); else url.searchParams.delete("sort");
  if (activeId) url.searchParams.set("loop", activeId); else url.searchParams.delete("loop");
  history.replaceState(null, "", url);
}

function fitLoops(list) {
  let minLat = Infinity, maxLat = -Infinity, minLon = Infinity, maxLon = -Infinity;
  for (const l of list) {
    for (const [lat, lon] of l.points) {
      if (lat < minLat) minLat = lat;
      if (lat > maxLat) maxLat = lat;
      if (lon < minLon) minLon = lon;
      if (lon > maxLon) maxLon = lon;
    }
  }
  if (minLat <= maxLat && minLon <= maxLon) {
    map.fitBounds([[minLat, minLon], [maxLat, maxLon]], { padding: [36, 36], maxZoom: 15 });
  }
}

function onFilterChange() {
  shown = PAGE_SIZE;
  render();
  if (currentList.length) {
    const view = map.getBounds();
    const anyVisible = currentList.some((l) => l.points.some((p) => view.contains(p)));
    if (!anyVisible) fitLoops(currentList);
  }
}

map.on("click", () => {
  if (loopClicked) {
    loopClicked = false;
    return;
  }
  if (!activeId) return;
  activeId = null;
  drawSelected();
  renderDetail(null);
  document.querySelectorAll(".loop-card.active").forEach((el) => el.classList.remove("active"));
  saveUrl();
});

$("len-min").addEventListener("input", (e) => {
  minLen = Math.min(+e.target.value, maxLen);
  onFilterChange();
});
$("len-max").addEventListener("input", (e) => {
  maxLen = Math.max(+e.target.value, minLen);
  onFilterChange();
});
document.querySelectorAll("#len-presets button").forEach((b) => b.addEventListener("click", () => {
  minLen = +b.dataset.min;
  maxLen = +b.dataset.max;
  onFilterChange();
}));

$("min-path").addEventListener("input", (e) => {
  minPath = +e.target.value;
  onFilterChange();
});
$("max-busy").addEventListener("input", (e) => {
  maxBusy = +e.target.value;
  onFilterChange();
});
$("max-road").addEventListener("input", (e) => {
  maxRoad = +e.target.value;
  onFilterChange();
});
$("sort").addEventListener("change", (e) => {
  sortBy = e.target.value;
  onFilterChange();
});
$("reset-filters").addEventListener("click", () => {
  minLen = MIN_BOUND;
  maxLen = MAX_BOUND;
  minPath = 0;
  maxBusy = 100;
  maxRoad = 100;
  sortBy = "score";
  onFilterChange();
});
$("show-more").addEventListener("click", () => {
  shown += PAGE_SIZE;
  renderList(currentList);
});

render();
if (activeId && byId.has(activeId)) {
  fit(byId.get(activeId));
} else {
  fitBoundary();
}
