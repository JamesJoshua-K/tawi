// Called by tests/test_parity.py. Reads a JSON job from stdin and writes the results to stdout.
import { yieldFraction, lowerHumidity, tankNeeded, machinesNeeded, peakEnergy, tankLevels } from "../site/js/model.js";

let text = "";
for await (const part of process.stdin) text += part;
const job = JSON.parse(text);
console.log(
  JSON.stringify({
    yields: job.hours.map(([t, rh]) => yieldFraction(job.table, t, rh)),
    lower: job.hours.map(([t, rh]) => lowerHumidity(t, rh, 2.4)),
    peak: peakEnergy(job.daily, job.daily.map(() => 0.5), job.demand, job.outage, job.tank, job.starts),
    tanks: Array.from(tankNeeded(job.daily, job.demand, job.outage)),
    machines: machinesNeeded(job.daily, job.demand, job.tank, job.outage, 1.1, 40),
    dry: job.starts.map((s) => tankLevels(job.daily, s, job.demand, job.outage, job.tank).dryDay),
  }),
);
