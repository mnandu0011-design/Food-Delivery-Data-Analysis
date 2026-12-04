"""REST API. Every number comes from SQLite at request time - nothing is hard-coded."""
import sqlite3

import numpy as np
from flask import Blueprint, current_app, jsonify, request

import config
from database.database import query, run_sql_file

api = Blueprint("api", __name__, url_prefix="/api")

SORTABLE = {"order_id", "order_date", "customer_id", "restaurant_name", "cuisine_type", "city",
            "restaurant_rating", "delivery_time_minutes", "order_amount", "customer_orders"}


def _one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else {}


def _bad(msg, code=400):
    return jsonify({"error": msg}), code


# ----------------------------------------------------------------- health / meta
@api.get("/health")
def health():
    n = _one("SELECT COUNT(*) AS n FROM orders")["n"]
    return jsonify({"status": "ok", "orders_in_database": n})


@api.get("/filters")
def filters():
    return jsonify({
        "cuisines": [r["v"] for r in query("SELECT DISTINCT cuisine_type AS v FROM orders ORDER BY v")],
        "cities": [r["v"] for r in query("SELECT DISTINCT city AS v FROM orders ORDER BY v")],
        "restaurants": [r["v"] for r in query("SELECT DISTINCT restaurant_name AS v FROM orders ORDER BY v")],
    })


# ----------------------------------------------------------------- dashboard
@api.get("/dashboard")
def dashboard():
    kpi = _one("""SELECT COUNT(*) AS total_orders, COUNT(DISTINCT customer_id) AS total_customers,
                         COUNT(DISTINCT restaurant_name) AS total_restaurants,
                         ROUND(AVG(restaurant_rating), 2) AS avg_rating,
                         ROUND(AVG(delivery_time_minutes), 1) AS avg_delivery_time,
                         ROUND(SUM(order_amount), 2) AS total_revenue,
                         ROUND(AVG(order_amount), 2) AS avg_order_value,
                         MIN(order_date) AS first_date, MAX(order_date) AS last_date,
                         SUM(rating_available = 0) AS missing_ratings FROM orders""")
    return jsonify({
        "kpis": kpi,
        "dataset_note": config.DATASET_NOTE,
        "monthly": query("SELECT order_month AS month, COUNT(*) AS orders, ROUND(SUM(order_amount),2) AS revenue "
                         "FROM orders GROUP BY order_month ORDER BY order_month"),
        "cuisines": query("SELECT cuisine_type AS cuisine, COUNT(*) AS orders FROM orders GROUP BY cuisine_type "
                          "ORDER BY orders DESC LIMIT 6"),
        "cities": query("SELECT city, COUNT(*) AS orders, ROUND(SUM(order_amount),2) AS revenue FROM orders "
                        "GROUP BY city ORDER BY orders DESC"),
    })


