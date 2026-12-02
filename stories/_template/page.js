import { colors, rankBars } from "../assets/charts.js";

const rows = await (await fetch("data/main.json")).json();
rankBars(document.getElementById("main-chart"), {
  items: rows.map((r) => ({ key: r.label, label: r.label, value: r.value, color: colors.teal })),
  format: (v) => v.toLocaleString("en-US", { maximumFractionDigits: 1 }),
});
