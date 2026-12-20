const data = await (await fetch("data/loops.json")).json();

const COLORS = { trail: "#2a9d8f", sidewalk: "#8fa7b8", quiet: "#d9b26f", busy: "#d1495b" };
const MILE = 1609.344;
const NEAR_M = 1200;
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
let scope = params.get("scope") === "all" ? "all" : "near";
let sortBy = ["score", "trail", "roads", "short", "long", "near"].includes(params.get("sort")) ? params.get("sort") : "score";
let activeId = params.get("loop");
let pin = params.has("lat") ? [+params.get("lat"), +params.get("lon")] : data.center;
let shown = PAGE_SIZE;

// Precompute miles and road share for fast client-side filtering.
for (const l of data.loops) {
  l.miles = l.length_m / MILE;
  l.pathPct = l.mix.trail * 100;
  l.busyPct = l.mix.busy * 100;
  l.roadPct = (l.mix.quiet + l.mix.busy) * 100;
}

// Configure range bounds from data.
for (const el of [$("len-min"), $("len-max")]) {
  el.min = MIN_BOUND;
  el.max = MAX_BOUND;
}
const lastPreset = document.querySelector("#len-presets button:last-child");
const firstPreset = document.querySelector("#len-presets button:first-child");
if (firstPreset) { firstPreset.dataset.min = MIN_BOUND; firstPreset.dataset.max = MAX_BOUND; }
if (lastPreset) { lastPreset.dataset.max = MAX_BOUND; }

const map = L.map("map", { zoomControl: true, scrollWheelZoom: true }).setView(pin, 13);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  maxZoom: 19,
}).addTo(map);

L.polyline(data.boundary, { color: "#1f1d1a", weight: 1.5, dashArray: "4 6", opacity: 0.5, interactive: false }).addTo(map);
L.polyline(data.network.trail, { color: COLORS.trail, weight: 3.5, opacity: 0.9, interactive: false }).addTo(map);
$("legend").innerHTML = [
  `<span><i style="background:#1f1d1a"></i>Selected loop</span>`,
  `<span><i style="background:${COLORS.trail}"></i>Walk &amp; cycling paths</span>`,
].join("");
$("mix-legend").innerHTML = Object.entries(data.classes)
  .map(([kind, label]) => `<span><i style="background:${COLORS[kind]}"></i>${label}</span>`)
  .join("");

