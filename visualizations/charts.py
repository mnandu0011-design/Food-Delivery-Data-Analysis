"""Static Matplotlib / Seaborn charts, all drawn from the SQLite database (Chocolate & Vanilla theme)."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from database.database import get_connection  # noqa: E402

T = config.THEME
PALETTE = [T["dark"], T["brown"], T["mocha"], T["caramel"], "#A1887F", "#D7B98E", "#8D6E63", "#6D4C41", "#BCAAA4", "#B08968"]


def _style():
    sns.set_theme(style="whitegrid", rc={
        "figure.facecolor": T["cream"], "axes.facecolor": T["cream"], "axes.edgecolor": T["beige"],
        "grid.color": T["beige"], "text.color": T["text"], "axes.labelcolor": T["text"],
        "xtick.color": T["text"], "ytick.color": T["text"], "axes.titleweight": "bold",
        "axes.titlesize": 14, "font.family": "DejaVu Sans"})


def _df(sql):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn)


def _save(fig, name):
    config.CHART_DIR.mkdir(parents=True, exist_ok=True)
    path = config.CHART_DIR / name
    fig.tight_layout()
    fig.savefig(path, dpi=130, facecolor=T["cream"])
    plt.close(fig)
    return path


def popular_cuisines():
    d = _df("SELECT cuisine_type, COUNT(*) AS orders FROM orders GROUP BY cuisine_type ORDER BY orders DESC")
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=d, x="orders", y="cuisine_type", hue="cuisine_type", palette=PALETTE, legend=False, ax=ax)
    ax.set(title="Popular Cuisines (Orders per Cuisine)", xlabel="Number of orders", ylabel="Cuisine")
    for c in ax.containers:
        ax.bar_label(c, padding=3, color=T["text"])
    return _save(fig, "01_popular_cuisines.png")


def delivery_histogram():
    d = _df("SELECT delivery_time_minutes AS m FROM orders")
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(d["m"], bins=range(10, 75, 5), color=T["brown"], edgecolor=T["cream"], ax=ax, label="Orders")
    ax.axvline(d["m"].mean(), color=T["caramel"], lw=2.5, ls="--", label=f"Mean = {d['m'].mean():.1f} min")
    ax.set(title="Delivery Time Distribution", xlabel="Delivery time (minutes)", ylabel="Number of orders")
    ax.legend()
    return _save(fig, "02_delivery_time_histogram.png")


def rating_donut():
    d = _df("""SELECT CASE WHEN restaurant_rating < 3 THEN 'Poor (<3.0)'
                          WHEN restaurant_rating < 4 THEN 'Fair (3.0-3.9)'
                          WHEN restaurant_rating < 4.5 THEN 'Good (4.0-4.4)'
                          ELSE 'Excellent (4.5-5.0)' END AS band, COUNT(*) AS n
               FROM orders WHERE restaurant_rating IS NOT NULL GROUP BY band""")
    order = ["Poor (<3.0)", "Fair (3.0-3.9)", "Good (4.0-4.4)", "Excellent (4.5-5.0)"]
    d = d.set_index("band").reindex(order).dropna().reset_index()
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.pie(d["n"], labels=None, colors=[T["beige"], T["mocha"], T["caramel"], T["dark"]][:len(d)], startangle=90,
           autopct="%1.1f%%", pctdistance=0.78, wedgeprops=dict(width=0.45, edgecolor=T["cream"], linewidth=2),
           textprops=dict(color="white", weight="bold"))
    ax.legend(d["band"], title="Rating band", loc="center left", bbox_to_anchor=(0.95, 0.5), frameon=False)
    ax.set_title("Restaurant Rating Distribution (rated orders only)")
    return _save(fig, "03_rating_distribution_donut.png")


def monthly_trend():
    d = _df("SELECT order_month, COUNT(*) AS orders FROM orders GROUP BY order_month ORDER BY order_month")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(d["order_month"], d["orders"], marker="o", color=T["brown"], lw=2.8, label="Orders")
    ax.fill_between(d["order_month"], d["orders"], color=T["caramel"], alpha=0.25)
    ax.set(title="Monthly Order Trend", xlabel="Month", ylabel="Number of orders")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    return _save(fig, "04_monthly_order_trend.png")


def city_orders():
    d = _df("SELECT city, COUNT(*) AS orders FROM orders GROUP BY city ORDER BY orders DESC")
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=d, x="city", y="orders", hue="city", palette=PALETTE[: len(d)], legend=False, ax=ax)
    ax.set(title="City-wise Orders", xlabel="City", ylabel="Number of orders")
    for c in ax.containers:
        ax.bar_label(c, padding=3, color=T["text"])
    return _save(fig, "05_city_wise_orders.png")


def restaurant_performance():
    d = _df("""SELECT restaurant_name, ROUND(AVG(restaurant_rating),2) AS avg_rating, COUNT(*) AS orders
               FROM orders GROUP BY restaurant_name HAVING COUNT(restaurant_rating) >= 10
               ORDER BY avg_rating DESC LIMIT 12""")
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.barplot(data=d, x="avg_rating", y="restaurant_name", color=T["mocha"], ax=ax, label="Average rating")
    ax.axvline(4.0, color=T["caramel"], ls="--", lw=2, label="4.0 benchmark")
    ax.set(xlim=(3, 4.6), title="Restaurant Performance - Top 12 by Average Rating", xlabel="Average rating (1-5)", ylabel="Restaurant")
    ax.legend(loc="lower right")
    return _save(fig, "06_restaurant_performance.png")


def generate_all():
    _style()
    return [f.name for f in (popular_cuisines(), delivery_histogram(), rating_donut(),
                             monthly_trend(), city_orders(), restaurant_performance())]


if __name__ == "__main__":
    print("Saved:", generate_all())
