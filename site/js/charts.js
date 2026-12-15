// Small SVG charts. All text goes in with textContent.
const NS = "http://www.w3.org/2000/svg";
let W = 720; // set from the width of the figure, so that the text keeps its size on a phone
const H = 260;
const PAD = { top: 24, right: 16, bottom: 28, left: 52 };
const tip = () => document.getElementById("tip");

function add(parent, tag, attributes = {}, text) {
  const node = document.createElementNS(NS, tag);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

function niceMax(value) {
  const power = 10 ** Math.floor(Math.log10(value));
  return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].map((k) => k * power).find((x) => x >= value);
}

function frame(target, label, top) {
  target.replaceChildren();
  const style = getComputedStyle(target);
  W = Math.max(280, target.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight));
  const svg = add(target, "svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": label });
  const max = niceMax(top);
  const y = (value) => H - PAD.bottom - (value / max) * (H - PAD.top - PAD.bottom);
  for (let i = 0; i <= 4; i += 1) {
    const value = (max * i) / 4;
    add(svg, "line", { class: i ? "grid" : "base", x1: PAD.left, x2: W - PAD.right, y1: y(value), y2: y(value) });
    add(svg, "text", { x: PAD.left - 8, y: y(value) + 4, "text-anchor": "end" }, Math.round(value).toLocaleString("en-US"));
  }
  return { svg, y };
}

function needLine(svg, y, value, label, x = W - PAD.right, anchor = "end") {
  add(svg, "line", { class: "need", x1: PAD.left, x2: W - PAD.right, y1: y(value), y2: y(value) });
  add(svg, "text", { class: "strong", x, y: y(value) - 6, "text-anchor": anchor }, label);
}

function hover(node, text) {
  const show = (event) => {
    const box = tip();
    box.textContent = text;
    box.hidden = false;
    const area = node.getBoundingClientRect();
    const x = event.clientX ?? area.left + area.width / 2;
    const yy = event.clientY ?? area.top;
    box.style.left = `${Math.min(x + 12, window.innerWidth - box.offsetWidth - 8)}px`;
    box.style.top = `${Math.max(8, yy - box.offsetHeight - 12)}px`;
  };
  const hide = () => { tip().hidden = true; };
  node.addEventListener("pointermove", show);
  node.addEventListener("pointerleave", hide);
  node.addEventListener("focus", show);
  node.addEventListener("blur", hide);
}

/** One Tab stop for each chart. The arrow keys move between the marks. */
function arrowKeys(svg) {
  const marks = [...svg.querySelectorAll(".hit")];
  marks.forEach((mark, i) => mark.setAttribute("tabindex", i ? -1 : 0));
  svg.addEventListener("keydown", (event) => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    const next = marks[marks.indexOf(document.activeElement) + move];
    if (!move || !next) return;
    event.preventDefault();
    next.focus();
  });
}

export function barChart(target, { label, names, values, need, needLabel, unit }) {
  const { svg, y } = frame(target, label, Math.max(...values, need) * 1.08);
  const slot = (W - PAD.left - PAD.right) / values.length;
  const width = Math.min(24, slot * 0.6);
  const every = Math.ceil(Math.max(...names.map((name) => name.length)) * 7.5 / slot); // skip names that do not fit
  const low = values.indexOf(Math.min(...values));
  values.forEach((value, i) => {
    const x = PAD.left + slot * i + (slot - width) / 2;
    const top = y(value);
    const r = Math.min(4, y(0) - top);
    const hit = add(svg, "rect", { class: "hit", x: PAD.left + slot * i, y: PAD.top, width: slot, height: H - PAD.top - PAD.bottom, role: "img", "aria-label": `${names[i]}: ${unit(value)}` });
    add(svg, "path", { class: "bar-mark", "pointer-events": "none", d: `M${x},${y(0)}V${top + r}q0,${-r} ${r},${-r}h${width - 2 * r}q${r},0 ${r},${r}V${y(0)}Z` });
    hover(hit, `${unit(value)}\n${names[i]}`);
    if (i % every === 0) add(svg, "text", { x: x + width / 2, y: H - 8, "text-anchor": "middle" }, names[i]);
    if (i === low) add(svg, "text", { class: "strong", x: x + width / 2, y: top - 6, "text-anchor": "middle" }, unit(value));
  });
  needLine(svg, y, need, needLabel);
  arrowKeys(svg);
}

export function tankChart(target, { label, tawi, brochure, need, needLabel, unit, day, names }) {
  const { svg, y } = frame(target, label, Math.max(...tawi, ...brochure, need) * 1.05);
  const step = (W - PAD.left - PAD.right - 20) / Math.max(1, tawi.length - 1);
  const x = (i) => PAD.left + 10 + step * i;
  needLine(svg, y, need, needLabel, PAD.left + (W - PAD.left) * 0.3, "start");
  [["brochure", brochure], ["tawi", tawi]].forEach(([name, levels]) => {
    add(svg, "polyline", { class: `line line-${name}`, points: levels.map((v, i) => `${x(i)},${y(v)}`).join(" ") });
    add(svg, "circle", { class: `dot dot-${name}`, cx: x(levels.length - 1), cy: y(levels.at(-1)), r: 5 });
  });
  const every = W < 500 ? 10 : 5;
  const cross = add(svg, "line", { class: "base", y1: PAD.top, y2: y(0), x1: 0, x2: 0, visibility: "hidden" });
  tawi.forEach((value, i) => {
    if (i === 0 || (i + 1) % every === 0) add(svg, "text", { x: x(i), y: H - 8, "text-anchor": "middle" }, String(i + 1));
    const text = `${day(i + 1)}\n${names[0]}: ${unit(value)}\n${names[1]}: ${unit(brochure[i])}`;
    const hit = add(svg, "rect", { class: "hit", x: x(i) - step / 2, y: PAD.top, width: step, height: H - PAD.top - PAD.bottom, role: "img", "aria-label": text.replaceAll("\n", ", ") });
    const mark = () => { cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible"); };
    hit.addEventListener("pointerenter", mark);
    hit.addEventListener("focus", mark);
    hit.addEventListener("pointerleave", () => cross.setAttribute("visibility", "hidden"));
    hit.addEventListener("blur", () => cross.setAttribute("visibility", "hidden"));
    hover(hit, text);
  });
  arrowKeys(svg);
}
