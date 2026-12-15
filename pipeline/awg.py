"""Yield of a refrigeration water-from-air machine (AWG), from published output tables.

Each table gives the litres per day by temperature and humidity (data/machines/README.md).
We divide each table by its own litres at 30 C and 80% humidity, the rating condition of the maker.
The result is a share: 1.0 is the brochure number. Then we take the mean of the 5 tables.

Between the cells: linear interpolation.
Empty cells (cold and dry air): zero.
Below 20% humidity the five tables have no data, so we use two cases:
  "stops"  the share falls in a straight line to zero at 10% humidity. This is the cautious case.
  "works"  at 10% humidity, the share is the value at 20% multiplied by the ratio of these two rows in the
           2021 table of the same maker, which has a row for 10%.
Above 45 C: the value at 45 C. Below 10 C: zero.
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = ["genaq_2023_s50", "genaq_2023_s200", "genaq_2023_n500", "genaq_2023_n4500", "genaq_2023_c5000"]
T_AXIS = [10, 15, 20, 25, 30, 35, 40, 45]
RH_AXIS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


def share_table(name):
    """One published table as shares. Rows: RH_AXIS. Columns: T_AXIS."""
    wide = pd.read_csv(os.path.join(ROOT, "data", "machines", name + ".csv"), index_col=0)
    wide.columns = [int(c) for c in wide.columns]
    shares = (wide / wide.loc[80, 30]).reindex(index=RH_AXIS, columns=T_AXIS).fillna(0.0)
    shares.loc[10] = 0.0
    return shares.to_numpy()


def dry_air_ratio():
    """Output at 10% humidity divided by the output at 20%, for each temperature, from the 2021 table."""
    wide = pd.read_csv(os.path.join(ROOT, "data", "machines", "genaq_2021_n500.csv"), index_col=0)
    wide.columns = [int(c) for c in wide.columns]
    rows = wide.reindex(columns=T_AXIS).fillna(0.0)
    return np.divide(rows.loc[10], rows.loc[20], out=np.zeros(len(T_AXIS)), where=rows.loc[20].to_numpy() > 0)


def machine(kind="mean", names=None, dry_air="stops"):
    """The table that the planner uses. `low` and `high` are the extremes of the 5 tables."""
    stack = np.stack([share_table(name) for name in (names or TABLES)])
    table = {"mean": stack.mean, "low": stack.min, "high": stack.max}[kind](axis=0)
    if dry_air == "works":
        table[0] = table[1] * np.asarray(dry_air_ratio())
    return table


def yield_fraction(table, t_c, rh_pct):
    """Yield as a share of the brochure number at 30 C and 80%, for each hour."""
    t_c, rh_pct = np.broadcast_arrays(np.asarray(t_c, dtype=float), np.asarray(rh_pct, dtype=float))
    t_axis, rh_axis = np.array(T_AXIS, dtype=float), np.array(RH_AXIS, dtype=float)
    t = np.clip(t_c, t_axis[0], t_axis[-1])
    rh = np.clip(rh_pct, rh_axis[0], rh_axis[-1])
    i = np.clip(np.searchsorted(t_axis, t, side="right") - 1, 0, len(t_axis) - 2)
    j = np.clip(np.searchsorted(rh_axis, rh, side="right") - 1, 0, len(rh_axis) - 2)
    a = (t - t_axis[i]) / (t_axis[i + 1] - t_axis[i])
    b = (rh - rh_axis[j]) / (rh_axis[j + 1] - rh_axis[j])
    value = ((1 - a) * (1 - b) * table[j, i] + a * (1 - b) * table[j, i + 1]
             + (1 - a) * b * table[j + 1, i] + a * b * table[j + 1, i + 1])
    return np.where(t_c < t_axis[0], 0.0, value)
