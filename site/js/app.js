import { TEXT } from "./i18n.js";
import { barChart, tankChart } from "./charts.js";
import { brochureMachines, lowerHumidity, machinesNeeded, peakEnergy, tankLevels, tankNeeded, yieldFraction } from "./model.js";

const OUTAGE = 60; // days, as in pipeline/config.py
const MARGIN = 1.1;
const MOST = 40; // times the brochure number of machines
const TANKS = [3, 5, 7, 10, 14, 30];
const GALLON = 4.54609; // litres in one imperial gallon, the unit of most rooftop tanks in the UAE
const LIMITS = { people: [1, 5000], litres: [1, 50], rated: [5, 20000] };
const $ = (id) => document.getElementById(id);
const cache = new Map();
let lang = new URLSearchParams(location.search).get("lang") ?? localStorage.getItem("lang") ?? "en";
if (!TEXT[lang]) lang = "en";
let places = [];
let table;
let run = 0;
let lastShare = "";
let outage = null; // the outage that the two tanks show
let timer = 0;

async function getJson(url) {
  if (!cache.has(url)) {
    cache.set(url, fetch(url).then((r) => {
      if (!r.ok) throw new Error(`${r.status} ${url}`);
      return r.json();
    }));
    cache.get(url).catch(() => cache.delete(url));
  }
  return cache.get(url);
}

function fillSelect(id, rows) {
  const old = $(id).value;
  $(id).replaceChildren(...rows.map(([value, label]) => new Option(label, value)));
  if (rows.some(([value]) => String(value) === old)) $(id).value = old;
}

function applyLanguage() {
  const t = TEXT[lang];
  document.documentElement.lang = lang;
  document.documentElement.dir = t.dir;
  document.title = `${t.brand}: ${t.title}`;
  document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t[node.dataset.i18n]; });
  $("lang").textContent = t.other;
  $("lang").lang = lang === "en" ? "ar" : "en";
  $("rated-help").textContent = t.ratedHelp;
  fillSelect("place", places.map((p) => [p.id, p[lang]]));
  fillSelect("tank", TANKS.map((d) => [d, t.tankDays(d)]));
  fillSelect("tank-unit", [["l", t.unitLitres], ["gal", t.unitGallons]]);
  $("tank-unit").setAttribute("aria-label", t.tankUnit);
  fillSelect("season", [["", t.anyMonth], ...t.months.map((name, i) => [i + 1, name])]);
}

function readNumber(id) {
  const [low, high] = LIMITS[id];
  const value = Number($(id).value);
  const ok = $(id).value !== "" && value >= low && value <= high;
  $(id).setAttribute("aria-invalid", String(!ok));
  $(`${id}-error`).hidden = ok;
  $(`${id}-error`).textContent = ok ? "" : TEXT[lang].range(low, high);
  return ok ? value : null;
}

function showStatus(message) {
  $("status").textContent = message;
  $("status").hidden = false;
  $("result").hidden = true;
  $("details").hidden = true;
}

const percent = (share) => (share > 0 && share < 0.01 ? "<1%" : `${Math.round(share * 100)}%`);

/** Keep only the outages that start in the selected month. */
function pickStarts(dates, month) {
  const last = dates.length - OUTAGE;
  const starts = [];
  for (let s = 0; s <= last; s += 1) if (!month || dates[s].getUTCMonth() + 1 === month) starts.push(s);
  return starts;
}

