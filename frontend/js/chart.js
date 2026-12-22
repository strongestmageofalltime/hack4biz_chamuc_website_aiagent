import { h, mil, day, money } from "./ui.js";

const NS = "http://www.w3.org/2000/svg";
function s(tag, attrs, text) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (text !== undefined) el.textContent = text;
  return el;
}

function niceStep(range) {
  const raw = range / 5, p = 10 ** Math.floor(Math.log10(raw)), f = raw / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
}

// Số dư cuối tuần: đường xanh = không làm gì, đường cam = phương án. Bảng số nằm ngay dưới biểu đồ.
export function balanceChart(weeks, buffer, after, afterLabel, baseLabel = "Không làm gì") {
  const W = 1000, H = 300, L = 92, R = 20, T = 14, B = 34;
  const base = weeks.map((w) => w.balance), all = [...base, ...(after || []), 0, buffer];
  const step = niceStep(Math.max(...all) - Math.min(...all) || 1);
  const lo = Math.floor(Math.min(...all) / step) * step, hi = Math.ceil(Math.max(...all) / step) * step;
  const x = (i) => L + (i * (W - L - R)) / (weeks.length - 1), y = (v) => T + ((hi - v) * (H - T - B)) / (hi - lo);
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Số dư cuối tuần trong 26 tuần. Số liệu chi tiết ở bảng bên dưới." });
  for (let v = lo; v <= hi + step / 2; v += step) {
    svg.append(s("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: Math.abs(v) < step / 2 ? "zero" : "grid" }));
    svg.append(s("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, mil(Math.round(v))));
  }
  svg.append(s("line", { x1: L, x2: W - R, y1: y(buffer), y2: y(buffer), class: "buffer" }));
  weeks.forEach((w, i) => { if (i % 5 === 0 || i === 25) svg.append(s("text", { x: x(i), y: H - 10, "text-anchor": "middle" }, "Tuần " + w.index)); });
  const path = (vals) => vals.map((v, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1)).join("");
  svg.append(s("path", { d: path(base), class: "line s1" }));
  if (after) svg.append(s("path", { d: path(after), class: "line s2" }));
  const cross = s("line", { y1: T, y2: H - B, class: "cross", visibility: "hidden" });
  const dots = [s("circle", { r: 5, class: "d1", visibility: "hidden" }), s("circle", { r: 5, class: "d2", visibility: "hidden" })];
  svg.append(cross, ...dots);
  const tip = h("div", { class: "tip", hidden: true });
  const box = h("div", { class: "chart scroll" }, svg, tip);
  svg.addEventListener("pointermove", (e) => {
    const r = svg.getBoundingClientRect();
    const i = Math.min(25, Math.max(0, Math.round((((e.clientX - r.left) / r.width) * W - L) / ((W - L - R) / 25))));
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    [base, after].forEach((vals, k) => { if (vals) { dots[k].setAttribute("cx", x(i)); dots[k].setAttribute("cy", y(vals[i])); dots[k].setAttribute("visibility", "visible"); } });
    tip.replaceChildren(h("strong", {}, `Tuần ${weeks[i].index}, ${day(weeks[i].start)} đến ${day(weeks[i].end)}`), h("div", {}, `${baseLabel}: ${money(base[i])}`));
    if (after) tip.append(h("div", {}, `${afterLabel}: ${money(after[i])}`));
    tip.hidden = false;
    const px = (x(i) / W) * r.width;
    tip.style.left = (px > r.width / 2 ? px - tip.offsetWidth - 12 : px + 12) + "px";
    tip.style.top = "14px";
  });
  svg.addEventListener("pointerleave", () => { tip.hidden = true; [cross, ...dots].forEach((n) => n.setAttribute("visibility", "hidden")); });
  return h("div", {}, h("div", { class: "legend" }, h("span", {}, h("i"), baseLabel), after && h("span", {}, h("i", { class: "l2" }), afterLabel),
    h("span", {}, h("i", { class: "lb" }), "Mức tiền an toàn")), box);
}
