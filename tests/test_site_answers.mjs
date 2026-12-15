// The answers of the website for all towns. Compared with Python by tests/test_site_answers.py.
import { readFileSync } from "node:fs";
import { machinesNeeded, brochureMachines } from "../site/js/model.js";

const read = (name) => JSON.parse(readFileSync(new URL(`../site/data/${name}`, import.meta.url)));
const result = {};
for (const people of [50, 1000]) {
  const demand = people * 3;
  const most = 40 * brochureMachines(demand, 150);
  result[people] = {};
  for (const place of read("places.json")) {
    const data = read(`yield_${place.id}.json`);
    result[people][place.id] = ["yield", "yield_works"].map((name) => {
      const one = data[name].map((v) => (v / 100000) * 150);
      return [3, 5, 7, 10, 14, 30].map((d) => machinesNeeded(one, demand, d * demand, 60, 1.1, most));
    });
  }
}
console.log(JSON.stringify(result));
