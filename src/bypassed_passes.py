"""Bypassed Passes: line-breaking passes vs. ball-in-play time across 25 leagues (2025/26).

Reproduces the full analysis and the three figures:

    python src/bypassed_passes.py
    python src/bypassed_passes.py --data data/League_Playing_Styles.xlsx --out images

Outputs (in --out):
    trend1_bypassed_vs_playtime.png   Trend 1: Bypassed Passes vs. effective playing time
    trend2_aerial_vs_bypassed.png     Trend 2: Aerial Duels vs. Bypassed Passes (colour = Second Ball Wins)
    radar_serieA_bundesliga.png       Case study: Serie A vs. 1. Bundesliga
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.formula.api as smf
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from scipy import stats

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
TOP5 = ["Serie A", "Premier League", "LaLiga", "1. Bundesliga", "Ligue 1"]
SECOND = ["Serie B", "Championship", "LaLiga2", "2. Bundesliga", "Ligue 2"]
GROUP_COLORS = {
    "Top-5 first divisions": "#007AFF",
    "Second divisions": "#23863A",
    "Other leagues": "#B7ADA0",
}
BOLD_T2 = ["Championship", "Ligue 1", "Superligaen", "Fortuna Liga",
           "Premyer Liqa", "Super League", "Serie A"]
RADAR_LEAGUES = ["Serie A", "1. Bundesliga"]
RADAR_METRICS = ["Bypassed Passes", "PxT+", "Second Ball Wins",
                 "Aerial Duels", "Fouls", "Press Height"]

# Hand-tuned label positions (x_text, y_text, horizontal alignment) so that no label
# overlaps a point or another label. Leagues missing here fall back to just above the point.
LABELS_T1 = {
    "PKO BP Ekstraklasa": (-1.52, 51.9, "center"), "Fortuna Liga": (-1.40, 47.0, "center"),
    "Premier Liga": (-1.32, 49.0, "right"), "Championship": (-1.20, 53.6, "center"),
    "Serie B": (-1.05, 49.0, "left"), "Niké Liga": (-0.92, 51.6, "left"),
    "Bundesliga (AUT)": (-0.82, 48.2, "right"), "Premyer Liqa": (-0.58, 47.4, "center"),
    "Liga Portugal": (-0.50, 49.8, "center"), "Süper Lig": (-0.22, 49.5, "center"),
    "Serie A": (-0.14, 54.3, "right"), "Premier League": (-0.25, 53.2, "right"),
    "Ligue 2": (0.10, 54.5, "center"), "Jupiler Pro League": (0.28, 52.2, "left"),
    "2. Bundesliga": (0.26, 51.3, "left"), "LaLiga2": (0.08, 50.1, "center"),
    "Super League": (0.34, 49.2, "center"), "Besta deild": (0.44, 56.2, "right"),
    "Eredivisie": (0.76, 56.0, "left"), "Eliteserien": (0.80, 58.4, "center"),
    "LaLiga": (1.00, 52.8, "center"), "Allsvenskan": (1.36, 56.5, "center"),
    "1. Bundesliga": (1.36, 54.2, "center"), "Ligue 1": (1.66, 54.3, "left"),
    "Superligaen": (2.00, 55.6, "center"),
}
LABELS_T2 = {
    "Superligaen": (-1.15, 2.04, "left"), "Ligue 1": (-1.42, 1.80, "left"),
    "Allsvenskan": (-0.92, 1.62, "left"), "LaLiga": (-0.95, 1.04, "right"),
    "Eliteserien": (-0.55, 0.92, "left"), "Besta deild": (-0.35, 0.54, "left"),
    "Eredivisie": (0.08, 0.94, "left"), "1. Bundesliga": (0.48, 1.58, "left"),
    "LaLiga2": (-0.88, 0.14, "right"), "Ligue 2": (-0.42, -0.22, "center"),
    "Süper Lig": (-0.90, -0.22, "right"), "Liga Portugal": (-0.68, -0.58, "right"),
    "Premyer Liqa": (-1.45, -0.88, "left"), "Serie A": (-0.18, -0.36, "right"),
    "Premier Liga": (-0.38, -1.52, "right"), "Premier League": (0.40, 0.24, "center"),
    "Jupiler Pro League": (0.78, 0.42, "center"), "Super League": (1.24, 0.50, "left"),
    "2. Bundesliga": (1.20, 0.08, "left"), "Niké Liga": (0.14, -1.02, "right"),
    "PKO BP Ekstraklasa": (0.30, -1.75, "center"), "Serie B": (0.96, -1.04, "left"),
    "Fortuna Liga": (0.96, -1.62, "left"), "Bundesliga (AUT)": (1.46, -0.68, "left"),
    "Championship": (2.68, -0.92, "right"),
}


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
def load_data(path: Path) -> pd.DataFrame:
    """Read the league table and tidy league names ("Serie A (Italy)" -> "Serie A")."""
    if not path.exists():
        raise SystemExit(f"Dataset not found: {path}\nThe data is not published; see data/README.md for the expected format.")
    df = pd.read_excel(path, header=2)
    df["League"] = df["League"].str.split(" (", regex=False).str[0].str.strip()
    df["League"] = df["League"].replace({"Bundesliga": "Bundesliga (AUT)"})  # avoid clash with 1. Bundesliga
    df = df.set_index("League")
    df["Group"] = np.where(df.index.isin(TOP5), "Top-5 first divisions",
                  np.where(df.index.isin(SECOND), "Second divisions", "Other leagues"))
    return df


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def loo_range(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    """Range of Pearson r when one league at a time is left out."""
    r = [stats.pearsonr(x.drop(i), y.drop(i))[0] for i in x.index]
    return min(r), max(r)


def report_stats(df: pd.DataFrame) -> None:
    """Print every number quoted in the README / presentation."""
    # Trend 1: Bypassed Passes -> EffPlaytime_min
    x, y = df["Bypassed Passes"], df["EffPlaytime_min"]
    r, p = stats.pearsonr(x, y)
    fit = stats.linregress(x, y)
    n, z = len(df), np.arctanh(r)
    lo, hi = np.tanh([z - 1.96 / np.sqrt(n - 3), z + 1.96 / np.sqrt(n - 3)])
    rho, _ = stats.spearmanr(x, y)
    l_lo, l_hi = loo_range(x, y)
    d = df.rename(columns={"Bypassed Passes": "Bypassed", "EffPlaytime_min": "Playtime"})
    m2 = smf.ols("Playtime ~ Bypassed + Fouls", d).fit()
    print("TREND 1: Bypassed Passes vs effective playing time")
    print(f"  Pearson r = {r:.2f} (95% CI {lo:.2f}-{hi:.2f}), R2 = {r**2:.2f}, p = {p:.2g}")
    print(f"  Spearman rho = {rho:.2f}")
    print(f"  Slope = {fit.slope:.2f} min per +1 SD; leave-one-out r = {l_lo:.2f} to {l_hi:.2f}")
    print(f"  Slope controlling for Fouls = {m2.params['Bypassed']:.2f} min per +1 SD")

    # Trend 2: Aerial Duels -> Bypassed Passes (+ Second Ball Wins)
    xa, ya, sb = df["Aerial Duels"], df["Bypassed Passes"], df["Second Ball Wins"]
    r2_, _ = stats.pearsonr(xa, ya)
    a_lo, a_hi = loo_range(xa, ya)
    r_sb, _ = stats.pearsonr(sb, ya)
    m = smf.ols("B ~ A + S", pd.DataFrame({"B": ya, "A": xa, "S": sb})).fit()
    print("\nTREND 2: Aerial Duels vs Bypassed Passes")
    print(f"  Pearson r = {r2_:.2f}, R2 = {r2_**2:.2f}; leave-one-out r = {a_lo:.2f} to {a_hi:.2f}")
    print(f"  Second Ball Wins alone: r = {r_sb:.2f}; Aerial + Second Ball: R2 = {m.rsquared:.2f}\n")


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def _annotate(ax, name, xy, positions, strong, strong_color, weak_color, fs=(9.8, 8.8)):
    xt, yt, ha = positions.get(name, (xy[0], xy[1] + 0.7, "center"))
    ax.annotate(name, xy=xy, xytext=(xt, yt), ha=ha, va="center",
                fontsize=fs[0] if strong else fs[1],
                fontweight="bold" if strong else "normal",
                color=strong_color if strong else weak_color,
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.75, shrinkA=3, shrinkB=5),
                zorder=5)


def plot_trend1(df: pd.DataFrame, out: Path) -> None:
    x, y = df["Bypassed Passes"], df["EffPlaytime_min"]
    r, _ = stats.pearsonr(x, y)
    fit = stats.linregress(x, y)

    sns.set_theme(style="ticks", font="DejaVu Sans")
    fig, ax = plt.subplots(figsize=(13.5, 8.5), dpi=200)
    ax.set_xlim(-1.85, 2.35)
    ax.set_ylim(45.2, 60.2)

    sns.regplot(x=x, y=y, ax=ax, scatter=False, ci=95, truncate=False,
                color="#FFB020", line_kws=dict(color="#FFB020", lw=2.3, ls="--", zorder=2))
    ax.collections[0].set_alpha(0.12)
    ax.axvline(0, color="#BBBBBB", ls=":", lw=1.1, zorder=1)
    ax.axhline(y.mean(), color="#BBBBBB", ls=":", lw=1.1, zorder=1)
    ax.text(2.30, y.mean() + 0.15, f"Unweighted avg (25 leagues): {y.mean():.1f} min",
            ha="right", va="bottom", fontsize=9.5, color="#666666")
    ax.text(0.04, 45.4, "Average passing (0)", ha="left", va="bottom", fontsize=9.5, color="#666666")

    for group, color in GROUP_COLORS.items():
        s = df[df.Group == group]
        ax.scatter(s["Bypassed Passes"], s["EffPlaytime_min"], s=85 if group == "Other leagues" else 115,
                   color=color, edgecolor="white", linewidth=1.3, label=group, zorder=3)
    for name, row in df.iterrows():
        _annotate(ax, name, (row["Bypassed Passes"], row["EffPlaytime_min"]), LABELS_T1,
                  row["Group"] != "Other leagues", "#222222", "#666666")

    ax.text(2.30, 59.8, "MORE LINE-BREAKING PASSES\nMORE BALL-IN-PLAY TIME", ha="right", va="top",
            fontsize=9.5, fontweight="bold", color="#4D3215", alpha=0.75)
    ax.text(-1.80, 45.4, "FEWER LINE-BREAKING PASSES\nLESS BALL-IN-PLAY TIME", ha="left", va="bottom",
            fontsize=9.5, fontweight="bold", color="#2A7F9E", alpha=0.75)
    ax.grid(axis="y", color="#EAEAEA", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Bypassed Passes per match (z-score; 0 = average of the 25 leagues)", fontsize=12.5, labelpad=10)
    ax.set_ylabel("Effective playing time (minutes per match)", fontsize=12.5, labelpad=10)
    ax.set_title("More line-breaking passes, more ball-in-play time", loc="left",
                 fontsize=18, fontweight="bold", color="#4D3215", pad=32)
    ax.text(0, 1.025, f"25 leagues, 2025/26  |  r = {r:.2f} (R² = {r**2:.2f})  |  "
            f"+{fit.slope:.2f} min per +1 SD  |  band = 95% CI",
            transform=ax.transAxes, fontsize=11, color="#555555")
    ax.tick_params(labelsize=11.5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.95,
              edgecolor="#DDDDDD", fontsize=10.5)
    sns.despine()
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_trend2(df: pd.DataFrame, out: Path) -> None:
    x, y, c = df["Aerial Duels"], df["Bypassed Passes"], df["Second Ball Wins"]
    r, _ = stats.pearsonr(x, y)
    fit = stats.linregress(x, y)
    r_sb, _ = stats.pearsonr(c, y)
    X = np.column_stack([np.ones(len(x)), x, c])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r2_multi = 1 - np.sum((y - X @ beta) ** 2) / np.sum((y - y.mean()) ** 2)

    cmap = LinearSegmentedColormap.from_list("diverging", ["#0057FF", "#ECECEC", "#FF4696"])
    m = max(abs(c.min()), abs(c.max()))
    norm = TwoSlopeNorm(vmin=-m, vcenter=0, vmax=m)

    sns.set_theme(style="ticks", font="DejaVu Sans")
    fig, ax = plt.subplots(figsize=(13.5, 8.6), dpi=200)
    ax.set_xlim(-1.75, 2.95)
    ax.set_ylim(-2.20, 2.65)
    sns.regplot(x=x, y=y, ax=ax, scatter=False, ci=95, truncate=False, color="#064E3B",
                line_kws=dict(color="#064E3B", lw=2.3, ls="--", zorder=2))
    ax.collections[0].set_alpha(0.14)
    ax.axvline(0, color="#BBBBBB", ls=":", lw=1.1, zorder=1)
    ax.axhline(0, color="#BBBBBB", ls=":", lw=1.1, zorder=1)
    ax.scatter(x, y, s=135, c=c, cmap=cmap, norm=norm, edgecolor="#064E3B", linewidth=0.9, zorder=3)
    for name in df.index:
        _annotate(ax, name, (x[name], y[name]), LABELS_T2, name in BOLD_T2, "#064E3B", "#444444")

    ax.text(-1.68, 2.55, "FEWER AERIAL DUELS\nMORE LINE-BREAKING PASSES", ha="left", va="top",
            fontsize=9.2, fontweight="bold", color="#0057FF", alpha=0.9)
    ax.text(2.88, -2.10, "MORE AERIAL DUELS\nFEWER LINE-BREAKING PASSES", ha="right", va="bottom",
            fontsize=9.2, fontweight="bold", color="#FF4696", alpha=0.95)
    ax.grid(axis="y", color="#EAEAEA", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Aerial Duels per match (z-score; 0 = average of the 25 leagues)", fontsize=12.5, labelpad=10)
    ax.set_ylabel("Bypassed Passes per match (z-score)", fontsize=12.5, labelpad=10)
    ax.set_title("More aerial duels, fewer opponents bypassed by passes", loc="left",
                 fontsize=18, fontweight="bold", color="#064E3B", pad=32)
    ax.text(0, 1.025, f"25 leagues, 2025/26  |  r = {r:.2f} (R² = {r**2:.2f})  |  "
            f"{fit.slope:.2f} per +1 SD  |  band = 95% CI  |  color = Second Ball Wins",
            transform=ax.transAxes, fontsize=10.8, color="#555555")
    ax.tick_params(labelsize=11.5)
    sns.despine(ax=ax)

    fig.subplots_adjust(left=0.07, right=0.89, top=0.88, bottom=0.14)
    cax = fig.add_axes([0.915, 0.27, 0.015, 0.44])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_label("Second Ball Wins (z-score)", fontsize=11, color="#064E3B", labelpad=8)
    cb.ax.tick_params(labelsize=10)
    cb.outline.set_edgecolor("#CCCCCC")
    fig.text(0.07, 0.025,
             f"Note: Second Ball Wins alone has virtually no correlation with Bypassed Passes (r = {r_sb:.2f}), "
             f"but combined with Aerial Duels it explains R² = {r2_multi:.2f} (vs. R² = {r**2:.2f} for Aerial Duels alone).",
             fontsize=9.8, color="#555555", style="italic")
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_radar(df: pd.DataFrame, out: Path) -> None:
    data = df.loc[RADAR_LEAGUES, RADAR_METRICS].astype(float)
    angles = np.linspace(0, 2 * np.pi, len(RADAR_METRICS), endpoint=False).tolist()
    closed = angles + angles[:1]
    colors = {"Serie A": "#0057FF", "1. Bundesliga": "#FF4696"}

    fig, ax = plt.subplots(figsize=(9.5, 9.5), subplot_kw=dict(polar=True), dpi=200)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ring = np.linspace(0, 2 * np.pi, 200)
    ax.plot(ring, np.zeros_like(ring), color="#888888", ls="--", lw=1.2, label="League average (0)")
    for league, row in data.iterrows():
        vals = row.tolist() + [row.iloc[0]]
        ax.plot(closed, vals, color=colors[league], lw=2.4, label=league)
        ax.fill(closed, vals, color=colors[league], alpha=0.18)

    ax.set_ylim(-2.0, 2.0)
    ax.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax.set_yticklabels(["-1.5", "-1.0", "-0.5", "0", "+0.5", "+1.0", "+1.5"], fontsize=9, color="#666666")
    ax.set_rlabel_position(30)
    ax.set_xticks(angles)
    ax.set_xticklabels([])
    for angle, label in zip(angles, RADAR_METRICS):       # alignment adapts to the angle
        s, c = np.sin(angle), np.cos(angle)
        ax.text(angle, 2.18, label, ha="center" if abs(s) < 1e-6 else ("left" if s > 0 else "right"),
                va="center" if abs(c) < 1e-6 else ("bottom" if c > 0 else "top"),
                fontsize=11, fontweight="bold", color="#064E3B", clip_on=False)
    ax.grid(color="#DCDCDC", lw=0.8)
    ax.spines["polar"].set_color("#CCCCCC")

    fig.suptitle("Serie A vs 1. Bundesliga — Playing Style Profile (2025/26)",
                 fontsize=15, fontweight="bold", color="#064E3B", y=0.97)
    fig.text(0.5, 0.925, "z-scores (0 = average of the 25 leagues)", ha="center", fontsize=11, color="#555555")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=True,
              facecolor="white", edgecolor="#DDDDDD", fontsize=10.5)
    fig.subplots_adjust(top=0.81, bottom=0.16)
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=Path("data/League_Playing_Styles.xlsx"))
    ap.add_argument("--out", type=Path, default=Path("images"))
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    df = load_data(args.data)
    print(f"Loaded {df.shape[0]} leagues x {df.shape[1] - 1} metrics; missing values: {int(df.isna().sum().sum())}\n")
    report_stats(df)
    plot_trend1(df, args.out / "trend1_bypassed_vs_playtime.png")
    plot_trend2(df, args.out / "trend2_aerial_vs_bypassed.png")
    plot_radar(df, args.out / "radar_serieA_bundesliga.png")
    print(f"Figures saved to {args.out.resolve()}")


if __name__ == "__main__":
    main()
