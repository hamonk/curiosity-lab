import { colors, countUp, fmt, lineChart, linear, niceTicks, responsive, svgEl, tooltip } from "../assets/charts.js";

const data = await (await fetch("data/page.json")).json();
const $ = (id) => document.getElementById(id);
const fill = (sel, text) => document.querySelectorAll(sel).forEach((n) => (n.textContent = text));
const fmtMoney = (v) => `$${Math.round(v).toLocaleString("en-US")}`;
const fmtBillions = (usd) => (usd >= 1e12 ? `$${(usd / 1e12).toFixed(2)}T` : `$${(usd / 1e9).toFixed(0)}B`);
const fmtPct = (v) => `${v.toFixed(1)}%`;

const byIso = Object.fromEntries(data.countries.map((c) => [c.iso3, c]));
const usa = byIso.USA;
const fra = byIso.FRA;

// --- Hero stats ---
const empVals = data.trials.map((t) => t.employment_pp).sort((a, b) => a - b);
const medEmp = empVals[Math.floor(empVals.length / 2)];
$("stat-emp").textContent = `${medEmp > 0 ? "+" : ""}${medEmp.toFixed(1)} pp`;
countUp($("stat-alaska"), data.alaska.avg_real_monthly, (v) => `$${Math.round(v)}/mo`);
const us1kPct = ((usa.population * usa.adult_share * 12000) / usa.gdp_usd) * 100;
countUp($("stat-us-cost"), us1kPct, (v) => `${v.toFixed(1)}%`);

// --- Chapter 1: Real UBI trials (diverging horizontal bar chart + inspector card) ---
let trialFilter = "all";
let selectedTrialId = "germany";

function filteredTrials() {
  return data.trials
    .filter((t) => {
      if (trialFilter === "europe") return t.region === "Europe";
      if (trialFilter === "rct") return t.type.includes("RCT");
      if (trialFilter === "universal") return t.type === "Universal";
      return true;
    })
    .sort((a, b) => b.employment_pp - a.employment_pp);
}

function renderTrialCard(t) {
  const empClass = t.employment_pp < -0.5 ? "neg" : t.employment_pp > 0.5 ? "pos" : "";
  const designClass = t.design === "Unconditional" ? "pos" : t.design.includes("phase-out") ? "neg" : "";
  const sizePill = t.income_share_pct !== null
    ? `~${fmtMoney(t.monthly_usd)}/mo (${t.income_share_pct}% income)`
    : `~${fmtMoney(t.monthly_usd)}/mo existing aid`;
  $("trial-card").innerHTML = `
    <div>
      <h3>${t.name}</h3>
      <div class="trial-meta">
        <span class="pill">${t.years}</span>
        <span class="pill">${t.type}</span>
        <span class="pill ${designClass}">${t.design}</span>
        <span class="pill">${sizePill}</span>
        <span class="pill ${empClass}">${t.short_label}</span>
      </div>
      <div class="trial-kv"><b>Transfer size:</b> ${t.income_basis}.</div>
      <div class="trial-kv" style="margin-top:4px"><b>Outcome metric:</b> ${t.outcome_metric}.</div>
      <div class="trial-kv" style="margin-top:4px"><b>Work &amp; income:</b> ${t.headline}.</div>
    </div>
    <div class="trial-kv">
      <div><b>Wellbeing &amp; health:</b> ${t.wellbeing}.</div>
      <div style="margin-top:8px"><b>Scale:</b> ${fmt.int(t.participants)} participants (${t.duration_months >= 120 ? `${Math.round(t.duration_months / 12)} yrs` : `${t.duration_months} mo`})</div>
      <div style="margin-top:6px"><a href="${t.url}" target="_blank" rel="noopener">Source: ${t.source} ↗</a></div>
    </div>`;
}

