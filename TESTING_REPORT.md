# Testing Report

*Generated 2026-12-07 by `tests/make_report.py` from the real output of `tests/test_api.py` and `tests/test_browser.py`.*

## Summary

* **252 automated checks executed - 252 PASS, 0 FAIL.**
* API / data / SQL / database checks: 150 · Browser checks (Chromium, 5 viewports): 102
* Environment: Python 3.12.3, Chromium via Playwright 1.63, Linux sandbox without internet.
* Anything that could not be run is listed under **NOT TESTED** below. Nothing there is claimed as passed.

How to reproduce: `python tests/test_api.py`, `python tests/test_browser.py`, then `python tests/make_report.py`.

## Defects found while testing and the fixes applied

| # | Where | Problem found | Fix applied |
|---|---|---|---|
| 1 | Original cleaning report | 3 rows of `Bubby's ` (trailing space) were silently trimmed but never listed, so the report did not match what the code did. | Cleaning rewritten: whitespace fixes are logged and shown separately. Test 'Report whitespace fix' now proves report = reality. |
| 2 | Original cleaning report | Outlier sentence ('values are inside realistic ranges') and encoding text were typed by hand, not computed. | Report is built only from measured values (`cleaning_report.py`); outlier counts are re-computed independently in tests. |
| 3 | Original charts | Rating chart legend showed one swatch for three differently coloured bars; correlation heat-map had a washed-out scale; no legends on weekday/prep charts. | All 7 charts redrawn: meaningful legends, % labels, masked heat-map with -1..+1 theme scale, no overlaps. |
| 4 | Chart rewrite (mine) | `bar_label` crashed (`'list' object has no attribute 'patches'`) in the first version of the new chart script. | Passed the bar container instead of a list. Charts re-generated and viewed. |
| 5 | Chart rewrite (mine) | Box-plot legend overlapped the 'Italian' box. | Legend moved below the axis. |
| 6 | Browser probe | Every page contained one image with an empty `src` (lightbox placeholder) - flagged as a broken image on all 44 page/viewport combinations. | Lightbox image is now created only when a chart is opened. |
| 7 | Visual review | 'Weekday and weekend' select text was cut off at tablet width; dataset search placeholder truncated. | Labels shortened ('Any day', 'Name or ID'). |
| 8 | Visual review | Dataset table was 71 px wider than its card at 1440 px (last column clipped). | Cell padding reduced, header labels shortened, derived 'Total' column removed from the display table. |
| 9 | Visual review | 'Not given' column appeared first in the dashboard rating chart; some donut slices looked grey (off-theme). | Order is 3,4,5 then Not given; donut palette blended only from forest/emerald/cream. |
| 10 | Original project (gaps, from code review + running it) | Missing features required by the brief: no table sorting, no restaurant or delivery-time filters, no CSV export, no report/cleaned-data downloads, no dashboard refresh, n | All added or fixed (see README): sort, filters, exports, downloads, refresh, retry buttons, legends/tooltips, `/api/dashboard`, read-only DB (`mode=ro`), strict 400/404/4 |
| 11 | My own test code | First test runs showed 10 failures that were bugs in the tests: helper functions defined after use, harness mis-reading tuple results such as `(0, 0)`. | Harness now uses an explicit `res()` marker; a deliberate wrong expectation was run to prove tests can fail. |
| 12 | My own test code | Tooltip test hovered the empty hole of a donut ring; later a stale test expected the old bar order; deliberate 404 page counted as a console error. | Test hovers a real ring point, expects the new order, and excludes intentionally injected failures. Behaviour was also confirmed manually. |
| 13 | Test environment | `fuser` is not installed, so early 'restarts' did not stop the old server and some screenshots showed cached templates. | Old process killed by PID. The browser suite always starts its own fresh server on a random port, so its results are not affected. |

## NOT TESTED

