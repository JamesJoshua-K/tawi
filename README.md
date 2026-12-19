# Tawi (طوي)

> **Judges:** start with [JUDGES.md](JUDGES.md). Live tool: https://jamesjoshua-k.github.io/tawi/

**In Liwa, a water-from-air machine makes about a third of its rated output. Tawi shows how many machines, or how large a tank, keeps a site supplied when the normal water stops.**

Tatweer Hackathon Edition 2, Track 1: Environment. Idea: "Make backup water available when normal supply is at risk."

In July 2011, most of Ghayathi had no water for two days ([The National](https://thenationalnews.com/uae/water-disruption-problem-in-al-gharbia-repaired-1.460704)).
A machine that makes drinking water from air is one possible backup for a farm, a camp, a school or a clinic.
But its rated output is for warm and humid air (30 °C and 80% humidity). Desert air is dry, so the machine makes much less.

Tawi is a free web tool in English and Arabic. You select your town, the number of people and the size of your water tank.
Tawi tells you how many machines keep your site supplied when nobody knows how long the outage will be.

## Result

Example: 50 people, 3 litres per person per day, a 7-day tank (1,050 litres), machines of 150 litres per day.
Each plan was made with the weather of 2010 to 2019. Then we tried it on each possible 60-day outage in January to November 2026. We downloaded 2026 only after we fixed the rule.

| Town | Calculated yield (share of rated output) | Plan from rated output: machines | ran dry in 2026 | Tawi plan: machines | ran dry in 2026 |
|---|---|---|---|---|---|
| Liwa | 31% | 1 | 100%, usually on day 10 | 6 to 9 | 0% |
| Hameem | 30% | 1 | 100%, usually on day 10 | 7 to 10 | 0% |
| Madinat Zayed | 40% | 1 | 100%, usually on day 11 | 4 to 5 | 0% |
| Ghayathi | 41% | 1 | 100%, usually on day 12 | 5 | 0% |
| Al Mirfa | 54% | 1 | 100%, usually on day 14 | 3 | 0% |
| Al Ruwais | 53% | 1 | 100%, usually on day 14 | 3 | 0% |
| Al Sila | 56% | 1 | 100%, usually on day 16 | 4 | 0% |
| Delma Island | 60% | 1 | 100%, usually on day 15 | 3 | 0% |

**Why a range?** The machine tables have no data for air below 20% humidity, and 21% of the hours in Liwa are drier than that.
If the machine stops in this air, Liwa needs 9. If it works as an older table of the maker shows, Liwa needs 6. So the first question to a seller is: "What is the output below 20% humidity?"

**The range can be wider.** The maker's 5 tables for similar machines also differ. With the lowest of the 5 tables, Liwa needs 12 machines with a 7-day tank, not 9. The tool does not show this spread yet.

**A tank can be the better answer.** For an outage with a known end of a few days, a larger tank is usually simpler and cheaper than machines. Tawi shows the tank-only answer for every site.

**A fair comparison.** A plan from monthly averages is much better than the brochure. With this 7-day tank it also never ran dry in 2026.
In 2020 to 2025 it failed only in Liwa and Hameem, in 10% of the outages or fewer. With a 3-day tank it failed in 20% to 31% of the outages at the 4 inland towns.
A very large tank is also a good answer: for 60 days, 50 people need 9,000 litres and no machine. Machines help when nobody knows how long the outage will be.

**The main limit.** The yield is calculated from published machine tables and weather data. Nobody measured a machine at these sites for this project.

All results and limits are in [docs/PROOF.md](docs/PROOF.md).

## What it protects

- **People** at remote sites, when the desalinated supply stops.
- **Groundwater.** In Abu Dhabi emirate, 79% of the groundwater reserve is highly saline and 18% is brackish ([EAD, 2021](https://www.ead.gov.ae/en/Media-Centre/News/022021-Groundwater-Feature)). Water from air takes nothing from it.

## How it works

1. **Weather.** Hourly temperature and humidity for 8 towns, 2010 to 2025 (Copernicus ERA5 through Open-Meteo).
2. **Machine.** The mean of 5 output tables that a machine maker published from climate chamber tests, with two cases for very dry air.
3. **Outage.** Tawi starts a 60-day outage on each day of the 16 years and follows the water in the tank.
4. **Answer.** The smallest number of machines that never ran dry, with a 10% safety margin on the tank, for each of the two cases.

The website also shows the next 7 days from the weather forecast. It runs in the browser, needs no account and stores no personal data.

## Run it

```bash
cd site && python -m http.server 8765      # then open http://127.0.0.1:8765
```

Check the results in about 1 minute (Python 3 with numpy and pandas, and Node.js):

```bash
pip install -r requirements.txt
python check.py
```

Make the results again from the weather data:

```bash
python pipeline/check_weather.py
python pipeline/check_machine.py
python pipeline/backtest.py
python pipeline/build_site_data.py
```

## Documents

- [video/tawi-demo.mp4](video/tawi-demo.mp4): the demo video with voice, 2 minutes 2 seconds ([how it was made](video/README.md))
- [deck/tawi-pitch-deck.pdf](deck/tawi-pitch-deck.pdf): the pitch deck, 8 slides
- [docs/PROOF.md](docs/PROOF.md): the tests, the results and the limits
- [docs/EXISTING.md](docs/EXISTING.md): what already exists and what Tawi adds
- [docs/SOURCES.md](docs/SOURCES.md): the source of each fact
- [docs/AI_TOOLS.md](docs/AI_TOOLS.md): the AI tools that we used

## License

Code: MIT. Video and pitch deck: CC BY-SA 4.0, with photos from Wikimedia Commons ([credits](video/README.md#licences)). Font: Rubik, SIL Open Font License 1.1. Weather data: Copernicus Climate Change Service through Open-Meteo, CC BY 4.0.