function drawTrials(width) {
  const container = $("trials-chart");
  container.replaceChildren();
  const items = filteredTrials();
  if (!items.some((t) => t.id === selectedTrialId)) selectedTrialId = items[0].id;
  renderTrialCard(items.find((t) => t.id === selectedTrialId));

  const narrow = width < 540;
  const compact = width < 760;
  const rowH = 31;
  const m = { top: 28, right: narrow ? 48 : compact ? 68 : 142, bottom: 26, left: narrow ? 148 : 206 };
  const h = m.top + items.length * rowH + m.bottom;
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg" }, container);
  const xs = linear([-14, 9.5], [m.left, width - m.right]);
  const zeroX = xs(0);

  const grid = svgEl("g", { class: "grid" }, svg);
  for (const t of [-12, -8, -4, 0, 4, 8]) {
    svgEl("line", {
      x1: xs(t), x2: xs(t), y1: m.top - 4, y2: h - m.bottom,
      stroke: t === 0 ? colors.ink : undefined,
      "stroke-width": t === 0 ? 1.5 : 1,
    }, grid);
    svgEl("text", { x: xs(t), y: m.top - 10, "text-anchor": "middle" }, grid, `${t > 0 ? "+" : ""}${t}`);
  }
  svgEl("text", { x: width - m.right, y: h - 4, "text-anchor": "end", class: "unit" }, svg, "Reported labor effect (pp or % hours, by study metric)");

  items.forEach((t, i) => {
    const y = m.top + i * rowH;
    const g = svgEl("g", { class: `trial-row${t.id === selectedTrialId ? " selected" : ""}`, tabindex: 0 }, svg);
    svgEl("rect", { class: "bar-bg", x: 0, y, width, height: rowH, rx: 6, fill: "transparent" }, g);
    const x1 = Math.min(zeroX, xs(t.employment_pp));
    const w = Math.max(3, Math.abs(xs(t.employment_pp) - zeroX));
    const fillCol = t.employment_pp < -0.5 ? colors.red : t.employment_pp > 0.5 ? colors.teal : colors.muted;
    svgEl("rect", { x: t.employment_pp === 0 ? zeroX - 2 : x1, y: y + 6, width: t.employment_pp === 0 ? 4 : w, height: rowH - 12, rx: 3, fill: fillCol }, g);
    svgEl("text", { x: m.left - 10, y: y + rowH / 2, dy: "0.32em", "text-anchor": "end", class: "bar-label" }, g, t.name);
    const valLabel = compact
      ? (t.employment_pp === 0 ? "0.0" : `${t.employment_pp > 0 ? "+" : ""}${t.employment_pp.toFixed(1)}`)
      : t.short_label;
    // Place negative-bar labels to the right of zero so they never collide with study names on the left.
    const tx = t.employment_pp >= 0 ? xs(t.employment_pp) + 7 : zeroX + 7;
    svgEl("text", {
      x: tx, y: y + rowH / 2, dy: "0.32em",
      "text-anchor": "start",
      fill: fillCol, "font-weight": 700, "font-size": 11.5,
    }, g, valLabel);

    const pick = () => {
      selectedTrialId = t.id;
      container.querySelectorAll(".trial-row").forEach((n, idx) => n.classList.toggle("selected", items[idx].id === selectedTrialId));
      renderTrialCard(t);
    };
    g.addEventListener("click", pick);
    g.addEventListener("keydown", (e) => e.key === "Enter" && pick());
    g.addEventListener("pointermove", (e) => tooltip.show(
      `<div class="tip-title">${t.name} (${t.years})</div>
       <div class="tip-row">Design<b>${t.design}</b></div>
       <div class="tip-row">Transfer<b>${t.income_share_pct !== null ? `~${fmtMoney(t.monthly_usd)}/mo (~${t.income_share_pct}% income)` : `~${fmtMoney(t.monthly_usd)}/mo (existing aid)`}</b></div>
       <div class="tip-row">Metric<b>${t.outcome_metric}</b></div>
       <div class="tip-row">Effect<b>${t.short_label}</b></div>`, e));
    g.addEventListener("pointerleave", () => tooltip.hide());
  });
}

const redrawTrials = responsive($("trials-chart"), drawTrials);
$("trial-filter").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    trialFilter = btn.dataset.filter;
    $("trial-filter").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
    redrawTrials();
  });
});