# ----------------------------------------------------------------- delivery
@api.get("/delivery")
def delivery():
    times = np.array([r["t"] for r in query("SELECT delivery_time_minutes AS t FROM orders")])
    if times.size == 0:
        return jsonify({"empty": True})
    stats = {"average": round(float(times.mean()), 2), "minimum": int(times.min()), "maximum": int(times.max()),
             "median": float(np.median(times)), "p90": float(np.percentile(times, 90)),
             "std_dev": round(float(times.std(ddof=1)), 2)}
    dist = query("""SELECT (delivery_time_minutes / 10) * 10 AS start, COUNT(*) AS orders FROM orders
                    GROUP BY start ORDER BY start""")
    for d in dist:
        d["label"] = f"{d['start']}-{d['start'] + 9}"
    total = len(times)
    cats = query("""SELECT delivery_category AS category, COUNT(*) AS orders,
                           ROUND(100.0 * COUNT(*) / ?, 1) AS percent FROM orders GROUP BY delivery_category""", (total,))
    order = {"Fast": 0, "Standard": 1, "Slow": 2}
    cats.sort(key=lambda c: order.get(c["category"], 9))
    by_city = query("SELECT city, ROUND(AVG(delivery_time_minutes),1) AS avg_minutes, COUNT(*) AS orders "
                    "FROM orders GROUP BY city ORDER BY avg_minutes")
    by_cuisine = query("SELECT cuisine_type AS cuisine, ROUND(AVG(delivery_time_minutes),1) AS avg_minutes "
                       "FROM orders GROUP BY cuisine_type ORDER BY avg_minutes")
    rated = query("SELECT delivery_time_minutes AS t, restaurant_rating AS r FROM orders WHERE restaurant_rating IS NOT NULL")
    corr = float(np.corrcoef([x["t"] for x in rated], [x["r"] for x in rated])[0, 1]) if len(rated) > 2 else None

    fast = next((c for c in cats if c["category"] == "Fast"), {"percent": 0})
    slow = next((c for c in cats if c["category"] == "Slow"), {"percent": 0})
    insights = [
        f"Average delivery takes {stats['average']} minutes; half of all orders arrive within {stats['median']:.0f} minutes.",
        f"{fast['percent']}% of orders are Fast (30 min or less) and {slow['percent']}% are Slow (over 45 min).",
        f"{by_city[0]['city']} has the quickest average delivery ({by_city[0]['avg_minutes']} min); "
        f"{by_city[-1]['city']} is the slowest ({by_city[-1]['avg_minutes']} min).",
        f"{by_cuisine[0]['cuisine']} is delivered fastest ({by_cuisine[0]['avg_minutes']} min on average), "
        f"{by_cuisine[-1]['cuisine']} slowest ({by_cuisine[-1]['avg_minutes']} min).",
        f"The 90th percentile is {stats['p90']:.0f} minutes: 1 in 10 customers waits at least that long.",
    ]
    if corr is not None:
        strength = "no meaningful" if abs(corr) < 0.1 else ("a weak" if abs(corr) < 0.3 else "a noticeable")
        insights.append(f"Delivery time and rating show {strength} relationship (correlation {corr:.2f}).")
    return jsonify({"stats": stats, "distribution": dist, "categories": cats, "by_city": by_city,
                    "by_cuisine": by_cuisine, "correlation_time_rating": corr, "insights": insights})


# ----------------------------------------------------------------- restaurants
@api.get("/restaurants")
def restaurants():
    min_n = config.MIN_RATINGS_FOR_RANKING
    summary = _one("""SELECT ROUND(AVG(restaurant_rating),2) AS avg_rating, COUNT(restaurant_rating) AS rated_orders,
                             SUM(rating_available = 0) AS missing_ratings, MIN(restaurant_rating) AS min_rating,
                             MAX(restaurant_rating) AS max_rating FROM orders""")
    base = """SELECT restaurant_name AS restaurant, cuisine_type AS cuisine, COUNT(*) AS orders,
                     ROUND(AVG(restaurant_rating),2) AS avg_rating, COUNT(restaurant_rating) AS ratings_count,
                     ROUND(AVG(delivery_time_minutes),1) AS avg_delivery, ROUND(SUM(order_amount),2) AS revenue
              FROM orders GROUP BY restaurant_name, cuisine_type """
    ranked = f"HAVING COUNT(restaurant_rating) >= {int(min_n)} "
    top = query(base + ranked + "ORDER BY avg_rating DESC, ratings_count DESC LIMIT 5")
    bottom = query(base + ranked + "ORDER BY avg_rating ASC, ratings_count DESC LIMIT 5")
    comparison = query(base + "HAVING COUNT(restaurant_rating) > 0 ORDER BY avg_rating DESC")
    distribution = query("""SELECT CASE WHEN restaurant_rating < 3 THEN 'Poor (<3.0)'
                                        WHEN restaurant_rating < 4 THEN 'Fair (3.0-3.9)'
                                        WHEN restaurant_rating < 4.5 THEN 'Good (4.0-4.4)'
                                        ELSE 'Excellent (4.5-5.0)' END AS band, COUNT(*) AS orders
                            FROM orders WHERE restaurant_rating IS NOT NULL GROUP BY band""")
    order = ["Poor (<3.0)", "Fair (3.0-3.9)", "Good (4.0-4.4)", "Excellent (4.5-5.0)"]
    distribution.sort(key=lambda d: order.index(d["band"]))
    by_cuisine = query("SELECT cuisine_type AS cuisine, ROUND(AVG(restaurant_rating),2) AS avg_rating FROM orders "
                       "WHERE restaurant_rating IS NOT NULL GROUP BY cuisine_type ORDER BY avg_rating DESC")
    return jsonify({"summary": summary, "min_ratings_for_ranking": min_n, "top": top, "bottom": bottom,
                    "comparison": comparison, "distribution": distribution, "by_cuisine": by_cuisine,
                    "note": f"Orders without a rating ({summary['missing_ratings']}) are excluded from rating averages; "
                            f"rankings need at least {min_n} ratings."})


