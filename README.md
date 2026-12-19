<div align="center">

# 🧱 Bypassed Passes

### Do line-breaking passes keep the ball in play longer?
**A data analysis of 25 football leagues, season 2025/26**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-8CAAE6?logo=scipy&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-4051B5)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557c)
![Status](https://img.shields.io/badge/status-complete-23863A)

</div>

<p align="center">
  <img src="images/trend1_bypassed_vs_playtime.png" alt="Bypassed Passes vs effective playing time" width="92%">
</p>

---

## 📌 TL;DR

| | Finding | Strength |
|---|---|---|
| **Trend 1** | Leagues whose passes bypass more opponents have **more ball-in-play time**: about **+2.15 min per +1 SD** | `r = 0.84`, `R² = 0.70` — strong and stable |
| **Trend 2** | Leagues with more **aerial duels** bypass **fewer** opponents with passes | `r = −0.53`, `R² = 0.28` — medium and stable |
| **Twist** | *Second Ball Wins* alone say nothing about bypassed passes (`r = −0.04`), but together with aerial duels they lift `R²` from **0.28 to 0.63** | multivariate |

> ⚠️ **These are associations across 25 leagues in one season, not proof of cause and effect.**

---

## 🎯 Questions

1. Do leagues with a more line-breaking passing game have more **effective playing time** (minutes per match with the ball in play)?
2. What kind of game sits at the opposite end — and how do **aerial duels** and **second balls** fit in?
3. How do two well-known leagues (**Serie A** and **1. Bundesliga**) compare as a concrete example?

## 📊 Data

- **File:** `data/League_Playing_Styles.xlsx` — 25 leagues × 19 style-of-play metrics, season 2025/26. 🔒 **Not included in this repository** (see [`data/README.md`](data/README.md) for the expected format).
- **Metrics:** 18 dimensions in four groups (pressing, territory, threat & packing, duels & physicality), all **z-score normalised** (0 = average of the 25 leagues), based on Impect squad scores and KPIs.
- **Exception:** `EffPlaytime_min` is **not** a z-score. It is real minutes of ball-in-play time per match (range about 48–58).
- **Full column dictionary:** [`docs/column_guide.pdf`](docs/column_guide.pdf)

Metrics used here:

| Metric | Meaning |
|---|---|
| `Bypassed Passes` | Opponents bypassed per match by passes and crosses — a line-breaking passing game |
| `EffPlaytime_min` | Effective playing time: minutes per match with the ball in play |
| `Aerial Duels` | Aerial duels per match (won + lost) |
| `Second Ball Wins` | Loose balls won per match |
| `Fouls` | Fouls committed per match |

---

## 🔎 Trend 1 — More line-breaking passes, more ball-in-play time

<p align="center">
  <img src="images/trend1_bypassed_vs_playtime.png" alt="Trend 1" width="90%">
</p>

| Check | Result |
|---|---|
| Pearson correlation | **r = 0.84** (95% CI 0.66 – 0.93), p ≈ 2·10⁻⁷ |
| Variance explained | **R² = 0.70** |
| Slope | **+2.15 min** per +1 SD of Bypassed Passes |
| Rank correlation (Spearman) | ρ = 0.84 — not driven by extreme values |
| Leave-one-league-out | r stays between **0.81 and 0.86** |
| Controlling for Fouls | slope goes from 2.15 to **1.93 min** — similar |

**Extremes:** Superligaen has the most bypassed passes and 56.7 min of play; Fortuna Liga has few and 47.9 min.

## 🔎 Trend 2 — More aerial duels, fewer opponents bypassed

<p align="center">
  <img src="images/trend2_aerial_vs_bypassed.png" alt="Trend 2" width="90%">
</p>

| Check | Result |
|---|---|
| Pearson correlation | **r = −0.53**, **R² = 0.28** |
| Leave-one-league-out | r stays between **−0.60 and −0.47** |
| Second Ball Wins alone vs Bypassed Passes | r = −0.04 (no link) |
| Aerial Duels + Second Ball Wins | **R² = 0.63** |

**Reading both trends together:** two broad profiles appear. **A** — more bypassed passes and more minutes of play. **B** — more aerial duels and second balls, fewer bypassed passes and, probably, fewer minutes.

## ⚽ Example — Serie A vs 1. Bundesliga

<p align="center">
  <img src="images/radar_serieA_bundesliga.png" alt="Radar Serie A vs 1. Bundesliga" width="62%">
</p>

|  | Bypassed Passes (z) | Effective playing time |
|---|---|---|
| 1. Bundesliga | **+1.4** | **55.2 min** |
| Serie A | −0.1 | 53.2 min |

This fits Trend 1. For Trend 2, the Bundesliga is an exception: it has *more* aerial duels **and** more bypassed passes. Two leagues are an example, not a test.

---

## ⚠️ Limitations

- One season, 25 leagues: a small sample, so every result is a link, **not a cause**.
- Metrics are league-level averages; they say nothing about individual teams.
- Z-scores are rounded to one decimal in the source file, so some leagues share identical coordinates (e.g. Serie A and Premier League on Trend 1).
- Natural next step: repeat the analysis over **more seasons**.

## 🚀 Reproduce

```bash
git clone https://github.com/<tberzoini>/League-Playing-Styles-2025-26.git
cd League-Playing-Styles-2025-26
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# add your copy of the dataset as data/League_Playing_Styles.xlsx (not published)
python src/bypassed_passes.py
```

The script prints every statistic quoted above and regenerates the three figures in `images/`.
Options: `--data <path-to-xlsx>` and `--out <output-folder>`.

## 🗂️ Repository structure

```
League-Playing-Styles-2025-26/
├── README.md
├── requirements.txt
├── data/
│   └── README.md                         # dataset is private, expected format described here
├── docs/
│   ├── column_guide.pdf                  # what every column means
│   └── Interview_Presentation.pptx       # slides built from this analysis
├── images/                               # figures used in this README
└── src/
    └── bypassed_passes.py                # full analysis: stats + figures
```

## 🛠️ Tech stack

`pandas` · `NumPy` · `SciPy` (Pearson, Spearman, linear regression) · `statsmodels` (OLS) · `Matplotlib` · `seaborn`

---

<div align="center">

**Tommaso Berzoini** — Data Analyst
Built for a data-analyst interview presentation.

</div>