// --- Chapter 2: Transfer Size vs. Labor Effect (interactive scatter plot) ---
let sizeFilter = "all";
const sizeShortNames = {
  alaska: "Alaska (3.5%)",
  cherokee: "Cherokee",
  kenya: "Kenya",
  stockton: "Stockton",
  iran: "Iran",
  finland: "Finland",
  openresearch: "OpenResearch",
  netherlands: "Netherlands",
  germany: "Germany (€1,200/mo)",
  mincome: "Mincome",
  barcelona: "Barcelona B-MINCOME",
  simedime: "US SIME/DIME",
};
const sizeOffsets = {
  alaska: [-8, -14, "start"],
  cherokee: [0, 18, "middle"],
  kenya: [8, -11, "start"],
  stockton: [10, 4, "start"],
  iran: [4, 18, "start"],
  finland: [10, -4, "start"],
  openresearch: [-10, 14, "end"],
  netherlands: [10, -10, "start"],
  germany: [10, -6, "start"],
  mincome: [10, 13, "start"],
  barcelona: [10, 4, "start"],
  simedime: [-10, 4, "end"],
};

function filteredSizeTrials() {
  return data.trials.filter((t) => {
    if (t.income_share_pct === null) return false;
    if (sizeFilter === "substantial") return t.income_share_pct >= 20;
    if (sizeFilter === "europe") return t.region === "Europe";
    return true;
  });
}

function sizeSummaryHtml(items) {
  const uncond = items.filter((t) => t.design === "Unconditional");
  const phased = items.filter((t) => t.design !== "Unconditional");
  const scopeLabel = sizeFilter === "substantial"
    ? "Substantial transfers (≥20% of income)"
    : sizeFilter === "europe"
      ? "European cash-transfer trials"
      : "All 11 cash-transfer studies";
  const uList = uncond.map((t) => `${sizeShortNames[t.id].replace(/ \(.*\)/, "")}: <b>${t.short_label}</b>`);
  const pList = phased.map((t) => `${sizeShortNames[t.id].replace(/ \(.*\)/, "")}: <b>${t.short_label}</b>`);
  const uText = uncond.length <= 3
    ? uList.join(", ")
    : `${uncond.length} studies ranging from <b>-2.0 pp</b> (OpenResearch) to <b>+7.0 pp</b> full-time (Stockton), with Germany at <b>-0.3 pp</b> (n.s.) and Kenya/Iran near zero`;
  return `${scopeLabel} — <b>Unconditional:</b> ${uText}. <b>Means-tested / phase-out:</b> ${pList.join("; ")}. Hover, focus, or click any point for full details.`;
}