# ----------------------------------------------------------------- customers
@api.get("/customers")
def customers():
    summary = _one("""SELECT COUNT(*) AS total_orders, COUNT(DISTINCT customer_id) AS total_customers,
                             ROUND(1.0 * COUNT(*) / COUNT(DISTINCT customer_id), 2) AS orders_per_customer,
                             ROUND(AVG(order_amount),2) AS avg_order_value FROM orders""")
    repeat = _one("""SELECT SUM(n > 1) AS repeat_customers, COUNT(*) AS customers FROM
                     (SELECT COUNT(*) AS n FROM orders GROUP BY customer_id)""")
    summary["repeat_customers"] = repeat["repeat_customers"]
    summary["repeat_rate_percent"] = round(100 * repeat["repeat_customers"] / repeat["customers"], 1)
    top = query("""SELECT customer_id, COUNT(*) AS orders, ROUND(SUM(order_amount),2) AS total_spent,
                          ROUND(AVG(order_amount),2) AS avg_order_value, GROUP_CONCAT(DISTINCT city) AS cities
                   FROM orders GROUP BY customer_id ORDER BY orders DESC, total_spent DESC LIMIT 10""")
    frequency = query("""SELECT orders_placed, COUNT(*) AS customers FROM
                         (SELECT COUNT(*) AS orders_placed FROM orders GROUP BY customer_id)
                         GROUP BY orders_placed ORDER BY orders_placed""")
    monthly = query("SELECT order_month AS month, COUNT(*) AS orders FROM orders GROUP BY order_month ORDER BY order_month")
    cities = query("SELECT city, COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS customers FROM orders "
                   "GROUP BY city ORDER BY orders DESC")
    weekday = query("""SELECT weekday, COUNT(*) AS orders FROM orders GROUP BY weekday""")
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday.sort(key=lambda w: days.index(w["weekday"]))
    insights = [
        f"{summary['total_customers']} customers placed {summary['total_orders']} orders "
        f"({summary['orders_per_customer']} orders per customer on average).",
        f"{summary['repeat_rate_percent']}% of customers ordered more than once.",
        f"Customer {top[0]['customer_id']} is the most active with {top[0]['orders']} orders "
        f"worth {top[0]['total_spent']:.2f}.",
        f"{max(weekday, key=lambda w: w['orders'])['weekday']} is the busiest day of the week.",
    ]
    return jsonify({"summary": summary, "top_customers": top, "frequency": frequency, "monthly": monthly,
                    "cities": cities, "weekday": weekday, "insights": insights,
                    "note": "Order counts are calculated from the order rows. The dataset column "
                            "'customer_orders' is shown in the Data Explorer as supplied, but it is not "
                            "consistent across rows of the same customer, so it is not used for totals."})


# ----------------------------------------------------------------- cuisines / monthly
@api.get("/cuisines")
def cuisines():
    rows = query("""SELECT cuisine_type AS cuisine, COUNT(*) AS orders, ROUND(SUM(order_amount),2) AS revenue,
                           ROUND(AVG(order_amount),2) AS avg_order_value, ROUND(AVG(restaurant_rating),2) AS avg_rating,
                           ROUND(AVG(delivery_time_minutes),1) AS avg_delivery,
                           COUNT(DISTINCT restaurant_name) AS restaurants
                    FROM orders GROUP BY cuisine_type ORDER BY orders DESC""")
    total = sum(r["orders"] for r in rows) or 1
    for r in rows:
        r["share_percent"] = round(100 * r["orders"] / total, 1)
    insights = []
    if rows:
        top_rev = max(rows, key=lambda r: r["revenue"])
        top_aov = max(rows, key=lambda r: r["avg_order_value"])
        rated = [r for r in rows if r["avg_rating"] is not None]
        insights = [f"{rows[0]['cuisine']} is the most ordered cuisine ({rows[0]['orders']} orders, {rows[0]['share_percent']}%).",
                    f"{top_rev['cuisine']} earns the most revenue ({top_rev['revenue']:.2f}).",
                    f"{top_aov['cuisine']} has the highest average order value ({top_aov['avg_order_value']:.2f}).",
                    f"The top 3 cuisines account for {sum(r['share_percent'] for r in rows[:3]):.1f}% of all orders."]
        if rated:
            best = max(rated, key=lambda r: r["avg_rating"])
            insights.append(f"{best['cuisine']} has the best average rating ({best['avg_rating']}).")
    return jsonify({"cuisines": rows, "insights": insights})


