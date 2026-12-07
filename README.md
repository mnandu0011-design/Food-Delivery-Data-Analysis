# Food Delivery Data Analysis

A college mini-project that cleans a real food-delivery dataset, stores it in SQLite, analyses it with Python, and shows the results on a Flask website with a dashboard, charts, SQL queries and a searchable data table.

**Theme colours:** Forest Green `#123C32` · Warm Cream `#F5F1E8` · Emerald Green `#087F5B`

---
## 📊 Dataset Source

The Food Delivery Data Analysis project uses the `food_order.csv` dataset obtained from Hugging Face.

**Original Dataset Details:**
- **Dataset Name:** Ahsan81 Food Ordering and Delivery App Dataset
- **CSV File:** `food_order.csv`
- **Source Platform:** Hugging Face
- **Dataset Repository:** [jason1966/ahsan81_food-ordering-and-delivery-app-dataset](https://huggingface.co/datasets/jason1966/ahsan81_food-ordering-and-delivery-app-dataset)
- **Original CSV File:** [View food_order.csv](https://huggingface.co/datasets/jason1966/ahsan81_food-ordering-and-delivery-app-dataset/blob/main/food_order.csv)
- **Direct Download:** [Download CSV](https://huggingface.co/datasets/jason1966/ahsan81_food-ordering-and-delivery-app-dataset/resolve/main/food_order.csv)

**Dataset Location in This Project:**

`data/food_order.csv`

The downloaded CSV is used as the input dataset for data cleaning, preprocessing, exploratory data analysis, visualization, and SQL-based analysis.

**Note:** The dataset is sourced from Hugging Face. Please check the dataset's licence and usage terms before redistributing it.
## 1. Project description
Online food-delivery companies want to know: *How fast do orders arrive? Which restaurants and cuisines are popular? Who orders the most? How are ratings spread?*
This project answers these questions from the **original `food_order.csv` file** (1,898 orders). No data was invented or generated. Every number on the website is calculated from the database at the moment the page opens.

## 2. Objectives
1. Clean the raw data correctly (missing values, duplicates, outliers, wrong text and types, encoding) and **document** what was done.
2. Store the cleaned data in an SQLite database and query it with SQL.
3. Create at least seven meaningful charts with Matplotlib and Seaborn.
4. Build a Flask website with JSON APIs and eleven working pages.
5. Make the site responsive, accessible and ready to deploy on Render.
6. Test everything and report the results honestly (see `TESTING_REPORT.md`).

## 3. Dataset
* **Source:** Hugging Face dataset `jason1966/ahsan81_food-ordering-and-delivery-app-dataset` (file `food_order.csv`).
* **Size:** 1,898 rows × 9 columns. The original file is never changed (`data/food_order.csv`).

| Column | Meaning |
|---|---|
| order_id | Unique order number |
| customer_id | Customer identifier |
| restaurant_name | Restaurant that prepared the order |
| cuisine_type | Cuisine (14 types) |
| cost_of_the_order | Cost in dollars |
| day_of_the_week | `Weekday` or `Weekend` |
| rating | 3, 4, 5 or `Not given` |
| food_preparation_time | Minutes to prepare |
| delivery_time | Minutes to deliver |

## 4. Technologies
Python 3.12 · Pandas · NumPy · Matplotlib · Seaborn · SQLite · Flask · Gunicorn · HTML5 · CSS3 · vanilla JavaScript (own SVG chart code, no external libraries) · Render.

## 5. Data cleaning methods
All steps are in `preprocessing/data_cleaning.py`. The script also writes a report (`data/cleaning_report.json` and `.txt`) **from the real numbers of that run**, shown on the *Data Cleaning* page.

| Problem | What was found | What was done |
|---|---|---|
| Missing values | 736 ratings are `Not given` (38.78 %) | Converted to **missing (NULL), not 0**. Rows are kept because cost, time and cuisine are valid. Average rating uses only the 1,162 real ratings. |
| Duplicates | 0 full-row duplicates, 0 repeated `order_id` | Checked and none removed. |
| Outliers | Tukey rule (below Q1 − 1.5·IQR or above Q3 + 1.5·IQR) on cost, prep time, delivery time: 0 outliers | Method documented; flagged values would be kept. |
| Inconsistent values | 7 restaurant-name problems (52 rows): broken characters (`CafÌ© China`), promo text (`$1.99 Delivery`), `(closed)` / `(archived)` notes, junk symbols, a case difference (`Dirty Bird To Go`). Also 3 rows of `Bubby's ` with a trailing space. | Names repaired and trimmed. 178 raw name variants became 177 restaurants. |
| Wrong data types | `rating` was text | Converted to a nullable integer. IDs and times are integers, cost is a float. |
| Encoding | – | `is_weekend` (1/0), `cuisine_code` (label encoding, A–Z), `rating_available` (1/0). Derived: `total_time`, `delivery_speed` (Fast ≤ 24 min, Standard 25–30, Slow > 30). |

Result: **1,898 rows before, 1,898 after** (no valid record was thrown away).

## 6. Visualizations (`visualizations/generate_charts.py`)
Charts are drawn from the cleaned CSV and saved to `static/charts/`.

| # | Chart | What it shows |
|---|---|---|
| 1 | Delivery time analysis | Histogram + curve with mean and median |
| 2 | Restaurant rating analysis | Bars for 3, 4, 5 stars; "Not given" is explained, not counted as 0 |
| 3 | Popular cuisine analysis | Top 10 cuisines with percentages |
| 4 | Weekday vs weekend | Orders, average cost and delivery time |
| 5 | Food preparation time | Histogram and box plot for the six busiest cuisines |
| 6 | Correlation analysis | Heat-map (almost no relation between cost, times and rating) |
| 7 | Top restaurant analysis | Top 10 restaurants by orders |

The website also has live interactive charts (donuts, column charts, bars) built from the API.

## 7. Database and SQL
* Database file: `database/food_delivery.db`, one table `orders` (14 columns, `order_id` primary key, CHECK rules: rating must be 1–5 or NULL, day must be Weekday/Weekend, cost > 0, 3 indexes).
* `database/init_db.py` builds it from `data/cleaned_food_order.csv` and **verifies** the row count, the NULL ratings and that no rating is 0.
* The website opens the database **read-only**.

The 11 queries in `sql/queries.sql` are shown with their live results on the *SQL Insights* page:

| Query | Idea used |
|---|---|
| total_orders | `COUNT(*)`, `COUNT(DISTINCT …)` |
| popular_cuisines | `GROUP BY`, sub-query for percentage |
| avg_delivery_time | `AVG`, `MIN`, `MAX` |
| restaurant_ratings | `WHERE rating IS NOT NULL`, `HAVING COUNT ≥ 10` |
| weekday_vs_weekend | `GROUP BY` day type |
| avg_prep_time | average per cuisine |
| top_customers | orders and total spent per customer |
| top_restaurants | ranking with average cost and delivery |
| delivery_speed_groups | uses the derived `delivery_speed` column |
| rating_distribution | `CASE` shows NULL as "Not given" |
| repeat_customers | sub-query: one-time vs repeat customers |

## 8. Website features
* **11 pages:** Home, Dashboard, Data Cleaning, Visualizations, Restaurant Analysis, Cuisine Analysis, Delivery Time, Customer Insights, SQL Insights, Dataset Preview, About.
* **Dashboard:** six KPI cards with count-up animation, restaurant / cuisine / delivery / rating / weekday charts, customer insights, cleaning summary, recent-orders table, **Refresh** button.
* **Dataset Preview:** search, cuisine / restaurant / day / speed / rating / delivery-time filters, click-to-sort columns, pagination, page-size, **Clear filters**, **Export filtered CSV**, **Download cleaned dataset**, shareable URLs.
* **Restaurant & Delivery pages:** filters, empty states, clear button. **Cuisine & customer tables** link to the filtered dataset.
* **Data Cleaning page:** downloads for the report (TXT/JSON), cleaned CSV and original CSV.
* Loading skeletons, friendly error messages with a **Try again** button, informative empty states.
* Animations: page fade, collapsible sidebar, hover effects, chart animations, progress bars, button ripple, soft background. They are switched off automatically when the visitor prefers **reduced motion**.
* Responsive: desktop, laptop, tablet, mobile (slide-in menu, tables scroll inside their own box).

### API
`/api/health` `/api/stats` `/api/dashboard` `/api/recent-orders` `/api/restaurants` `/api/cuisines` `/api/delivery` `/api/weekly` `/api/ratings` `/api/customers` `/api/cleaning-report` `/api/sql` `/api/filters` `/api/charts` `/api/dataset` `/api/dataset/export` and downloads under `/download/…`.
Bad input returns HTTP **400** with a JSON message, unknown routes **404**, wrong method **405**, database problems **503**.

## 9. Folder structure
```
app.py                        Flask backend + JSON API
build.sh  render.yaml         Render build script and service config
requirements.txt
data/
  food_order.csv              ORIGINAL dataset (never modified)
  cleaned_food_order.csv      cleaned dataset (generated)
  cleaning_report.json/.txt   cleaning report (generated)
preprocessing/                data_cleaning.py, cleaning_report.py
database/                     init_db.py  ->  food_delivery.db
sql/queries.sql               the 11 SQL queries
visualizations/               generate_charts.py  ->  static/charts/*.png
templates/                    HTML (Jinja) pages
static/css, static/js         styling and front-end code
static/images                 food-delivery SVG illustrations
static/charts                 the 7 generated charts
tests/                        test_api.py, test_browser.py, results/
TESTING_REPORT.md             what was tested and the results
```

## 10. Run it on your computer
```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python preprocessing/data_cleaning.py     # 1. clean data + report
python database/init_db.py                # 2. build and verify SQLite database
python visualizations/generate_charts.py  # 3. draw the 7 charts
python app.py                             # 4. open http://127.0.0.1:5000
```
(`app.py` rebuilds any missing generated file by itself on start-up.)

Run the tests (the second one needs `pip install playwright` and `playwright install chromium`):
```bash
python tests/test_api.py
python tests/test_browser.py
```

## 11. Deploy on Render
1. Push the project to GitHub (keep `data/food_order.csv`).
2. Render → **New + → Blueprint**, choose the repository (it reads `render.yaml`). Or **New + → Web Service** and enter:
   * **Build Command:** `bash build.sh`
   * **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
   * **Environment variable:** `PYTHON_VERSION` = `3.12.3`
   * **Health Check Path:** `/api/health`
3. Deploy. The build installs packages, cleans the data, builds and verifies the database and draws the charts. If any step fails, the build stops.

**SQLite and persistent storage on Render:** Render's free web service has an *ephemeral* disk: files written while running are lost on every restart or redeploy. This is fine here because the website only **reads** the database (opened read-only) and the database is **rebuilt from the CSV on every deploy** by `build.sh`. If you ever add features that *write* data (for example user accounts), attach a Render **Persistent Disk** (paid) and store the `.db` file on it, or use PostgreSQL. A free service also "sleeps" after 15 minutes without visits, so the first request after a break can take about 30–60 seconds.
