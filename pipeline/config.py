"""Fixed settings for the whole project.

Every number that can change a result is in this file.
The backtest rule is in section 4, with the changes that we made to it.
"""

# ---------------------------------------------------------------------------
# 1. Places: 8 towns of the Al Dhafra region (4 inland, 4 on the coast).
#    Coordinates: Open-Meteo geocoding API (GeoNames), except where noted.
# ---------------------------------------------------------------------------
PLACES = [
    # id, English name, Arabic name, latitude, longitude, setting
    ("liwa", "Liwa (Mezaira'a)", "ليوا (مزيرعة)", 23.14355, 53.78810, "inland"),
    ("hameem", "Hameem", "حميم", 22.95805, 54.29721, "inland"),
    ("madinat_zayed", "Madinat Zayed", "مدينة زايد", 23.69990, 53.74756, "inland"),
    ("ghayathi", "Ghayathi", "غياثي", 23.84250, 52.81000, "inland"),
    ("mirfa", "Al Mirfa", "المرفأ", 24.09911, 53.49077, "coast"),
    ("ruwais", "Al Ruwais", "الرويس", 24.11028, 52.73056, "coast"),
    # Al Sila: town centre, between the harbour and the customs point (approximate).
    ("sila", "Al Sila", "السلع", 24.07000, 51.77000, "coast"),
    # Delma Island: position of the former airport weather station (OMDL).
    ("delma", "Delma Island", "جزيرة دلما", 24.47000, 52.32000, "coast"),
]

# ---------------------------------------------------------------------------
# 2. Weather data
# ---------------------------------------------------------------------------
# Hourly reanalysis from the Open-Meteo archive API (no account, CC BY 4.0).
# "era5_seamless" is ERA5-Land (about 9 km) with ERA5 (about 25 km) as fill.
# One model for all years, so the design years and the test years are comparable.
WEATHER_MODEL = "era5_seamless"
WEATHER_START = "2008-01-01"
WEATHER_END = "2025-12-31"
WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "surface_pressure"]
TIMEZONE = "Asia/Dubai"

# Weather stations with observed reports.
# No inland station in Al Dhafra has enough public reports (Medina Zayed has 2, Buhasa has 6).
# Al Ain is the nearest inland station with a long record. It is outside the region.
# Source: NOAA Global Hourly (ISD), public bucket noaa-global-hourly-pds.
# Used only to check the reanalysis. The planner does not use them.
STATIONS = [
    # NOAA id, short name, name, latitude, longitude, first year, last year
    ("41218099999", "al_ain", "Al Ain (inland, outside Al Dhafra)", 24.262, 55.609, 2010, 2020),
    ("41216199999", "al_hamra", "Al Hamra (west coast)", 24.074, 52.464, 2008, 2020),
    ("41216399999", "delma", "Delma Island", 24.510, 52.335, 2008, 2025),
]

# The weather model is too humid on Delma Island (it sees the sea, not the island).
# Dew point error in degrees C for each month, January to December, measured against the
# Delma station with the design years only (see proof/weather_check.json for all years).
# We subtract it. We never raise the humidity, so a correction can only make a plan safer.
DEW_POINT_TOO_HIGH = {
    "delma": [2.4, 2.1, 2.0, 3.0, 4.8, 4.7, 2.7, 0.7, 0.9, 1.1, 1.0, 1.3],
}

# ---------------------------------------------------------------------------
# 3. Years
# ---------------------------------------------------------------------------
# A plan is designed with the design years only.
# The test years are held back and are used one time, in the backtest.
DESIGN_YEARS = (2010, 2019)   # inclusive
TEST_YEARS = (2020, 2025)     # inclusive

# ---------------------------------------------------------------------------
# 4. Planning rule and backtest rule
# ---------------------------------------------------------------------------
# Example site for the backtest.
PEOPLE = 50
LITRES_PER_PERSON_DAY = 3.0      # drinking water only; see docs/SOURCES.md
RATED_LITRES_DAY = 150.0         # brochure number of one machine, at 30 C and 80% humidity

# An outage can start on any day. The tank is full on the first day. The site uses the water of
# one day in the morning. The water that the machines make that day is ready on the next day.
#
# RULE 1 (withdrawn on 14 Dec 2026). One machine, and the tool selected the tank. We ran it one time
# on 2020-2025. It ran dry in 0% of the tests, but only because the tank was almost as large as a
# tank with no machine. The machine did no useful work, so the result had no value.
#
# RULE 2 (this rule). Nobody knows how long an outage will be. So the tank is the same for every plan,
# and the plans differ only in the number of machines. We selected rule 2 with the design years.
TANK_DAYS = (7, 3)               # main case: 7 days of demand. Second case: 3 days.
OUTAGE_DAYS = 60                 # a long outage, as a stand-in for "no known end"
SAFETY_MARGIN = 1.10             # the plan must also work with a tank that is smaller by this factor
MAX_MACHINES = 40                # times the brochure plan (1 machine here). Above this, the tank is too small
#
# Brochure plan: machines = demand / brochure number, rounded up.
# Monthly plan:  machines = demand / yield of the worst month (mean of the design years), rounded up.
#                This is the method of calculators that use monthly averages.
# Tawi plan:     the smallest number of machines that never ran dry for any start day in the design years.
#
# Score: the share of start days when the site runs dry in the 60 days, and the day when it occurs.
# Periods for the score:
#   "later"  2020-2025. Rule 1 was tried on these years, rule 2 was not selected with them.
#   "fresh"  2026. Downloaded only after rule 2 was written. This is the cleanest test.
FRESH_YEAR = ("2026-01-01", "2026-11-30")
REAL_MACHINE = ("low", "mean", "high")   # the plan uses the mean table; the real machine can differ
#
# ADDED AFTER THE TEST (14 Dec 2026, after an independent audit). The five tables have no data below 20%
# humidity. Rule 2 assumes zero output at 10% ("stops"). An older table of the maker shows some output there.
# So we now also calculate each plan with that output ("works", see awg.py) and show both numbers.
# Rule 2 and its numbers did not change.
DRY_AIR = ("stops", "works")
#
# What the backtest can show: if a plan made from past weather also works in later weather.
# What it cannot show: the yield of a real machine at the site. No such data were available to us.
