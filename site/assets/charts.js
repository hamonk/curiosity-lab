// Curiosity Lab charts: small dependency-free SVG helpers shared by every story page.

const NS = "http://www.w3.org/2000/svg";

export const colors = {
  ink: "#1f1d1a",
  muted: "#8a847a",
  faint: "#d9d3c7",
  red: "#d1495b",
  teal: "#00798c",
  amber: "#e09f3e",
  navy: "#30638e",
};

export const fmt = {
  one: (v) => (Math.round(v * 10) / 10).toFixed(1),
  int: (v) => Math.round(v).toLocaleString("en-US"),
  times: (v) => `${(Math.round(v * 10) / 10).toFixed(1)}×`,
};

export function svgEl(tag, attrs = {}, parent = null, text = null) {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== undefined && value !== null) node.setAttribute(key, value);
  }
  if (text !== null) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}

export function linear([d0, d1], [r0, r1]) {
  const scale = (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
  scale.invert = (p) => d0 + ((p - r0) / (r1 - r0 || 1)) * (d1 - d0);
  return scale;
}

export function niceTicks(max, count = 5) {
  const raw = max / count;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw);
  const top = Math.ceil(max / step) * step;
  const ticks = [];
  for (let v = 0; v <= top + step / 1e6; v += step) ticks.push(+v.toFixed(6));
  return { ticks, max: top };
}

export function mix(hexA, hexB, t) {
  const a = hexA.match(/\w\w/g).map((h) => parseInt(h, 16));
  const b = hexB.match(/\w\w/g).map((h) => parseInt(h, 16));
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * Math.min(1, Math.max(0, t))));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

let tipNode = null;
export const tooltip = {
  show(html, event) {
    if (!tipNode) {
      tipNode = document.createElement("div");
      tipNode.className = "tooltip";
      document.body.appendChild(tipNode);
    }
    tipNode.innerHTML = html;
    tipNode.classList.add("visible");
    const pad = 16;
    const rect = tipNode.getBoundingClientRect();
    let x = event.clientX + pad;
    let y = event.clientY + pad;
    if (x + rect.width > window.innerWidth - 8) x = event.clientX - rect.width - pad;
    if (y + rect.height > window.innerHeight - 8) y = event.clientY - rect.height - pad;
    tipNode.style.transform = `translate(${Math.max(8, x)}px, ${Math.max(8, y)}px)`;
  },
  hide() {
    tipNode?.classList.remove("visible");
  },
};

// Calls draw(width) now and whenever the container width changes; returns a redraw function.
export function responsive(container, draw) {
  let width = 0;
  new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (w && w !== width) {
      width = w;
      draw(width);
    }
  }).observe(container);
  return () => width && draw(width);
}

export function countUp(node, value, format = fmt.one, ms = 1200) {
  const start = performance.now();
  const tick = (now) => {
    const t = Math.min(1, (now - start) / ms);
    node.textContent = format(value * (1 - (1 - t) ** 3));
    if (t < 1) requestAnimationFrame(tick);
  };
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) node.textContent = format(value);
  else requestAnimationFrame(tick);
}

function spreadLabels(items, minGap, lo, hi) {
  const sorted = [...items].sort((a, b) => a.y - b.y);
  for (let i = 1; i < sorted.length; i++) {
    sorted[i].y = Math.max(sorted[i].y, sorted[i - 1].y + minGap);
  }
  const overflow = sorted.length ? sorted[sorted.length - 1].y - hi : 0;
  if (overflow > 0) sorted.forEach((s) => (s.y -= overflow));
  sorted.forEach((s) => (s.y = Math.max(lo, s.y)));
  return items;
}

