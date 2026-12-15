"""Check the reanalysis weather against observed station reports.

The planner uses reanalysis (modelled) weather. This script shows how wrong it is
at 3 stations: 2 on the Al Dhafra coast, and Al Ain (inland, outside the region). Each station report is matched to the nearest hour.

Run:     python pipeline/check_weather.py
Output:  proof/weather_check.json
"""
import csv
import gzip
import json
import os
import sys
from datetime import datetime, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config   # noqa: E402
import psychro  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UAE_OFFSET = timedelta(hours=4)


def read_model(short):
    table = {}
    with gzip.open(os.path.join(ROOT, "data", "weather", f"station_{short}.csv.gz"), "rt", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["t_c"] and row["rh_pct"]:
                table[row["time"]] = (float(row["t_c"]), float(row["rh_pct"]))
    return table


def read_station(short):
    with gzip.open(os.path.join(ROOT, "data", "stations", f"{short}.csv.gz"), "rt", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            local = datetime.fromisoformat(row["time_utc"]) + UAE_OFFSET
            hour = (local + timedelta(minutes=30)).replace(minute=0, second=0)
            yield hour.strftime("%Y-%m-%dT%H:00"), float(row["t_c"]), float(row["dew_c"])


def score(model, seen):
    error = model - seen
    return {
        "mean_observed": round(float(seen.mean()), 2),
        "mean_model": round(float(model.mean()), 2),
        "bias": round(float(error.mean()), 2),
        "mean_abs_error": round(float(np.abs(error).mean()), 2),
        "correlation": round(float(np.corrcoef(model, seen)[0, 1]), 3),
    }


def main():
    result = {}
    for _sid, short, name, *_rest in config.STATIONS:
        model = read_model(short)
        pairs = [(*model[stamp], t_c, dew_c) for stamp, t_c, dew_c in read_station(short) if stamp in model]
        if len(pairs) < 100:
            result[short] = {"name": name, "pairs": len(pairs), "note": "too few reports to score"}
            continue
        mt, mrh, st, sd = np.array(pairs).T
        result[short] = {
            "name": name,
            "pairs": len(pairs),
            "temperature_c": score(mt, st),
            "dew_point_c": score(psychro.dew_point(mt, mrh), sd),
            "water_in_air_g_m3": score(psychro.absolute_humidity(mt, mrh),
                                       psychro.absolute_humidity(st, psychro.relative_humidity(st, sd))),
        }
    os.makedirs(os.path.join(ROOT, "proof"), exist_ok=True)
    with open(os.path.join(ROOT, "proof", "weather_check.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
