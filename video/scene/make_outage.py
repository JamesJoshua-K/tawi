"""Write outage.json: the water in the tank for one real outage in Liwa, with 1 and with 9 machines."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
import backtest  # noqa: E402
import config    # noqa: E402

START, PEOPLE, LITRES, TANK_DAYS, DAYS = "2021-03-01", 50, 3, 7, 60


def main():
    demand = PEOPLE * LITRES
    tank = demand * TANK_DAYS
    one = backtest.daily_share("liwa", config.TEST_YEARS) * config.RATED_LITRES_DAY
    dates = [str(d)[:10] for d in one.index]
    first = dates.index(START)
    made = one.to_numpy()[first:first + DAYS]
    result = {"place": "Liwa", "start": START, "people": PEOPLE, "demand_litres": demand, "tank_litres": tank, "morning_litres": {}, "dry_day": {}}
    for machines in (1, 9):
        level, series, dry = float(tank), [], None
        for day, litres in enumerate(made, 1):
            series.append(round(level, 1))
            if dry is None and level + 1e-9 < demand:
                dry = day
            level = min(tank, max(0.0, level - demand) + machines * litres)
        result["morning_litres"][str(machines)] = series
        result["dry_day"][str(machines)] = dry
    with open(os.path.join(HERE, "outage.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1)
    print(result["dry_day"], "lowest with 9 machines:", min(result["morning_litres"]["9"]) / tank)


if __name__ == "__main__":
    main()