/** Multi-series line chart with a hover crosshair. series: [{label, color, values, width}] */
export function lineChart(container, { x, series, unit = "", format = fmt.one, height = 400 }) {
  let current = series;
  let currentUnit = unit;
  let firstDraw = true;
  const redraw = responsive(container, draw);

  function draw(width) {
    container.replaceChildren();
    const narrow = width < 560;
    const m = { top: 30, right: narrow ? 104 : 150, bottom: 34, left: 38 };
    const h = narrow ? Math.min(height, 320) : height;
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg" }, container);
    const { ticks, max } = niceTicks(Math.max(...current.flatMap((s) => s.values)) * 1.05);
    const xs = linear([x[0], x[x.length - 1]], [m.left, width - m.right]);
    const ys = linear([0, max], [h - m.bottom, m.top]);

    const grid = svgEl("g", { class: "grid" }, svg);
    for (const t of ticks) {
      svgEl("line", { x1: m.left, x2: width - m.right, y1: ys(t), y2: ys(t) }, grid);
      svgEl("text", { x: m.left - 8, y: ys(t), dy: "0.32em", "text-anchor": "end" }, grid, t);
    }
    if (currentUnit) svgEl("text", { x: m.left - 8, y: 12, class: "unit" }, svg, currentUnit);
    const every = Math.ceil(x.length / Math.max(2, Math.floor((width - m.left - m.right) / 56)));
    x.forEach((v, i) => {
      if (i % every === 0 || i === x.length - 1) {
        svgEl("text", { x: xs(v), y: h - 10, "text-anchor": "middle", class: "axis" }, svg, v);
      }
    });

    const labels = [];
    for (const s of current) {
      const d = s.values.map((v, i) => `${i ? "L" : "M"}${xs(x[i])},${ys(v)}`).join("");
      const path = svgEl("path", { d, class: "line", stroke: s.color, "stroke-width": s.width ?? 3 }, svg);
      if (firstDraw && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const len = path.getTotalLength();
        path.style.strokeDasharray = len;
        path.style.strokeDashoffset = len;
        requestAnimationFrame(() => {
          path.style.transition = "stroke-dashoffset 1.4s cubic-bezier(.3,.7,.2,1)";
          path.style.strokeDashoffset = 0;
        });
      }
      const lastV = s.values[s.values.length - 1];
      svgEl("circle", { cx: xs(x[x.length - 1]), cy: ys(lastV), r: 4.5, fill: s.color }, svg);
      labels.push({ y: ys(lastV), s, v: lastV });
    }
    spreadLabels(labels, 30, m.top, h - m.bottom);
    for (const { y, s, v } of labels) {
      const g = svgEl("g", { class: "end-label" }, svg);
      svgEl("text", { x: width - m.right + 12, y: y - 2, fill: s.color, class: "end-value" }, g, format(v));
      svgEl("text", { x: width - m.right + 12, y: y + 12, fill: s.color, class: "end-name" }, g, s.label);
    }
    firstDraw = false;

    const focus = svgEl("g", { class: "focus", opacity: 0 }, svg);
    const rule = svgEl("line", { y1: m.top, y2: h - m.bottom }, focus);
    const dots = current.map((s) => svgEl("circle", { r: 5, fill: s.color }, focus));
    const overlay = svgEl("rect", {
      x: m.left, y: 0, width: width - m.left - m.right, height: h, fill: "transparent",
    }, svg);
    overlay.addEventListener("pointermove", (event) => {
      const px = event.offsetX * (width / svg.getBoundingClientRect().width);
      let i = 0;
      x.forEach((v, j) => { if (Math.abs(xs(v) - px) < Math.abs(xs(x[i]) - px)) i = j; });
      focus.setAttribute("opacity", 1);
      rule.setAttribute("x1", xs(x[i]));
      rule.setAttribute("x2", xs(x[i]));
      current.forEach((s, k) => {
        dots[k].setAttribute("cx", xs(x[i]));
        dots[k].setAttribute("cy", ys(s.values[i]));
      });
      const rows = [...current].sort((a, b) => b.values[i] - a.values[i]).map(
        (s) => `<div class="tip-row"><i style="background:${s.color}"></i>${s.label}<b>${format(s.values[i])}</b></div>`,
      );
      tooltip.show(`<div class="tip-title">${x[i]}</div>${rows.join("")}`, event);
    });
    overlay.addEventListener("pointerleave", () => {
      focus.setAttribute("opacity", 0);
      tooltip.hide();
    });
  }

  return {
    update(next, nextUnit = currentUnit) {
      current = next;
      currentUnit = nextUnit;
      firstDraw = true;
      redraw();
    },
  };
}

