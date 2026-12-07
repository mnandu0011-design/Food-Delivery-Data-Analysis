#!/usr/bin/env bash
# Render build script: install packages, clean the data, build + verify the SQLite DB, draw the 7 charts.
# Any failing step stops the build (errexit), so a broken deploy never goes live.
set -o errexit -o pipefail -o nounset
cd "$(dirname "$0")"

python -m pip install --upgrade pip
pip install -r requirements.txt

test -f data/food_order.csv || { echo "ERROR: data/food_order.csv (original dataset) is missing"; exit 1; }

python preprocessing/data_cleaning.py        # data/cleaned_food_order.csv + cleaning_report.json/.txt
python database/init_db.py                   # database/food_delivery.db (verified against the CSV)
python visualizations/generate_charts.py     # static/charts/*.png (7 charts)

echo "Build finished OK"