async function update() {
  const ticket = (run += 1);
  const t = TEXT[lang];
  const [people, litres, rated] = ["people", "litres", "rated"].map(readNumber);
  if (people === null || litres === null || rated === null) { showStatus(t.fix); return; }
  const place = places.find((p) => p.id === $("place").value);
  const demand = people * litres;
  // A tank size typed in litres or gallons selects the largest choice that the tank can fill.
  const size = Number($("tank-size").value);
  if ($("tank-size").value !== "" && size > 0) {
    const litresInTank = size * ($("tank-unit").value === "gal" ? GALLON : 1);
    const days = litresInTank / demand;
    const pick = [...TANKS].reverse().find((d) => d <= days) ?? TANKS[0];
    $("tank").value = String(pick);
    $("tank-size-help").textContent = t.tankSizeHelp(litresInTank, days, pick);
  } else $("tank-size-help").textContent = "";
  const tankDays = Number($("tank").value);
  const tank = tankDays * demand;
  const month = Number($("season").value);
  $("tank-help").textContent = t.tankHelp(tank);

  let data;
  try { data = await getJson(`data/yield_${place.id}.json`); } catch { if (ticket === run) showStatus(t.failed); return; }
  if (ticket !== run) return;

  const first = Date.parse(`${data.start}T00:00:00Z`);
  const dates = data.yield.map((_, i) => new Date(first + i * 86400000));
  const one = data.yield.map((v) => (v / 100000) * rated);
  const oneWorks = data.yield_works.map((v) => (v / 100000) * rated); // a machine that still works in very dry air
  const starts = pickStarts(dates, month);
  const brochure = brochureMachines(demand, rated);
  const search = (daily, size) => machinesNeeded(daily, demand, size, OUTAGE, MARGIN, MOST * brochure, starts);
  const find = (size) => ({ low: search(oneWorks, size), high: search(one, size) });
  const { low, high: machines } = find(tank);

  // The brochure plan on every past outage.
  const brochureDaily = one.map((v) => v * brochure);
  const dryDays = starts.map((s) => tankLevels(brochureDaily, s, demand, OUTAGE, tank).dryDay).filter(Boolean).sort((a, b) => a - b);

  $("status").hidden = true;
  $("result").hidden = false;
  $("details").hidden = false;
  $("corrected").hidden = !place.dew_point_too_high;
  $("corrected").textContent = t.corrected;
  const facts = [];
  let power = null;
  $("result").classList.toggle("warn", machines === null);
  let headline;
  if (machines === null) {
    $("range-note").hidden = true;
    headline = t.tooSmall(place[lang]);
    $("headline").textContent = headline;
    $("compare").textContent = t.tooSmallText;
    if (low !== null) facts.push(t.factOnlyDry(low));
  } else {
    headline = t.headline(place[lang], low, machines, brochure);
    showNumber(t, place[lang], low, machines, brochure);
    if (dryDays.length) {
      $("compare").textContent = t.compareBad(brochure, percent(dryDays.length / starts.length), dryDays[Math.floor(dryDays.length / 2)]);
    } else if (machines === brochure) $("compare").textContent = t.compareGood;
    else $("compare").textContent = machines > brochure ? t.compareMargin : t.compareLess;
    if (low < machines) facts.push(t.factRange(low, machines));
    $("range-note").hidden = !(low < machines);
    $("range-note").textContent = t.rangeNote;
    facts.push(t.factTest(dates[0].getUTCFullYear(), dates.at(-1).getUTCFullYear(), month && t.months[month - 1], low < machines));
    const rate = dates.map((date) => place.kwh_per_litre[date.getUTCMonth()]);
    const peak = peakEnergy(one.map((v) => v * machines), rate, demand, OUTAGE, tank, starts);
    power = [demand * Math.max(...place.kwh_per_litre), peak];
    facts.push(t.factPower(...power));
  }
  facts.push(t.factTank(tankDays));
  $("facts").replaceChildren(...facts.map((text) => Object.assign(document.createElement("li"), { textContent: text })));
  lastShare = t.shareText({ headline, people, litres, tank, rated, power, range: machines !== null && low < machines && t.factRange(low, machines), link: `${location.origin}${location.pathname}?lang=${lang}` });

  drawOutage(t, one, dates, starts, demand, tank, machines, brochure);
  drawMonths(t, one, dates, rated);
  drawOptions(t, demand, find, tankDays);
  drawForecast(t, place, rated, ticket);
}

/** The answer as one large number. */
function showNumber(t, name, low, high, brochure) {
  const part = (className, text) => Object.assign(document.createElement("span"), { className, textContent: text });
  $("headline").replaceChildren(part("where", name), " ", part("number", t.count(low, high)), " ", part("unit", t.unit(high)), " ",
    ...(low > brochure ? [part("says", t.says(brochure))] : []));
}

