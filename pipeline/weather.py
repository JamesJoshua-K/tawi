"""Read the hourly weather of a place, with the Delma correction from config.py."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config   # noqa: E402
import psychro  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def correct(place, month, t_c, rh_pct):
    """Lower the humidity where the weather model is known to be too humid."""
    shift = config.DEW_POINT_TOO_HIGH.get(place)
    if shift is None:
        return np.asarray(rh_pct, dtype=float)
    dew = psychro.dew_point(t_c, rh_pct) - np.asarray(shift)[np.asarray(month) - 1]
    return psychro.relative_humidity(t_c, dew)


def load(place, years=None, folder="weather"):
    """Hourly table with the columns time, t_c, rh_pct, p_hpa. `years` is (first, last), inclusive."""
    table = pd.read_csv(os.path.join(ROOT, "data", folder, place + ".csv.gz"), parse_dates=["time"])
    if years:
        table = table[table.time.dt.year.between(*years)]
    table = table.dropna().reset_index(drop=True)
    table["rh_pct"] = correct(place, table.time.dt.month.to_numpy(), table.t_c.to_numpy(), table.rh_pct.to_numpy())
    return table
