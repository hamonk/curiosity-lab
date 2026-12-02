const data = await (await fetch("data/loops.json")).json();

const COLORS = { trail: "#2a9d8f", sidewalk: "#8fa7b8", quiet: "#d9b26f", busy: "#d1495b" };
const NEAR_M = 1200;
const SHOWN = 8;
const $ = (id) => document.getElementById(id);
const esc = (text) => String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const params = new URLSearchParams(location.search);

let miles = [1, 2, 3].includes(+params.get("miles")) ? +params.get("miles") : 2;
let activeId = params.get("loop");
let pin = params.has("lat") ? [+params.get("lat"), +params.get("lon")] : data.center;

const map = L.map("map", { zoomControl: true, scrollWheelZoom: true }).setView(pin, 14);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  maxZoom: 19,
}).addTo(map);

L.polyline(data.boundary, { color: "#1f1d1a", weight: 1.5, dashArray: "4 6", opacity: 0.5, interactive: false }).addTo(map);
L.polyline(data.network.trail, { color: COLORS.trail, weight: 3.5, opacity: 0.9, interactive: false }).addTo(map);
$("legend").innerHTML = [
  `<span><i style="background:#1f1d1a"></i>Selected loop</span>`,
  `<span><i style="background:${COLORS.trail}"></i>Trails and park paths</span>`,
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

function candidates() {
  return data.loops
    .filter((l) => l.miles === miles)
    .map((l) => ({ ...l, access: nearestOnLoop(l.points, pin).distance }));
}

function render() {
  document.querySelectorAll("#distance button").forEach((b) => b.setAttribute("aria-pressed", +b.dataset.miles === miles));
  const all = candidates();
  let near = all.filter((l) => l.access <= NEAR_M).sort((a, b) => a.score - b.score || a.access - b.access);
  let note;
  if (near.length) {
    note = `<b>${near.length}</b> ${miles}-mile loop${near.length > 1 ? "s" : ""} pass within ${(NEAR_M / 1609.344).toFixed(1)} mi of your pin. Best first.`;
  } else {
    near = all.sort((a, b) => a.access - b.access);
    note = `No ${miles}-mile loop passes close to your pin; these are the nearest.`;
  }
  near = near.slice(0, SHOWN);
  $("near-summary").innerHTML = note;
  $("loops").innerHTML = near.map((l) => {
    const pct = (k) => Math.round(l.mix[k] * 100);
    const mix = Object.keys(COLORS).map((k) => `<span style="width:${l.mix[k] * 100}%;background:${COLORS[k]}"></span>`).join("");
    const via = l.names.length ? `Via ${l.names.slice(0, 3).map(esc).join(", ")}` : "Unnamed paths and streets";
    return `<li class="loop-card${l.id === activeId ? " active" : ""}" data-id="${l.id}" tabindex="0">
      <div class="top"><span class="dist">${(l.length_m / 1609.344).toFixed(2)} mi</span><span class="free">${pct("trail")}% trail</span></div>
      <div class="mixbar">${mix}</div>
      <div class="meta">${pct("busy")}% next to traffic · ${l.crossings} road crossing${l.crossings === 1 ? "" : "s"} · starts ${fmtDistance(l.access)} away<br>${via}</div>
      <div class="actions"><button data-gpx="${l.id}">Download GPX</button></div>
    </li>`;
  }).join("");
  if (!near.some((l) => l.id === activeId)) activeId = near[0]?.id ?? null;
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
  return m < 160 ? `${Math.round(m * 3.28084 / 10) * 10} ft` : `${(m / 1609.344).toFixed(1)} mi`;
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
  render();
  fit();
}

function downloadGpx(id) {
  const loop = data.loops.find((l) => l.id === id);
  const name = `Coppell ${(loop.length_m / 1609.344).toFixed(2)} mi loop`;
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
  url.searchParams.set("miles", miles);
  url.searchParams.set("lat", pin[0].toFixed(5));
  url.searchParams.set("lon", pin[1].toFixed(5));
  if (activeId) url.searchParams.set("loop", activeId);
  history.replaceState(null, "", url);
}

document.querySelectorAll("#distance button").forEach((b) => b.addEventListener("click", () => {
  miles = +b.dataset.miles;
  activeId = null;
  render();
  fit();
}));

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
