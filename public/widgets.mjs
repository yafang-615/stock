import { tools, simulate } from "./finance.mjs";
export const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
export const num = (n) =>
  new Intl.NumberFormat("zh-TW", { maximumFractionDigits: 2 }).format(n);
export function chart(result, names, hero = false) {
  const { points, axis } = result,
    values = points.flat();
  const min = Math.min(...values),
    max = Math.max(...values),
    range = max - min || 1;
  const x = (i) => 58 + (i * 288) / (points.length - 1),
    y = (v) => 135 - ((v - min) / range) * 102;
  const lines = [0, 1].map((j) =>
    points.map((p, i) => x(i).toFixed(1) + "," + y(p[j]).toFixed(1)).join(" "),
  );
  const colors = hero ? ["#9fb3a9", "#e7b489"] : ["#7c8d84", "#a6432a"];
  const tick = [0, 0.5, 1]
    .map(
      (f) =>
        `<line x1="58" x2="346" y1="${33 + f * 102}" y2="${33 + f * 102}" stroke="currentColor" opacity=".2"/><text x="54" text-anchor="end" y="${37 + f * 102}" fill="currentColor">${num(min + range * (1 - f))}</text>`,
    )
    .join("");
  return `<svg class="chart" viewBox="0 0 370 165" role="img" aria-label="${esc(names.join("與") + "。" + axis + "。末值 " + points.at(-1).map(num).join("、"))}">${tick}${lines.map((p, j) => `<polyline points="${p}" fill="none" stroke="${colors[j]}" stroke-width="3" ${j === 0 ? 'stroke-dasharray="6 3"' : ""}/>`).join("")}<text x="202" y="159" text-anchor="middle" fill="currentColor">${esc(axis)}</text></svg><small>┄ ${esc(names[0])}　━ ${esc(names[1])}</small>`;
}
export function widget(id) {
  const spec = tools[id];
  return `<section class="chartbox" data-widget="${id}"><h3>${spec.name}</h3><p class="muted">教育模擬 · 假設數值</p>${spec.fields.map(([label, v, min, max]) => `<label>${label}<input type="number" step="any" min="${min}" max="${max}" value="${v}"></label>`).join("")}<div data-output aria-live="polite"></div><details><summary>公式與假設</summary><p>${spec.formula}</p><p>${spec.assumption}</p></details><p>${spec.question}</p></section>`;
}
export function draw(box) {
  const id = box.dataset.widget;
  const out = box.querySelector("[data-output]");
  try {
    const result = simulate(
      id,
      [...box.querySelectorAll("input")].map((e) => e.valueAsNumber),
    );
    out.innerHTML = `<div class="metric">${num(result.value)} ${result.unit}</div><small>${result.note}</small>${chart(result, tools[id].series)}`;
  } catch (e) {
    out.textContent = e.message;
  }
}
