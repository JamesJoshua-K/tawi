"""Write the data files of the website.

Output:
  site/data/places.json        the 8 places, with the kWh for each litre in each month
  site/data/machine.json       the yield table of the machine
  site/data/yield_<place>.json the yield of each day, 2010 to 2025. 100000 is the brochure number.
                               `yield_works`: the same, for a machine that still works in very dry air (see awg.py)

Run: python pipeline/build_site_data.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import awg       # noqa: E402
import backtest  # noqa: E402
import config    # noqa: E402
import weather   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site", "data")
YEARS = (config.DESIGN_YEARS[0], config.TEST_YEARS[1])


def energy_by_month(place):
    """kWh for each litre in each month: the mean of the energy table, weighted by the litres."""
    wide = pd.read_csv(os.path.join(ROOT, "data", "machines", "energy_2023_n500.csv"), index_col=0)
    wide.columns = [int(c) for c in wide.columns]
    # An empty cell makes no water in our table. The highest value of the table is a safe filler.
    table = wide.reindex(index=awg.RH_AXIS, columns=awg.T_AXIS).fillna(wide.max().max()).to_numpy()
    hours = weather.load(place, YEARS)
    litres = awg.yield_fraction(awg.machine(), hours.t_c.to_numpy(), hours.rh_pct.to_numpy())
    rate = np.maximum(awg.yield_fraction(table, hours.t_c.to_numpy(), hours.rh_pct.to_numpy()), wide.min().min())
    month = hours.time.dt.month.to_numpy()
    return [round(float((litres * rate)[month == m].sum() / litres[month == m].sum()), 3) for m in range(1, 13)]


def write(name, data):
    with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    write("machine.json", {"t": awg.T_AXIS, "rh": awg.RH_AXIS,
                           "share": [[round(float(v), 4) for v in row] for row in awg.machine()]})
    places = []
    for pid, en, ar, lat, lon, setting in config.PLACES:
        daily = backtest.daily_share(pid, YEARS)
        works = backtest.daily_share(pid, YEARS, dry_air="works")
        write(f"yield_{pid}.json", {"start": daily.index[0].strftime("%Y-%m-%d"),
                                    "yield": [round(100000 * value) for value in daily],
                                    "yield_works": [round(100000 * value) for value in works]})
        energy = energy_by_month(pid)
        places.append({"id": pid, "en": en, "ar": ar, "lat": lat, "lon": lon, "setting": setting,
                       "dew_point_too_high": config.DEW_POINT_TOO_HIGH.get(pid), "kwh_per_litre": energy})
        print(f"{pid}: {len(daily)} days, mean {daily.mean():.0%} of the brochure number, "
              f"energy {min(energy)} to {max(energy)} kWh for each litre")
    write("places.json", places)


if __name__ == "__main__":
    main()