const pinMarker = L.marker(pin, {
  draggable: true,
  icon: L.divIcon({ className: "", html: '<div class="start-pin"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }),
  title: "Your starting point (drag me)",
}).addTo(map);
pinMarker.on("dragend", () => setPin(pinMarker.getLatLng()));
map.on("click", (e) => setPin(e.latlng));

const loopLayer = L.layerGroup().addTo(map);
const previewLayer = L.layerGroup().addTo(map);

function metres([lat1, lon1], [lat2, lon2]) {
  const k = Math.PI / 180;
  const x = (lon2 - lon1) * k * Math.cos(((lat1 + lat2) / 2) * k);
  return Math.hypot(x, (lat2 - lat1) * k) * 6371000;
}

// Closest point to `point` on the loop's segments: { segment index, point, distance in metres }.
function nearestOnLoop(points, point) {
  const k = Math.PI / 180;
  const sx = Math.cos(point[0] * k) * k * 6371000;
  const sy = k * 6371000;
  const xy = ([lat, lon]) => [(lon - point[1]) * sx, (lat - point[0]) * sy];
  let best = { index: 0, point: points[0], distance: Infinity };
  for (let i = 0; i < points.length - 1; i++) {
    const [x1, y1] = xy(points[i]);
    const [x2, y2] = xy(points[i + 1]);
    const len2 = (x2 - x1) ** 2 + (y2 - y1) ** 2;
    const t = len2 ? Math.max(0, Math.min(1, -(x1 * (x2 - x1) + y1 * (y2 - y1)) / len2)) : 0;
    const x = x1 + t * (x2 - x1);
    const y = y1 + t * (y2 - y1);
    const distance = Math.hypot(x, y);
    if (distance < best.distance) {
      best = { index: i, point: [point[0] + y / sy, point[1] + x / sx], distance };
    }
  }
  return best;
}

// The loop starting (and ending) at its point nearest to the pin.
function rotated(loop) {
  const { index, point } = nearestOnLoop(loop.points, pin);
  const start = point.map((v) => +v.toFixed(6));
  return [start, ...loop.points.slice(index + 1), ...loop.points.slice(1, index + 1), start];
}

function filteredLoops() {
  const eps = 1e-6;
  return data.loops
    .filter((l) =>
      l.miles >= minLen - 0.05 &&
      l.miles <= maxLen + 0.05 &&
      l.pathPct >= minPath - eps &&
      l.busyPct <= maxBusy + eps &&
      l.roadPct <= maxRoad + eps
    )
    .map((l) => ({ ...l, access: nearestOnLoop(l.points, pin).distance }));
}

function sortLoops(list) {
  const cmp = {
    score: (a, b) => a.score - b.score || a.access - b.access,
    trail: (a, b) => b.pathPct - a.pathPct || a.roadPct - b.roadPct || a.access - b.access,
    roads: (a, b) => a.roadPct - b.roadPct || a.busyPct - b.busyPct || b.pathPct - a.pathPct,
    short: (a, b) => a.length_m - b.length_m || a.score - b.score,
    long: (a, b) => b.length_m - a.length_m || a.score - b.score,
    near: (a, b) => a.access - b.access || a.score - b.score,
  }[sortBy];
  return list.sort(cmp);
}

function syncControls() {
  document.querySelectorAll("#scope button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.scope === scope));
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

function render() {
  syncControls();
  const all = filteredLoops();
  let list;
  let note;
  if (!all.length) {
    list = [];
    note = "No loops match these filters. Try widening the length or path/road sliders.";
  } else if (scope === "all") {
    list = sortLoops(all);
    note = `<b>${list.length}</b> matching loop${list.length === 1 ? "" : "s"} across Coppell.`;
  } else {
    const near = all.filter((l) => l.access <= NEAR_M);
    if (near.length) {
      list = sortLoops(near);
      note = `<b>${near.length}</b> loop${near.length === 1 ? "" : "s"} within ${(NEAR_M / MILE).toFixed(1)} mi of your pin (<b>${all.length}</b> in Coppell).`;
    } else {
      list = all.sort((a, b) => a.access - b.access || a.score - b.score);
      note = `No matching loop passes close to your pin; showing nearest of <b>${all.length}</b> in Coppell.`;
    }
  }

  const activeIdx = activeId ? list.findIndex((l) => l.id === activeId) : -1;
  if (activeIdx >= shown) {
    shown = Math.ceil((activeIdx + 1) / PAGE_SIZE) * PAGE_SIZE;
  } else if (activeIdx === -1) {
    activeId = list[0]?.id ?? null;
  }

  const visible = list.slice(0, shown);
  $("near-summary").innerHTML = note;
  $("loops").innerHTML = visible.map((l) => {
    const pct = (k) => Math.round(l.mix[k] * 100);
    const roadPct = Math.round(l.roadPct);
    const busyPct = pct("busy");
    const mix = Object.keys(COLORS).map((k) => `<span style="width:${l.mix[k] * 100}%;background:${COLORS[k]}"></span>`).join("");
    const via = l.names.length ? `Via ${l.names.slice(0, 3).map(esc).join(", ")}` : "Unnamed paths and streets";
    return `<li class="loop-card${l.id === activeId ? " active" : ""}" data-id="${l.id}" tabindex="0">
      <div class="top"><span class="dist">${l.miles.toFixed(2)} mi</span><span class="free">${pct("trail")}% path</span></div>
      <div class="mixbar">${mix}</div>
      <div class="meta">${roadPct}% roads (${busyPct}% busy) · ${l.crossings} crossing${l.crossings === 1 ? "" : "s"} · starts ${fmtDistance(l.access)} away<br>${via}</div>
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
      activeId = card.dataset.id;
      render();
      fit();
    });
    card.addEventListener("keydown", (e) => e.key === "Enter" && card.click());
    card.addEventListener("mouseenter", () => preview(card.dataset.id));
    card.addEventListener("mouseleave", () => previewLayer.clearLayers());
  }
  document.querySelector(`.loop-card[data-id="${activeId}"]`)?.classList.add("active");
  draw();
  saveUrl();
}

function fmtDistance(m) {
  return m < 160 ? `${Math.round(m * 3.28084 / 10) * 10} ft` : `${(m / MILE).toFixed(1)} mi`;
}

function draw() {
  loopLayer.clearLayers();
  const loop = data.loops.find((l) => l.id === activeId);
  if (!loop) return;
  const pts = rotated(loop);
  L.polyline(pts, { color: "#fff", weight: 9, opacity: 0.95, interactive: false }).addTo(loopLayer);
  L.polyline(pts, { color: "#1f1d1a", weight: 5, opacity: 0.9, interactive: false }).addTo(loopLayer);
  L.marker(pts[0], {
    icon: L.divIcon({ className: "", html: '<div class="finish-pin"></div>', iconSize: [16, 16], iconAnchor: [8, 8] }),
    title: "Start and finish",
    interactive: false,
  }).addTo(loopLayer);
  if (metres(pts[0], pin) > 30) {
    L.polyline([pin, pts[0]], { color: "#1f1d1a", weight: 2, dashArray: "2 6", interactive: false }).addTo(loopLayer);
  }
}

function preview(id) {
  previewLayer.clearLayers();
  if (id === activeId) return;
  const loop = data.loops.find((l) => l.id === id);
  if (!loop) return;
  L.polyline(loop.points, { color: "#e09f3e", weight: 4, opacity: 0.9, dashArray: "6 6", interactive: false }).addTo(previewLayer);
}

function fit() {
  const loop = data.loops.find((l) => l.id === activeId);
  if (loop) map.fitBounds(L.latLngBounds([...loop.points, pin]), { padding: [40, 40], maxZoom: 16 });
}

function setPin(latlng) {
  pin = [latlng.lat, latlng.lng];
  pinMarker.setLatLng(pin);
  activeId = null;
  shown = PAGE_SIZE;
  render();
  fit();
}

function downloadGpx(id) {
  const loop = data.loops.find((l) => l.id === id);
  const name = `Coppell ${loop.miles.toFixed(2)} mi loop`;
  const trkpts = rotated(loop).map(([lat, lon]) => `<trkpt lat="${lat}" lon="${lon}"></trkpt>`).join("");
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
  url.searchParams.delete("miles");
  url.searchParams.set("min", minLen.toFixed(1));
  url.searchParams.set("max", maxLen.toFixed(1));
  if (minPath > 0) url.searchParams.set("minPath", minPath); else url.searchParams.delete("minPath");
  if (maxBusy < 100) url.searchParams.set("maxBusy", maxBusy); else url.searchParams.delete("maxBusy");
  if (maxRoad < 100) url.searchParams.set("maxRoad", maxRoad); else url.searchParams.delete("maxRoad");
  if (scope !== "near") url.searchParams.set("scope", scope); else url.searchParams.delete("scope");
  if (sortBy !== "score") url.searchParams.set("sort", sortBy); else url.searchParams.delete("sort");
  url.searchParams.set("lat", pin[0].toFixed(5));
  url.searchParams.set("lon", pin[1].toFixed(5));
  if (activeId) url.searchParams.set("loop", activeId); else url.searchParams.delete("loop");
  history.replaceState(null, "", url);
}

function onFilterChange({ refit = false } = {}) {
  shown = PAGE_SIZE;
  render();
  if (refit) fit();
}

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
  activeId = null;
  onFilterChange({ refit: true });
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
  activeId = null;
  onFilterChange({ refit: true });
});
document.querySelectorAll("#scope button").forEach((b) => b.addEventListener("click", () => {
  scope = b.dataset.scope;
  activeId = null;
  onFilterChange({ refit: true });
}));
$("reset-filters").addEventListener("click", () => {
  minLen = MIN_BOUND;
  maxLen = MAX_BOUND;
  minPath = 0;
  maxBusy = 100;
  maxRoad = 100;
  sortBy = "score";
  activeId = null;
  onFilterChange({ refit: true });
});
$("show-more").addEventListener("click", () => {
  shown += PAGE_SIZE;
  render();
});

$("locate").addEventListener("click", () => {
  if (!navigator.geolocation) return;
  $("locate").textContent = "Locating…";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      $("locate").textContent = "◎ Use my location";
      setPin({ lat: pos.coords.latitude, lng: pos.coords.longitude });
    },
    () => ($("locate").textContent = "Location unavailable"),
    { enableHighAccuracy: true, timeout: 10000 },
  );
});

render();
fit();