/** Ranked horizontal bars with an optional reference line. items: [{key, label, value, color}] */
export function rankBars(container, { items, reference, selected, onSelect, format = fmt.one, tip }) {
  let state = { items, selected, reference };
  let rows = new Map();
  let xs;
  let width = 0;
  const rowH = 19;
  const m = { top: 30, right: 44, bottom: 8 };
  const redraw = responsive(container, (w) => {
    width = w;
    build();
  });

  function build() {
    container.replaceChildren();
    rows = new Map();
    m.left = width < 420 ? 96 : 132;
    const h = m.top + state.items.length * rowH + m.bottom;
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg bars" }, container);
    const max = Math.max(...state.items.map((d) => d.value), state.reference?.value ?? 0);
    xs = linear([0, niceTicks(max).max], [m.left, width - m.right]);
    const axis = svgEl("g", { class: "grid" }, svg);
    for (const t of niceTicks(max, width < 420 ? 3 : 5).ticks) {
      svgEl("line", { x1: xs(t), x2: xs(t), y1: m.top - 6, y2: h - m.bottom }, axis);
      svgEl("text", { x: xs(t), y: m.top - 12, "text-anchor": "middle" }, axis, t);
    }
    const body = svgEl("g", {}, svg);
    for (const d of state.items) {
      const g = svgEl("g", { class: "bar-row", tabindex: 0 }, body);
      const rect = svgEl("rect", { x: m.left, y: 2, height: rowH - 5, rx: 3 }, g);
      const label = svgEl("text", { x: m.left - 8, y: rowH / 2, dy: "0.1em", "text-anchor": "end", class: "bar-label" }, g, d.label);
      const value = svgEl("text", { y: rowH / 2, dy: "0.1em", class: "bar-value" }, g);
      g.addEventListener("click", () => onSelect?.(d.key));
      g.addEventListener("keydown", (e) => e.key === "Enter" && onSelect?.(d.key));
      g.addEventListener("pointermove", (e) => tip && tooltip.show(tip(rows.get(d.key).d), e));
      g.addEventListener("pointerleave", () => tooltip.hide());
      rows.set(d.key, { g, rect, label, value, d });
    }
    if (state.reference) {
      const ref = svgEl("g", { class: "reference" }, svg);
      state.refLine = svgEl("line", { y1: m.top - 4, y2: h - m.bottom }, ref);
      state.refText = svgEl("text", { y: m.top - 12, class: "ref-label" }, ref);
    } else {
      state.refLine = null;
      state.refText = null;
    }
    place();
  }

  function place() {
    const order = [...state.items].sort((a, b) => b.value - a.value);
    order.forEach((d, i) => {
      const row = rows.get(d.key);
      row.d = d;
      row.g.style.transform = `translate(0px, ${m.top + i * rowH}px)`;
      row.rect.setAttribute("width", Math.max(1, xs(d.value) - m.left));
      row.rect.style.fill = d.color;
      row.value.setAttribute("x", xs(d.value) + 5);
      row.value.textContent = format(d.value);
      row.g.classList.toggle("selected", d.key === state.selected);
    });
    if (state.reference) {
      const x = xs(state.reference.value);
      state.refLine.setAttribute("x1", x);
      state.refLine.setAttribute("x2", x);
      state.refText.setAttribute("x", x + 6);
      state.refText.textContent = `${state.reference.label} ${format(state.reference.value)}`;
    }
  }

  return {
    update(next) {
      const sameKeys = next.items
        ? next.items.length === rows.size && next.items.every((d) => rows.has(d.key))
        : true;
      state = { ...state, ...next };
      if (!width) return;
      const max = Math.max(...state.items.map((d) => d.value), state.reference?.value ?? 0);
      const refChanged = Boolean(state.reference) !== Boolean(state.refLine);
      if (!sameKeys || refChanged || niceTicks(max).max !== xs.invert(width - m.right)) redraw();
      else place();
    },
  };
}

/** US tile grid map. tiles: [{key, abbr, row, col}]; fill(key), tip(key) provided by the page. */
export function tileMap(container, { tiles, fill, label, tip, selected, onSelect }) {
  let state = { selected };
  const nodes = new Map();
  const cols = Math.max(...tiles.map((t) => t.col)) + 1;
  const rowsN = Math.max(...tiles.map((t) => t.row)) + 1;
  responsive(container, (width) => {
    container.replaceChildren();
    nodes.clear();
    const gap = width < 480 ? 3 : 5;
    const size = Math.min(64, (width - gap * (cols - 1)) / cols);
    const w = cols * size + (cols - 1) * gap;
    const h = rowsN * size + (rowsN - 1) * gap;
    const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, class: "chart-svg tiles" }, container);
    for (const t of tiles) {
      const g = svgEl("g", {
        class: "tile", tabindex: 0,
        transform: `translate(${t.col * (size + gap)},${t.row * (size + gap)})`,
      }, svg);
      const rect = svgEl("rect", { width: size, height: size, rx: size * 0.14 }, g);
      const abbr = svgEl("text", { x: size / 2, y: size * 0.44, "text-anchor": "middle", class: "tile-abbr", "font-size": size * 0.3 }, g, t.abbr);
      const val = svgEl("text", { x: size / 2, y: size * 0.75, "text-anchor": "middle", class: "tile-value", "font-size": size * 0.21 }, g);
      g.addEventListener("click", () => onSelect?.(t.key));
      g.addEventListener("keydown", (e) => e.key === "Enter" && onSelect?.(t.key));
      g.addEventListener("pointermove", (e) => tooltip.show(tip(t.key), e));
      g.addEventListener("pointerleave", () => tooltip.hide());
      nodes.set(t.key, { g, rect, abbr, val });
    }
    paint();
  });

  function paint() {
    for (const [key, n] of nodes) {
      const color = fill(key);
      n.rect.style.fill = color;
      const dark = luminance(color) < 0.45;
      n.abbr.style.fill = dark ? "#fff" : colors.ink;
      n.val.style.fill = dark ? "rgba(255,255,255,.85)" : "rgba(31,29,26,.7)";
      n.val.textContent = label(key);
      n.g.classList.toggle("selected", key === state.selected);
    }
  }

  return {
    update(next) {
      state = { ...state, ...next };
      paint();
    },
  };
}

