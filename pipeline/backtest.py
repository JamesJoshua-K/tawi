"""Backtest: make each plan with the design years, then try it on years that came later.

The rules are in config.py, section 4.
Run:     python pipeline/backtest.py
Output:  proof/backtest.json
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import awg      # noqa: E402
import config   # noqa: E402
import planner  # noqa: E402
import weather  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def daily_share(place, years=None, kind="mean", folder="weather", dry_air="stops"):
    """Mean yield of each day, as a share of the brochure number."""
    table = weather.load(place, years, folder)
    table["share"] = awg.yield_fraction(awg.machine(kind, dry_air=dry_air), table.t_c.to_numpy(), table.rh_pct.to_numpy())
    daily = table.groupby(table.time.dt.normalize()).share.agg(["mean", "size"])
    if (daily["size"] != 24).any():
        raise ValueError(f"{place}: a day does not have 24 hours")
    return daily["mean"]


def score(share, machines, demand, tank):
    made = share.to_numpy() * config.RATED_LITRES_DAY * machines
    day = planner.first_dry_day(made, demand, config.OUTAGE_DAYS, tank)
    return {"dry": round(float((day > 0).mean()), 4),
            "median_dry_day": int(np.median(day[day > 0])) if (day > 0).any() else None}


def make_plans(design, demand, tank):
    """The number of machines of each plan, and the yield of the worst month."""
    worst_month = float(design.groupby(design.index.month).mean().min())
    return worst_month, {
        "brochure": planner.brochure_machines(demand, config.RATED_LITRES_DAY),
        "monthly": math.ceil(demand / (config.RATED_LITRES_DAY * worst_month) - 1e-9),
        "tawi": planner.machines_needed(design.to_numpy() * config.RATED_LITRES_DAY, demand, tank,
                                        config.OUTAGE_DAYS, config.SAFETY_MARGIN, config.MAX_MACHINES),
    }


def dry_air_case(pid, demand, tank):
    """The same test for a machine that still makes some water at 10% humidity."""
    _worst, plans = make_plans(daily_share(pid, config.DESIGN_YEARS, dry_air="works"), demand, tank)
    later = daily_share(pid, config.TEST_YEARS, dry_air="works")
    fresh = daily_share(pid, None, folder="weather_2026", dry_air="works")
    found = {name: count for name, count in plans.items() if count is not None}
    return {"machines": plans, "later": {name: score(later, count, demand, tank) for name, count in found.items()},
            "fresh": {name: score(fresh, count, demand, tank) for name, count in found.items()}}


def main():
    demand = config.PEOPLE * config.LITRES_PER_PERSON_DAY
    result = {"demand_litres_day": demand, "rated_litres_day": config.RATED_LITRES_DAY,
              "outage_days": config.OUTAGE_DAYS, "cases": []}
    for tank_days in config.TANK_DAYS:
        tank = tank_days * demand
        print(f"\nTank: {tank_days} days ({tank:g} L). Numbers: machines, then share of starts that ran dry "
              "(median dry day)")
        print(f"{'place':18s}{'yield':>6s} | {'machines: broch':>15s}{'month':>6s}{'TAWI':>5s} | "
              f"{'2020-25: broch':>15s}{'month':>12s}{'TAWI':>7s} | {'2026: broch':>13s}{'month':>12s}{'TAWI':>7s} | "
              f"{'TAWI if real machine is low, high':>20s}")
        for pid, name, *_rest in config.PLACES:
            design = daily_share(pid, config.DESIGN_YEARS)
            later = {kind: daily_share(pid, config.TEST_YEARS, kind) for kind in config.REAL_MACHINE}
            fresh = {kind: daily_share(pid, None, kind, "weather_2026") for kind in config.REAL_MACHINE}
            worst_month, plans = make_plans(design, demand, tank)
            case = {"place": pid, "name": name, "tank_days": tank_days, "mean_yield_design": round(float(design.mean()), 3),
                    "worst_month_yield_design": round(worst_month, 3), "machines": plans, "later": {}, "fresh": {},
                    "tawi_if_real_machine_is": {}}
            for plan, machines in plans.items():
                if machines is None:
                    continue
                case["later"][plan] = score(later["mean"], machines, demand, tank)
                case["fresh"][plan] = score(fresh["mean"], machines, demand, tank)
            if plans["tawi"] is not None:
                for kind in ("low", "high"):
                    case["tawi_if_real_machine_is"][kind] = {
                        "later": score(later[kind], plans["tawi"], demand, tank),
                        "fresh": score(fresh[kind], plans["tawi"], demand, tank)}
            case["if_machine_works_in_dry_air"] = dry_air_case(pid, demand, tank)
            result["cases"].append(case)

            def cell(period, plan):
                if plan not in case[period]:
                    return "-"
                s = case[period][plan]
                return f"{s['dry']:.1%}" + (f" (d{s['median_dry_day']})" if s["median_dry_day"] and plan != "tawi" else "")
            extra = " ".join(f"{k}: {v['later']['dry']:.1%}/{v['fresh']['dry']:.1%}" for k, v in case["tawi_if_real_machine_is"].items())
            print(f"{name:18s}{case['mean_yield_design']:6.0%} | {plans['brochure']:15d}{plans['monthly']:6d}{str(plans['tawi']):>5s} | "
                  f"{cell('later', 'brochure'):>15s}{cell('later', 'monthly'):>12s}{cell('later', 'tawi'):>7s} | "
                  f"{cell('fresh', 'brochure'):>13s}{cell('fresh', 'monthly'):>12s}{cell('fresh', 'tawi'):>7s} | {extra}")
    with open(os.path.join(ROOT, "proof", "backtest.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1)


if __name__ == "__main__":
    main()
