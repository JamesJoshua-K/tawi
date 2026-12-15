"""Size a backup for a water outage: how many machines, for a given tank.

Input: the litres that ONE machine makes on each day (an array), the demand for each day,
and the length of the outage. No cost assumption is necessary.

Rule for each day of the outage:
  1. The site takes the demand of the day from the tank. If the tank holds less, the site runs dry.
  2. The machines make water. The water goes into the tank, up to the size of the tank.
"""
import math

import numpy as np


def tank_needed(daily_litres, demand, outage_days):
    """Smallest tank (litres) that covers an outage, for each possible start day.

    daily_litres: litres made on each day by ALL machines together.
    Returns one value for each start day that has a full outage after it.
    """
    made = np.asarray(daily_litres, dtype=float)
    starts = len(made) - outage_days + 1
    if starts < 1:
        raise ValueError("the period is shorter than the outage")
    gap = np.zeros(starts)      # litres missing from a full tank, in the morning
    need = np.full(starts, float(demand))
    for day in range(outage_days):
        need = np.maximum(need, gap + demand)
        gap = np.maximum(0.0, gap + demand - made[day:day + starts])
    return need


def runs_dry(daily_litres, demand, outage_days, tank):
    """True for each start day when this tank is too small."""
    return tank_needed(daily_litres, demand, outage_days) > tank + 1e-9


def simulate(daily_litres, demand, tank):
    """Plain day-by-day simulation of one outage. Returns the first dry day, or None."""
    level = float(tank)
    for day, made in enumerate(daily_litres):
        if level + 1e-9 < demand:
            return day
        level = min(float(tank), level - demand + made)
    return None


def brochure_machines(demand, rated_litres):
    return max(1, math.ceil(demand / rated_litres - 1e-9))


def machines_needed(one_machine, demand, tank, outage_days, margin=1.0, most=40):
    """Smallest number of machines that keeps water in the tank for every start day, or None."""
    made = np.asarray(one_machine, dtype=float)
    for machines in range(most + 1):
        if tank_needed(made * machines, demand, outage_days).max() * margin <= tank + 1e-9:
            return machines
    return None


def first_dry_day(daily_litres, demand, outage_days, tank):
    """For each start day: the day of the outage (1, 2, ...) when the site runs dry, or 0 for never."""
    made = np.asarray(daily_litres, dtype=float)
    starts = len(made) - outage_days + 1
    level = np.full(starts, float(tank))
    result = np.zeros(starts, dtype=int)
    for day in range(outage_days):
        dry = (level + 1e-9 < demand) & (result == 0)
        result[dry] = day + 1
        level = np.minimum(tank, np.maximum(0.0, level - demand) + made[day:day + starts])
    return result
