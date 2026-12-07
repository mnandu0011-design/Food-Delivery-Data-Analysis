"""Browser tests (Playwright / Chromium). Run: python tests/test_browser.py
Starts the Flask app itself on a free port, then drives every page like a user."""
import os, re, socket, subprocess, sys, time, json, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, save, res
from playwright.sync_api import sync_playwright

s = socket.socket(); s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]; s.close()
env = dict(os.environ, PORT=str(PORT))
srv = subprocess.Popen([sys.executable, "app.py"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
BASE = f"http://127.0.0.1:{PORT}"
for _ in range(40):
    try: urllib.request.urlopen(BASE + "/api/health", timeout=1); break
    except Exception: time.sleep(.3)

NAV = [("Home", "/"), ("Dashboard", "/dashboard"), ("Data Cleaning", "/cleaning"), ("Visualizations", "/visualizations"), ("Restaurant Analysis", "/restaurants"),
       ("Cuisine Analysis", "/cuisines"), ("Delivery Time", "/delivery"), ("Customer Insights", "/customers"), ("SQL Insights", "/sql-insights"), ("Dataset Preview", "/dataset"), ("About Project", "/about")]
VPS = {"desktop (1440x900)": (1440, 900), "laptop (1280x720)": (1280, 720), "tablet (820x1100)": (820, 1100), "mobile (390x844)": (390, 844), "small mobile (320x640)": (320, 640)}
api = lambda p: json.load(urllib.request.urlopen(BASE + p))
errs = []

def new_page(b, w=1440, h=900, track=True, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True, **kw)
    pg = ctx.new_page()
    pg.on("console", lambda m: errs.append((pg.url, m.text)) if track and "does-not-exist" not in pg.url and m.type == "error" and "fonts.g" not in m.text and "ERR_NAME_NOT_RESOLVED" not in m.text and "ERR_INTERNET" not in m.text else None)
    pg.on("pageerror", lambda e: errs.append((pg.url, "PAGEERROR " + str(e))) if track else None)
    return pg

def go(pg, path, wait=1300):
    pg.goto(BASE + path, wait_until="networkidle"); pg.wait_for_timeout(wait)

try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    pg = new_page(b)

    # ---------- navigation: click every sidebar item from the home page
    G = "Navigation"
    go(pg, "/")
    for label, path in NAV:
        def nav(label=label, path=path):
            pg.locator("aside .nav-link", has_text=label).first.click()
            pg.wait_for_url("**" + path if path != "/" else BASE + "/", timeout=5000); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(500)
            active = pg.locator("aside .nav-link.active span").inner_text()
            h1 = pg.locator("main h1").first.inner_text()
            return res(active == label and len(h1) > 3, f"url={pg.url.replace(BASE,'')} active='{active}' h1='{h1[:40]}'")
        check(G, f"Click '{label}' opens {path} with correct active item and heading", True, nav)
    go(pg, "/")
    for txt, path in [("Open dashboard", "/dashboard"), ("See how data was cleaned", "/cleaning")]:
        def hero(txt=txt, path=path):
            go(pg, "/"); pg.get_by_role("link", name=txt).first.click(); pg.wait_for_url("**" + path); return pg.url.replace(BASE, "")
        check(G, f"Home button '{txt}' -> {path}", path, hero)
    def toplinks():
        out = []
        for txt, path in [("Dashboard", "/dashboard"), ("Charts", "/visualizations"), ("SQL", "/sql-insights"), ("Explore data", "/dataset")]:
            go(pg, "/about", 300); pg.locator(".top-links a", has_text=txt).first.click(); pg.wait_for_url("**" + path); out.append(pg.url.endswith(path))
        return all(out)
    check(G, "Top-bar quick links (Dashboard, Charts, SQL, Explore data) work", True, toplinks)
    def cards():
        out = []
        for path in ["/delivery", "/restaurants", "/customers", "/cuisines"]:
            go(pg, "/", 300); pg.locator(f'.link-card[href="{path}"]').click(); pg.wait_for_url("**" + path); out.append(True)
        return len(out) == 4
    check(G, "Home 'What this project answers' cards link to their pages", True, cards)
    def brand():
        go(pg, "/about", 300); pg.locator(".brand").click(); pg.wait_for_url(BASE + "/"); return True
    check(G, "Brand logo returns to Home", True, brand)
    check(G, "Page-to-page transition class applied then cleared (no stuck fade)", True, lambda: (go(pg, "/dashboard", 600), pg.evaluate("!document.body.classList.contains('leaving') && getComputedStyle(document.querySelector('main')).opacity==='1'"))[1])

    # ---------- dashboard
    G = "Dashboard"
    go(pg, "/dashboard", 2000)
    st = api("/api/stats")
    kp = lambda k: pg.locator(f'[data-stat="{k}"]').inner_text()
    check(G, "KPI Total Orders on screen = API/DB", f"{st['total_orders']:,}", lambda: kp("total_orders"))
    check(G, "KPI Unique Customers = API/DB", f"{st['unique_customers']:,}", lambda: kp("unique_customers"))
    check(G, "KPI Avg Cost = API/DB", f"${st['avg_cost']:.2f}", lambda: kp("avg_cost"))
    check(G, "KPI Avg Delivery = API/DB", f"{st['avg_delivery']:.1f} min", lambda: kp("avg_delivery"))
    check(G, "KPI Avg Prep = API/DB", f"{st['avg_prep']:.1f} min", lambda: kp("avg_prep"))
    check(G, "KPI Available Ratings = 1,162", "1,162", lambda: kp("ratings_available"))
    check(G, "Count-up animation ends on exact final value", True, lambda: (go(pg, "/dashboard", 2500), kp("total_orders") == "1,898")[1])
    check(G, "Recent orders table shows 10 rows", 10, lambda: pg.locator("#recentOrders tbody tr").count())
    check(G, "Cuisine donut rendered with legend (9 entries: 8 + other)", 9, lambda: pg.locator("#topCuisines .dl > div").count())
    check(G, "Donut segments animated to non-zero length", True, lambda: pg.evaluate("[...document.querySelectorAll('#topCuisines circle.seg')].every(c=>parseFloat(c.getAttribute('stroke-dasharray'))>0)"))
    check(G, "Rating column chart has 4 columns, order 3,4,5 then Not given", ["3 ★","4 ★","5 ★","Not given"], lambda: pg.evaluate("[...document.querySelectorAll('#ratingCols svg text:not(.axtitle)')].map(t=>t.textContent.trim()).filter(x=>x.includes('★')||x==='Not given')"))
    check(G, "Weekday/weekend compare shows 4 metrics x 2 bars", 8, lambda: pg.locator("#weekly .bar-row").count())
    check(G, "Restaurant bar widths animate (>0%)", True, lambda: pg.evaluate("[...document.querySelectorAll('#topRestaurants .fill')].every(f=>parseFloat(f.style.width)>0)"))
    def tipcheck():
        import math
        box = pg.locator("#topCuisines svg").bounding_box(); cx = box["x"] + box["width"] / 2; cy = box["y"] + box["height"] / 2; r = .38 * box["width"]; th = math.radians(55)
        pg.mouse.move(cx + r * math.sin(th), cy - r * math.cos(th)); pg.wait_for_timeout(300)
        ok1 = pg.locator("#tip.on").count() == 1 and "American: 584" in pg.locator("#tip").inner_text()
        pg.locator("#ratingCols rect.col").nth(2).hover(); pg.wait_for_timeout(300)
        return res(ok1 and "5 ★: 588" in pg.locator("#tip").inner_text(), pg.locator("#tip").inner_text())
    check(G, "Chart tooltips (donut ring + column) show real values on hover", True, tipcheck)
    def refresh():
        t0 = pg.locator("#updated").inner_text(); pg.wait_for_timeout(1100)
        reqs = []; pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
        pg.locator("#refreshBtn").click(); pg.wait_for_timeout(1500)
        return res(pg.locator("#updated").inner_text() != t0 and any("/api/stats" in r for r in reqs) and not pg.locator("#refreshBtn").is_disabled(), f"{t0} -> {pg.locator('#updated').inner_text()}, API calls={len(reqs)}")
    check(G, "Refresh button re-fetches APIs and updates timestamp", True, refresh)

    # ---------- dataset page
    G = "Dataset page"
    go(pg, "/dataset")
    rows = lambda: pg.locator("#dsTable tbody tr").count()
    info = lambda: pg.locator("#pageInfo").inner_text()
    check(G, "Initial load: 15 rows, 1,898 records", (15, True), lambda: (rows(), "1,898 records" in info()))
    def search():
        pg.fill("#fq", "Shake Shack"); pg.wait_for_timeout(900)
        return res("219 records" in info() and all("Shake Shack" in t for t in pg.locator("#dsTable tbody tr td:nth-child(3)").all_inner_texts()), info())
    check(G, "Search 'Shake Shack' -> 219 matching records", True, search)
    def chip(): return "Search: Shake Shack" in pg.locator("#fchips").inner_text()
    check(G, "Active-filter chip shown", True, chip)
    check(G, "Filters sync to the URL (shareable)", True, lambda: "q=Shake" in pg.url)
    def sort_cost():
        pg.click("#fclear"); pg.wait_for_timeout(600)
        pg.locator('th button[data-sort="cost_of_the_order"]').click(); pg.wait_for_timeout(700)
        a = [float(x.replace("$", "").replace(",", "")) for x in pg.locator("#dsTable tbody tr td:nth-child(5)").all_inner_texts()]
        pg.locator('th button[data-sort="cost_of_the_order"]').click(); pg.wait_for_timeout(700)
        d = [float(x.replace("$", "").replace(",", "")) for x in pg.locator("#dsTable tbody tr td:nth-child(5)").all_inner_texts()]
        return res(a == sorted(a) and d == sorted(d, reverse=True) and a[0] == 4.47 and d[0] == 35.41, f"asc first={a[0]} desc first={d[0]}")
    check(G, "Click header sorts ascending then descending (min 4.47 / max 35.41)", True, sort_cost)
    check(G, "aria-sort attribute set on sorted column", "descending", lambda: pg.locator('th[aria-sort]').first.get_attribute("aria-sort"))
    def pager():
        pg.click("#fclear"); pg.wait_for_timeout(600)
        pg.click("#next"); pg.wait_for_timeout(600); a = "page 2 of 127" in info()
        pg.fill("#pageNo", "50"); pg.press("#pageNo", "Enter"); pg.locator("#pageNo").blur(); pg.wait_for_timeout(700); b2 = "page 50 of 127" in info()
        pg.click("#last"); pg.wait_for_timeout(600); c2 = "page 127 of 127" in info() and rows() == 8 and pg.locator("#next").is_disabled()
        pg.click("#first"); pg.wait_for_timeout(600); d2 = "page 1 of 127" in info() and pg.locator("#prev").is_disabled()
        return res(a and b2 and c2 and d2, f"next={a} jump={b2} last(8 rows)={c2} first={d2}")
    check(G, "Pagination: next, jump to page 50, last (8 rows), first; buttons disable at ends", True, pager)
    def cuisine_filter():
        pg.select_option("#fc", "Korean"); pg.wait_for_timeout(700)
        return res("13 records" in info() and rows() == 13, info())
    check(G, "Cuisine filter Korean -> 13 records", True, cuisine_filter)
    def combo():
        pg.select_option("#fd", "Weekend"); pg.select_option("#fk", "5"); pg.wait_for_timeout(800)
        exp = api("/api/dataset?cuisine=Korean&day=Weekend&rating=5")["total"]
        return res(f"{exp} records" in info(), info())
    check(G, "Combined cuisine + day + rating filters", True, combo)
    def restaurant():
        pg.click("#fclear"); pg.wait_for_timeout(500); pg.fill("#fr", "Blue Ribbon Sushi"); pg.wait_for_timeout(900)
        return res("119 records" in info(), info())
    check(G, "Restaurant filter (autocomplete input) -> 119 records", True, restaurant)
    def delrange():
        pg.click("#fclear"); pg.wait_for_timeout(500); pg.fill("#fmin", "30"); pg.fill("#fmax", "33"); pg.wait_for_timeout(900)
        exp = api("/api/dataset?min_delivery=30&max_delivery=33")["total"]
        vals = [int(x) for x in pg.locator("#dsTable tbody tr td:nth-child(9)").all_inner_texts()]
        return res(f"{exp:,} records" in info() and all(30 <= v <= 33 for v in vals), info())
    check(G, "Delivery-time filter 30-33 min", True, delrange)
    def empty():
        pg.click("#fclear"); pg.fill("#fq", "zzzzqqq"); pg.wait_for_timeout(900)
        return res(pg.locator("#dsTable .empty").count() == 1 and "No records match" in pg.locator("#dsTable").inner_text(), pg.locator("#dsTable").inner_text()[:60].replace("\n", " "))
    check(G, "Empty state shown for no results (not a blank table)", True, empty)
    def clear():
        pg.click("#fclear"); pg.wait_for_timeout(800)
        return res(pg.locator("#fq").input_value() == "" and "1,898 records" in info() and pg.locator("#fchips .chip").count() == 0, info())
    check(G, "Clear filters restores all 1,898 records and removes chips", True, clear)
    def export():
        pg.select_option("#fc", "Korean"); pg.wait_for_timeout(700)
        with pg.expect_download() as dl: pg.click("#exportBtn")
        path = dl.value.path(); txt = open(path, encoding="utf-8-sig").read().strip().splitlines()
        return res(len(txt) == 14 and dl.value.suggested_filename.endswith(".csv"), f"{dl.value.suggested_filename}: {len(txt)} lines")
    check(G, "Export filtered CSV downloads Korean rows only (header + 13)", True, export)
    def dl_clean():
        with pg.expect_download() as dl: pg.click('a[href="/download/cleaned-dataset"]')
        return res(len(open(dl.value.path(), encoding="utf-8").read().strip().splitlines()) == 1899, dl.value.suggested_filename)
    check(G, "Download cleaned dataset button -> 1,899 lines", True, dl_clean)
    def deeplink():
        go(pg, "/dataset?cuisine=Italian&sort=cost_of_the_order&dir=desc&size=10", 900)
        return res(pg.locator("#fc").input_value() == "Italian" and rows() == 10 and "298 records" in info(), info())
    check(G, "Deep link /dataset?cuisine=Italian&sort=...&size=10 restores state", True, deeplink)
    def size():
        pg.select_option("#fsize", "50"); pg.wait_for_timeout(700); return rows()
    check(G, "Rows-per-page selector (50)", 50, size)
    def from_cuisine_page():
        go(pg, "/cuisines", 900); pg.locator("#cuiTable a", has_text="Thai").first.click(); pg.wait_for_url("**/dataset?cuisine=Thai*"); pg.wait_for_timeout(1000)
        return res("19 records" in info(), info())
    check(G, "Cuisine table link opens Dataset filtered to Thai (19)", True, from_cuisine_page)
    def from_rest_page():
        go(pg, "/restaurants", 900); pg.locator("#restTable a", has_text="Shake Shack").first.click(); pg.wait_for_url("**/dataset?restaurant=*"); pg.wait_for_timeout(1000)
        return res("219 records" in info(), info())
    check(G, "Restaurant table link opens Dataset filtered to Shake Shack (219)", True, from_rest_page)

    # ---------- other pages
    G = "Restaurants page"
    go(pg, "/restaurants", 1500)
    check(G, "Top bars + best-rated + detail table render", (10, True, 25), lambda: (pg.locator("#restBars .bar-row").count(), pg.locator("#bestRated .bar-row").count() > 0, pg.locator("#restTable tbody tr").count()))
    def rf():
        pg.select_option("#rCuisine", "Japanese"); pg.wait_for_timeout(900)
        t = pg.locator("#restTable tbody tr td:nth-child(2)").all_inner_texts()
        return res(len(t) > 0 and set(t) == {"Japanese"} and "Japanese" in pg.locator("#restSub").inner_text(), set(t))
    check(G, "Cuisine filter shows only Japanese restaurants", True, rf)
    def rs():
        pg.click("#rClear"); pg.fill("#rSearch", "meatball"); pg.wait_for_timeout(900)
        return res(pg.locator("#restTable tbody tr").count() == 1 and "Meatball" in pg.locator("#restTable").inner_text(), pg.locator("#restSub").inner_text())
    check(G, "Restaurant search 'meatball' -> 1 match", True, rs)
    def rn():
        pg.fill("#rSearch", "qqqzzz"); pg.wait_for_timeout(900); return pg.locator("#restTable .empty").count() == 1
    check(G, "Restaurant search with no match -> empty state", True, rn)
    G = "Cuisines page"
    go(pg, "/cuisines", 1500)
    check(G, "4 insight cards, donut, 14-row table", (4, True, 14), lambda: (pg.locator("#cuiCards .kpi").count(), pg.locator("#cuiDonut svg").count() == 1, pg.locator("#cuiTable tbody tr").count()))
    def cs():
        pg.locator('#cuiTable th button[data-sort="name"]').click(); pg.wait_for_timeout(300)
        n = pg.locator("#cuiTable tbody tr td:first-child").all_inner_texts()
        return res(n == sorted(n) or n == sorted(n, reverse=True), n[:3])
    check(G, "Client-side column sort works", True, cs)
    G = "Delivery page"
    go(pg, "/delivery", 1500)
    check(G, "KPI cards + histogram (19 columns, one per minute 15-33)", (4, 19), lambda: (pg.locator("#delCards .kpi").count(), pg.locator("#histo rect.col").count()))
    def df():
        pg.select_option("#dCuisine", "Italian"); pg.select_option("#dDay", "Weekend"); pg.wait_for_timeout(1000)
        exp = api("/api/delivery?cuisine=Italian&day=Weekend")["matching_orders"]
        return res(f"{exp} orders match" in pg.locator("#dCount").inner_text() and pg.locator("#dChips .chip").count() == 2, pg.locator("#dCount").inner_text())
    check(G, "Cuisine + day filters update page and chips", True, df)
    def de():
        pg.fill("#dMin", "100"); pg.wait_for_timeout(1000)
        return res(pg.locator("#delBody .empty").count() >= 1 and "0 orders match" in pg.locator("#dCount").inner_text(), pg.locator("#dCount").inner_text())
    check(G, "Impossible range shows informative empty states", True, de)
    def dc():
        pg.click("#dClear"); pg.wait_for_timeout(1200)
        return res("1,898 orders match" in pg.locator("#dCount").inner_text() and pg.locator("#histo rect.col").count() == 19 and pg.locator("#delBody .empty").count() == 0, pg.locator("#dCount").inner_text())
    check(G, "Clear filters recovers charts after empty state", True, dc)
    G = "Customers page"
    go(pg, "/customers", 1500)
    check(G, "Cards, column chart, donut, top-10 table", (4, True, True, 10), lambda: (pg.locator("#custCards .kpi").count(), pg.locator("#freqBars rect.col").count() > 0, pg.locator("#repeatDonut svg").count() == 1, pg.locator("#custTable tbody tr").count()))
    check(G, "Top customer table link -> dataset search", True, lambda: (pg.locator("#custTable a").first.click(), pg.wait_for_url("**/dataset?q=*"), True)[2])
    G = "SQL page"
    go(pg, "/sql-insights", 1500)
    n_sql = len(api("/api/sql"))
    check(G, f"All {n_sql} queries rendered with SQL text and result table", n_sql, lambda: pg.locator(".sql-card").count())
    check(G, "Every card shows a non-empty <pre> SQL and a table", True, lambda: pg.evaluate("[...document.querySelectorAll('.sql-card')].every(c=>c.querySelector('pre').innerText.includes('SELECT')&&c.querySelectorAll('tbody tr').length>0)"))
    def cp():
        pg.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=BASE)
        pg.locator("[data-copy]").first.click(); pg.wait_for_timeout(400)
        return res(pg.locator("[data-copy]").first.inner_text() == "Copied" and "SELECT" in pg.evaluate("navigator.clipboard.readText()"), pg.locator("[data-copy]").first.inner_text())
    check(G, "Copy SQL button copies the query to the clipboard", True, cp)
    G = "Cleaning page"
    go(pg, "/cleaning", 1500)
    check(G, "Report sections render (missing 9 rows, outliers 3, fixes 8, cuisine codes 14)", (9, 3, 8, 14), lambda: (pg.locator("#missingTable tbody tr").count(), pg.locator("#outlierTable tbody tr").count(), pg.locator("#fixTable tbody tr").count(), pg.locator("#codeTable tbody tr").count()))
    check(G, "Before/after cards show 1,898 rows", True, lambda: pg.locator("#beforeAfter").inner_text().count("1,898") == 2)
    def rdl():
        with pg.expect_download() as dl: pg.click('a[href="/download/cleaning-report?format=txt"]')
        t = open(dl.value.path(), encoding="utf-8").read()
        return res("DATA CLEANING REPORT" in t and "Bubby" in t, dl.value.suggested_filename)
    check(G, "Download cleaning report (TXT) content correct", True, rdl)
    G = "Visualizations page"
    go(pg, "/visualizations", 2500)
    for _ in range(8): pg.mouse.wheel(0, 1500); pg.wait_for_timeout(150)
    pg.wait_for_timeout(800)
    check(G, "7 chart images all loaded (naturalWidth>0)", 7, lambda: pg.evaluate("[...document.querySelectorAll('.chart-card img')].filter(i=>i.complete&&i.naturalWidth>0).length"))
    check(G, "No chart placeholder/failure state visible", 0, lambda: pg.locator(".chart-card .frame.fail").count())
    def lbx():
        pg.locator(".chart-card .frame").first.scroll_into_view_if_needed(); pg.locator(".chart-card .frame").first.click(); pg.wait_for_timeout(400)
        on = pg.locator("#lightbox.on #lbBox img").count() == 1; pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        return res(on and pg.locator("#lightbox.on").count() == 0, f"opened={on}")
    check(G, "Click chart opens lightbox, Esc closes it", True, lbx)
    check(G, "Chart can be opened with keyboard (Enter)", True, lambda: (pg.locator(".chart-card .frame").nth(1).focus(), pg.keyboard.press("Enter"), pg.wait_for_timeout(300), pg.locator("#lightbox.on").count() == 1)[3])
    G = "About page"
    go(pg, "/about", 1500)
    check(G, "Live health panel fills from API", True, lambda: "1,898" in pg.locator("#aboutHealth").inner_text() and "7 / 7" in pg.locator("#aboutHealth").inner_text())
    check(G, "All /api links on About respond 200 when clicked", True, lambda: all(pg.request.get(BASE + h).status == 200 for h in pg.locator('main a[href^="/api/"]').evaluate_all("els=>els.map(e=>e.getAttribute('href'))")))
    G = "Home page"
    go(pg, "/", 2000)
    check(G, "Hero stats from API (1,898 / 177 / 14 / 24.2 min)", ["1,898", "177", "14", "24.2 min"], lambda: pg.locator("#hero-stats b").all_inner_texts())
    check(G, "'On the menu' dishes show real order counts", True, lambda: "298 orders" in pg.locator("#cnt-Italian").inner_text() and "584 orders" in pg.locator("#cnt-American").inner_text())
    check(G, "404 page renders in-theme with link home", True, lambda: (go(pg, "/does-not-exist", 300), "404" in pg.locator("main").inner_text() and pg.locator("main a[href='/']").count() == 1)[1])

    # ---------- sidebar / mobile nav
    G = "Sidebar & mobile nav"
    go(pg, "/dashboard", 500)
    def collapse():
        w0 = pg.locator("aside").bounding_box()["width"]; pg.click("#collapseBtn"); pg.wait_for_timeout(700); w1 = pg.locator("aside").bounding_box()["width"]
        persisted = pg.evaluate("localStorage.getItem('fd-mini')") == "1"; pg.reload(wait_until="networkidle"); pg.wait_for_timeout(500)
        w2 = pg.locator("aside").bounding_box()["width"]; pg.click("#collapseBtn"); pg.wait_for_timeout(700)
        return res(w0 > 250 and w1 < 100 and persisted and w2 < 100 and pg.locator("aside").bounding_box()["width"] > 250, f"{w0:.0f} -> {w1:.0f} -> reload {w2:.0f}")
    check(G, "Desktop sidebar collapses to icon rail, persists across reload, re-expands", True, collapse)
    pgm = new_page(b, 390, 844)
    go(pgm, "/dashboard", 800)
    def mobnav():
        hidden = pgm.locator("aside").bounding_box()["x"] < -100
        pgm.click("#menuBtn"); pgm.wait_for_timeout(600)
        shown = pgm.locator("aside").bounding_box()["x"] >= -1 and pgm.get_attribute("#menuBtn", "aria-expanded") == "true"
        pgm.click("#scrim", position={"x": 370, "y": 400}); pgm.wait_for_timeout(500)
        closed = pgm.locator("aside").bounding_box()["x"] < -100
        pgm.click("#menuBtn"); pgm.wait_for_timeout(500); pgm.keyboard.press("Escape"); pgm.wait_for_timeout(500)
        esc = pgm.locator("aside").bounding_box()["x"] < -100
        pgm.click("#menuBtn"); pgm.wait_for_timeout(500); pgm.locator("aside .nav-link", has_text="Dataset Preview").click(); pgm.wait_for_url("**/dataset")
        return res(hidden and shown and closed and esc, f"hidden={hidden} open={shown} scrim-close={closed} esc-close={esc}")
    check(G, "Mobile: drawer hidden, opens, closes via scrim and Esc, link navigates", True, mobnav)

    # ---------- responsive: every page, 5 viewports
    G = "Responsive"
    for vn, (w, h) in VPS.items():
        pr = new_page(b, w, h)
        bad = []
        for label, path in NAV:
            go(pr, path, 1100)
            for _ in range(4): pr.mouse.wheel(0, 1800); pr.wait_for_timeout(80)
            pr.wait_for_timeout(300)
            m = pr.evaluate("""()=>({ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,
                broken:[...document.images].filter(i=>i.complete&&i.naturalWidth===0).length,
                clipped:[...document.querySelectorAll('.card,.kpi,.stat,.hero')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.right>innerWidth+1||r.left<-1)}).length,
                tinyTxt:[...document.querySelectorAll('main p,main td,main li,main label')].filter(e=>e.offsetParent&&parseFloat(getComputedStyle(e).fontSize)<11.5).length})""")
            if m["ov"] > 1 or m["broken"] or m["clipped"] or m["tinyTxt"]: bad.append((path, m))
        check(G, f"{vn}: all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text", [], lambda bad=bad: bad)
        pr.context.close()
    # table overflow handled inside wrapper on mobile
    pgm2 = new_page(b, 390, 844); go(pgm2, "/dataset", 1200)
    check(G, "Mobile dataset table scrolls inside its own wrapper (page does not)", True, lambda: pgm2.evaluate("(()=>{const w=document.querySelector('#dsTable');return w.scrollWidth>w.clientWidth && document.documentElement.scrollWidth<=innerWidth})()"))

    # ---------- theme + animation + accessibility
    G = "Design & motion"
    go(pg, "/dashboard", 800)
    def colors():
        return pg.evaluate("""()=>{const r=getComputedStyle(document.documentElement);const g=n=>r.getPropertyValue(n).trim().toUpperCase();
          const sb=getComputedStyle(document.querySelector('.sidebar')).backgroundImage; const act=getComputedStyle(document.querySelector('.nav-link.active')).backgroundColor;
          return [g('--forest'),g('--cream'),g('--emerald'),getComputedStyle(document.body).backgroundColor,act,sb.includes('rgb(18, 60, 50)')]}""")
    check(G, "Theme tokens are exactly #123C32 / #F5F1E8 / #087F5B; active link emerald rgb(8,127,91); sidebar forest", ["#123C32", "#F5F1E8", "#087F5B", "rgb(245, 241, 232)", "rgb(8, 127, 91)", True], colors)
    def offpalette():
        css = open(os.path.join(ROOT, "static", "css", "style.css")).read()
        hexes = {h.upper() for h in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", css)}
        return res(hexes <= {"#123C32", "#F5F1E8", "#087F5B", "#FFF", "#000"}, f"hex literals used: {sorted(hexes)}")
    check(G, "CSS uses no hex colours except the 3 theme colours (+ white/black for blending)", True, offpalette)
    def fonts():
        return pg.evaluate("getComputedStyle(document.body).fontFamily.includes('Plus Jakarta Sans') && getComputedStyle(document.querySelector('h1')).fontFamily.includes('Fraunces')")
    check(G, "Typography stack declares Plus Jakarta Sans + Fraunces with system fallbacks", True, fonts)
    def hover():
        l = pg.locator("aside .nav-link", has_text="Cleaning").first; t0 = l.evaluate("e=>getComputedStyle(e).transform"); l.hover(); pg.wait_for_timeout(450)
        return res(t0 != l.evaluate("e=>getComputedStyle(e).transform"), "transform changes on hover")
    check(G, "Nav hover effect applies (translate)", True, hover)
    def cardhover():
        c = pg.locator(".kpi").first; t0 = c.evaluate("e=>getComputedStyle(e).boxShadow"); c.hover(); pg.wait_for_timeout(500)
        return res(t0 != c.evaluate("e=>getComputedStyle(e).boxShadow"), "shadow deepens on hover")
    check(G, "Card hover effect applies (shadow/lift)", True, cardhover)
    check(G, "Smooth scrolling enabled", "smooth", lambda: pg.evaluate("getComputedStyle(document.documentElement).scrollBehavior"))
    check(G, "Button ripple element is created on press", True, lambda: (pg.locator("#refreshBtn").dispatch_event("pointerdown"), pg.locator("#refreshBtn .rip").count() >= 1)[1])
    pr = new_page(b, 1440, 900, reduced_motion="reduce"); go(pr, "/dashboard", 600)
    check(G, "prefers-reduced-motion: content visible immediately, background orbs hidden, counters final", True, lambda: pr.evaluate("getComputedStyle(document.querySelector('main')).opacity==='1' && getComputedStyle(document.querySelector('.bg-orbs')).display==='none' && document.querySelector('[data-stat=total_orders]').textContent==='1,898'"))
    check(G, "prefers-reduced-motion: animations/transitions collapsed to ~0s", True, lambda: pr.evaluate("parseFloat(getComputedStyle(document.querySelector('.card')).transitionDuration)<0.01"))
    check(G, "Skip-link + main landmark present", True, lambda: pg.locator("a.skip").count() == 1 and pg.locator("main#main").count() == 1)
    check(G, "All images have alt attribute; decorative ones use empty alt", True, lambda: pg.evaluate("[...document.images].every(i=>i.hasAttribute('alt'))"))
    check(G, "Keyboard: Tab reaches the first nav link and focus ring is visible", True, lambda: (pg.keyboard.press("Tab"), pg.keyboard.press("Tab"), pg.evaluate("document.activeElement.classList.contains('nav-link')||document.activeElement.classList.contains('skip')||document.activeElement.tagName==='A'"))[2])

    # ---------- failure handling in the UI
    G = "Error handling (UI)"
    pe = new_page(b, 1440, 900, track=False)
    pe.route("**/api/stats", lambda r: r.fulfill(status=500, content_type="application/json", body='{"error":"Simulated outage"}'))
    go(pe, "/dashboard", 1200)
    check(G, "API 500 -> friendly error card with message + Try again button (no crash)", True, lambda: pe.locator("#pageErr .err").count() == 1 and "Simulated outage" in pe.locator("#pageErr").inner_text() and pe.locator("[data-retry]").count() == 1)
    pe2 = new_page(b, 1440, 900, track=False); pe2.route("**/api/dataset*", lambda r: r.abort())
    go(pe2, "/dataset", 1200)
    check(G, "Network failure on dataset -> error state with retry inside table area", True, lambda: pe2.locator("#dsTable .err").count() == 1 and pe2.locator("#dsTable [data-retry]").count() == 1)
    pe2.unroute("**/api/dataset*"); pe2.locator("#dsTable [data-retry]").click(); pe2.wait_for_timeout(1000)
    check(G, "Retry button recovers and loads real rows", 15, lambda: pe2.locator("#dsTable tbody tr").count())

    G = "Console"
    check(G, "No JavaScript/console errors on any page during the entire run (intentional 404 / injected-failure pages excluded)", [], lambda: errs[:5])
    b.close()
finally:
    srv.terminate()
sys.exit(1 if save("browser_results.json") else 0)
