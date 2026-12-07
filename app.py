"""Food Delivery Data Analysis - Flask backend.

Every number returned by the API is calculated from the SQLite database, which is
built from the cleaned copy of the original food_order.csv. Nothing is hard-coded.
"""
import csv
import io
import json
import os
import re
import sqlite3
import sys

from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory
from werkzeug.exceptions import HTTPException

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "database", "food_delivery.db")
DATA_DIR = os.path.join(BASE, "data")
CLEAN_CSV = os.path.join(DATA_DIR, "cleaned_food_order.csv")
REPORT_PATH = os.path.join(DATA_DIR, "cleaning_report.json")
REPORT_TXT = os.path.join(DATA_DIR, "cleaning_report.txt")
SQL_PATH = os.path.join(BASE, "sql", "queries.sql")
CHART_DIR = os.path.join(BASE, "static", "charts")

CHARTS = [
    ("delivery_time.png", "Delivery time analysis", "Distribution of delivery minutes with mean and median."),
    ("ratings.png", "Restaurant rating analysis", "Rated orders only. 'Not given' is missing data, not a zero rating."),
    ("cuisines.png", "Popular cuisine analysis", "The ten cuisines with the most orders."),
    ("weekday_weekend.png", "Weekday vs weekend orders", "Order volume, average cost and delivery time by day type."),
    ("preparation_time.png", "Food preparation time analysis", "Overall distribution and the six busiest cuisines."),
    ("correlation.png", "Correlation analysis", "Pearson correlation between cost, times and rating."),
    ("top_restaurants.png", "Top restaurant analysis", "The ten restaurants with the most orders."),
]

ORDER_COLS = ["order_id", "customer_id", "restaurant_name", "cuisine_type", "cost_of_the_order",
              "day_of_the_week", "rating", "food_preparation_time", "delivery_time"]
SORTABLE = set(ORDER_COLS) | {"total_time"}

app = Flask(__name__)
app.json.sort_keys = False  # keep SQL column order in API responses
app.config["JSON_AS_ASCII"] = False


# ---------------------------------------------------------------- database
def ensure_database():
    """Rebuild cleaned CSV, database and charts if any generated file is missing
    (protects first start on hosts where the build step was skipped)."""
    need_clean = not (os.path.exists(CLEAN_CSV) and os.path.exists(REPORT_PATH) and os.path.exists(REPORT_TXT))
    need_db = not os.path.exists(DB_PATH)
    need_charts = not all(os.path.exists(os.path.join(CHART_DIR, c[0])) for c in CHARTS)
    if not (need_clean or need_db or need_charts):
        return
    sys.path.insert(0, BASE)
    if need_clean:
        from preprocessing import data_cleaning
        data_cleaning.main()
        need_db = True
    if need_db:
        from database import init_db
        init_db.init_db()
    if need_charts:
        from visualizations import generate_charts
        generate_charts.main()


