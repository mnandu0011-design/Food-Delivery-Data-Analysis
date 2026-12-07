"""Generates the 7 Matplotlib/Seaborn charts shown on the Visualizations page.

Input : data/cleaned_food_order.csv   Output: static/charts/*.png
Colours are the project palette plus tints blended from those three colours.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
from matplotlib.patches import Patch
import seaborn as sns
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "static", "charts")
os.makedirs(OUT, exist_ok=True)

FOREST, CREAM, EMERALD = "#123C32", "#F5F1E8", "#087F5B"


def mix(a, b, t):
    """Blend colour a toward b by t (0..1)."""
    return to_hex(tuple(x * (1 - t) + y * t for x, y in zip(to_rgb(a), to_rgb(b))))


MID, LIGHT, PALE = mix(EMERALD, CREAM, .35), mix(EMERALD, CREAM, .62), mix(EMERALD, CREAM, .85)
GRID = mix(FOREST, CREAM, .85)
CARD = "#FBF9F3"

sns.set_theme(style="whitegrid", rc={
    "figure.facecolor": CARD, "axes.facecolor": CARD, "axes.edgecolor": mix(FOREST, CREAM, .55),
    "axes.labelcolor": FOREST, "text.color": FOREST, "xtick.color": FOREST, "ytick.color": FOREST,
    "grid.color": GRID, "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlepad": 14,
    "axes.labelsize": 11, "font.size": 11, "legend.frameon": True, "legend.facecolor": CARD,
    "legend.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=140, facecolor=CARD)
    plt.close(fig)


def main():
    df = pd.read_csv(os.path.join(ROOT, "data", "cleaned_food_order.csv"))
    n = len(df)

    # 1. Delivery time analysis -------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.5, 5))
    sns.histplot(df["delivery_time"], bins=range(15, 35), color=EMERALD, edgecolor=CARD, kde=True, ax=ax, label="Orders per minute value")
    mean, med = df["delivery_time"].mean(), df["delivery_time"].median()
    ax.axvline(mean, color=FOREST, ls="--", lw=2, label=f"Mean = {mean:.1f} min")
    ax.axvline(med, color=MID, ls=":", lw=2.4, label=f"Median = {med:.0f} min")
    ax.set(title="Delivery Time Distribution", xlabel="Delivery time (minutes)", ylabel="Number of orders", xticks=range(15, 35, 2))
    ax.legend(loc="upper left")
    save(fig, "delivery_time.png")

    # 2. Restaurant rating analysis (rated orders only; 'Not given' is missing) --
    rated = df.dropna(subset=["rating"])
    cnt = rated["rating"].astype(int).value_counts().sort_index()
    cols = [LIGHT, MID, EMERALD][-len(cnt):]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    bars = ax.bar([f"{i} stars" for i in cnt.index], cnt.values, color=cols, edgecolor=FOREST, width=.6)
    ax.bar_label(bars, labels=[f"{v}  ({v / len(rated) * 100:.0f}%)" for v in cnt.values], padding=4, fontsize=10)
    ax.set(title="Restaurant Rating Distribution", xlabel="Rating given by the customer", ylabel="Number of orders", ylim=(0, cnt.max() * 1.18))
    ax.legend(handles=[Patch(facecolor=EMERALD, edgecolor=FOREST, label=f"{len(rated):,} rated orders (mean {rated['rating'].mean():.2f})"),
                       Patch(facecolor=CARD, edgecolor=FOREST, hatch="//", label=f"{int(df['rating'].isna().sum()):,} 'Not given' (excluded, not counted as 0)")], loc="upper left")
    save(fig, "ratings.png")

    # 3. Popular cuisines --------------------------------------------------------
    top = df["cuisine_type"].value_counts().head(10).sort_values()
    fig, ax = plt.subplots(figsize=(8.5, 5.4))
    bars = ax.barh(top.index, top.values, color=EMERALD, edgecolor=FOREST, label="Orders")
    ax.bar_label(bars, labels=[f"{v}  ({v / n * 100:.1f}%)" for v in top.values], padding=4, fontsize=10)
    ax.set(title="Top 10 Most Popular Cuisines", xlabel="Number of orders", ylabel="", xlim=(0, top.max() * 1.22))
    ax.legend(loc="lower right")
    save(fig, "cuisines.png")

    # 4. Weekday vs weekend -----------------------------------------------------
    g = df.groupby("day_of_the_week").agg(orders=("order_id", "count"), cost=("cost_of_the_order", "mean"), delivery=("delivery_time", "mean")).reindex(["Weekday", "Weekend"])
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.8))
    for ax, col, title, yl, fmt in zip(axes, ["orders", "cost", "delivery"], ["Number of orders", "Average order cost", "Average delivery time"], ["Orders", "Dollars ($)", "Minutes"], ["%d", "$%.2f", "%.1f min"]):
        b = ax.bar(g.index, g[col], color=[MID, EMERALD], edgecolor=FOREST, width=.62)
        ax.bar_label(b, fmt=fmt, padding=3, fontsize=10)
        ax.set(title=title, ylabel=yl, xlabel="", ylim=(0, g[col].max() * 1.2))
        ax.title.set_fontsize(12)
    fig.suptitle("Weekday vs Weekend Orders", fontweight="bold", color=FOREST, fontsize=15)
    fig.legend(handles=[Patch(facecolor=MID, edgecolor=FOREST, label="Weekday"), Patch(facecolor=EMERALD, edgecolor=FOREST, label="Weekend")], loc="lower center", ncol=2, bbox_to_anchor=(.5, -.01))
    fig.tight_layout(rect=(0, .07, 1, 1))
    fig.savefig(os.path.join(OUT, "weekday_weekend.png"), dpi=140, facecolor=CARD); plt.close(fig)

    # 5. Food preparation time --------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), gridspec_kw={"width_ratios": [1, 1.15]})
    pm = df["food_preparation_time"].mean()
    sns.histplot(df["food_preparation_time"], bins=range(20, 37), color=MID, edgecolor=CARD, ax=axes[0], label="Orders")
    axes[0].axvline(pm, color=FOREST, ls="--", lw=2, label=f"Mean = {pm:.1f} min")
    axes[0].set(title="Preparation Time Distribution", xlabel="Preparation time (minutes)", ylabel="Number of orders", ylim=(0, axes[0].get_ylim()[1] * 1.25))
    axes[0].legend(loc="upper left")
    top_c = df["cuisine_type"].value_counts().head(6).index
    order = df[df["cuisine_type"].isin(top_c)].groupby("cuisine_type")["food_preparation_time"].median().sort_values().index
    sub = df[df["cuisine_type"].isin(top_c)]
    sns.boxplot(data=sub, y="cuisine_type", x="food_preparation_time", order=order, color=EMERALD, ax=axes[1], linecolor=FOREST, orient="h", linewidth=1.3)
    axes[1].axvline(pm, color=FOREST, ls="--", lw=1.5)
    axes[1].set(title="Preparation Time by Cuisine (6 busiest)", xlabel="Preparation time (minutes)", ylabel="")
    axes[1].legend(handles=[Patch(facecolor=EMERALD, edgecolor=FOREST, label="Box = middle 50% of orders"), plt.Line2D([], [], color=FOREST, ls="--", label="Overall mean")], loc="upper center", bbox_to_anchor=(.5, -.2), ncol=2, fontsize=9)
    save(fig, "preparation_time.png")

    # 6. Correlation analysis ---------------------------------------------------
    cols = ["cost_of_the_order", "food_preparation_time", "delivery_time", "rating"]
    labels = ["Order cost", "Prep time", "Delivery time", "Rating"]
    corr = df[cols].corr()
    corr.index = corr.columns = labels
    cmap = LinearSegmentedColormap.from_list("theme", [FOREST, CREAM, EMERALD])
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    mask = pd.DataFrame(False, index=corr.index, columns=corr.columns)
    for i in range(len(labels)):
        for j in range(i + 1, len(labels)):
            mask.iloc[i, j] = True
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap=cmap, vmin=-1, vmax=1, center=0, linewidths=2, linecolor=CARD,
                cbar_kws={"label": "Pearson correlation (-1 to +1)"}, ax=ax, annot_kws={"fontsize": 12, "fontweight": "bold"})
    ax.set_title("Correlation Between Numeric Features"); ax.tick_params(axis="x", rotation=20)
    ax.text(0.99, -0.2, "Values near 0 = no linear relationship. Rating uses rated orders only.", transform=ax.transAxes, ha="right", fontsize=9, color=FOREST)
    save(fig, "correlation.png")

    # 7. Top restaurants --------------------------------------------------------
    tr = df["restaurant_name"].value_counts().head(10).sort_values()
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    bars = ax.barh(tr.index, tr.values, color=EMERALD, edgecolor=FOREST, label="Orders")
    ax.bar_label(bars, padding=4, fontsize=10)
    ax.set(title="Top 10 Restaurants by Orders", xlabel="Number of orders", ylabel="", xlim=(0, tr.max() * 1.12))
    ax.legend(loc="lower right")
    save(fig, "top_restaurants.png")
    print("7 charts saved to", OUT)


if __name__ == "__main__":
    main()
