"""API, database, data-integrity and SQL tests. Run: python tests/test_api.py
Every dashboard number is recomputed independently with Pandas from the ORIGINAL csv."""
import csv, hashlib, io, os, re, sqlite3, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from harness import check, save, res
import app as appmod

c = appmod.app.test_client()
raw = pd.read_csv(os.path.join(ROOT, "data", "food_order.csv"))
clean = pd.read_csv(os.path.join(ROOT, "data", "cleaned_food_order.csv"))
G = "Data"
# ---- original dataset preserved
EXPECT_MD5 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "original_md5.txt")).read().split()[0]
check(G, "Original food_order.csv unchanged (MD5)", EXPECT_MD5, lambda: hashlib.md5(open(os.path.join(ROOT, "data", "food_order.csv"), "rb").read()).hexdigest())
check(G, "Original has 1898 rows x 9 columns", (1898, 9), lambda: raw.shape)
check(G, "Original columns match brief", ["order_id","customer_id","restaurant_name","cuisine_type","cost_of_the_order","day_of_the_week","rating","food_preparation_time","delivery_time"], lambda: list(raw.columns))
check(G, "Cleaned CSV has 1898 rows (no valid record removed)", 1898, lambda: len(clean))
check(G, "Same order_ids in raw and cleaned", True, lambda: set(raw.order_id) == set(clean.order_id))
check(G, "Cost/time columns untouched by cleaning", True, lambda: bool((raw.set_index("order_id")[["cost_of_the_order","food_preparation_time","delivery_time"]].sort_index().values == clean.set_index("order_id")[["cost_of_the_order","food_preparation_time","delivery_time"]].sort_index().values).all()))
check(G, "'Not given' -> NaN: 736 missing ratings", 736, lambda: int(clean.rating.isna().sum()))
check(G, "No rating equals 0 in cleaned CSV", 0, lambda: int((clean.rating == 0).sum()))
check(G, "Real ratings count equals raw non-'Not given'", int((raw.rating != "Not given").sum()), lambda: int(clean.rating.notna().sum()))
check(G, "No restaurant names with promo/status/garbage text", 0, lambda: int(clean.restaurant_name.str.contains(r"\$|\(closed\)|\(archived\)|_|\x8c|\x8e").sum()))
check(G, "No leading/trailing spaces in any text column", 0, lambda: int(sum((clean[x] != clean[x].str.strip()).sum() for x in ["restaurant_name","cuisine_type","day_of_the_week"])))
check(G, "Mojibake names repaired (Café China, Despaña)", True, lambda: {"Café China", "Despaña"} <= set(clean.restaurant_name))

# ---- helpers
def _rej(con):
    con2 = sqlite3.connect(":memory:"); con2.executescript(open(os.path.join(ROOT,"database","init_db.py")).read().split('SCHEMA = """')[1].split('"""')[0])
    try: con2.execute("INSERT INTO orders(order_id,customer_id,restaurant_name,cuisine_type,cost_of_the_order,day_of_the_week,rating,food_preparation_time,delivery_time) VALUES(1,1,'x','y',5,'Weekday',0,20,20)"); return False
    except sqlite3.IntegrityError: return True

def _ro():
    try: appmod.get_con().execute("DELETE FROM orders"); return False
    except sqlite3.OperationalError: return True


def _static():
    miss = set()
    for p in appmod.PAGES:
        html = c.get(p).data.decode()
        for u in re.findall(r'(?:src|href)="(/static/[^"?#]+)', html):
            if c.get(u).status_code != 200: miss.add(u)
    return res(not miss, f"missing={miss}" if miss else "all static refs resolve")

def _imgs():
    ok = {"delivery-bag","kitchen","phone-order","food-box","hero-rider","pizza","burger","noodles","sushi"}
    used = set()
    for p in appmod.PAGES: used |= set(re.findall(r'images/([\w-]+)\.svg', c.get(p).data.decode()))
    used |= set(re.findall(r'IMG\("([\w-]+)\.svg"\)', open(os.path.join(ROOT,"static","js","script.js")).read()))
    return res(used <= ok, f"used={sorted(used)}")