function drawSizeVsWork(width) {
  const container = $("size-work-chart");
  container.replaceChildren();
  const items = filteredSizeTrials();
  $("size-callout").innerHTML = sizeSummaryHtml(items);

  const narrow = width < 560;
  const h = narrow ? 330 : 390;
  const m = { top: 24, right: narrow ? 20 : 30, bottom: 44, left: 48 };
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg" }, container);

  const xMin = sizeFilter === "substantial" ? 15 : sizeFilter === "europe" ? 20 : 0;
  const xMax = sizeFilter === "europe" ? 75 : 90;
  const xs = linear([xMin, xMax], [m.left, width - m.right]);
  const ys = linear([-15, 9], [h - m.bottom, m.top]);

  if (xMin === 0) {
    svgEl("rect", {
      x: xs(0), y: m.top, width: xs(10) - xs(0), height: h - m.bottom - m.top,
      fill: "#e8e2d7", opacity: 0.55,
    }, svg);
    if (!narrow) {
      svgEl("text", {
        x: xs(5), y: m.top + 16, "text-anchor": "middle",
        fill: "#6e685f", "font-size": 10.5, "font-style": "italic",
      }, svg, "Small dividend");
      svgEl("text", {
        x: xs(5), y: m.top + 29, "text-anchor": "middle",
        fill: "#6e685f", "font-size": 10.5, "font-style": "italic",
      }, svg, "(<10% income)");
    }
  }

  const grid = svgEl("g", { class: "grid" }, svg);
  for (const yt of [-15, -10, -5, 0, 5]) {
    svgEl("line", {
      x1: m.left, x2: width - m.right, y1: ys(yt), y2: ys(yt),
      stroke: yt === 0 ? colors.ink : undefined,
      "stroke-width": yt === 0 ? 1.4 : 1,
    }, grid);
    svgEl("text", { x: m.left - 8, y: ys(yt), dy: "0.32em", "text-anchor": "end" }, grid, `${yt > 0 ? "+" : ""}${yt}`);
  }
  const xTicks = sizeFilter === "europe" ? [20, 30, 40, 50, 60, 70] : [0, 20, 40, 60, 80].filter((t) => t >= xMin);
  for (const xt of xTicks) {
    svgEl("line", { x1: xs(xt), x2: xs(xt), y1: m.top, y2: h - m.bottom }, grid);
    svgEl("text", { x: xs(xt), y: h - m.bottom + 16, "text-anchor": "middle" }, grid, `${xt}%`);
  }
  svgEl("text", { x: (m.left + width - m.right) / 2, y: h - 6, "text-anchor": "middle", class: "unit" }, svg, "Transfer size (% of recipients' baseline or local median income)");
  svgEl("text", { x: m.left, y: 12, class: "unit" }, svg, "Reported labor effect (pp or % hours)");

  for (const t of items) {
    const cx = xs(t.income_share_pct);
    const cy = ys(t.employment_pp);
    const col = t.design === "Unconditional" ? colors.teal : colors.red;
    const g = svgEl("g", {
      class: "size-dot",
      tabindex: 0,
      role: "button",
      "aria-label": `${t.name} (${t.years}): ${t.design}, ~${t.income_share_pct}% of income (~${fmtMoney(t.monthly_usd)}/mo), ${t.short_label}`,
    }, svg);
    svgEl("circle", { cx, cy, r: narrow ? 6 : 7, fill: col, stroke: "#fff", "stroke-width": 1.6 }, g);
    const [dx, dy, anchor] = sizeOffsets[t.id] || [8, -8, "start"];
    const lbl = narrow ? sizeShortNames[t.id].replace(" (€1,200/mo)", "").replace(" (3.5%)", "").replace(" B-MINCOME", "") : sizeShortNames[t.id];
    svgEl("text", {
      x: cx + dx, y: cy + dy, "text-anchor": anchor,
      fill: "#2b2824", "font-size": narrow ? 10 : 11.5,
      "font-weight": t.region === "Europe" || t.id === "alaska" ? 700 : 500,
    }, g, lbl);

    const tipHtml = `<div class="tip-title">${t.name} (${t.years})</div>
       <div class="tip-row">Design<b>${t.design}</b></div>
       <div class="tip-row">Size<b>~${t.income_share_pct}% of income (~${fmtMoney(t.monthly_usd)}/mo)</b></div>
       <div class="tip-row">Effect<b>${t.short_label}</b></div>
       <div class="tip-row">Basis<b>${t.income_basis}</b></div>`;
    const showDetail = () => {
      $("size-callout").innerHTML = `<b>${t.name} (${t.years})</b> · ${t.design} · <b>~${t.income_share_pct}% of income</b> (${t.income_basis}) · Effect: <b>${t.short_label}</b>.`;
    };
    const showAtDot = () => {
      const rect = g.querySelector("circle").getBoundingClientRect();
      tooltip.show(tipHtml, { clientX: rect.left + rect.width / 2, clientY: rect.top });
      showDetail();
    };
    g.addEventListener("pointermove", (e) => tooltip.show(tipHtml, e));
    g.addEventListener("pointerleave", () => tooltip.hide());
    g.addEventListener("focus", showAtDot);
    g.addEventListener("blur", () => tooltip.hide());
    g.addEventListener("click", showDetail);
    g.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        showAtDot();
      } else if (e.key === "Escape") {
        tooltip.hide();
        $("size-callout").innerHTML = sizeSummaryHtml(items);
      }
    });
  }
}

const redrawSize = responsive($("size-work-chart"), drawSizeVsWork);
$("size-filter").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    sizeFilter = btn.dataset.size;
    $("size-filter").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
    redrawSize();
  });
});

// --- Chapter 2: Alaska PFD timeline (1982–2025) ---
const ak = data.alaska;
const akPeakVal = Math.max(...ak.real);
const akPeakYear = ak.years[ak.real.indexOf(akPeakVal)];
$("ak-total").textContent = `$${ak.total_disbursed_billions.toFixed(1)} billion`;
$("ak-avg").textContent = `${fmtMoney(ak.avg_real_annual)}/year (${fmtMoney(ak.avg_real_monthly)}/month)`;
$("ak-peak").textContent = `${fmtMoney(akPeakVal)} (${akPeakYear})`;

