# Data (not included)

The dataset is **not published** in this repository.

To reproduce the analysis, place your own copy of the file here as:

```
data/League_Playing_Styles.xlsx
```

Expected layout: header on the 3rd row (`header=2`), one row per league, a `League` column
(e.g. `Serie A (Italy)`) and the 19 metric columns described in [`docs/column_guide.pdf`](../docs/column_guide.pdf).
All columns are z-scores except `EffPlaytime_min` (minutes per match).
