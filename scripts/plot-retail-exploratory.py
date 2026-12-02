"""Render the existing exploratory equity CSVs locally with Matplotlib."""
import argparse
from collections import defaultdict
import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, YearLocator
from matplotlib.ticker import StrMethodFormatter


STUDIES = {
    "us100": ("US100 closing hedge demand", "Closed trades on the observed-session cohort",
              {"demand": "Closing demand", "long": "Same-clock long", "opening": "Opening direction"}),
    "gold": ("XAUUSD daily trend", "Daily sampled liquidation marks at one ounce",
             {"trend": "EMA direction", "long": "Matched long"}),
}
COLORS = ("#086a60", "#8b4d7b", "#674c14")


def plot(study, folder):
    title, subtitle, arms = STUDIES[study]
    points = defaultdict(list)
    with (folder / "equity.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            points[row["series"]].append((date.fromisoformat(row["day"]),
                                          float(row["equity_usd"]) - 100_000))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True, layout="constrained")
    for ax, cost in zip(axes, ("base", "stress")):
        for (arm, name), color in zip(arms.items(), COLORS):
            values = points[f"{arm}_{cost}"]
            days, equity = zip((date(2015, 1, 1), 0.), *values)
            ax.step(days, equity, where="post", label=name, linewidth=1.55, color=color)
        ax.axhline(0, color="#68727b", linewidth=.8)
        ax.set_title(f"{cost.capitalize()} costs", loc="left")
        ax.set_xlim(date(2015, 1, 1), date(2021, 12, 31))
        ax.xaxis.set_major_locator(YearLocator())
        ax.xaxis.set_major_formatter(DateFormatter("%Y"))
        ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="best", frameon=False, fontsize=9)
    axes[0].set_ylabel("Change in modeled equity (USD)")
    fig.suptitle(f"{title} · Exploratory discovery\n{subtitle}", fontsize=14)
    output = folder / "equity-curves.png"
    fig.savefig(output, dpi=175)
    plt.close(fig)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=STUDIES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.study, args.output)
