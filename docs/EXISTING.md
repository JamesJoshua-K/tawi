# What already exists, and what Tawi adds

Checked on 14 December 2026. "We found" means that our search found it. It does not prove that nothing else exists.

## The 3 closest tools

| | [Akvo Water Calculator](https://akvosphere.com/air-to-water-technology/) | [AWH-Geo](https://github.com/AWH-GlobalPotential-X/AWH-Geo) ([Nature, 2021](https://doi.org/10.1038/s41586-021-03900-w)) | [Origen Site Atlas](https://atmosphere.ventures/products.html#atlas) | **Tawi** |
|---|---|---|---|---|
| Made by | A machine maker | X, the Moonshot Factory (Google) | A machine seller | Hackathon team, open source |
| Question that it answers | How many machines cover the need in each month? | How much water can a device make, anywhere on Earth? | How much does our machine make at this site? | **How many machines keep my site supplied when nobody knows how long the outage will be?** |
| Weather | Monthly averages of one year (2023) | Hourly, 2010 to 2019 | Monthly climate averages | Hourly, 2010 to 2025 |
| Yield method | A table in proportion to the water in the air | The user supplies the output table of the device | The output of one product | The mean of 5 published climate chamber tables, with two cases for very dry air |
| Uses the size of the water tank | No | No | No | **Yes** |
| Follows the tank day by day through an outage | No | No | No | **Yes** |
| Statistics of water shortfall | None found | **Yes** | None found | Yes, as "ran dry" |
| Tested on years that it did not see | Not stated | Not stated | Not stated | **Yes** |
| Forecast for the next 7 days | No | No | No | **Yes** |
| Places in mainland Al Dhafra | Any place, by search | Global map | None found | 8 towns |
| Arabic | None found | None found | None found | **Yes** |
| Use without code | Yes | No (notebooks) | Yes | Yes |

We read the source code of the Akvo calculator, the README of AWH-Geo and the Origen page. We did not run AWH-Geo.

## Research that came before us

- [Sadowski, 2022](https://scholar.afit.edu/etd/5422) studied how reliable water-from-air machines are across the United States.
- [Khalaf et al., 2024](https://doi.org/10.1016/j.cscee.2024.100855) measured a real machine in Masdar City, Abu Dhabi. Its output fell by 71% in the cooler and drier months.
- [A 2023 study](https://www.mdpi.com/2076-3417/13/5/3094) tested a machine in a worker village in Dubai for 10 days in December 2017, and then modelled a full year.
- [Gido, Friedler and Broday, 2016](https://cris.iucc.ac.il/en/publications/assessment-of-atmospheric-moisture-harvesting-by-direct-cooling/) made an index for direct cooling of moist air.

## What we claim

We found no other public tool that does all of these things together:

1. It finds the number of machines that keeps a given tank supplied through a long outage.
2. It tests the plan against years of hourly local weather that it did not use for the design.
3. It works in Arabic and English for towns in Al Dhafra.

## What we do not claim

- A plan from monthly averages is not useless. With a 7-day tank, it failed only in Liwa and Hameem in our tests, in 10% of the outages or fewer (see PROOF.md).
- We are not the first to calculate water-from-air yield from local weather.
- We are not the first to study how reliable these machines are.
- Tawi does not replace the public network, the Liwa strategic reserve or the emergency authorities.
