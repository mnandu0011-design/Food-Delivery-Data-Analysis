"""One command to rebuild everything: clean -> report -> database -> SQL check -> charts.
Usage:  python run_pipeline.py            (idempotent, safe to repeat)
        python run_pipeline.py --reset    (drop and rebuild the database tables)
"""
import sys

import config
from database.database import init_db, load_orders, run_sql_file
from preprocessing.clean_data import clean_dataset
from preprocessing.cleaning_report import print_report, save_report


def main(reset=False):
    print(f"Reading dataset: {config.RAW_DATASET}")
    df, report = clean_dataset()
    save_report(report)
    print_report(report)
    init_db(reset=reset)
    print("Database load:", load_orders(df, report))
    print("SQL queries executed:", len(run_sql_file()))
    try:
        from visualizations.charts import generate_all
        print("Charts:", generate_all())
    except Exception as exc:  # charts are optional for the website to run
        print("Chart generation skipped:", exc)


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
