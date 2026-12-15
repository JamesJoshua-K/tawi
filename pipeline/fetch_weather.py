"""Download hourly weather for each place and each check station.

Source: Open-Meteo archive API (ERA5 / ERA5-Land reanalysis). No account is necessary.
Output: data/weather/<id>.csv.gz with the columns time, t_c, rh_pct, p_hpa.

Run:  python pipeline/fetch_weather.py
The script does not download a file that is already there.
"""
import csv
import gzip
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "weather")
API = "https://archive-api.open-meteo.com/v1/archive"


def fetch(lat, lon, start, end, model=config.WEATHER_MODEL):
    query = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "hourly": ",".join(config.WEATHER_VARS),
        "models": model,
        "timezone": config.TIMEZONE,
    })
    request = urllib.request.Request(API + "?" + query, headers={"User-Agent": "backup-water-planner"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.load(response)
        except Exception as error:  # network error or rate limit
            wait = 20 * (attempt + 1)
            print(f"  retry in {wait} s ({error})")
            time.sleep(wait)
    raise RuntimeError("download failed")


def save(name, data):
    hourly = data["hourly"]
    path = os.path.join(OUT_DIR, name + ".csv.gz")
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time", "t_c", "rh_pct", "p_hpa"])
        for row in zip(hourly["time"], hourly["temperature_2m"],
                       hourly["relative_humidity_2m"], hourly["surface_pressure"]):
            writer.writerow(["" if value is None else value for value in row])
    return path, len(hourly["time"]), data.get("latitude"), data.get("longitude"), data.get("elevation")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    jobs = [(pid, lat, lon, config.WEATHER_START, config.WEATHER_END)
            for pid, _en, _ar, lat, lon, _setting in config.PLACES]
    jobs += [("station_" + short, lat, lon, f"{y1}-01-01", f"{y2}-12-31")
             for _sid, short, _name, lat, lon, y1, y2 in config.STATIONS]
    grid = {}
    for name, lat, lon, start, end in jobs:
        path = os.path.join(OUT_DIR, name + ".csv.gz")
        if os.path.exists(path):
            print(f"{name}: already there")
            continue
        print(f"{name}: download {start} to {end}")
        data = fetch(lat, lon, start, end)
        _path, rows, glat, glon, elev = save(name, data)
        grid[name] = {"asked": [lat, lon], "grid": [glat, glon], "elevation_m": elev, "hours": rows}
        print(f"  {rows} hours, grid point {glat}, {glon}, elevation {elev} m")
        time.sleep(8)  # stay well under the free rate limit
    if grid:
        meta_path = os.path.join(OUT_DIR, "grid_points.json")
        old = {}
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as handle:
                old = json.load(handle)
        old.update(grid)
        with open(meta_path, "w", encoding="utf-8") as handle:
            json.dump(old, handle, indent=1)


if __name__ == "__main__":
    main()
