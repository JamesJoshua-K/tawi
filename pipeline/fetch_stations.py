"""Download observed weather reports for the check stations.

Source: NOAA Global Hourly (ISD), public storage bucket. No account is necessary.
Output: data/stations/<name>.csv.gz with the columns time_utc, t_c, dew_c.
Only values that NOAA did not mark as suspect or wrong are kept.

Run:  python pipeline/fetch_stations.py
"""
import csv
import gzip
import io
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "stations")
BUCKET = "https://noaa-global-hourly-pds.s3.amazonaws.com"
BAD_FLAGS = {"2", "3", "6", "7"}  # NOAA quality codes: suspect or erroneous


def value(field):
    """'+0253,1' gives 25.3. A missing or suspect value gives None."""
    number, _, flag = (field or "").partition(",")
    if not number or number.lstrip("+-") == "9999" or flag in BAD_FLAGS:
        return None
    return int(number) / 10.0


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for sid, short, name, _lat, _lon, y1, y2 in config.STATIONS:
        rows = {}
        per_year = {}
        for year in range(y1, y2 + 1):
            request = urllib.request.Request(f"{BUCKET}/{year}/{sid}.csv",
                                             headers={"User-Agent": "backup-water-planner"})
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    text = response.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    per_year[year] = "no file"
                    continue
                raise
            count = 0
            for row in csv.DictReader(io.StringIO(text)):
                t_c, dew_c = value(row.get("TMP")), value(row.get("DEW"))
                if t_c is None or dew_c is None or dew_c > t_c + 0.5:
                    continue
                rows[row["DATE"]] = (t_c, dew_c)
                count += 1
            per_year[year] = count
        with gzip.open(os.path.join(OUT_DIR, short + ".csv.gz"), "wt", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["time_utc", "t_c", "dew_c"])
            for stamp in sorted(rows):
                writer.writerow([stamp, *rows[stamp]])
        print(f"{name}: {len(rows)} reports  {per_year}")


if __name__ == "__main__":
    main()