/** The two tanks on one day of the outage. */
function showDay(day) {
  const { t, demand, tank, plans } = outage;
  $("day").value = String(day);
  $("day-label").textContent = t.dayOf(day);
  for (const [id, levels, dryDay] of plans) {
    const node = $(id);
    const dry = dryDay > 0 && day >= dryDay;
    const litres = dry ? 0 : levels[day - 1];
    node.classList.toggle("is-dry", dry);
    node.querySelector(".water").style.transform = `scaleY(${Math.max(0, litres / tank)})`;
    node.querySelector(".tank-litres").textContent = dry ? t.dryOn(dryDay) : t.daysLeft(litres, litres / demand);
  }
}

function stop() {
  cancelAnimationFrame(timer);
  timer = 0;
  if (outage) $("play").textContent = outage.t.play;
}

/** Play the 60 days in 8 seconds. */
function play() {
  stop();
  const begin = performance.now();
  $("play").textContent = outage.t.pause;
  const step = (now) => {
    const day = Math.min(OUTAGE, 1 + Math.floor(((now - begin) / 8000) * OUTAGE));
    showDay(day);
    if (day < OUTAGE) timer = requestAnimationFrame(step);
    else stop();
  };
  timer = requestAnimationFrame(step);
}

function drawOutage(t, one, dates, starts, demand, tank, machines, brochure) {
  const section = $("outage-chart").closest("section");
  section.hidden = machines === null;
  $("tanks").hidden = machines === null;
  stop();
  if (machines === null) return;
  const tawiDaily = one.map((v) => v * machines);
  const need = tankNeeded(tawiDaily, demand, OUTAGE);
  const top = starts.reduce((best, s) => Math.max(best, need[s]), 0);
  // Of the equally hard outages, show the one with its lowest day near the middle of the chart.
  const lowestDay = (s) => {
    const { levels } = tankLevels(tawiDaily, s, demand, OUTAGE, tank);
    return levels.indexOf(Math.min(...levels));
  };
  const start = starts.filter((s) => need[s] >= top - 1e-6)
    .reduce((best, s) => (Math.abs(lowestDay(s) - OUTAGE / 2) < Math.abs(lowestDay(best) - OUTAGE / 2) ? s : best));
  const fill = ({ levels }) => [...levels, ...Array(OUTAGE - levels.length).fill(0)];
  const tawi = tankLevels(tawiDaily, start, demand, OUTAGE, tank);
  const other = tankLevels(one.map((v) => v * brochure), start, demand, OUTAGE, tank);
  const date = `${dates[start].getUTCDate()} ${t.months[dates[start].getUTCMonth()]} ${dates[start].getUTCFullYear()}`;
  $("outage-text").textContent = t.outageText(date, other.dryDay);
  $("key-tawi").textContent = t.planKey(t.tawiPlan, machines);
  $("key-brochure").textContent = t.planKey(t.brochurePlan, brochure);
  tankChart($("outage-chart"), {
    label: `${t.outageTitle}. ${$("outage-text").textContent}`, tawi: fill(tawi), brochure: fill(other), need: demand,
    needLabel: t.need(demand), unit: t.litresUnit, day: t.day, names: [t.tawiPlan, t.brochurePlan],
  });
  outage = { t, demand, tank, plans: [["tank-brochure", fill(other), other.dryDay], ["tank-tawi", fill(tawi), tawi.dryDay]] };
  $("tank-brochure").querySelector(".tank-name").textContent = t.planKey(t.brochurePlan, brochure);
  $("tank-tawi").querySelector(".tank-name").textContent = t.planKey(t.tawiPlan, machines);
  $("tanks-text").textContent = t.tanksText(date);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  showDay(still ? other.dryDay || OUTAGE : 1);
  if (!still) play();
}

