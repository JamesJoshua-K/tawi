// The same model as pipeline/awg.py and pipeline/planner.py.
// tests/test_parity.py checks that both versions give the same numbers.

/** Yield as a share of the brochure number (30 C, 80% humidity), for one hour. */
export function yieldFraction(table, tC, rhPct) {
  const { t: T, rh: RH, share } = table;
  if (tC < T[0]) return 0;
  const t = Math.min(Math.max(tC, T[0]), T.at(-1));
  const rh = Math.min(Math.max(rhPct, RH[0]), RH.at(-1));
  let i = 0;
  while (i < T.length - 2 && T[i + 1] <= t) i += 1;
  let j = 0;
  while (j < RH.length - 2 && RH[j + 1] <= rh) j += 1;
  const a = (t - T[i]) / (T[i + 1] - T[i]);
  const b = (rh - RH[j]) / (RH[j + 1] - RH[j]);
  return (1 - a) * (1 - b) * share[j][i] + a * (1 - b) * share[j][i + 1]
    + (1 - a) * b * share[j + 1][i] + a * b * share[j + 1][i + 1];
}

/** Humidity after a decrease of the dew point, as in pipeline/weather.py. */
export function lowerHumidity(tC, rhPct, dewShift) {
  const pressure = (t) => 6.1094 * Math.exp((17.625 * t) / (t + 243.04));
  const x = Math.log(Math.max((pressure(tC) * rhPct) / 100, 1e-6) / 6.1094);
  const dew = (243.04 * x) / (17.625 - x) - dewShift;
  return (100 * pressure(dew)) / pressure(tC);
}

/** Smallest tank (litres) that covers an outage, for each possible start day. */
export function tankNeeded(daily, demand, outageDays) {
  const starts = daily.length - outageDays + 1;
  if (starts < 1) throw new Error("the period is shorter than the outage");
  const result = new Float64Array(starts);
  for (let s = 0; s < starts; s += 1) {
    let gap = 0;
    let need = demand;
    for (let d = 0; d < outageDays; d += 1) {
      need = Math.max(need, gap + demand);
      gap = Math.max(0, gap + demand - daily[s + d]);
    }
    result[s] = need;
  }
  return result;
}

/**
 * Smallest number of machines that keeps water in the tank, or null if `most` machines are not enough.
 * `starts` is the list of start days to protect. Without it, all start days count.
 * More machines never need a larger tank, so a binary search is correct.
 */
export function machinesNeeded(one, demand, tank, outageDays, margin, most, starts = null) {
  const enough = (machines) => {
    const need = tankNeeded(one.map((v) => v * machines), demand, outageDays);
    const fits = (value) => value * margin <= tank + 1e-9;
    return starts ? starts.every((s) => fits(need[s])) : need.every(fits);
  };
  if (!enough(most)) return null;
  let low = 0;
  let high = most;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    if (enough(middle)) high = middle;
    else low = middle + 1;
  }
  return low;
}

/** Water in the tank each morning, before use. Stops at the first dry morning. */
export function tankLevels(daily, start, demand, outageDays, tank) {
  const levels = [];
  let level = tank;
  let dryDay = 0;
  for (let d = 0; d < outageDays; d += 1) {
    levels.push(level);
    if (level + 1e-9 < demand) { dryDay = d + 1; break; }
    level = Math.min(tank, level - demand + daily[start + d]);
  }
  return { levels, dryDay };
}

/** Highest electricity use of one day (kWh), for all start days. The machines stop when the tank is full. */
export function peakEnergy(daily, kwhPerLitre, demand, outageDays, tank, starts) {
  let peak = 0;
  for (const start of starts) {
    let level = tank;
    for (let d = start; d < start + outageDays; d += 1) {
      level = Math.max(0, level - demand);
      const made = Math.min(daily[d], tank - level);
      peak = Math.max(peak, made * kwhPerLitre[d]);
      level += made;
    }
  }
  return peak;
}

export const brochureMachines = (demand, rated) => Math.max(1, Math.ceil(demand / rated - 1e-9));
