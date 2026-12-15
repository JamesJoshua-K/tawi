"""Check the machine table against data that it did not use.

Run:     python pipeline/check_machine.py
Output:  proof/machine_check.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import awg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def compare(predicted, seen):
    rows = np.array(awg.RH_AXIS)
    use = (seen > 0)
    error = np.where(use, predicted - seen, np.nan)
    dry = error[(rows >= 20) & (rows <= 50)]
    return {"cells": int(use.sum()), "mean_error": round(float(np.nanmean(error)), 3),
            "mean_abs_error": round(float(np.nanmean(np.abs(error))), 3),
            "mean_error_dry_air": round(float(np.nanmean(dry)), 3)}


def electricity_check():
    """kWh for each litre: our table against 10 days of measurements in Dubai, December 2017."""
    wide = pd.read_csv(os.path.join(ROOT, "data", "machines", "energy_2023_n500.csv"), index_col=0)
    wide.columns = [int(c) for c in wide.columns]
    table = wide.reindex(index=awg.RH_AXIS, columns=awg.T_AXIS).fillna(wide.max().max()).to_numpy()
    days = pd.read_csv(os.path.join(ROOT, "data", "machines", "dubai_2017_measured.csv"))
    ours = awg.yield_fraction(table, days.t_c.to_numpy(), days.rh_pct.to_numpy())
    measured, expected = days.kwh.sum() / days.litres.sum(), (ours * days.litres).sum() / days.litres.sum()
    return {"measured_kwh_per_litre": round(float(measured), 3), "our_table": round(float(expected), 3),
            "measured_divided_by_ours": round(float(measured / expected), 2)}


def main():
    result = {"unit": "share of the litres at 30 C and 80% humidity", "each_table_predicted_by_the_other_4": {}}
    for held in awg.TABLES:
        others = awg.machine(names=[name for name in awg.TABLES if name != held])
        result["each_table_predicted_by_the_other_4"][held] = compare(others, awg.share_table(held))
    mean = awg.machine()
    result["genaq_2021_n500_older_table"] = compare(mean, awg.share_table("genaq_2021_n500"))
    standard = {kind: round(float(awg.yield_fraction(awg.machine(kind), 26.7, 60)), 3) for kind in ("low", "mean", "high")}
    result["watergen_at_26.7C_60pct"] = {"our_table": standard, "GEN-M Pro (550 of 1000)": 0.55, "GEN-L (3600 of 6000)": 0.6}
    result["electricity_dubai_2017"] = electricity_check()
    with open(os.path.join(ROOT, "proof", "machine_check.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1)
    print(json.dumps(result, indent=1))
    print("mean table (rows: humidity, columns:", awg.T_AXIS, ")")
    for rh, row in zip(awg.RH_AXIS, mean):
        print(f"{rh:4d}", " ".join(f"{v:5.2f}" for v in row))


if __name__ == "__main__":
    main()
