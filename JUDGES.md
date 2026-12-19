# Tawi (طوي): proof for the judges

**In Liwa, a water-from-air machine makes about a third of its rated output. Tawi shows how many machines, or how large a tank, keeps a site supplied when the normal water stops.**

- Live tool: https://jamesjoshua-k.github.io/tawi/
- Repository: https://github.com/JamesJoshua-K/tawi
- Track 1: Environment. Brief idea: "Make backup water available when normal supply is at risk."

## Try it in 2 minutes

1. Open the live tool on a phone or a laptop.
2. Keep the defaults: Liwa (Mezaira'a), 50 people, a 7-day tank.
3. Read the answer: "6 to 9 machines, not 1". The line below explains why there are two numbers.
4. The outage plays by itself. Press "Pause" or move the day slider. Two tanks drain day by day in the hardest outage, which starts on 19 February 2010. The tank of the plan from the rated output runs dry on day 8. The Tawi tank does not.
5. Change the town to Al Mirfa on the coast. The answer falls to 3, because coastal air is more humid.
6. Type your own tank size in litres or UK gallons. Tawi picks the matching number of days.
7. Press "العربية". The whole tool works in Arabic, right to left.
8. Scroll down: the year chart, the table "A larger tank needs fewer machines", and the next 7 days from the live weather forecast.

## The problem

- A water-from-air machine is one possible backup for a remote farm, camp, school or clinic in Al Dhafra.
- Its rated output is measured in warm, humid air: 30 °C and 80% humidity.
- Liwa air is much drier. The median humidity is 38%. About 1 hour in 5 is below 20%.
- In our calculation, one machine rated for 50 people serves about 15 people in Liwa on average.
- A buyer who trusts the rated output buys 1 machine for 50 people. In our test, that tank ran dry in every 60-day outage, usually on day 10.
- Long outages are rare. Our sources show a 2-day outage in Ghayathi in July 2011. We use 60 days as the case with no known end. For a short outage with a known end, a larger tank is usually the better answer, and Tawi shows it.

## How it works

```mermaid
flowchart LR
  A[ERA5 hourly weather<br/>8 towns, 2010-2025<br/>data/weather/*.csv.gz] --> C
  B[Published machine tables<br/>5 tables, output by<br/>temperature and humidity<br/>data/machines/*.csv] --> C
  C[pipeline/awg.py<br/>hourly yield as a share<br/>of the rated output] --> D[Daily yield per town<br/>2 cases for air below<br/>20% humidity]
  D --> E[pipeline/planner.py<br/>60-day outage from every<br/>start day, tank level each day]
  E --> F[Smallest number of machines<br/>that never ran dry<br/>with a 10% tank margin]
  D --> G[pipeline/build_site_data.py<br/>site/data/yield_*.json]
  G --> H[Website in the browser<br/>site/js/model.js does<br/>the same tank replay]
  I[User inputs: town, people,<br/>tank, litres, rating] --> H
  J[Open-Meteo forecast<br/>next 7 days, live] --> H
  K[2020-2025 and 2026 weather,<br/>not used to build the plan] --> L[pipeline/backtest.py<br/>test on unseen weather]
  F --> L
```

**The data:**

| Data | File | Source |
|---|---|---|
| Hourly temperature and humidity, 8 towns, 2010 to 2025 | `data/weather/*.csv.gz` | Copernicus ERA5 through Open-Meteo |
| The same for 2026, kept apart for the test | `data/weather_2026/*.csv.gz` | Copernicus ERA5 through Open-Meteo |
| 3 weather stations to check ERA5 | `data/stations/*.csv.gz` | NOAA Global Hourly (ISD) |
| Machine output tables | `data/machines/genaq_*.csv` | Published tables of one machine maker (climate chamber tests) |
| A measured machine in Dubai, 2017 | `data/machines/dubai_2017_measured.csv` | Published field study |
| Daily yield per town for the website | `site/data/yield_*.json` | Made by `pipeline/build_site_data.py` |

The website stores no personal data. It needs no account. It sends nothing to a server except the request for the 7-day forecast.

## Technical notes

| File | What it does |
|---|---|
| `pipeline/awg.py` | Turns temperature and humidity into the share of the rated output, hour by hour. Holds the 2 cases for very dry air. |
| `pipeline/planner.py` | Replays a 60-day outage from each start day. Finds the smallest number of machines that never runs dry. |
| `pipeline/backtest.py` | Builds the plan on 2010 to 2019. Tests it on every start day in 2020 to 2025 and in 2026. Writes `proof/backtest.json`. |
| `pipeline/check_weather.py`, `check_machine.py` | Check ERA5 against stations, and each machine table against the other 4. |
| `site/js/model.js` | The same tank replay in JavaScript, so the website gives the same answers as Python. |
| `site/js/app.js`, `charts.js`, `i18n.js` | The page, the charts, and the English and Arabic texts. |
| `tests/` | Unit tests of the planner, Python-JavaScript parity, and the website answers for all towns and tanks. |
| `check.py` | Runs all tests and compares the published tables with `proof/backtest.json`. |

**Run the tool:** `cd site && python -m http.server 8765`, then open http://127.0.0.1:8765. No build step.

**Check everything in about 1 minute** (Python 3 with numpy and pandas, and Node.js):

```bash
pip install -r requirements.txt
python check.py
```

Expected output: 7 tests pass, then 3 lines that start with "pass".

**Make the results again from the raw data:** see "Run it" in [README.md](README.md).

## What is new

1. **A tank replay on 16 years of hourly local weather, not one average.** A seller's sizing uses the rated output or a monthly mean. Tawi follows the tank through every possible 60-day outage, so a run of dry days shows. See `machines_needed` in `pipeline/planner.py` and `site/js/model.js`.
2. **The dry-air gap is shown, not hidden.** The machine tables stop at 20% humidity. Tawi gives two numbers, one for each case, and says which question to ask the seller. See `pipeline/awg.py`.
3. **Tank or machines, in one answer.** The table "A larger tank needs fewer machines" shows every mix that keeps the site supplied. The tool also says how long the tank alone lasts.
4. **A test on weather that the plan never saw.** The plan was built on 2010 to 2019. It was tested on 2020 to 2025, and on 2026, which was kept apart until the end. See `proof/backtest.json` and [docs/PROOF.md](docs/PROOF.md).
5. **The website and the science give the same numbers.** `tests/test_parity.py` and `tests/test_site_answers.py` check this for all towns and tanks.

What already exists, and what Tawi adds, is in [docs/EXISTING.md](docs/EXISTING.md).

## What is real and what is not

| Real and live | Simulated or not done yet |
|---|---|
| The website, live on GitHub Pages, in English and Arabic | No machine was measured at an Al Dhafra site. The yield comes from published tables and weather data. |
| Hourly weather data, 2010 to 2026, from ERA5 | The 60-day outage is a scenario. Our sources show only short outages in the region. |
| The 7-day forecast on the website, from Open-Meteo | No table gives the output below 20% humidity. This is why the answer is a range. |
| The published machine tables | The 5 tables differ. With the lowest table, Liwa needs 12 machines with a 7-day tank. The tool shows 6 to 9, from the mean table. |
| 2 real user tests on 15 December 2026 (below) | The testers were Abu Dhabi residents, not managers of a remote site. |
| The 2 changes that we made after the tests (commit `aff0d4f`) | No partner. No buyer has used the answer yet. |
| | A native Arabic speaker has not checked the Arabic text. |
| | The video was made on 14 December. It uses our older headline, "The brochure says 1 machine. Liwa needs 6 to 9." The tool, the deck and this file use the newer wording. |

## User tests

The details are in [proof/user_tests.csv](proof/user_tests.csv).

| Tester | Where they stopped | Their words | What we changed |
|---|---|---|---|
| Villa resident, Abu Dhabi | The tank field. They knew their rooftop tank only in gallons. | "I know our tank is in gallons, not litres, so I had to stop and look up the conversion." | A tank size field in litres or UK gallons |
| University student, Abu Dhabi | The result. Two numbers looked like an error. | "I did not get why it gave two numbers instead of one until you explained the dry air." | A one-line note under the result that explains the range |

## Limits and next steps

- Measure one real machine in Liwa for a few weeks, mainly in air below 20% humidity. This one test would close the range.
- Show the spread between the machine tables in the tool, not only in this file.
- Add the cost and the energy of each option: a tank, a water truck, machines. The tool already shows the energy in kWh.
- Test with the manager of a real farm, camp or school in Al Dhafra.
- Let a native speaker check the Arabic.
