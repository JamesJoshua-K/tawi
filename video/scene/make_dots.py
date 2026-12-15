"""Write dots.json: the first dry day for an outage that starts on each day (0 = it never ran dry).

liwa_all: 1 machine in Liwa, all starts from 2010 to 2025.
towns: 8 towns, starts from 2020 to 2025, for the brochure plan and for the Tawi plan. The plans use 2010 to 2019 only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
import backtest  # noqa: E402
import config    # noqa: E402


def dry_days(share, machines, demand, tank):
    made = share.to_numpy() * config.RATED_LITRES_DAY * machines
    result = []
    for start in range(len(made) - config.OUTAGE_DAYS + 1):
        level, dry = tank, 0
        for day in range(config.OUTAGE_DAYS):
            if level + 1e-9 < demand:
                dry = day + 1
                break
            level = min(tank, level - demand + made[start + day])
        result.append(dry)
    return result


def main():
    demand = config.PEOPLE * config.LITRES_PER_PERSON_DAY
    tank = 7 * demand
    years = (config.DESIGN_YEARS[0], config.TEST_YEARS[1])
    everything = dry_days(backtest.daily_share("liwa", years), 1, demand, tank)
    with open(os.path.join(HERE, "..", "..", "proof", "backtest.json"), encoding="utf-8") as handle:
        plans = {c["place"]: c["machines"]["tawi"] for c in json.load(handle)["cases"] if c["tank_days"] == 7}
    towns = []
    for pid, name, *_ in config.PLACES:
        share = backtest.daily_share(pid, config.TEST_YEARS)
        towns.append({"name": name, "machines": plans[pid], "brochure": dry_days(share, 1, demand, tank),
                      "tawi": dry_days(share, plans[pid], demand, tank)})
    with open(os.path.join(HERE, "dots.json"), "w", encoding="utf-8") as handle:
        json.dump({"first_year": years[0], "liwa_all": everything, "towns": towns}, handle, separators=(",", ":"))
    print(len(everything), "starts in Liwa, not dry:", everything.count(0), "days", min(everything), "to", max(everything))
    for t in towns:
        print(t["name"], t["machines"], len(t["brochure"]), "brochure not dry:", t["brochure"].count(0), "Tawi dry:", sum(1 for d in t["tawi"] if d))


if __name__ == "__main__":
    main()