| Item | Why it could not be tested / what was done instead |
|---|---|
| `pip install -r requirements.txt` | The test machine has no internet access (pip could not resolve any host). Packages were already installed: Flask 3.1.3, pandas 3.0.6, numpy 2.5.4, matplotlib 3.11.2, seab |
| Gunicorn start command (`gunicorn app:app ...`) | gunicorn is not installed and cannot be downloaded here. The same `app:app` object was imported and exercised with Flask's test client and the Flask server; the exact gun |
| Real deployment on Render.com | No Render account / network. `render.yaml` was parsed as valid YAML, `build.sh` passed `bash -n`, and the build steps (without pip) plus the auto-rebuild fallback were ru |
| Compatibility with pandas 2.x | Only pandas 3.0.6 is available. `requirements.txt` allows pandas >=2.2,<4, which is expected to work but was NOT tested. |
| Google Fonts (Fraunces, Plus Jakarta Sans) | No internet in the test browser, so the fallback serif/sans-serif fonts were what the screenshots and tests used. The CSS declares the fallbacks; the web fonts themselves |
| Browsers other than Chromium; physical phones/tablets | Only headless Chromium (Playwright) was used. Mobile/tablet results come from emulated viewports (390x844, 320x640, 820x1100), not real devices. Safari/Firefox were NOT t |
| Screen-reader behaviour | Landmarks, alt text, aria-sort, aria-expanded and keyboard focus were checked in code/DOM; actual screen readers (NVDA, VoiceOver) were NOT used. |

## Requirement-to-test map

| Brief item | Evidence |
|---|---|
| 14.1 Install dependencies | **NOT TESTED** (no network). Installed versions recorded above |
| 14.2 Data cleaning script | Cold-start run from a copy with all generated files removed: `Cleaned 1898 -> 1898 rows`; group *Data* and *Cleaning report* |
| 14.3-14.4 DB init + records | Group *Database* (rows, NULLs, constraints, equality with CSV, read-only) |
| 14.5 Seven visualizations | Group *Charts/Files* (7 valid PNGs served) + browser *Visualizations page* (7 loaded, lightbox) |
| 14.6-14.8 Flask, every endpoint, every SQL query | Groups *API*, *Accuracy*, *Dataset API*, *SQL* |
| 14.9-14.11 Pages, navigation, JavaScript | Groups *Navigation*, *Dashboard*, *Dataset page*, *Restaurants/Cuisines/Delivery/Customers/SQL/Cleaning/About page* |
| 14.12-14.13 Console errors, broken images | Group *Console* and per-viewport checks in *Responsive* |
| 14.14 Mobile responsiveness | Group *Responsive* (desktop, laptop, tablet, mobile, 320 px) + *Sidebar & mobile nav* |
| 14.15 Render configuration | `render.yaml` parse, `build.sh` syntax, cold build simulation; **real Render deploy and gunicorn NOT TESTED** |

## Detailed results

### Data (12/12 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Original food_order.csv unchanged (MD5) | 74822655fc59efa1599164ec6c8f02f5 | 74822655fc59efa1599164ec6c8f02f5 | PASS | - |
| Original has 1898 rows x 9 columns | (1898, 9) | (1898, 9) | PASS | - |
| Original columns match brief | ['order_id', 'customer_id', 'restaurant_name', 'cuisine_type', 'cost_of_the_order', 'day_of_the_week', 'rating', 'food_preparation_time', 'delivery_time'] | ['order_id', 'customer_id', 'restaurant_name', 'cuisine_type', 'cost_of_the_order', 'day_of_the_week', 'rating', 'food_preparation_time', 'delivery_time'] | PASS | - |
| Cleaned CSV has 1898 rows (no valid record removed) | 1898 | 1898 | PASS | - |
| Same order_ids in raw and cleaned | True | True | PASS | - |
| Cost/time columns untouched by cleaning | True | True | PASS | - |
| 'Not given' -> NaN: 736 missing ratings | 736 | 736 | PASS | - |
| No rating equals 0 in cleaned CSV | 0 | 0 | PASS | - |
| Real ratings count equals raw non-'Not given' | 1162 | 1162 | PASS | - |
| No restaurant names with promo/status/garbage text | 0 | 0 | PASS | - |
| No leading/trailing spaces in any text column | 0 | 0 | PASS | - |
| Mojibake names repaired (Café China, Despaña) | True | True | PASS | - |

