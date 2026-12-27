# Forecasting tomorrow’s electricity demand across Ireland

Does last week’s quarter-hourly load curve improve if we adjust it for the last three days of demand growth?

The adjustment cut average error by **26.63 MW** and won on 12 of 19 days. The sample is too short to call it a reliable improvement. A paired three-day block bootstrap puts the 95% interval for the change in MAE at **−64.06 to +9.27 MW**.

| Forecast | Mean absolute error (MW) | Mean absolute peak error (MW) | Mean daily shortfall (MWh) |
| --- | ---: | ---: | ---: |
| Same weekday last week | 191.21 | 215.21 | 3,856.88 |
| Last week plus recent shift | 164.58 | 155.46 | 2,143.82 |

## How the replay works

Each evening, take the three most recent complete days. For each day subtract the mean demand of the same weekday a week earlier. Add the median of those three changes to every point on last week's curve for tomorrow. The median limits the influence of a single unusual day. The forecast assumes readings through the end of the day are immediately available.

The replay covers 31 October to 18 November 2025. It scores both methods on the same days and ignores the feed's forecast column. Peak error compares daily maxima, regardless of timing. Shortfall sums positive errors times a quarter hour. Overestimates do not offset shortages. This measure omits the cost of buying excess power, so it cannot establish savings.

For the interval, resample consecutive blocks of three daily MAE differences with replacement, wrapping around the end of the sample. Trim each draw to 19 days and take the 2.5th and 97.5th percentiles of 5,000 means. With fewer than three weeks of scores this is an exploratory estimate.

## Reproduce

Download [system-demand.csv](https://github.com/Crowe07/EirGrid-Analysis/blob/8e4d896abdc8a0b4d7e52f5a0a9c83587ba84bc4/system-demand.csv) from Crowe07’s snapshot of the [EirGrid dashboard](https://www.eirgrid.ie/grid/real-time-system-information). Source data remain with the provider. Run from this directory using Python 3.11+ and an English date locale.

```sh
python -m unittest test_load_curve
python load_curve.py system-demand.csv
```

The snapshot has 29 complete 96-slot profiles and a partial 19 November. Missing lag days skip a forecast. Duplicate slots stop the run. The file uses local clock labels without time-zone offsets, including the October clock change. The replay treats each supplied profile as a fixed grid of 96 points. Check against interval data with explicit offsets and a full year of weather and holidays before using this for procurement.