@api.get("/monthly")
def monthly():
    return jsonify({"monthly": query("SELECT order_month AS month, COUNT(*) AS orders, ROUND(SUM(order_amount),2) AS revenue, "
                                     "ROUND(AVG(delivery_time_minutes),1) AS avg_delivery FROM orders "
                                     "GROUP BY order_month ORDER BY order_month")})


# ----------------------------------------------------------------- data explorer
@api.get("/data")
def data():
    try:
        page = int(request.args.get("page", 1))
        size = int(request.args.get("page_size", 15))
    except ValueError:
        return _bad("page and page_size must be integers")
    if page < 1 or not 1 <= size <= 100:
        return _bad("page must be >= 1 and page_size must be between 1 and 100")
    sort = request.args.get("sort", "order_id")
    direction = request.args.get("direction", "asc").lower()
    if sort not in SORTABLE:
        return _bad(f"Cannot sort by '{sort}'. Allowed: {', '.join(sorted(SORTABLE))}")
    if direction not in ("asc", "desc"):
        return _bad("direction must be 'asc' or 'desc'")

    where, params = [], []
    for arg, col in [("cuisine", "cuisine_type"), ("city", "city"), ("restaurant", "restaurant_name")]:
        val = request.args.get(arg, "").strip()
        if val:
            where.append(f"{col} = ?")
            params.append(val)
    search = request.args.get("search", "").strip()
    if search:
        where.append("(restaurant_name LIKE ? OR cuisine_type LIKE ? OR city LIKE ? "
                     "OR CAST(order_id AS TEXT) LIKE ? OR CAST(customer_id AS TEXT) LIKE ?)")
        params += [f"%{search}%"] * 5
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    total = _one(f"SELECT COUNT(*) AS n FROM orders {clause}", params)["n"]
    # NULL ratings are always listed last when sorting by rating
    order_by = f"{sort} IS NULL, {sort} {direction.upper()}, order_id ASC"
    rows = query(f"""SELECT order_id, order_date, customer_id, restaurant_name, cuisine_type, customer_orders,
                            restaurant_rating, delivery_time_minutes, order_amount, city, delivery_category
                     FROM orders {clause} ORDER BY {order_by} LIMIT ? OFFSET ?""", params + [size, (page - 1) * size])
    return jsonify({"rows": rows, "total": total, "page": page, "page_size": size,
                    "pages": max(1, -(-total // size))})


# ----------------------------------------------------------------- SQL, report, charts
@api.get("/sql-queries")
def sql_queries():
    return jsonify({"queries": run_sql_file()})


@api.get("/cleaning-report")
def cleaning_report():
    row = query("SELECT report_json FROM cleaning_report WHERE id = 1")
    if not row:
        return _bad("Cleaning report not found. Run: python run_pipeline.py", 404)
    import json
    return jsonify(json.loads(row[0]["report_json"]))


@api.get("/charts")
def charts():
    titles = {"01": "Popular Cuisines", "02": "Delivery Time Distribution", "03": "Rating Distribution",
              "04": "Monthly Order Trend", "05": "City-wise Orders", "06": "Restaurant Performance"}
    files = sorted(p.name for p in config.CHART_DIR.glob("*.png")) if config.CHART_DIR.exists() else []
    return jsonify({"charts": [{"file": f, "url": f"/charts/{f}", "title": titles.get(f[:2], f)} for f in files]})


# ----------------------------------------------------------------- error handling
@api.errorhandler(sqlite3.Error)
def db_error(exc):
    current_app.logger.exception("Database error")
    return jsonify({"error": "Database error. Run 'python run_pipeline.py' to (re)build the database."}), 500


@api.errorhandler(404)
def api_404(_):
    return _bad("API endpoint not found", 404)


@api.get("/dataset-info")
def dataset_info():
    """Dataset provenance shown on the About page (comes from config, so it is never hard-coded in HTML)."""
    return jsonify({"note": config.DATASET_NOTE, "source_name": config.DATASET_SOURCE_NAME,
                    "source_url": config.DATASET_SOURCE_URL, "attribution": config.DATASET_ATTRIBUTION,
                    "file": config.RAW_DATASET.name})
