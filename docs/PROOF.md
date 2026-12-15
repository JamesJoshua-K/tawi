# Proof

All numbers come from the scripts in `pipeline/`. The output files are in `proof/`.

## 1. Does the plan work in years that it did not see?

Site: 50 people, 150 litres per day. Outage: 60 days, as a stand-in for "no known end". An outage starts on each possible day.
All plans have the same tank. Only the number of machines is different.

- **Brochure plan:** the demand divided by the brochure number.
- **Monthly plan:** the demand divided by the yield of the worst month. Calculators that use monthly averages work in this way.
- **Tawi plan:** the smallest number of machines that never ran dry in 2010 to 2019.

Share of the outages that ran dry:

| 7-day tank | Machines: brochure / monthly / Tawi | 2020-2025: brochure / monthly / Tawi | 2026: brochure / monthly / Tawi |
|---|---|---|---|
| Liwa | 1 / 5 / 9 | 100% / 10% / 0% | 100% / 0% / 0% |
| Hameem | 1 / 6 / 10 | 100% / 0% / 0% | 100% / 0% / 0% |
| Madinat Zayed | 1 / 4 / 5 | 100% / 0% / 0% | 100% / 0% / 0% |
| Ghayathi | 1 / 4 / 5 | 100% / 0% / 0% | 100% / 0% / 0% |
| Al Mirfa | 1 / 3 / 3 | 100% / 0% / 0% | 100% / 0% / 0% |
| Al Ruwais | 1 / 3 / 3 | 100% / 0% / 0% | 100% / 0% / 0% |
| Al Sila | 1 / 3 / 4 | 100% / 0% / 0% | 100% / 0% / 0% |
| Delma Island | 1 / 3 / 3 | 100% / 0% / 0% | 100% / 0% / 0% |

| 3-day tank | Machines: brochure / monthly / Tawi | 2020-2025: brochure / monthly / Tawi | 2026: brochure / monthly / Tawi |
|---|---|---|---|
| Liwa | 1 / 5 / none | 100% / 31% / - | 100% / 34% / - |
| Hameem | 1 / 6 / none | 100% / 24% / - | 100% / 0% / - |
| Madinat Zayed | 1 / 4 / 18 | 100% / 22% / 0% | 100% / 0% / 0% |
| Ghayathi | 1 / 4 / 30 | 100% / 24% / 0% | 100% / 8% / 0% |
| Al Mirfa | 1 / 3 / 4 | 100% / 3% / 0% | 100% / 0% / 0% |
| Al Ruwais | 1 / 3 / 4 | 100% / 3% / 0% | 100% / 0% / 0% |
| Al Sila | 1 / 3 / 11 | 100% / 0% / 0% | 100% / 0% / 0% |
| Delma Island | 1 / 3 / 5 | 100% / 0% / 0% | 100% / 0% / 0% |

"None" means that even 40 times the brochure number of machines does not protect this tank, if the machines stop in very dry air (see section 2).

**What we learned**

1. In this example, the brochure number was never enough for a 60-day outage.
2. With a 7-day tank, the simple monthly plan is almost as good as Tawi. It failed only in Liwa (10%), or in Liwa (1%) and Hameem (2%) if the machines work in very dry air.
3. With a 3-day tank, the monthly plan is not safe at the inland towns. Tawi shows this before the site buys anything.
4. A very large tank is also an answer. For 60 days, this site needs 9,000 litres and no machine.

**Two numbers for the video and the slides** (Liwa, 1 machine of 150 litres per day, 2010 to 2025)

- The machine gives 47 litres per day on average. At 3 litres per person, this is enough for about 15 people, not 50.
- An outage can start on 5,785 different days. With a 7-day tank, the tank ran dry each time, between day 8 and day 15 (`video/scene/make_dots.py`).

**The rule changed one time.** Our first rule used one machine and a tank that the tool selected. It ran dry in 0% of the tests,
but only because the tank was almost as large as a tank with no machine. The result had no value, so we withdrew the rule.
We selected the second rule with 2010 to 2019 only. The first rule was tried on 2020 to 2025, so those years are not a fully clean test.
We downloaded 2026 (January to November) only after the second rule was written. It is the cleanest test.
This is our own statement. We have no independent record of the order.