function luminance(hex) {
  const [r, g, b] = hex.match(/\w\w/g).map((h) => parseInt(h, 16) / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** One row of dots per group, dodged so they don't overlap. points: [{key, label, group, value}] */
export function beeswarm(container, { points, groups, reference, highlight = {}, format = fmt.one, unit = "" }) {
  let marks = { ...highlight };
  let nodes = new Map();
  const redraw = responsive(container, draw);

  function draw(width) {
    container.replaceChildren();
    nodes = new Map();
    const narrow = width < 560;
    const r = narrow ? 3.4 : 4.6;
    const m = { top: 34, right: 16, bottom: 30, left: 12 };
    const { ticks, max } = niceTicks(Math.max(...points.map((p) => p.value)));
    const xs = linear([0, max], [m.left, width - m.right]);
    const layout = groups.map((group) => {
      const placed = [];
      const items = points.filter((p) => p.group === group).sort((a, b) => a.value - b.value);
      for (const p of items) {
        const px = xs(p.value);
        let k = 0;
        let y = 0;
        const hit = (yy) => placed.some((q) => (q.px - px) ** 2 + (q.py - yy) ** 2 < (2 * r + 1) ** 2);
        while (hit(y)) {
          k += 1;
          y = (k % 2 ? -1 : 1) * Math.ceil(k / 2) * r * 0.75;
        }
        placed.push({ p, px, py: y });
      }
      const spread = Math.max(r, ...placed.map((q) => Math.abs(q.py)));
      return { group, placed, spread };
    });
    const labelH = 22;
    let y = m.top;
    for (const row of layout) {
      row.y = y + labelH + row.spread + r;
      y = row.y + row.spread + r + 14;
    }
    const h = y + m.bottom;
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg swarm" }, container);
    const grid = svgEl("g", { class: "grid" }, svg);
    for (const t of ticks) {
      svgEl("line", { x1: xs(t), x2: xs(t), y1: m.top - 4, y2: h - m.bottom }, grid);
      svgEl("text", { x: xs(t), y: h - 10, "text-anchor": "middle" }, grid, t);
    }
    if (unit && !narrow) svgEl("text", { x: width - m.right, y: m.top - 12, "text-anchor": "end", class: "unit" }, svg, unit);
    if (reference) {
      const x = xs(reference.value);
      svgEl("line", { x1: x, x2: x, y1: m.top - 8, y2: h - m.bottom, class: "swarm-ref" }, svg);
      svgEl("text", { x: x + 6, y: m.top - 12, class: "ref-label" }, svg, `${reference.label} ${format(reference.value)}`);
    }
    for (const row of layout) {
      const name = narrow && row.group.length > 30 ? `${row.group.slice(0, 28).trim()}…` : row.group;
      svgEl("text", { x: m.left, y: row.y - row.spread - r - 8, class: "group-label" }, svg, name);
      for (const { p, px, py } of row.placed) {
        const c = svgEl("circle", { cx: px, cy: row.y + py, r, class: "dot" }, svg);
        c.addEventListener("pointermove", (e) => tooltip.show(
          `<div class="tip-title">${p.label}</div><div class="tip-row">${p.group}<b>${format(p.value)}</b></div>`, e));
        c.addEventListener("pointerleave", () => tooltip.hide());
        nodes.set(p.key, { c, p, x: px, y: row.y + py });
      }
    }
    svg.appendChild(svgEl("g", { class: "marks" }));
    paint(svg, width);
  }

  function paint(svg = container.querySelector("svg"), width = svg?.viewBox.baseVal.width) {
    if (!svg) return;
    const layer = svg.querySelector(".marks");
    layer.replaceChildren();
    for (const [key, n] of nodes) {
      const color = marks[key];
      n.c.style.fill = color ?? "";
      n.c.classList.toggle("marked", Boolean(color));
      if (!color) continue;
      svgEl("circle", { cx: n.x, cy: n.y, r: +n.c.getAttribute("r") + 2.5, class: "mark-ring", stroke: color }, layer);
      const anchorEnd = n.x > width * 0.75;
      svgEl("text", {
        x: n.x + (anchorEnd ? -10 : 10), y: n.y - 8, "text-anchor": anchorEnd ? "end" : "start",
        class: "mark-label", fill: color,
      }, layer, `${n.p.label} ${format(n.p.value)}`);
    }
  }

  return {
    mark(next) {
      marks = { ...highlight, ...next };
      paint();
    },
    redraw,
  };
}