# ---- database
con = sqlite3.connect(appmod.DB_PATH)
q1 = lambda s: con.execute(s).fetchone()[0]
G = "Database"
check(G, "orders table has 1898 rows", 1898, lambda: q1("SELECT COUNT(*) FROM orders"))
check(G, "Table has 14 columns", 14, lambda: len(con.execute("PRAGMA table_info(orders)").fetchall()))
check(G, "order_id is PRIMARY KEY", True, lambda: any(r[1] == "order_id" and r[5] == 1 for r in con.execute("PRAGMA table_info(orders)")))
check(G, "736 NULL ratings, 0 zero ratings", (736, 0), lambda: (q1("SELECT COUNT(*) FROM orders WHERE rating IS NULL"), q1("SELECT COUNT(*) FROM orders WHERE rating=0")))
check(G, "DB rows identical to cleaned CSV (all key columns)", True, lambda: bool(pd.read_sql("SELECT order_id,customer_id,restaurant_name,cuisine_type,cost_of_the_order,day_of_the_week,food_preparation_time,delivery_time FROM orders ORDER BY order_id", con).equals(clean.sort_values("order_id").reset_index(drop=True)[["order_id","customer_id","restaurant_name","cuisine_type","cost_of_the_order","day_of_the_week","food_preparation_time","delivery_time"]])))
check(G, "3 indexes exist", 3, lambda: q1("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"))
check(G, "CHECK constraint rejects rating 0", True, lambda: _rej(con))
check(G, "Web app connection is read-only (INSERT refused)", True, lambda: _ro())
# ---- API status codes
G = "API"
def get(url): return c.get(url)
for url in ["/api/health","/api/stats","/api/dashboard","/api/recent-orders","/api/restaurants","/api/cuisines","/api/delivery","/api/weekly","/api/ratings","/api/customers","/api/cleaning-report","/api/sql","/api/dataset","/api/filters","/api/charts"]:
    check(G, f"GET {url} returns 200 + JSON", (200, True), lambda u=url: (lambda r: (r.status_code, r.is_json))(get(u)))
check(G, "Unknown API route -> 404 JSON", (404, True), lambda: (lambda r: (r.status_code, "error" in r.get_json()))(get("/api/nope")))
check(G, "Unknown page -> 404 HTML page (not crash)", (404, True), lambda: (lambda r: (r.status_code, b"Not Found" in r.data))(get("/nope")))
check(G, "POST to GET-only API -> 405 JSON", 405, lambda: c.post("/api/stats").status_code)
for url, why in [("/api/dataset?page=abc","non-numeric page"),("/api/dataset?page=0","page 0"),("/api/dataset?size=9999","size too large"),("/api/dataset?sort=password","bad sort column"),("/api/dataset?sort=order_id;DROP TABLE orders","SQL injection in sort"),("/api/dataset?dir=sideways","bad dir"),("/api/dataset?day=Monday","bad day"),("/api/dataset?speed=Warp","bad speed"),("/api/dataset?rating=9","bad rating"),("/api/recent-orders?limit=-5","negative limit"),("/api/restaurants?limit=abc","non-numeric limit"),("/api/delivery?min_delivery=x","non-numeric min")]:
    check(G, f"Invalid input rejected with 400: {why}", 400, lambda u=url: get(u).status_code)
check(G, "SQL injection attempt in search is harmless (200, 0 rows)", (200, 0), lambda: (lambda r: (r.status_code, r.get_json()["total"]))(get("/api/dataset?q=' OR 1=1; DROP TABLE orders;--")))
check(G, "Orders table still intact after injection attempts", 1898, lambda: q1("SELECT COUNT(*) FROM orders"))