### Database (8/8 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| orders table has 1898 rows | 1898 | 1898 | PASS | - |
| Table has 14 columns | 14 | 14 | PASS | - |
| order_id is PRIMARY KEY | True | True | PASS | - |
| 736 NULL ratings, 0 zero ratings | (736, 0) | (736, 0) | PASS | - |
| DB rows identical to cleaned CSV (all key columns) | True | True | PASS | - |
| 3 indexes exist | 3 | 3 | PASS | - |
| CHECK constraint rejects rating 0 | True | True | PASS | - |
| Web app connection is read-only (INSERT refused) | True | True | PASS | - |

### API (32/32 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| GET /api/health returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/stats returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/dashboard returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/recent-orders returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/restaurants returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/cuisines returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/delivery returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/weekly returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/ratings returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/customers returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/cleaning-report returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/sql returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/dataset returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/filters returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| GET /api/charts returns 200 + JSON | (200, True) | (200, True) | PASS | - |
| Unknown API route -> 404 JSON | (404, True) | (404, True) | PASS | - |
| Unknown page -> 404 HTML page (not crash) | (404, True) | (404, True) | PASS | - |
| POST to GET-only API -> 405 JSON | 405 | 405 | PASS | - |
| Invalid input rejected with 400: non-numeric page | 400 | 400 | PASS | - |
| Invalid input rejected with 400: page 0 | 400 | 400 | PASS | - |
| Invalid input rejected with 400: size too large | 400 | 400 | PASS | - |
| Invalid input rejected with 400: bad sort column | 400 | 400 | PASS | - |
| Invalid input rejected with 400: SQL injection in sort | 400 | 400 | PASS | - |
| Invalid input rejected with 400: bad dir | 400 | 400 | PASS | - |
| Invalid input rejected with 400: bad day | 400 | 400 | PASS | - |
| Invalid input rejected with 400: bad speed | 400 | 400 | PASS | - |
| Invalid input rejected with 400: bad rating | 400 | 400 | PASS | - |
| Invalid input rejected with 400: negative limit | 400 | 400 | PASS | - |
| Invalid input rejected with 400: non-numeric limit | 400 | 400 | PASS | - |
| Invalid input rejected with 400: non-numeric min | 400 | 400 | PASS | - |
| SQL injection attempt in search is harmless (200, 0 rows) | (200, 0) | (200, 0) | PASS | - |
| Orders table still intact after injection attempts | 1898 | 1898 | PASS | - |