let akUnit = "annual";
const akSeries = () => {
  const div = akUnit === "monthly" ? 12 : 1;
  return [
    { label: `Real (${ak.base_year} $)`, color: colors.teal, values: ak.real.map((v) => v / div), width: 3.2 },
    { label: "Nominal $", color: colors.muted, values: ak.nominal.map((v) => v / div), width: 2.2 },
  ];
};
const akChart = lineChart($("alaska-chart"), {
  x: ak.years,
  series: akSeries(),
  unit: `Annual dividend per resident (${ak.base_year} USD)`,
  format: fmtMoney,
  height: 360,
});
function updateAlaskaCallout() {
  const div = akUnit === "monthly" ? 12 : 1;
  const suffix = akUnit === "monthly" ? "/month" : "/year";
  const lastIdx = ak.years.length - 1;
  $("alaska-callout").innerHTML = `44-year inflation-adjusted average: <b>${fmtMoney(ak.avg_real_annual / div)}${suffix}</b>. Peak in ${akPeakYear}: <b>${fmtMoney(akPeakVal / div)}${suffix}</b>. In ${ak.years[lastIdx]}: <b>${fmtMoney(ak.real[lastIdx] / div)}${suffix}</b> paid to ${fmt.int(ak.paid_count[lastIdx])} Alaskans.`;
}
updateAlaskaCallout();
$("alaska-unit").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    akUnit = btn.dataset.unit;
    $("alaska-unit").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
    const unitLabel = akUnit === "monthly" ? `Monthly equivalent (${ak.base_year} USD)` : `Annual dividend per resident (${ak.base_year} USD)`;
    akChart.update(akSeries(), unitLabel);
    updateAlaskaCallout();
  });
});

// --- Chapter 3: Interactive OECD Fiscal Explorer ---
let selectedIso = "USA";
let compareIso = "FRA";
let ubiMode = "pct"; // "pct" of GDP per capita OR "usd" fixed monthly
let ubiLevelPct = 20; // 20% of GDP per capita
let ubiLevelUsd = 1000; // $1,000/mo
let covMode = "adults"; // "adults" (15+), "mixed" (15+ full, <15 half), "all" (100%)

const countryPicker = $("country-picker");
const sortedByName = [...data.countries].sort((a, b) => a.name.localeCompare(b.name));
countryPicker.innerHTML = sortedByName.map((c) => `<option value="${c.iso3}">${c.name}</option>`).join("");
countryPicker.value = selectedIso;

const comparePicker = $("compare-picker");
const withQuintiles = sortedByName.filter((c) => c.quintiles);
comparePicker.innerHTML = withQuintiles.map((c) => `<option value="${c.iso3}">${c.name}</option>`).join("");
comparePicker.value = compareIso;

function effectiveShare(c) {
  if (covMode === "all") return 1.0;
  if (covMode === "mixed") return c.adult_share + 0.5 * (1 - c.adult_share);
  return c.adult_share;
}

function ubiCostPctGdp(c) {
  const share = effectiveShare(c);
  if (ubiMode === "pct") return ubiLevelPct * share;
  return ((c.population * share * ubiLevelUsd * 12) / c.gdp_usd) * 100;
}

function ubiMonthlyPerAdult(c) {
  if (ubiMode === "usd") return ubiLevelUsd;
  return (c.gdp_pcap_usd * (ubiLevelPct / 100)) / 12;
}

function ubiGrossUsd(c) {
  return (ubiCostPctGdp(c) / 100) * c.gdp_usd;
}