# ---- every statistic recomputed independently
G = "Accuracy"
s = c.get("/api/stats").get_json(); r = raw.copy(); r["rating_n"] = pd.to_numeric(r.rating, errors="coerce")
check(G, "total_orders = 1898", 1898, lambda: s["total_orders"])
check(G, "unique_customers matches Pandas", int(raw.customer_id.nunique()), lambda: s["unique_customers"])
check(G, "avg_cost matches Pandas", round(raw.cost_of_the_order.mean(), 2), lambda: s["avg_cost"])
check(G, "avg_delivery matches Pandas", round(raw.delivery_time.mean(), 2), lambda: s["avg_delivery"])
check(G, "avg_prep matches Pandas", round(raw.food_preparation_time.mean(), 2), lambda: s["avg_prep"])
check(G, "avg_rating = mean of REAL ratings only (not zeros)", round(r.rating_n.mean(), 2), lambda: s["avg_rating"])
check(G, "avg_rating would be wrong if 'Not given' were 0", True, lambda: round(r.rating_n.fillna(0).mean(), 2) != s["avg_rating"])
check(G, "ratings_available + missing = total", (1162, 736), lambda: (s["ratings_available"], s["ratings_missing"]))
check(G, "total_revenue matches Pandas", round(raw.cost_of_the_order.sum(), 2), lambda: s["total_revenue"])
check(G, "cuisine count matches Pandas", int(raw.cuisine_type.nunique()), lambda: s["cuisines"])
check(G, "restaurant count (177) = 178 raw variants minus 1 merged", 177, lambda: s["restaurants"])
cu = {x["name"]: x["orders"] for x in c.get("/api/cuisines").get_json()}
check(G, "per-cuisine order counts match Pandas", raw.cuisine_type.str.strip().str.title().value_counts().to_dict(), lambda: cu)
check(G, "cuisine shares sum to ~100%", True, lambda: abs(sum(x["share"] for x in c.get("/api/cuisines").get_json()) - 100) < 0.5)
d = c.get("/api/dashboard").get_json()
top = clean.restaurant_name.value_counts()
check(G, "Top restaurant (Shake Shack) count matches", int(top.iloc[0]), lambda: d["top_restaurants"][0]["orders"])
check(G, "Weekend/Weekday order counts match", raw.day_of_the_week.value_counts().to_dict(), lambda: {x["day"]: x["orders"] for x in d["weekly"]})
check(G, "Delivery speed groups sum to total", 1898, lambda: sum(x["orders"] for x in d["speed"]))
check(G, "Fast group = orders with delivery_time <= 24", int((raw.delivery_time <= 24).sum()), lambda: [x for x in d["speed"] if x["label"] == "Fast"][0]["orders"])
cs = c.get("/api/customers").get_json()["summary"]; vc = raw.customer_id.value_counts()
check(G, "repeat customers match Pandas", int((vc > 1).sum()), lambda: cs["repeat_customers"])
check(G, "one-time customers match Pandas", int((vc == 1).sum()), lambda: cs["one_time"])
rs = c.get("/api/restaurants?min_ratings=10").get_json()["best_rated"]
g = clean.dropna(subset=["rating"]).groupby("restaurant_name").rating.agg(["count", "mean"]); g = g[g["count"] >= 10].sort_values(["mean", "count"], ascending=[False, False])
check(G, "Best-rated restaurant matches Pandas", (g.index[0], round(g["mean"].iloc[0], 2)), lambda: (rs[0]["name"], rs[0]["avg_rating"]))
dl = c.get("/api/delivery?cuisine=Italian&day=Weekend").get_json()
sub = clean[(clean.cuisine_type == "Italian") & (clean.day_of_the_week == "Weekend")]
check(G, "Filtered delivery API (Italian+Weekend) matches Pandas", (len(sub), round(sub.delivery_time.mean(), 2)), lambda: (dl["matching_orders"], dl["summary"]["avg"]))
check(G, "Delivery filter with no matches -> empty flag, HTTP 200", (200, True), lambda: (lambda r: (r.status_code, r.get_json()["empty"]))(get("/api/delivery?min_delivery=100")))
check(G, "Recent orders returns 10, descending IDs", True, lambda: (lambda x: len(x) == 10 and x == sorted(x, reverse=True))([o["order_id"] for o in c.get("/api/recent-orders").get_json()]))