## 2. Is the machine table correct?

We use the mean of 5 output tables of one maker (GENAQ, 2023).

- When 4 tables predict the fifth one, the mean absolute error is 5 to 10 points of the brochure number.
- For 26.7 °C and 60% humidity, our table gives 61%. Watergen publishes 55% (GEN-M Pro) and 60% (GEN-L) for its own machines.
- An older table (2021) of the same maker gives higher yields in hot and dry air. The maker does not explain the difference. We use the lower tables.
- If the real machine follows the lowest of the 5 tables, the Tawi plans with a 7-day tank still never ran dry. With a 3-day tank, Al Mirfa ran dry in 2.6% of the 2020-2025 tests.

### Very dry air: the largest uncertainty

The 5 tables stop at 20% humidity. In 2010 to 2019, 21% of the hours in Liwa were drier than this. We calculate two cases:

- **Stops:** the yield falls in a straight line to zero at 10% humidity. This is the cautious case and the rule of section 1.
- **Works:** at 10% humidity, the machine keeps the part of its 20% yield that the 2021 table shows (17% at 30 °C, 41% at 45 °C).

| Town | 7-day tank: Tawi, stops / works | 3-day tank: Tawi, stops / works | 3-day tank, 2020-2025: monthly plan ran dry, stops / works |
|---|---|---|---|
| Liwa | 9 / 6 | none / 26 | 31% / 27% |
| Hameem | 10 / 7 | none / 27 | 24% / 24% |
| Madinat Zayed | 5 / 4 | 18 / 14 | 22% / 20% |
| Ghayathi | 5 / 5 | 30 / 19 | 24% / 21% |
| Al Mirfa | 3 / 3 | 4 / 4 | 3% / 3% |
| Al Ruwais | 3 / 3 | 4 / 4 | 3% / 0% |
| Al Sila | 4 / 4 | 11 / 11 | 0% / 0% |
| Delma Island | 3 / 3 | 5 / 5 | 0% / 0% |

In the "works" case, the Tawi plan also never ran dry in 2020 to 2025 or in 2026. Tawi shows both numbers, for example "6 to 9".
If a site in Liwa buys 6 machines and they stop in very dry air, the tank runs dry in 3% of the 2010 to 2019 outages and in none of the 2020 to 2026 outages.
An independent AI audit on 14 December 2026 found this point after the test. The rule and its numbers did not change. We added the second case.

### Electricity

The electricity comes from the table of one machine (GENAQ N500). We compared it with 10 days of measurements of a machine in Dubai, December 2017
([Cattani et al., 2023](https://www.mdpi.com/2076-3417/13/5/3094)). That machine used 0.59 kWh per litre. Our table gives 0.37 for the same air.
So real use can be about 60% higher. That machine also heated water, and the paper does not give its brochure number, so we cannot use it to check the yield.

## 3. Is the weather correct?

The weather is a reanalysis: a model that uses many observations. We compared it with station reports.

| Station | Reports | Water in the air: model against station |
|---|---|---|
| Al Ain (inland, outside Al Dhafra) | 96,726 | 8% too low |
| Al Hamra (west coast) | 44,790 | 4% too high |
| Delma Island | 50,635 | 17% too high |

For Delma, we lower the humidity by the measured error of each month. We found no public station inside inland Al Dhafra with enough reports. This is a gap.

## 4. Limits

- **Nobody measured a machine at these sites for this project.** The backtest shows that a plan from past weather also works in later weather. It does not prove the yield of a real machine.
- The machines need electricity. For 9 machines in Liwa, the table gives about 78 kWh on a normal day in the hardest month, and up to about 230 kWh on a day when they fill an empty tank. Real use can be higher (section 2).
- For a short outage of known length, a full tank with no machine is the simpler backup. Tawi shows how many days the tank alone lasts.
- The brochure number must be for 30 °C and 80% humidity. If the brochure uses 26.7 °C and 60%, the site needs fewer machines than Tawi says.
- 3 litres per person per day is a survival quantity. People who work outside in summer need more.