def get_con():
    """Read-only connection: the web app never modifies the database."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def query(sql, params=()):
    con = get_con()
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def load_named_queries():
    """Parse sql/queries.sql: blocks separated by blank lines with -- name / -- title / -- explain."""
    with open(SQL_PATH, encoding="utf-8") as f:
        text = f.read()
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        name = re.search(r"-- name: (\w+)", block)
        title = re.search(r"-- title: (.+)", block)
        explain = re.search(r"-- explain: (.+)", block)
        sql = "\n".join(l for l in block.splitlines() if not l.startswith("--")).strip()
        if name and sql:
            out.append({"name": name.group(1), "title": title.group(1) if title else name.group(1),
                        "explain": explain.group(1) if explain else "", "sql": sql})
    return out


class BadRequest(ValueError):
    pass


def int_arg(name, default, lo, hi):
    raw = request.args.get(name)
    if raw in (None, ""):
        return default
    try:
        v = int(raw)
    except ValueError:
        raise BadRequest(f"'{name}' must be a whole number")
    if not lo <= v <= hi:
        raise BadRequest(f"'{name}' must be between {lo} and {hi}")
    return v


def build_filters():
    """WHERE clause shared by the dataset, export and analysis endpoints."""
    where, params = [], []
    q = request.args.get("q", "").strip()
    if q:
        where.append("(restaurant_name LIKE ? OR CAST(order_id AS TEXT) LIKE ? OR CAST(customer_id AS TEXT) LIKE ?)")
        params += [f"%{q}%"] * 3
    for arg, col in (("cuisine", "cuisine_type"), ("restaurant", "restaurant_name")):
        v = request.args.get(arg, "").strip()
        if v:
            where.append(f"{col} = ?"); params.append(v)
    day = request.args.get("day", "").strip()
    if day:
        if day not in ("Weekday", "Weekend"):
            raise BadRequest("'day' must be Weekday or Weekend")
        where.append("day_of_the_week = ?"); params.append(day)
    speed = request.args.get("speed", "").strip()
    if speed:
        if speed not in ("Fast", "Standard", "Slow"):
            raise BadRequest("'speed' must be Fast, Standard or Slow")
        where.append("delivery_speed = ?"); params.append(speed)
    for arg, op in (("min_delivery", ">="), ("max_delivery", "<=")):
        v = request.args.get(arg, "")
        if v != "":
            where.append(f"delivery_time {op} ?"); params.append(int_arg(arg, 0, 0, 500))
    rating = request.args.get("rating", "").strip()
    if rating:
        if rating == "none":
            where.append("rating IS NULL")
        elif rating in ("1", "2", "3", "4", "5"):
            where.append("rating = ?"); params.append(int(rating))
        else:
            raise BadRequest("'rating' must be 1-5 or 'none'")
    return ("WHERE " + " AND ".join(where)) if where else "", params


def sort_clause():
    col = request.args.get("sort", "order_id")
    if col not in SORTABLE:
        raise BadRequest("Cannot sort by '" + col[:40] + "'")
    direction = request.args.get("dir", "asc").lower()
    if direction not in ("asc", "desc"):
        raise BadRequest("'dir' must be asc or desc")
    # NULL ratings always go last so 'Not given' never looks like the lowest rating
    return f"ORDER BY ({col} IS NULL), {col} {direction.upper()}, order_id"


def err(msg, code=500):
    return jsonify({"error": msg, "status": code}), code


# ---------------------------------------------------------------- errors
@app.errorhandler(BadRequest)
def bad_request(e):
    return err(str(e), 400)


@app.errorhandler(sqlite3.Error)
def db_error(e):
    app.logger.exception("database error")
    if request.path.startswith("/api/"):
        return err("Database error. Run `python database/init_db.py` to rebuild it.", 503)
    return render_template("error.html", page="", code=503, title="Database unavailable",
                           message="The database could not be read. Rebuild it with python database/init_db.py."), 503


@app.errorhandler(HTTPException)
def http_error(e):
    if request.path.startswith("/api/"):
        return err(e.description if e.code != 404 else "Endpoint not found", e.code)
    return render_template("error.html", page="", code=e.code, title=e.name, message=e.description), e.code


@app.errorhandler(Exception)
def server_error(e):
    app.logger.exception("unhandled error")
    if request.path.startswith("/api/"):
        return err("Internal server error", 500)
    return render_template("error.html", page="", code=500, title="Something went wrong", message="The server hit an unexpected problem."), 500


# ---------------------------------------------------------------- pages
PAGES = {
    "/": ("index.html", "home"), "/dashboard": ("dashboard.html", "dashboard"),
    "/cleaning": ("cleaning.html", "cleaning"), "/visualizations": ("visualizations.html", "visualizations"),
    "/restaurants": ("restaurants.html", "restaurants"), "/cuisines": ("cuisines.html", "cuisines"),
    "/delivery": ("delivery.html", "delivery"), "/customers": ("customers.html", "customers"),
    "/sql-insights": ("sql_insights.html", "sql"), "/dataset": ("dataset.html", "dataset"),
    "/about": ("about.html", "about"),
}


def make_view(tpl, key):
    def view():
        extra = {"charts": CHARTS} if key == "visualizations" else {}
        return render_template(tpl, page=key, **extra)
    view.__name__ = "view_" + key
    return view


for path, (tpl, key) in PAGES.items():
    app.add_url_rule(path, endpoint="page_" + key, view_func=make_view(tpl, key))


# ---------------------------------------------------------------- API
@app.route("/api/health")
def health():
    n = query("SELECT COUNT(*) AS n FROM orders")[0]["n"]
    charts_ok = all(os.path.exists(os.path.join(CHART_DIR, c[0])) for c in CHARTS)
    return jsonify({"status": "ok", "database": "connected", "rows": n, "charts_present": charts_ok})


@app.route("/api/stats")
def stats():
    where, params = build_filters()
    return jsonify(query(f"""SELECT COUNT(*) AS total_orders, COUNT(DISTINCT customer_id) AS unique_customers,
        ROUND(AVG(cost_of_the_order),2) AS avg_cost, ROUND(SUM(cost_of_the_order),2) AS total_revenue,
        ROUND(AVG(delivery_time),2) AS avg_delivery, ROUND(AVG(food_preparation_time),2) AS avg_prep,
        COUNT(rating) AS ratings_available, COUNT(*)-COUNT(rating) AS ratings_missing,
        ROUND(AVG(rating),2) AS avg_rating, COUNT(DISTINCT restaurant_name) AS restaurants,
        COUNT(DISTINCT cuisine_type) AS cuisines FROM orders {where}""", params)[0])


@app.route("/api/dashboard")
def dashboard():
    """One call that returns everything the dashboard needs."""
    top_rest = query("""SELECT restaurant_name AS name, COUNT(*) AS orders FROM orders GROUP BY restaurant_name ORDER BY orders DESC, name LIMIT 8""")
    top_cui = query("""SELECT cuisine_type AS name, COUNT(*) AS orders FROM orders GROUP BY cuisine_type ORDER BY orders DESC LIMIT 8""")
    speed = query("""SELECT delivery_speed AS label, COUNT(*) AS orders FROM orders GROUP BY delivery_speed
        ORDER BY CASE delivery_speed WHEN 'Fast' THEN 1 WHEN 'Standard' THEN 2 ELSE 3 END""")
    ratings = query("""SELECT COALESCE(CAST(rating AS TEXT),'Not given') AS label, COUNT(*) AS orders FROM orders GROUP BY rating ORDER BY rating DESC""")
    weekly = query("""SELECT day_of_the_week AS day, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order),2) AS avg_cost,
        ROUND(AVG(delivery_time),2) AS avg_delivery, ROUND(AVG(food_preparation_time),2) AS avg_prep FROM orders GROUP BY day_of_the_week""")
    cust = query("""SELECT COUNT(*) AS customers, ROUND(AVG(n),2) AS avg_orders, SUM(CASE WHEN n=1 THEN 1 ELSE 0 END) AS one_time,
        SUM(CASE WHEN n>1 THEN 1 ELSE 0 END) AS repeat_customers, MAX(n) AS max_orders
        FROM (SELECT COUNT(*) AS n FROM orders GROUP BY customer_id)""")[0]
    deliv = query("SELECT MIN(delivery_time) AS min, MAX(delivery_time) AS max, ROUND(AVG(delivery_time),2) AS avg FROM orders")[0]
    return jsonify({"top_restaurants": top_rest, "top_cuisines": top_cui, "speed": speed, "ratings": ratings,
                    "weekly": weekly, "customers": cust, "delivery": deliv})


@app.route("/api/recent-orders")
def recent_orders():
    limit = int_arg("limit", 10, 1, 50)
    return jsonify(query(f"""SELECT {', '.join(ORDER_COLS)} FROM orders ORDER BY order_id DESC LIMIT ?""", (limit,)))


@app.route("/api/restaurants")
def restaurants():
    cuisine = request.args.get("cuisine", "").strip()
    name_q = request.args.get("q", "").strip()
    limit = int_arg("limit", 15, 1, 100)
    min_ratings = int_arg("min_ratings", 10, 1, 500)
    conds, p = [], []
    if cuisine:
        conds.append("cuisine_type = ?"); p.append(cuisine)
    if name_q:
        conds.append("restaurant_name LIKE ?"); p.append(f"%{name_q}%")
    w = ("WHERE " + " AND ".join(conds)) if conds else ""
    wr = "WHERE rating IS NOT NULL" + ("".join(" AND " + c for c in conds))
    top = query(f"""SELECT restaurant_name AS name, cuisine_type AS cuisine, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order),2) AS avg_cost,
        ROUND(AVG(delivery_time),1) AS avg_delivery, ROUND(AVG(rating),2) AS avg_rating, COUNT(rating) AS ratings
        FROM orders {w} GROUP BY restaurant_name ORDER BY orders DESC, name LIMIT ?""", p + [limit])
    best = query(f"""SELECT restaurant_name AS name, COUNT(rating) AS ratings, ROUND(AVG(rating),2) AS avg_rating
        FROM orders {wr} GROUP BY restaurant_name HAVING COUNT(rating) >= ? ORDER BY avg_rating DESC, ratings DESC, name LIMIT 10""", p + [min_ratings])
    total = query(f"SELECT COUNT(DISTINCT restaurant_name) AS n FROM orders {w}", p)[0]["n"]
    return jsonify({"top_by_orders": top, "best_rated": best, "total_restaurants": total,
                    "min_ratings": min_ratings, "cuisine": cuisine or None, "query": name_q or None})


@app.route("/api/cuisines")
def cuisines():
    rows = query("""SELECT cuisine_type AS name, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order),2) AS avg_cost,
        ROUND(AVG(delivery_time),1) AS avg_delivery, ROUND(AVG(food_preparation_time),1) AS avg_prep,
        ROUND(AVG(rating),2) AS avg_rating, COUNT(rating) AS ratings, COUNT(DISTINCT restaurant_name) AS restaurants
        FROM orders GROUP BY cuisine_type ORDER BY orders DESC""")
    total = sum(r["orders"] for r in rows) or 1
    for r in rows:
        r["share"] = round(r["orders"] / total * 100, 1)
    return jsonify(rows)


@app.route("/api/delivery")
def delivery():
    where, params = build_filters()
    base = f"FROM orders {where}"
    count = query(f"SELECT COUNT(*) AS n {base}", params)[0]["n"]
    if count == 0:
        return jsonify({"empty": True, "histogram": [], "speed": [], "by_day": [], "summary": None, "slowest_cuisines": [], "matching_orders": 0})
    hist = query(f"SELECT delivery_time AS minutes, COUNT(*) AS orders {base} GROUP BY delivery_time ORDER BY delivery_time", params)
    speed = query(f"""SELECT delivery_speed AS label, COUNT(*) AS orders {base} GROUP BY delivery_speed
        ORDER BY CASE delivery_speed WHEN 'Fast' THEN 1 WHEN 'Standard' THEN 2 ELSE 3 END""", params)
    by_day = query(f"""SELECT day_of_the_week AS day, ROUND(AVG(delivery_time),2) AS avg_delivery,
        ROUND(AVG(food_preparation_time),2) AS avg_prep, ROUND(AVG(total_time),2) AS avg_total, COUNT(*) AS orders
        {base} GROUP BY day_of_the_week""", params)
    summ = query(f"""SELECT ROUND(AVG(delivery_time),2) AS avg, MIN(delivery_time) AS min, MAX(delivery_time) AS max,
        ROUND(AVG(total_time),2) AS avg_total {base}""", params)[0]
    slowest = query(f"""SELECT cuisine_type AS name, ROUND(AVG(delivery_time),1) AS avg_delivery, COUNT(*) AS orders {base}
        GROUP BY cuisine_type HAVING COUNT(*) >= 10 ORDER BY avg_delivery DESC LIMIT 6""", params)
    return jsonify({"empty": False, "histogram": hist, "speed": speed, "by_day": by_day, "summary": summ,
                    "slowest_cuisines": slowest, "matching_orders": count})


@app.route("/api/weekly")
def weekly():
    return jsonify(query("""SELECT day_of_the_week AS day, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order),2) AS avg_cost,
        ROUND(AVG(delivery_time),2) AS avg_delivery, ROUND(AVG(food_preparation_time),2) AS avg_prep FROM orders GROUP BY day_of_the_week"""))


@app.route("/api/ratings")
def ratings():
    return jsonify(query("SELECT COALESCE(CAST(rating AS TEXT),'Not given') AS label, COUNT(*) AS orders FROM orders GROUP BY rating ORDER BY rating DESC"))


@app.route("/api/customers")
def customers():
    top = query("""SELECT customer_id, COUNT(*) AS orders, ROUND(SUM(cost_of_the_order),2) AS total_spent,
        ROUND(AVG(cost_of_the_order),2) AS avg_cost FROM orders GROUP BY customer_id ORDER BY orders DESC, total_spent DESC LIMIT 10""")
    freq = query("""SELECT n AS orders_per_customer, COUNT(*) AS customers FROM
        (SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id) GROUP BY n ORDER BY n""")
    s = query("""SELECT COUNT(*) AS customers, ROUND(AVG(n),2) AS avg_orders,
        SUM(CASE WHEN n=1 THEN 1 ELSE 0 END) AS one_time, SUM(CASE WHEN n>1 THEN 1 ELSE 0 END) AS repeat_customers,
        MAX(n) AS max_orders FROM (SELECT COUNT(*) AS n FROM orders GROUP BY customer_id)""")[0]
    spend = query("""SELECT ROUND(AVG(t),2) AS avg_spend, ROUND(MAX(t),2) AS max_spend
        FROM (SELECT SUM(cost_of_the_order) AS t FROM orders GROUP BY customer_id)""")[0]
    return jsonify({"top_customers": top, "frequency": freq, "summary": {**s, **spend}})


@app.route("/api/cleaning-report")
def cleaning_report():
    with open(REPORT_PATH, encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/api/sql")
def sql_insights():
    out = []
    for q in load_named_queries():
        rows = query(q["sql"])
        out.append({**q, "columns": list(rows[0].keys()) if rows else [], "rows": rows})
    return jsonify(out)


@app.route("/api/filters")
def filters():
    return jsonify({
        "cuisines": [r["cuisine_type"] for r in query("SELECT DISTINCT cuisine_type FROM orders ORDER BY cuisine_type")],
        "restaurants": [r["restaurant_name"] for r in query("SELECT DISTINCT restaurant_name FROM orders ORDER BY restaurant_name")],
        "delivery_range": query("SELECT MIN(delivery_time) AS min, MAX(delivery_time) AS max FROM orders")[0],
    })


@app.route("/api/dataset")
def dataset():
    page = int_arg("page", 1, 1, 10**6)
    size = int_arg("size", 15, 5, 100)
    where, params = build_filters()
    order = sort_clause()
    total = query(f"SELECT COUNT(*) AS n FROM orders {where}", params)[0]["n"]
    rows = query(f"SELECT {', '.join(ORDER_COLS)}, total_time FROM orders {where} {order} LIMIT ? OFFSET ?", params + [size, (page - 1) * size])
    pages = max((total + size - 1) // size, 1)
    return jsonify({"rows": rows, "total": total, "page": page, "size": size, "pages": pages})


@app.route("/api/dataset/export")
def dataset_export():
    """CSV download of the records that match the current filters."""
    where, params = build_filters()
    rows = query(f"SELECT {', '.join(ORDER_COLS)} FROM orders {where} {sort_clause()}", params)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(ORDER_COLS)
    for r in rows:
        w.writerow(["" if r[c] is None else r[c] for c in ORDER_COLS])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=food_orders_filtered.csv", "X-Row-Count": str(len(rows))})


@app.route("/api/charts")
def charts_manifest():
    items = [{"file": f, "title": t, "description": d, "url": f"/static/charts/{f}",
              "exists": os.path.exists(os.path.join(CHART_DIR, f))} for f, t, d in CHARTS]
    return jsonify({"charts": items, "all_present": all(i["exists"] for i in items)})


# ---------------------------------------------------------------- downloads
@app.route("/download/cleaned-dataset")
def download_cleaned():
    return send_from_directory(DATA_DIR, "cleaned_food_order.csv", as_attachment=True, mimetype="text/csv")


@app.route("/download/original-dataset")
def download_original():
    return send_from_directory(DATA_DIR, "food_order.csv", as_attachment=True, mimetype="text/csv")


@app.route("/download/cleaning-report")
def download_report():
    fmt = request.args.get("format", "txt")
    if fmt == "json":
        return send_from_directory(DATA_DIR, "cleaning_report.json", as_attachment=True, mimetype="application/json")
    if fmt != "txt":
        abort(400, "format must be txt or json")
    return send_from_directory(DATA_DIR, "cleaning_report.txt", as_attachment=True, mimetype="text/plain")


ensure_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