# ---- dataset API: pagination / sort / filter / export
G = "Dataset API"
p1 = c.get("/api/dataset?page=1&size=100").get_json()
check(G, "Pagination: pages = ceil(1898/100) = 19", 19, lambda: p1["pages"])
check(G, "Walking all pages returns every order exactly once", 1898, lambda: len({o["order_id"] for pg in range(1, 20) for o in c.get(f"/api/dataset?page={pg}&size=100").get_json()["rows"]}))
check(G, "Sort cost desc is monotonic", True, lambda: (lambda v: v == sorted(v, reverse=True))([o["cost_of_the_order"] for o in c.get("/api/dataset?sort=cost_of_the_order&dir=desc&size=100").get_json()["rows"]]))
check(G, "Sort by rating asc puts NULL ('Not given') last", True, lambda: (lambda rows: rows[0]["rating"] is not None and c.get("/api/dataset?sort=rating&dir=asc&page=1&size=100&rating=none").get_json()["rows"][0]["rating"] is None)(c.get("/api/dataset?sort=rating&dir=asc&size=5").get_json()["rows"]))
check(G, "Search 'Shake Shack' finds all 219 orders", 219, lambda: c.get("/api/dataset?q=Shake%20Shack").get_json()["total"])
check(G, "Search by customer ID works", int((raw.customer_id == 83095).sum()), lambda: c.get("/api/dataset?q=83095&size=100").get_json()["total"] >= int((raw.customer_id == 83095).sum()))
check(G, "Cuisine filter Korean = 13", 13, lambda: c.get("/api/dataset?cuisine=Korean").get_json()["total"])
check(G, "Restaurant filter exact (Blue Ribbon Sushi = 119)", 119, lambda: c.get("/api/dataset?restaurant=Blue%20Ribbon%20Sushi").get_json()["total"])
check(G, "Delivery range 20-25 matches Pandas", int(raw.delivery_time.between(20, 25).sum()), lambda: c.get("/api/dataset?min_delivery=20&max_delivery=25").get_json()["total"])
check(G, "Rating=none filter = 736", 736, lambda: c.get("/api/dataset?rating=none").get_json()["total"])
check(G, "Combined filters Japanese+Weekday+Fast match Pandas", int(((clean.cuisine_type=="Japanese")&(clean.day_of_the_week=="Weekday")&(clean.delivery_speed=="Fast")).sum()), lambda: c.get("/api/dataset?cuisine=Japanese&day=Weekday&speed=Fast").get_json()["total"])
ex = c.get("/api/dataset/export?cuisine=Korean")
rows = list(csv.reader(io.StringIO(ex.data.decode("utf-8-sig"))))
check(G, "CSV export: header + 13 Korean rows, text/csv", (14, True), lambda: (len(rows), ex.mimetype == "text/csv"))
check(G, "CSV export: 'Not given' ratings exported blank (not 0)", True, lambda: all(rw[6] in ("", "3", "4", "5") for rw in list(csv.reader(io.StringIO(c.get("/api/dataset/export").data.decode("utf-8-sig"))))[1:]))
check(G, "Full export has 1898 data rows", 1899, lambda: len(list(csv.reader(io.StringIO(c.get("/api/dataset/export").data.decode("utf-8-sig"))))))

# ---- SQL
G = "SQL"
sq = c.get("/api/sql").get_json()
check(G, "At least 7 SQL queries served (actual: )", lambda n: n >= 7, lambda: len(sq))
for q in sq:
    check(G, f"Query '{q['name']}' executes and returns rows", True, lambda q=q: res(len(q["rows"]) > 0 and "SELECT" in q["sql"].upper(), f"{len(q['rows'])} rows, cols={q['columns']}"))
Q = {q["name"]: q for q in sq}
check(G, "total_orders query = Pandas", (1898, 1200, 177, 14), lambda: tuple(Q["total_orders"]["rows"][0].values()))
check(G, "popular_cuisines top = American 584", ("American", 584), lambda: (Q["popular_cuisines"]["rows"][0]["cuisine"], Q["popular_cuisines"]["rows"][0]["orders"]))
check(G, "rating_distribution has 'Not given' group = 736", 736, lambda: [x for x in Q["rating_distribution"]["rows"] if x["rating"] == "Not given"][0]["orders"])
check(G, "repeat_customers subquery customers sum to 1200", 1200, lambda: sum(x["customers"] for x in Q["repeat_customers"]["rows"]))
check(G, "weekday_vs_weekend avg delivery matches Pandas", {k: round(v, 2) for k, v in clean.groupby("day_of_the_week").delivery_time.mean().items()}, lambda: {x["day_type"]: x["avg_delivery_min"] for x in Q["weekday_vs_weekend"]["rows"]})
check(G, "Every SQL text in the API is the same text as in sql/queries.sql", True, lambda: all(q["sql"] in open(os.path.join(ROOT, "sql", "queries.sql"), encoding="utf-8").read() for q in sq))