function updateFiscalSummary() {
  const c = byIso[selectedIso];
  const costPct = ubiCostPctGdp(c);
  const grossUsd = ubiGrossUsd(c);
  const monthly = ubiMonthlyPerAdult(c);
  const ratioNonPen = c.social_non_pension_cash_gdp > 0 ? costPct / c.social_non_pension_cash_gdp : 0;
  const newTax = c.tax_gdp + costPct;
  const covText = covMode === "adults" ? "every resident age 15+" : covMode === "mixed" ? "every adult 15+ (half for children)" : "every resident";

  fill("[data-country]", c.name);
  $("f-cost-gdp").textContent = fmtPct(costPct);
  $("f-cost-usd").textContent = fmtBillions(grossUsd);
  $("f-per-adult").textContent = fmtMoney(monthly);
  $("f-vs-welfare").textContent = `${ratioNonPen.toFixed(1)}×`;
  $("f-nonpen").textContent = c.social_non_pension_cash_gdp.toFixed(1);
  $("f-tax-after").textContent = fmtPct(newTax);
  $("f-tax-now").textContent = c.tax_gdp.toFixed(1);

  $("fiscal-callout").innerHTML = `Paying <b>${fmtMoney(monthly)}/month</b> to ${covText} in <b>${c.name}</b> costs <b>${fmtBillions(grossUsd)}/year</b> (<b>${fmtPct(costPct)} of GDP</b>) — vs. <b>${fmtPct(c.social_cash_gdp)}</b> currently spent on all public cash transfers (${fmtPct(c.social_pensions_gdp)} pensions + ${fmtPct(c.social_non_pension_cash_gdp)} non-pension cash).`;
}

function drawFiscal(width) {
  const container = $("fiscal-chart");
  container.replaceChildren();
  const rows = [...data.countries]
    .map((c) => ({ ...c, ubiPct: ubiCostPctGdp(c) }))
    .sort((a, b) => b.social_cash_gdp - a.social_cash_gdp);

  const narrow = width < 520;
  const rowH = 22;
  const m = { top: 28, right: 48, bottom: 18, left: narrow ? 105 : 138 };
  const h = m.top + rows.length * rowH + m.bottom;
  const maxVal = Math.max(25, ...rows.map((r) => Math.max(r.social_cash_gdp, Math.min(r.ubiPct, 45))));
  const { ticks, max } = niceTicks(maxVal, narrow ? 4 : 6);
  const xs = linear([0, max], [m.left, width - m.right]);

  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg" }, container);
  const grid = svgEl("g", { class: "grid" }, svg);
  for (const t of ticks) {
    svgEl("line", { x1: xs(t), x2: xs(t), y1: m.top - 4, y2: h - m.bottom }, grid);
    svgEl("text", { x: xs(t), y: m.top - 10, "text-anchor": "middle" }, grid, `${t}%`);
  }

  rows.forEach((r, i) => {
    const y = m.top + i * rowH;
    const isSel = r.iso3 === selectedIso;
    const g = svgEl("g", { class: `fiscal-row${isSel ? " selected" : ""}`, tabindex: 0 }, svg);
    svgEl("rect", { class: "row-bg", x: 0, y, width, height: rowH, rx: 4, fill: "transparent" }, g);
    const wPen = Math.max(0, xs(r.social_pensions_gdp) - m.left);
    const wNon = Math.max(0, xs(r.social_non_pension_cash_gdp) - m.left);
    svgEl("rect", { x: m.left, y: y + 4, width: wPen, height: rowH - 8, rx: 2, fill: "#c8bfb0" }, g);
    svgEl("rect", { x: m.left + wPen, y: y + 4, width: wNon, height: rowH - 8, rx: 2, fill: colors.teal }, g);

    const capped = r.ubiPct > max;
    const dotX = xs(Math.min(r.ubiPct, max));
    svgEl("circle", { cx: dotX, cy: y + rowH / 2, r: isSel ? 5.5 : 4, fill: colors.red, stroke: "#fff", "stroke-width": 1.2 }, g);
    svgEl("text", { x: m.left - 8, y: y + rowH / 2, dy: "0.32em", "text-anchor": "end", class: "bar-label" }, g, r.name);
    if (isSel || !narrow) {
      svgEl("text", {
        x: dotX + 7, y: y + rowH / 2, dy: "0.32em",
        fill: isSel ? colors.red : colors.muted, "font-size": 11, "font-weight": isSel ? 700 : 500,
      }, g, capped ? `${r.ubiPct.toFixed(0)}%+` : `${r.ubiPct.toFixed(1)}%`);
    }

    const pick = () => selectCountry(r.iso3);
    g.addEventListener("click", pick);
    g.addEventListener("keydown", (e) => e.key === "Enter" && pick());
    g.addEventListener("pointermove", (e) => tooltip.show(
      `<div class="tip-title">${r.name}</div>
       <div class="tip-row"><i style="background:${colors.red}"></i>Selected UBI<b>${fmtPct(r.ubiPct)} GDP</b></div>
       <div class="tip-row"><i style="background:#c8bfb0"></i>Public pensions<b>${fmtPct(r.social_pensions_gdp)} GDP</b></div>
       <div class="tip-row"><i style="background:${colors.teal}"></i>Non-pension cash<b>${fmtPct(r.social_non_pension_cash_gdp)} GDP</b></div>
       <div class="tip-row">Current tax-to-GDP<b>${fmtPct(r.tax_gdp)}</b></div>`, e));
    g.addEventListener("pointerleave", () => tooltip.hide());
  });
}

