# Food Delivery Data Analysis – FDE Mini Project

A full data-engineering project: **CSV → Pandas cleaning → SQLite → SQL analysis → Flask REST API → animated Chart.js dashboard**, with Matplotlib/Seaborn charts, in a *Chocolate & Vanilla* theme.

> **Dataset status:** the bundled file is a **synthetic practice dataset** (1,000 orders, 30 restaurants, 4 cities, Jan–Nov 2026). It is NOT from Kaggle or any external source and must not be described as such. The college requires externally collected data, so replace it before submission - see *Replacing the dataset with a real source* below.

## Folder structure
```
Food_Delivery_Analysis/
├── config.py                  # paths + settings (dataset path configurable via DATASET_PATH)
├── run_pipeline.py            # one command: clean → report → database → SQL → charts
├── dataset/food_delivery_analysis_dataset.csv   # ORIGINAL (never modified)
├── preprocessing/clean_data.py, cleaning_report.py
├── database/database.py       # schema, loading, SQL-file runner (food_delivery.db is generated)
├── sql/queries.sql            # 10 SQL queries
├── visualizations/charts.py   # 6 Matplotlib/Seaborn charts -> visualizations/output/
├── backend/app.py, routes.py  # Flask app + REST API
├── frontend/*.html (incl. 404.html), css/style.css, js/script.js
├── requirements.txt, render.yaml, .gitignore, .env.example
```