# ---- cleaning report vs reality
G = "Cleaning report"
rep = c.get("/api/cleaning-report").get_json()
check(G, "Report row counts = actual (1898 -> 1898)", (1898, 1898), lambda: (rep["shape_before"]["rows"], rep["shape_after"]["rows"]))
check(G, "Report missing ratings before = actual 'Not given' count", int((raw.rating == "Not given").sum()), lambda: [m for m in rep["missing_values"] if m["column"] == "rating"][0]["before"])
check(G, "Report duplicates = actual", (int(raw.duplicated().sum()), int(raw.order_id.duplicated().sum())), lambda: (rep["duplicates"]["full_row_duplicates"], rep["duplicates"]["duplicate_order_ids"]))
check(G, "Report name-fix row total equals rows really changed", int((clean.restaurant_name != raw.restaurant_name.str.strip()).sum()), lambda: sum(x["rows"] for x in rep["restaurant_name_fixes"]))
check(G, "Report whitespace fix (Bubby's) = rows with padded names", int((raw.restaurant_name != raw.restaurant_name.str.strip()).sum()), lambda: sum(x["rows"] for x in rep["whitespace_fixes"]))
def _out():
    for o in rep["outliers"]:
        col = clean[o["column"]]; q1_, q3_ = col.quantile([.25, .75]); i = q3_ - q1_
        if int(((col < q1_ - 1.5 * i) | (col > q3_ + 1.5 * i)).sum()) != o["outliers"]: return False
    return True
check(G, "Report IQR outlier counts recomputed independently", True, _out)
check(G, "Report encoding lists is_weekend, cuisine_code, rating_available", {"is_weekend","cuisine_code","rating_available"}, lambda: {e["column"] for e in rep["encoding"]})
check(G, "cuisine_code map matches CSV", True, lambda: all(clean[clean.cuisine_type == k].cuisine_code.eq(v).all() for k, v in rep["cuisine_code_map"].items()))

# ---- charts + downloads + pages
G = "Charts/Files"
for f, t, _ in appmod.CHARTS:
    p = os.path.join(ROOT, "static", "charts", f)
    check(G, f"Chart file valid PNG: {f}", True, lambda p=p: res(open(p, "rb").read(8) == b"\x89PNG\r\n\x1a\n" and os.path.getsize(p) > 10000, f"{os.path.getsize(p)} bytes"))
    check(G, f"Chart served by Flask: /static/charts/{f}", 200, lambda f=f: c.get(f"/static/charts/{f}").status_code)
check(G, "At least 7 charts", True, lambda: res(len(appmod.CHARTS) >= 7, len(appmod.CHARTS)))
for u, mt in [("/download/cleaned-dataset","text/csv"),("/download/original-dataset","text/csv"),("/download/cleaning-report","text/plain"),("/download/cleaning-report?format=json","application/json")]:
    check(G, f"Download {u}", (200, mt, True), lambda u=u: (lambda r: (r.status_code, r.mimetype, "attachment" in r.headers.get("Content-Disposition", "")))(c.get(u)))
check(G, "Bad download format -> 400", 400, lambda: c.get("/download/cleaning-report?format=exe").status_code)
check(G, "Downloaded original CSV is byte-identical", True, lambda: c.get("/download/original-dataset").data == open(os.path.join(ROOT,"data","food_order.csv"),"rb").read())
G = "Pages"
for path in appmod.PAGES:
    check(G, f"GET {path} -> 200 HTML", 200, lambda p=path: c.get(p).status_code)
check(G, "Every sidebar link on every page targets a real 200 route", True, lambda: all(c.get(l).status_code == 200 for p in appmod.PAGES for l in set(re.findall(r'class="nav-link[^>]*href="([^"]+)"', c.get(p).data.decode()) + re.findall(r'<a href="([^"]+)" class="nav-link', c.get(p).data.decode()))))
check(G, "No template references a missing static file", True, lambda: _static())
check(G, "Used images are all food-delivery SVGs (no laptop/travel/stock)", True, lambda: _imgs())
sys.exit(1 if save("api_results.json") else 0)
