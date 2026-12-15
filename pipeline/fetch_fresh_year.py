"""Download 2026, the fresh test year. Run this only after the rule in config.py is fixed.

Run: python pipeline/fetch_fresh_year.py      Output: data/weather_2026/<id>.csv.gz
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config         # noqa: E402
import fetch_weather  # noqa: E402

fetch_weather.OUT_DIR = os.path.join(fetch_weather.ROOT, "data", "weather_2026")

if __name__ == "__main__":
    os.makedirs(fetch_weather.OUT_DIR, exist_ok=True)
    for pid, _en, _ar, lat, lon, _setting in config.PLACES:
        data = fetch_weather.fetch(lat, lon, *config.FRESH_YEAR)
        _path, rows, *_rest = fetch_weather.save(pid, data)
        empty = sum(value is None for value in data["hourly"]["relative_humidity_2m"])
        print(f"{pid}: {rows} hours, {empty} empty")
        time.sleep(5)
