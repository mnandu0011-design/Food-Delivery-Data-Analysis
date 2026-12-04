"""Central configuration. Every path can be overridden with an environment variable,
so the same code runs locally and on Render without edits."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# --- Dataset (configurable) -------------------------------------------------
RAW_DATASET = Path(os.getenv("DATASET_PATH", BASE_DIR / "dataset" / "food_delivery_analysis_dataset.csv"))
CLEANED_DATASET = Path(os.getenv("CLEANED_DATASET_PATH", BASE_DIR / "dataset" / "cleaned_food_delivery_dataset.csv"))

# --- Database ---------------------------------------------------------------
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "database" / "food_delivery.db"))
SQL_FILE = BASE_DIR / "sql" / "queries.sql"

# --- Outputs ----------------------------------------------------------------
REPORT_DIR = Path(os.getenv("REPORT_DIR", BASE_DIR / "reports"))
CHART_DIR = BASE_DIR / "visualizations" / "output"
FRONTEND_DIR = BASE_DIR / "frontend"

# --- Business rules used by preprocessing and analysis ----------------------
# Where the data came from. The defaults are TRUE for the bundled file (synthetic practice data).
# When you switch to a genuinely sourced dataset, set these (env vars or edit here) so the website,
# cleaning report and README all show the real source. Never describe synthetic data as Kaggle data.
DATASET_NOTE = os.getenv("DATASET_NOTE", "Synthetic practice dataset created for a college mini-project. "
                                          "It does not contain real customer data.")
DATASET_SOURCE_NAME = os.getenv("DATASET_SOURCE_NAME", "Synthetic practice data (generated for this project, no external source)")
DATASET_SOURCE_URL = os.getenv("DATASET_SOURCE_URL", "")
DATASET_ATTRIBUTION = os.getenv("DATASET_ATTRIBUTION", "")

FAST_MAX_MIN = 30      # delivery <= 30 min  -> "Fast"
STANDARD_MAX_MIN = 45  # 31-45 min -> "Standard", > 45 -> "Slow"
MIN_RATINGS_FOR_RANKING = 10  # a restaurant needs >=10 ratings to appear in top/bottom lists

# Theme colours (Chocolate & Vanilla) shared by Matplotlib charts
THEME = {
    "dark": "#3E2723", "brown": "#5D4037", "mocha": "#795548", "cream": "#FFF8E7",
    "soft": "#F5EBD7", "beige": "#E8DCC8", "caramel": "#C68E50", "text": "#30221D",
}
