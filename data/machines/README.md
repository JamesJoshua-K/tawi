# Published machine output

Litres per day by air temperature (columns, degrees C) and relative humidity (rows, percent).
An empty cell is empty in the source.

- `genaq_2023_*.csv`: GENAQ catalogue 2023, https://merlin.market/sites/default/files/2023-12/GENAQ%20Catalogue%202023.pdf
  The maker says that the data come from a climate chamber and are audited and certified.
- `genaq_2021_n500.csv`: GENAQ catalogue 2021, https://airdrive.eventsair.com/eventsairseasiaprod/production-adb-public/7acb5dcee84548d7872f54663861bf68

The two catalogues disagree in hot and dry air for the same model. The maker does not explain why.
We use the mean of the five 2023 tables, which are lower and thus safer. We use the 2021 table as a check, and for the second
case in very dry air: it is the only table with a row for 10% humidity.

- `energy_2023_n500.csv`: kWh for each litre, model N500, from the same 2023 catalogue.
- `dubai_2017_measured.csv`: daily measurements of a large machine in a worker village in Dubai, December 2017. Source: Table 3 of
  Cattani, Cattani and Magrini, Applied Sciences 2023, 13(5), 3094, https://www.mdpi.com/2076-3417/13/5/3094 (CC BY 4.0).
  The paper does not give the brochure number of the machine, so we use this file only to check the electricity.
