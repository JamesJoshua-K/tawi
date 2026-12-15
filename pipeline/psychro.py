"""Moist-air formulas. Standard library and numpy only.

Saturation vapour pressure: Magnus form with the coefficients of Alduchov and Eskridge (1996).
All temperatures are in degrees C and all pressures are in hPa.
"""
import numpy as np


def saturation_pressure(t_c):
    """Saturation vapour pressure over liquid water, hPa."""
    t_c = np.asarray(t_c, dtype=float)
    return 6.1094 * np.exp(17.625 * t_c / (t_c + 243.04))


def vapour_pressure(t_c, rh_pct):
    return saturation_pressure(t_c) * np.asarray(rh_pct, dtype=float) / 100.0


def dew_point(t_c, rh_pct):
    """Dew point, degrees C."""
    e = np.maximum(vapour_pressure(t_c, rh_pct), 1e-6)
    x = np.log(e / 6.1094)
    return 243.04 * x / (17.625 - x)


def relative_humidity(t_c, dew_c):
    """Relative humidity in percent, from temperature and dew point."""
    return 100.0 * saturation_pressure(dew_c) / saturation_pressure(t_c)


def absolute_humidity(t_c, rh_pct):
    """Grams of water vapour in one cubic metre of air."""
    return 216.68 * vapour_pressure(t_c, rh_pct) / (np.asarray(t_c, dtype=float) + 273.15)