const redrawFiscal = responsive($("fiscal-chart"), drawFiscal);

// --- Chapter 4: Income Quintile Net Transfer Simulator ---
$("us-net-pct").textContent = `${usa.net_redistribution_pct.toFixed(1)}%`;

function drawQuintiles(width) {
  const container = $("quintile-chart");
  container.replaceChildren();
  const picked = byIso[selectedIso];
  const missingQuintiles = !picked?.quintiles;
  const c1 = missingQuintiles ? usa : picked;
  const c2 = byIso[compareIso]?.quintiles ? byIso[compareIso] : fra;
  $("q-primary-name").textContent = c1.name;

  const net1 = c1.quintiles.map((q) => 20 - q);
  const net2 = c2.quintiles.map((q) => 20 - q);
  const winners1 = net1.filter((v) => v > 0).length * 20;
  const winners2 = net2.filter((v) => v > 0).length * 20;
  // Equal 20% payout shares apply exactly to a universal per-person UBI across all residents.
  const monthly1 = ubiMonthlyPerAdult(c1);
  const universalGross1 = c1.population * monthly1 * 12;
  const netUsd1 = universalGross1 * (c1.net_redistribution_pct / 100);
  const missingNote = missingQuintiles
    ? `<em>World Bank does not report income quintile shares for ${picked.name}; showing ${c1.name} instead.</em> `
    : "";
  $("quintile-callout").innerHTML = `${missingNote}For a universal per-person UBI of <b>${fmtMoney(monthly1)}/mo</b> funded by a flat income tax in <b>${c1.name}</b> (so each 20% population slice receives exactly 20% of the pool), the bottom <b>${winners1}%</b> are net winners and only <b>${c1.net_redistribution_pct.toFixed(1)}%</b> of gross spending (<b>${fmtBillions(netUsd1)}/yr</b> of ${fmtBillions(universalGross1)}) shifts from net payers to net winners — vs. <b>${c2.net_redistribution_pct.toFixed(1)}%</b> in <b>${c2.name}</b> (bottom ${winners2}% net ahead).`;

  const labels = ["Bottom 20% (Q1)", "2nd 20% (Q2)", "Middle 20% (Q3)", "4th 20% (Q4)", "Top 20% (Q5)"];
  const shortLabels = ["Q1 (Bottom)", "Q2", "Q3 (Middle)", "Q4", "Q5 (Top)"];
  const narrow = width < 560;
  const h = narrow ? 320 : 370;
  const m = { top: 34, right: 20, bottom: 44, left: 46 };
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${h}`, class: "chart-svg" }, container);

  const minV = Math.min(-30, Math.floor(Math.min(...net1, ...net2) / 5) * 5 - 5);
  const maxV = Math.max(20, Math.ceil(Math.max(...net1, ...net2) / 5) * 5 + 5);
  const ys = linear([minV, maxV], [h - m.bottom, m.top]);
  const zeroY = ys(0);

  const grid = svgEl("g", { class: "grid" }, svg);
  for (let t = Math.ceil(minV / 10) * 10; t <= maxV; t += 10) {
    svgEl("line", {
      x1: m.left, x2: width - m.right, y1: ys(t), y2: ys(t),
      stroke: t === 0 ? colors.ink : undefined,
      "stroke-width": t === 0 ? 1.5 : 1,
    }, grid);
    svgEl("text", { x: m.left - 8, y: ys(t), dy: "0.32em", "text-anchor": "end" }, grid, `${t > 0 ? "+" : ""}${t}%`);
  }
  svgEl("text", { x: m.left, y: 14, class: "unit" }, svg, "Net transfer as % of total UBI pool (20% received minus income share paid)");

  const plotW = width - m.left - m.right;
  const groupW = plotW / 5;
  const barW = Math.min(44, groupW * 0.34);
  const sameCountry = c1.iso3 === c2.iso3;

  labels.forEach((lbl, i) => {
    const cx = m.left + (i + 0.5) * groupW;
    const pairs = sameCountry
      ? [{ c: c1, v: net1[i], col: colors.red, x: cx - barW / 2 }]
      : [
          { c: c1, v: net1[i], col: colors.red, x: cx - barW - 2 },
          { c: c2, v: net2[i], col: colors.teal, x: cx + 2 },
        ];
    for (const p of pairs) {
      const top = Math.min(zeroY, ys(p.v));
      const bh = Math.max(2, Math.abs(ys(p.v) - zeroY));
      const rect = svgEl("rect", { x: p.x, y: top, width: barW, height: bh, rx: 4, fill: p.col }, svg);
      svgEl("text", {
        x: p.x + barW / 2,
        y: p.v >= 0 ? top - 6 : top + bh + 13,
        "text-anchor": "middle",
        fill: p.col,
        "font-size": 11,
        "font-weight": 700,
      }, svg, `${p.v >= 0 ? "+" : ""}${p.v.toFixed(1)}%`);

      rect.addEventListener("pointermove", (e) => {
        const qShare = p.c.quintiles[i];
        tooltip.show(
          `<div class="tip-title">${p.c.name} · ${lbl}</div>
           <div class="tip-row">Share of UBI received<b>20.0%</b></div>
           <div class="tip-row">Share of flat tax paid<b>${qShare.toFixed(1)}%</b></div>
           <div class="tip-row">Net transfer<b>${p.v >= 0 ? "+" : ""}${p.v.toFixed(1)}%</b></div>`, e);
      });
      rect.addEventListener("pointerleave", () => tooltip.hide());
    }
    svgEl("text", { x: cx, y: h - 14, "text-anchor": "middle", class: "axis" }, svg, narrow ? shortLabels[i] : lbl);
  });
}

const redrawQuintiles = responsive($("quintile-chart"), drawQuintiles);

// --- Control wiring ---
const slider = $("ubi-slider");
function syncSliderUI() {
  if (ubiMode === "pct") {
    slider.min = 5;
    slider.max = 35;
    slider.step = 1;
    slider.value = ubiLevelPct;
    $("slider-label").textContent = "UBI level";
    $("slider-value").textContent = `${ubiLevelPct}%`;
  } else {
    slider.min = 200;
    slider.max = 2000;
    slider.step = 50;
    slider.value = ubiLevelUsd;
    $("slider-label").textContent = "Monthly UBI";
    $("slider-value").textContent = fmtMoney(ubiLevelUsd);
  }
}

function selectCountry(iso) {
  selectedIso = iso;
  countryPicker.value = iso;
  updateFiscalSummary();
  redrawFiscal();
  redrawQuintiles();
}

countryPicker.addEventListener("change", () => selectCountry(countryPicker.value));
comparePicker.addEventListener("change", () => {
  compareIso = comparePicker.value;
  redrawQuintiles();
});

$("ubi-mode").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    ubiMode = btn.dataset.mode;
    $("ubi-mode").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
    syncSliderUI();
    updateFiscalSummary();
    redrawFiscal();
    redrawQuintiles();
  });
});

slider.addEventListener("input", () => {
  if (ubiMode === "pct") ubiLevelPct = +slider.value;
  else ubiLevelUsd = +slider.value;
  syncSliderUI();
  updateFiscalSummary();
  redrawFiscal();
  redrawQuintiles();
});

$("coverage-mode").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    covMode = btn.dataset.cov;
    $("coverage-mode").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
    updateFiscalSummary();
    redrawFiscal();
    redrawQuintiles();
  });
});

syncSliderUI();
updateFiscalSummary();