function drawMonths(t, one, dates, rated) {
  const sum = Array(12).fill(0);
  const count = Array(12).fill(0);
  one.forEach((value, i) => { sum[dates[i].getUTCMonth()] += value; count[dates[i].getUTCMonth()] += 1; });
  const values = sum.map((v, i) => v / count[i]);
  const low = values.indexOf(Math.min(...values));
  const mean = one.reduce((a, b) => a + b, 0) / one.length / rated;
  $("month-text").textContent = t.monthText(values[low], t.months[low], percent(mean));
  barChart($("month-chart"), {
    label: `${t.monthTitle}. ${$("month-text").textContent}`, names: t.short, values,
    need: rated, needLabel: t.brochureLine(rated), unit: t.litresUnit,
  });
}

function drawOptions(t, demand, find, selected) {
  const cell = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
  const head = document.createElement("tr");
  head.append(...[t.colTank, t.colMachines].map((text) => Object.assign(cell("th", text), { scope: "col" })));
  const rows = TANKS.map((days) => {
    const row = document.createElement("tr");
    const { low, high } = find(days * demand);
    let text = t.count(low, high);
    if (high === null) text = low === null ? t.colNone : t.colOnlyDry(low);
    row.append(cell("td", t.tankCell(days, days * demand)), cell("td", text));
    if (days === selected) row.setAttribute("aria-current", "true");
    return row;
  });
  const alone = document.createElement("tr");
  alone.append(cell("td", t.tankCell(OUTAGE, OUTAGE * demand)), cell("td", t.colAlone));
  $("options").replaceChildren(head, ...rows, alone);
}

async function drawForecast(t, place, rated, ticket) {
  const url = `https://api.open-meteo.com/v1/forecast?latitude=${place.lat}&longitude=${place.lon}`
    + "&hourly=temperature_2m,relative_humidity_2m&forecast_days=7&timezone=Asia%2FDubai";
  if (!$("forecast-chart").hasChildNodes()) $("forecast-text").textContent = t.forecastLoading;
  try {
    const { hourly } = await getJson(url);
    if (ticket !== run) return;
    const days = new Map();
    hourly.time.forEach((time, i) => {
      const key = time.slice(0, 10);
      const tC = hourly.temperature_2m[i];
      const shift = place.dew_point_too_high?.[Number(time.slice(5, 7)) - 1] ?? 0;
      const share = yieldFraction(table, tC, lowerHumidity(tC, hourly.relative_humidity_2m[i], shift));
      days.set(key, (days.get(key) ?? 0) + (share * rated) / 24);
    });
    $("forecast-chart").hidden = false;
    $("forecast-text").textContent = t.forecastText;
    barChart($("forecast-chart"), {
      label: t.forecastTitle, names: [...days.keys()].map((d) => `${Number(d.slice(8))} ${t.short[Number(d.slice(5, 7)) - 1]}`),
      values: [...days.values()], need: rated, needLabel: t.brochureLine(rated), unit: t.litresUnit,
    });
  } catch {
    if (ticket !== run) return;
    $("forecast-chart").hidden = true;
    $("forecast-text").textContent = t.forecastFail;
  }
}

async function start() {
  try { [places, table] = await Promise.all([getJson("data/places.json"), getJson("data/machine.json")]); } catch {
    applyLanguage();
    showStatus(TEXT[lang].failed);
    return;
  }
  applyLanguage();
  $("tank").value = "7";
  $("tank").addEventListener("input", () => { $("tank-size").value = ""; }); // a chosen number of days replaces a typed size
  $("form").addEventListener("input", update);
  $("form").addEventListener("submit", (event) => event.preventDefault());
  $("lang").addEventListener("click", () => {
    lang = lang === "en" ? "ar" : "en";
    localStorage.setItem("lang", lang);
    history.replaceState(null, "", `?lang=${lang}`);
    applyLanguage();
    update();
  });
  $("share").addEventListener("click", () => window.open(`https://wa.me/?text=${encodeURIComponent(lastShare)}`, "_blank", "noopener"));
  $("print").addEventListener("click", () => window.print());
  $("play").addEventListener("click", () => (timer ? stop() : play()));
  $("day").addEventListener("input", (event) => { event.stopPropagation(); stop(); showDay(Number($("day").value)); });
  let width = window.innerWidth;
  window.addEventListener("resize", () => {
    if (window.innerWidth === width) return;
    width = window.innerWidth;
    update();
  });
  update();
}

start();