### Accuracy (23/23 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| total_orders = 1898 | 1898 | 1898 | PASS | - |
| unique_customers matches Pandas | 1200 | 1200 | PASS | - |
| avg_cost matches Pandas | 16.5 | 16.5 | PASS | - |
| avg_delivery matches Pandas | 24.16 | 24.16 | PASS | - |
| avg_prep matches Pandas | 27.37 | 27.37 | PASS | - |
| avg_rating = mean of REAL ratings only (not zeros) | 4.34 | 4.34 | PASS | - |
| avg_rating would be wrong if 'Not given' were 0 | True | True | PASS | - |
| ratings_available + missing = total | (1162, 736) | (1162, 736) | PASS | - |
| total_revenue matches Pandas | 31314.82 | 31314.82 | PASS | - |
| cuisine count matches Pandas | 14 | 14 | PASS | - |
| restaurant count (177) = 178 raw variants minus 1 merged | 177 | 177 | PASS | - |
| per-cuisine order counts match Pandas | {'American': 584, 'Japanese': 470, 'Italian': 298, 'Chinese': 215, 'Mexican': 77, 'Indian': 73, 'Middle Eastern': 49, 'Mediterranean': 46, 'Thai': 19, 'French': 18, 'Sout | {'American': 584, 'Japanese': 470, 'Italian': 298, 'Chinese': 215, 'Mexican': 77, 'Indian': 73, 'Middle Eastern': 49, 'Mediterranean': 46, 'Thai': 19, 'French': 18, 'Sout | PASS | - |
| cuisine shares sum to ~100% | True | True | PASS | - |
| Top restaurant (Shake Shack) count matches | 219 | 219 | PASS | - |
| Weekend/Weekday order counts match | {'Weekend': 1351, 'Weekday': 547} | {'Weekday': 547, 'Weekend': 1351} | PASS | - |
| Delivery speed groups sum to total | 1898 | 1898 | PASS | - |
| Fast group = orders with delivery_time <= 24 | 921 | 921 | PASS | - |
| repeat customers match Pandas | 416 | 416 | PASS | - |
| one-time customers match Pandas | 784 | 784 | PASS | - |
| Best-rated restaurant matches Pandas | ('The Kati Roll Company', np.float64(4.7)) | ('The Kati Roll Company', 4.7) | PASS | - |
| Filtered delivery API (Italian+Weekend) matches Pandas | (207, np.float64(22.71)) | (207, 22.71) | PASS | - |
| Delivery filter with no matches -> empty flag, HTTP 200 | (200, True) | (200, True) | PASS | - |
| Recent orders returns 10, descending IDs | True | True | PASS | - |

### Dataset API (14/14 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Pagination: pages = ceil(1898/100) = 19 | 19 | 19 | PASS | - |
| Walking all pages returns every order exactly once | 1898 | 1898 | PASS | - |
| Sort cost desc is monotonic | True | True | PASS | - |
| Sort by rating asc puts NULL ('Not given') last | True | True | PASS | - |
| Search 'Shake Shack' finds all 219 orders | 219 | 219 | PASS | - |
| Search by customer ID works | 1 | True | PASS | - |
| Cuisine filter Korean = 13 | 13 | 13 | PASS | - |
| Restaurant filter exact (Blue Ribbon Sushi = 119) | 119 | 119 | PASS | - |
| Delivery range 20-25 matches Pandas | 613 | 613 | PASS | - |
| Rating=none filter = 736 | 736 | 736 | PASS | - |
| Combined filters Japanese+Weekday+Fast match Pandas | 20 | 20 | PASS | - |
| CSV export: header + 13 Korean rows, text/csv | (14, True) | (14, True) | PASS | - |
| CSV export: 'Not given' ratings exported blank (not 0) | True | True | PASS | - |
| Full export has 1898 data rows | 1899 | 1899 | PASS | - |

### SQL (18/18 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| At least 7 SQL queries served (actual: ) | see test | 11 | PASS | - |
| Query 'total_orders' executes and returns rows | True | 1 rows, cols=['total_orders', 'unique_customers', 'restaurants', 'cuisines'] | PASS | - |
| Query 'popular_cuisines' executes and returns rows | True | 10 rows, cols=['cuisine', 'orders', 'share_percent', 'avg_cost'] | PASS | - |
| Query 'avg_delivery_time' executes and returns rows | True | 1 rows, cols=['avg_delivery_min', 'fastest_min', 'slowest_min', 'avg_total_min'] | PASS | - |
| Query 'restaurant_ratings' executes and returns rows | True | 10 rows, cols=['restaurant', 'ratings_given', 'avg_rating'] | PASS | - |
| Query 'weekday_vs_weekend' executes and returns rows | True | 2 rows, cols=['day_type', 'orders', 'avg_cost', 'avg_delivery_min', 'avg_prep_min'] | PASS | - |
| Query 'avg_prep_time' executes and returns rows | True | 14 rows, cols=['cuisine', 'avg_prep_min', 'orders'] | PASS | - |
| Query 'top_customers' executes and returns rows | True | 10 rows, cols=['customer_id', 'orders', 'total_spent'] | PASS | - |
| Query 'top_restaurants' executes and returns rows | True | 10 rows, cols=['restaurant', 'orders', 'avg_cost', 'avg_delivery_min'] | PASS | - |
| Query 'delivery_speed_groups' executes and returns rows | True | 3 rows, cols=['speed_group', 'orders', 'share_percent'] | PASS | - |
| Query 'rating_distribution' executes and returns rows | True | 4 rows, cols=['rating', 'orders'] | PASS | - |
| Query 'repeat_customers' executes and returns rows | True | 2 rows, cols=['customer_type', 'customers', 'orders'] | PASS | - |
| total_orders query = Pandas | (1898, 1200, 177, 14) | (1898, 1200, 177, 14) | PASS | - |
| popular_cuisines top = American 584 | ('American', 584) | ('American', 584) | PASS | - |
| rating_distribution has 'Not given' group = 736 | 736 | 736 | PASS | - |
| repeat_customers subquery customers sum to 1200 | 1200 | 1200 | PASS | - |
| weekday_vs_weekend avg delivery matches Pandas | {'Weekday': 28.34, 'Weekend': 22.47} | {'Weekday': 28.34, 'Weekend': 22.47} | PASS | - |
| Every SQL text in the API is the same text as in sql/queries.sql | True | True | PASS | - |

### Cleaning report (8/8 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Report row counts = actual (1898 -> 1898) | (1898, 1898) | (1898, 1898) | PASS | - |
| Report missing ratings before = actual 'Not given' count | 736 | 736 | PASS | - |
| Report duplicates = actual | (0, 0) | (0, 0) | PASS | - |
| Report name-fix row total equals rows really changed | 52 | 52 | PASS | - |
| Report whitespace fix (Bubby's) = rows with padded names | 3 | 3 | PASS | Cleaning rewritten: whitespace fixes are logged and shown separately. Test 'Report whitespace fix' now proves report = reality. |
| Report IQR outlier counts recomputed independently | True | True | PASS | - |
| Report encoding lists is_weekend, cuisine_code, rating_available | {'is_weekend', 'rating_available', 'cuisine_code'} | {'is_weekend', 'rating_available', 'cuisine_code'} | PASS | - |
| cuisine_code map matches CSV | True | True | PASS | - |

### Charts/Files (21/21 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Chart file valid PNG: delivery_time.png | True | 76492 bytes | PASS | - |
| Chart served by Flask: /static/charts/delivery_time.png | 200 | 200 | PASS | - |
| Chart file valid PNG: ratings.png | True | 66832 bytes | PASS | - |
| Chart served by Flask: /static/charts/ratings.png | 200 | 200 | PASS | - |
| Chart file valid PNG: cuisines.png | True | 84524 bytes | PASS | - |
| Chart served by Flask: /static/charts/cuisines.png | 200 | 200 | PASS | - |
| Chart file valid PNG: weekday_weekend.png | True | 96998 bytes | PASS | - |
| Chart served by Flask: /static/charts/weekday_weekend.png | 200 | 200 | PASS | - |
| Chart file valid PNG: preparation_time.png | True | 100196 bytes | PASS | - |
| Chart served by Flask: /static/charts/preparation_time.png | 200 | 200 | PASS | - |
| Chart file valid PNG: correlation.png | True | 88611 bytes | PASS | - |
| Chart served by Flask: /static/charts/correlation.png | 200 | 200 | PASS | - |
| Chart file valid PNG: top_restaurants.png | True | 78205 bytes | PASS | - |
| Chart served by Flask: /static/charts/top_restaurants.png | 200 | 200 | PASS | - |
| At least 7 charts | True | 7 | PASS | - |
| Download /download/cleaned-dataset | (200, 'text/csv', True) | (200, 'text/csv', True) | PASS | - |
| Download /download/original-dataset | (200, 'text/csv', True) | (200, 'text/csv', True) | PASS | - |
| Download /download/cleaning-report | (200, 'text/plain', True) | (200, 'text/plain', True) | PASS | - |
| Download /download/cleaning-report?format=json | (200, 'application/json', True) | (200, 'application/json', True) | PASS | - |
| Bad download format -> 400 | 400 | 400 | PASS | - |
| Downloaded original CSV is byte-identical | True | True | PASS | - |

### Pages (14/14 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| GET / -> 200 HTML | 200 | 200 | PASS | - |
| GET /dashboard -> 200 HTML | 200 | 200 | PASS | - |
| GET /cleaning -> 200 HTML | 200 | 200 | PASS | - |
| GET /visualizations -> 200 HTML | 200 | 200 | PASS | - |
| GET /restaurants -> 200 HTML | 200 | 200 | PASS | - |
| GET /cuisines -> 200 HTML | 200 | 200 | PASS | - |
| GET /delivery -> 200 HTML | 200 | 200 | PASS | - |
| GET /customers -> 200 HTML | 200 | 200 | PASS | - |
| GET /sql-insights -> 200 HTML | 200 | 200 | PASS | - |
| GET /dataset -> 200 HTML | 200 | 200 | PASS | - |
| GET /about -> 200 HTML | 200 | 200 | PASS | - |
| Every sidebar link on every page targets a real 200 route | True | True | PASS | - |
| No template references a missing static file | True | all static refs resolve | PASS | - |
| Used images are all food-delivery SVGs (no laptop/travel/stock) | True | used=['burger', 'delivery-bag', 'food-box', 'hero-rider', 'kitchen', 'noodles', 'phone-order', 'pizza', 'sushi'] | PASS | SVGs assigned so none repeats on one page. |

### Navigation (17/17 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Click 'Home' opens / with correct active item and heading | True | url=/ active='Home' h1='Every order, minute and rating, measured' | PASS | - |
| Click 'Dashboard' opens /dashboard with correct active item and heading | True | url=/dashboard active='Dashboard' h1='Dashboard' | PASS | - |
| Click 'Data Cleaning' opens /cleaning with correct active item and heading | True | url=/cleaning active='Data Cleaning' h1='Data cleaning with Python and Pandas' | PASS | - |
| Click 'Visualizations' opens /visualizations with correct active item and heading | True | url=/visualizations active='Visualizations' h1='Visualizations' | PASS | - |
| Click 'Restaurant Analysis' opens /restaurants with correct active item and heading | True | url=/restaurants active='Restaurant Analysis' h1='Restaurant analysis' | PASS | - |
| Click 'Cuisine Analysis' opens /cuisines with correct active item and heading | True | url=/cuisines active='Cuisine Analysis' h1='Cuisine analysis' | PASS | - |
| Click 'Delivery Time' opens /delivery with correct active item and heading | True | url=/delivery active='Delivery Time' h1='Delivery time analysis' | PASS | - |
| Click 'Customer Insights' opens /customers with correct active item and heading | True | url=/customers active='Customer Insights' h1='Customer insights' | PASS | - |
| Click 'SQL Insights' opens /sql-insights with correct active item and heading | True | url=/sql-insights active='SQL Insights' h1='SQL insights' | PASS | - |
| Click 'Dataset Preview' opens /dataset with correct active item and heading | True | url=/dataset active='Dataset Preview' h1='Dataset preview' | PASS | - |
| Click 'About Project' opens /about with correct active item and heading | True | url=/about active='About Project' h1='About this project' | PASS | - |
| Home button 'Open dashboard' -> /dashboard | /dashboard | /dashboard | PASS | - |
| Home button 'See how data was cleaned' -> /cleaning | /cleaning | /cleaning | PASS | - |
| Top-bar quick links (Dashboard, Charts, SQL, Explore data) work | True | True | PASS | - |
| Home 'What this project answers' cards link to their pages | True | True | PASS | - |
| Brand logo returns to Home | True | True | PASS | - |
| Page-to-page transition class applied then cleared (no stuck fade) | True | True | PASS | - |

### Dashboard (15/15 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| KPI Total Orders on screen = API/DB | 1,898 | 1,898 | PASS | - |
| KPI Unique Customers = API/DB | 1,200 | 1,200 | PASS | - |
| KPI Avg Cost = API/DB | $16.50 | $16.50 | PASS | - |
| KPI Avg Delivery = API/DB | 24.2 min | 24.2 min | PASS | - |
| KPI Avg Prep = API/DB | 27.4 min | 27.4 min | PASS | - |
| KPI Available Ratings = 1,162 | 1,162 | 1,162 | PASS | - |
| Count-up animation ends on exact final value | True | True | PASS | - |
| Recent orders table shows 10 rows | 10 | 10 | PASS | - |
| Cuisine donut rendered with legend (9 entries: 8 + other) | 9 | 9 | PASS | - |
| Donut segments animated to non-zero length | True | True | PASS | - |
| Rating column chart has 4 columns, order 3,4,5 then Not given | ['3 ★', '4 ★', '5 ★', 'Not given'] | ['3 ★', '4 ★', '5 ★', 'Not given'] | PASS | Order is 3,4,5 then Not given; donut palette blended only from forest/emerald/cream. |
| Weekday/weekend compare shows 4 metrics x 2 bars | 8 | 8 | PASS | - |
| Restaurant bar widths animate (>0%) | True | True | PASS | - |
| Chart tooltips (donut ring + column) show real values on hover | True | 5 ★: 588 orders | PASS | Verified behaviour; test corrected (see defects). |
| Refresh button re-fetches APIs and updates timestamp | True | Updated 4:52:30 AM -> Updated 4:52:36 AM, API calls=4 | PASS | - |

### Dataset page (19/19 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Initial load: 15 rows, 1,898 records | (15, True) | (15, True) | PASS | - |
| Search 'Shake Shack' -> 219 matching records | True | Showing 1–15 of 219 records · page 1 of 15 | PASS | - |
| Active-filter chip shown | True | True | PASS | - |
| Filters sync to the URL (shareable) | True | True | PASS | - |
| Click header sorts ascending then descending (min 4.47 / max 35.41) | True | asc first=4.47 desc first=35.41 | PASS | - |
| aria-sort attribute set on sorted column | descending | descending | PASS | - |
| Pagination: next, jump to page 50, last (8 rows), first; buttons disable at ends | True | next=True jump=True last(8 rows)=True first=True | PASS | - |
| Cuisine filter Korean -> 13 records | True | Showing 1–13 of 13 records · page 1 of 1 | PASS | - |
| Combined cuisine + day + rating filters | True | Showing 1–2 of 2 records · page 1 of 1 | PASS | - |
| Restaurant filter (autocomplete input) -> 119 records | True | Showing 1–15 of 119 records · page 1 of 8 | PASS | - |
| Delivery-time filter 30-33 min | True | Showing 1–15 of 282 records · page 1 of 19 | PASS | - |
| Empty state shown for no results (not a blank table) | True | No records match your filters  Try a different search or pre | PASS | - |
| Clear filters restores all 1,898 records and removes chips | True | Showing 1–15 of 1,898 records · page 1 of 127 | PASS | - |
| Export filtered CSV downloads Korean rows only (header + 13) | True | food_orders_filtered.csv: 14 lines | PASS | - |
| Download cleaned dataset button -> 1,899 lines | True | cleaned_food_order.csv | PASS | - |
| Deep link /dataset?cuisine=Italian&sort=...&size=10 restores state | True | Showing 1–10 of 298 records · page 1 of 30 | PASS | - |
| Rows-per-page selector (50) | 50 | 50 | PASS | - |
| Cuisine table link opens Dataset filtered to Thai (19) | True | Showing 1–15 of 19 records · page 1 of 2 | PASS | - |
| Restaurant table link opens Dataset filtered to Shake Shack (219) | True | Showing 1–15 of 219 records · page 1 of 15 | PASS | - |

### Restaurants page (4/4 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Top bars + best-rated + detail table render | (10, True, 25) | (10, True, 25) | PASS | - |
| Cuisine filter shows only Japanese restaurants | True | {'Japanese'} | PASS | - |
| Restaurant search 'meatball' -> 1 match | True | 1 restaurants match "meatball". | PASS | - |
| Restaurant search with no match -> empty state | True | True | PASS | - |

### Cuisines page (2/2 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| 4 insight cards, donut, 14-row table | (4, True, 14) | (4, True, 14) | PASS | - |
| Client-side column sort works | True | ['Vietnamese', 'Thai', 'Spanish'] | PASS | - |

### Delivery page (4/4 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| KPI cards + histogram (19 columns, one per minute 15-33) | (4, 19) | (4, 19) | PASS | - |
| Cuisine + day filters update page and chips | True | 207 orders match the current filters. | PASS | - |
| Impossible range shows informative empty states | True | 0 orders match the current filters. | PASS | - |
| Clear filters recovers charts after empty state | True | 1,898 orders match the current filters. | PASS | - |

### Customers page (2/2 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Cards, column chart, donut, top-10 table | (4, True, True, 10) | (4, True, True, 10) | PASS | - |
| Top customer table link -> dataset search | True | True | PASS | - |

### SQL page (3/3 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| All 11 queries rendered with SQL text and result table | 11 | 11 | PASS | - |
| Every card shows a non-empty <pre> SQL and a table | True | True | PASS | - |
| Copy SQL button copies the query to the clipboard | True | Copied | PASS | - |

### Cleaning page (3/3 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Report sections render (missing 9 rows, outliers 3, fixes 8, cuisine codes 14) | (9, 3, 8, 14) | (9, 3, 8, 14) | PASS | - |
| Before/after cards show 1,898 rows | True | True | PASS | - |
| Download cleaning report (TXT) content correct | True | cleaning_report.txt | PASS | - |

### Visualizations page (4/4 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| 7 chart images all loaded (naturalWidth>0) | 7 | 7 | PASS | - |
| No chart placeholder/failure state visible | 0 | 0 | PASS | - |
| Click chart opens lightbox, Esc closes it | True | opened=True | PASS | - |
| Chart can be opened with keyboard (Enter) | True | True | PASS | - |

### About page (2/2 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Live health panel fills from API | True | True | PASS | - |
| All /api links on About respond 200 when clicked | True | True | PASS | - |

### Home page (3/3 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Hero stats from API (1,898 / 177 / 14 / 24.2 min) | ['1,898', '177', '14', '24.2 min'] | ['1,898', '177', '14', '24.2 min'] | PASS | - |
| 'On the menu' dishes show real order counts | True | True | PASS | - |
| 404 page renders in-theme with link home | True | True | PASS | - |

### Sidebar & mobile nav (2/2 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Desktop sidebar collapses to icon rail, persists across reload, re-expands | True | 268 -> 78 -> reload 78 | PASS | - |
| Mobile: drawer hidden, opens, closes via scrim and Esc, link navigates | True | hidden=True open=True scrim-close=True esc-close=True | PASS | - |

### Responsive (6/6 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| desktop (1440x900): all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text | [] | [] | PASS | - |
| laptop (1280x720): all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text | [] | [] | PASS | - |
| tablet (820x1100): all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text | [] | [] | PASS | - |
| mobile (390x844): all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text | [] | [] | PASS | - |
| small mobile (320x640): all 11 pages - no horizontal overflow, broken images, clipped cards or tiny text | [] | [] | PASS | - |
| Mobile dataset table scrolls inside its own wrapper (page does not) | True | True | PASS | - |

### Design & motion (12/12 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| Theme tokens are exactly #123C32 / #F5F1E8 / #087F5B; active link emerald rgb(8,127,91); sidebar forest | ['#123C32', '#F5F1E8', '#087F5B', 'rgb(245, 241, 232)', 'rgb(8, 127, 91)', True] | ['#123C32', '#F5F1E8', '#087F5B', 'rgb(245, 241, 232)', 'rgb(8, 127, 91)', True] | PASS | - |
| CSS uses no hex colours except the 3 theme colours (+ white/black for blending) | True | hex literals used: ['#000', '#087F5B', '#123C32', '#F5F1E8', '#FFF'] | PASS | - |
| Typography stack declares Plus Jakarta Sans + Fraunces with system fallbacks | True | True | PASS | - |
| Nav hover effect applies (translate) | True | transform changes on hover | PASS | - |
| Card hover effect applies (shadow/lift) | True | shadow deepens on hover | PASS | - |
| Smooth scrolling enabled | smooth | smooth | PASS | - |
| Button ripple element is created on press | True | True | PASS | - |
| prefers-reduced-motion: content visible immediately, background orbs hidden, counters final | True | True | PASS | - |
| prefers-reduced-motion: animations/transitions collapsed to ~0s | True | True | PASS | - |
| Skip-link + main landmark present | True | True | PASS | - |
| All images have alt attribute; decorative ones use empty alt | True | True | PASS | - |
| Keyboard: Tab reaches the first nav link and focus ring is visible | True | True | PASS | - |

### Error handling (UI) (3/3 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| API 500 -> friendly error card with message + Try again button (no crash) | True | True | PASS | - |
| Network failure on dataset -> error state with retry inside table area | True | True | PASS | - |
| Retry button recovers and loads real rows | 15 | 15 | PASS | - |

### Console (1/1 pass)

| Test | Expected | Actual | Status | Fix applied |
|---|---|---|---|---|
| No JavaScript/console errors on any page during the entire run (intentional 404 / injected-failure pages excluded) | [] | [] | PASS | Lightbox image is now created only when a chart is opened. |