## Run locally (VS Code)
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows      (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run_pipeline.py          # cleans data, builds food_delivery.db, runs SQL, makes charts
python backend/app.py           # open http://127.0.0.1:5000
```
`run_pipeline.py` is safe to repeat (no duplicate rows). Use `python run_pipeline.py --reset` to rebuild the tables. To use another CSV: `set DATASET_PATH=path\to\file.csv` (Windows) / `export DATASET_PATH=...`.
The interactive charts use Chart.js from a CDN (jsDelivr, with a cdnjs fallback), so the browser needs an internet connection; the Matplotlib/Seaborn charts on the About page are plain PNG files and work offline.

## Pages
Home · Dashboard · Delivery Analysis · Restaurant Ratings · Customer Orders · Popular Cuisines · Data Explorer · About (cleaning report, live SQL output, Matplotlib gallery).

## REST API
| Endpoint | Purpose |
|---|---|
| `GET /api/health` | status + row count |
| `GET /api/dashboard` | KPIs, monthly trend, cuisines, cities |
| `GET /api/delivery` | delivery statistics, distribution, insights |
| `GET /api/restaurants` | ratings, top/bottom, distribution, comparison |
| `GET /api/customers` | top customers, ordering pattern, trends |
| `GET /api/cuisines`, `/api/monthly` | cuisine and monthly analysis |
| `GET /api/data?page=&page_size=&search=&cuisine=&city=&restaurant=&sort=&direction=` | cleaned records (400 on invalid input) |
| `GET /api/filters`, `/api/sql-queries`, `/api/cleaning-report`, `/api/charts` | supporting data |

## Data cleaning decisions (see `reports/cleaning_report.txt`)
* **Missing ratings (35):** kept as NULL, never imputed; excluded from rating averages only.
* **Duplicates:** checked on `order_id` and on (customer, date, restaurant, amount, delivery time) – none found.
* **Outliers (IQR):** 38 order amounts and 3 delivery times flagged and **kept** (valid values; removal would delete real revenue).
* **Standardisation / types / encoding:** names tidied, dates parsed, `cuisine_code`, `city_code`, `restaurant_code` added.
* **Data note:** `customer_orders` differs between rows of the same customer in this dataset, so totals are computed from the order rows themselves; the column is still shown in the Data Explorer as supplied.

## Deploy on Render
1. Create a GitHub repository and push:
   ```bash
   git init && git add . && git commit -m "Food Delivery Data Analysis"
   git branch -M main && git remote add origin https://github.com/<you>/food-delivery-analysis.git && git push -u origin main
   ```
   (The original CSV in `dataset/` must be committed. The `.db`, cleaned CSV, reports and charts are generated.)
2. On render.com: **New → Web Service** → connect the repo (or **New → Blueprint** to use `render.yaml`).
3. Settings: Runtime **Python 3** · Build `pip install -r requirements.txt && python run_pipeline.py` · Start `gunicorn backend.app:app --bind 0.0.0.0:$PORT` · Health check `/api/health`.
4. **Database persistence:** the SQLite file is rebuilt from the CSV on every deploy (and automatically on first start), so no disk is required for this read-only analysis project. Render's free filesystem is temporary; that is fine here because nothing is written by users.
5. Open the `.onrender.com` URL. Free services sleep when idle, so the first load can take ~50 seconds.

## Requirement checklist (honest status)
| # | College requirement | Status |
|---|---|---|
| 1 | Collect data from Kaggle / website / API | **NOT met yet** - bundled CSV is synthetic. Follow the steps below. |
| 2 | Missing values, duplicates, outliers, inconsistent data | Implemented in `preprocessing/clean_data.py`; results in `reports/cleaning_report.*` (35 missing ratings kept as NULL, 0 duplicates, 38 + 3 IQR outliers flagged and kept, 0 text values needed fixing). The *0 duplicates / 0 text fixes* come from the synthetic file being tidy; re-run on real data. |
| 3 | Encoding | `cuisine_code`, `city_code`, `restaurant_code` added |
| 4 | >= 4 Matplotlib/Seaborn visualisations | 6 charts, shown on Dashboard, Delivery, Restaurants, Cuisines, Customers and About |
| 5 | Cleaned data in SQLite/MySQL | SQLite `database/food_delivery.db`, table `orders` (1,000 rows) |
| 6 | >= 5 SQL queries | 10 queries in `sql/queries.sql`; actual outputs in `reports/sql_query_results.txt` and on the About page |
| 7 | Charts/tables/insights on the website | Yes (Chart.js interactive + Matplotlib PNGs + tables + insight lists) |
| 8 | Backend (processing, DB, API) | Flask + `backend/routes.py`, all values read from SQLite |

## Replacing the dataset with a real source
1. Download a genuine food-delivery dataset (for example from Kaggle) and note its page URL, author and licence.
2. Put it in `dataset/`. If its columns differ from `order_id, order_date, customer_id, restaurant_name, cuisine_type, customer_orders, restaurant_rating, delivery_time_minutes, order_amount, city`, adapt the column mapping at the top of `preprocessing/clean_data.py` (and the SQL/API fields that use missing columns).
3. Set the source so the website, report and README stay truthful:
   ```bash
   set DATASET_PATH=dataset\your_file.csv
   set DATASET_NOTE=Food delivery orders from <name>, downloaded <date>.
   set DATASET_SOURCE_NAME=<dataset title>
   set DATASET_SOURCE_URL=https://www.kaggle.com/datasets/<owner>/<dataset>
   set DATASET_ATTRIBUTION=<author, licence>
   python run_pipeline.py --reset
   ```
   (macOS/Linux: use `export`.) The About page reads these values from `/api/dataset-info`.

## Changes in this revision
* **Home KPI cards (main fix):** `.stats-strip` is a child of the flex-column `.main` and had `margin: auto`; auto margins stop a flex item from stretching, so the strip collapsed to ~180 px and its `auto-fit` grid made ONE column. Fixed with `width: 100%` plus an explicit grid: 4 equal cards per row on desktop (>= 1200 px), 2 per row on tablet/phone, 1 per row below 380 px. Same fix applied to `.section`.
* **Sticky nav:** `scroll-margin-top` added so the top bar no longer covers the first card or section when an anchor/scroll lands on it; the hero is slightly shorter so the cards show above the fold.
* **Matplotlib/Seaborn charts** now appear on Dashboard, Delivery, Restaurants, Cuisines and Customers (previously only on About).
* **Dataset honesty:** footer, Home banner and About page no longer hard-code "synthetic"; they read `config.py`/environment via `/api/dataset-info` (new endpoint).
* `reports/sql_query_results.txt` added (real outputs of all 10 queries).

## Tests performed
Flask started locally; all 12 API endpoints returned HTTP 200 and an unknown page returned 404; all 8 pages loaded in headless Chromium at 1440, 820 and 390 px with no console/JS errors, no broken chart images and no horizontal scrolling; all 8 nav links open the correct page; Home KPI values (1,000 / 247 / 4.00 / 34.7) match an independent pandas calculation and the SQLite database. Limitation: the test sandbox has no internet, so Chart.js (CDN) was stubbed and the *interactive* charts were not visually verified - open the site online to see them.
