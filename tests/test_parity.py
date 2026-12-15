"""The Python model and the JavaScript model must give the same numbers.

Run: python tests/test_parity.py   (Node.js is necessary)
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
import awg      # noqa: E402
import planner  # noqa: E402
import psychro  # noqa: E402


def test_same_numbers():
    rng = np.random.default_rng(3)
    hours = np.column_stack([rng.uniform(2, 52, 3000), rng.uniform(2, 100, 3000)])
    daily = rng.uniform(0, 150, 500)
    table = awg.machine()
    job = {"table": {"t": awg.T_AXIS, "rh": awg.RH_AXIS, "share": table.tolist()}, "hours": hours.tolist(),
           "daily": daily.tolist(), "demand": 150, "outage": 60, "tank": 600, "starts": list(range(441))}
    run = subprocess.run(["node", os.path.join(HERE, "parity.mjs")], input=json.dumps(job),
                         capture_output=True, text=True, check=True)
    result = json.loads(run.stdout)
    assert np.allclose(result["yields"], awg.yield_fraction(table, *hours.T), atol=1e-12)
    lower = psychro.relative_humidity(hours[:, 0], psychro.dew_point(*hours.T) - 2.4)
    assert np.allclose(result["lower"], lower, atol=1e-9)
    assert np.allclose(result["tanks"], planner.tank_needed(daily, 150, 60), atol=1e-9)
    assert result["machines"] == planner.machines_needed(daily, 150, 600, 60, 1.1, 40)
    peak = 0.0  # the most litres that the machines make in one day, from a separate loop
    for start in range(441):
        level = 600.0
        for made in daily[start:start + 60]:
            level = max(0.0, level - 150)
            peak = max(peak, min(made, 600 - level))
            level = min(600.0, level + made)
    assert abs(result["peak"] - 0.5 * peak) < 1e-9
    assert result["dry"] == planner.first_dry_day(daily, 150, 60, 600).tolist()


if __name__ == "__main__":
    test_same_numbers()
    print("pass: yields, tanks, machine count and dry days are the same in Python and JavaScript")
