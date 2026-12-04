"""Data preprocessing for the Food Delivery Data Analysis project.

Pipeline: load -> inspect -> validate -> standardise -> de-duplicate -> missing values ->
outliers -> type conversion -> feature engineering -> encoding -> validation -> save.

The ORIGINAL CSV is never modified. The cleaned data is written to a separate file.
Every step records what it did in a report dictionary, so nothing is removed silently.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

EXPECTED_COLUMNS = ["order_id", "order_date", "customer_id", "restaurant_name", "cuisine_type",
                    "customer_orders", "restaurant_rating", "delivery_time_minutes",
                    "order_amount", "city"]

# Only safe, obvious spelling variants. Anything not listed is simply tidied (spaces/case).
CUISINE_ALIASES = {"dessert": "Desserts", "burger": "Burgers", "pizzas": "Pizza",
                   "biriyani": "Biryani", "briyani": "Biryani", "southindian": "South Indian",
                   "northindian": "North Indian"}
CITY_ALIASES = {"bangalore": "Bengaluru", "bengalore": "Bengaluru", "madras": "Chennai",
                "covai": "Coimbatore", "hyd": "Hyderabad"}


def _tidy(value: str) -> str:
    """Trim, collapse repeated spaces, treat '_' and '-' as spaces."""
    return re.sub(r"[\s_\-]+", " ", str(value)).strip()


def _standardise_category(series: pd.Series, aliases: dict) -> pd.Series:
    def fix(v):
        t = _tidy(v)
        key = t.lower().replace(" ", "")
        return aliases.get(key, aliases.get(t.lower(), t.title()))
    return series.map(fix)


def _standardise_names(series: pd.Series) -> pd.Series:
    """Restaurant names: tidy spaces, then merge case-variants to the most frequent spelling."""
    tidy = series.map(_tidy)
    key = tidy.str.casefold()
    best = tidy.groupby(key).agg(lambda s: s.value_counts().idxmax())
    return key.map(best)


def _iqr_bounds(s: pd.Series):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)


def load_dataset(path=None) -> pd.DataFrame:
    path = Path(path or config.RAW_DATASET)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}. Set DATASET_PATH or place the CSV in /dataset.")
    return pd.read_csv(path)


def clean_dataset(raw_path=None, out_path=None, save=True):
    """Return (cleaned_df, report_dict)."""
    raw_path = Path(raw_path or config.RAW_DATASET)
    out_path = Path(out_path or config.CLEANED_DATASET)
    df = load_dataset(raw_path)
    rep = {"dataset_file": raw_path.name, "dataset_note": config.DATASET_NOTE,
           "original_records": int(len(df)), "original_columns": list(df.columns),
           "dtypes_original": {c: str(t) for c, t in df.dtypes.items()}}

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")
    df = df[EXPECTED_COLUMNS].copy()

    # 1. Missing values (before any change)
    rep["missing_values_original"] = {c: int(n) for c, n in df.isna().sum().items()}
    rep["missing_values_total"] = int(df.isna().sum().sum())

    # 2. Basic type coercion (invalid values become NaN and are then handled explicitly)
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    for c in ["order_id", "customer_id", "customer_orders", "delivery_time_minutes"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["restaurant_rating", "order_amount"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    rep["invalid_values_after_coercion"] = {c: int(n) for c, n in df.isna().sum().items()}

    # 3. Standardise text columns
    before = df[["restaurant_name", "cuisine_type", "city"]].copy()
    df["cuisine_type"] = _standardise_category(df["cuisine_type"], CUISINE_ALIASES)
    df["city"] = _standardise_category(df["city"], CITY_ALIASES)
    df["restaurant_name"] = _standardise_names(df["restaurant_name"])
    rep["standardised_values"] = {c: int((before[c] != df[c]).sum()) for c in before.columns}

    # 4. Records that cannot be used (essential field missing / impossible value). Logged, not hidden.
    essential = ["order_id", "order_date", "customer_id", "restaurant_name", "cuisine_type",
                 "delivery_time_minutes", "order_amount", "city"]
    bad_missing = df[essential].isna().any(axis=1)
    bad_range = (df["delivery_time_minutes"] <= 0) | (df["order_amount"] <= 0)
    invalid = bad_missing | bad_range
    rep["removed_missing_essential"] = int(bad_missing.sum())
    rep["removed_impossible_values"] = int((bad_range & ~bad_missing).sum())
    df = df[~invalid].copy()

    # 5. Duplicates: by primary key, then by business key (same order under a different id)
    dup_id = df.duplicated(subset=["order_id"], keep="first")
    rep["duplicate_order_id"] = int(dup_id.sum())
    df = df[~dup_id]
    business_key = ["customer_id", "order_date", "restaurant_name", "order_amount", "delivery_time_minutes"]
    dup_biz = df.duplicated(subset=business_key, keep="first")
    rep["duplicate_business_key"] = int(dup_biz.sum())
    df = df[~dup_biz]
    rep["duplicates_removed"] = rep["duplicate_order_id"] + rep["duplicate_business_key"]

    # 6. Missing ratings: NEVER invented. Kept as NULL; excluded from rating averages only.
    out_of_range = df["restaurant_rating"].notna() & ~df["restaurant_rating"].between(1, 5)
    rep["ratings_out_of_range_set_null"] = int(out_of_range.sum())
    df.loc[out_of_range, "restaurant_rating"] = np.nan
    df["rating_available"] = df["restaurant_rating"].notna().astype(int)
    rep["missing_ratings_kept_as_null"] = int((df["rating_available"] == 0).sum())
    rep["missing_rating_method"] = ("Kept as NULL (no imputation). Rating statistics use only rows "
                                    "that have a rating; the order itself stays in all other analysis.")

    # 7. Outliers (IQR, 1.5 x IQR). Flagged and KEPT: they are plausible values (big group
    # orders, traffic delays); deleting them would remove real revenue and delay behaviour.
    rep["outliers"] = {}
    for col, flag in [("order_amount", "is_amount_outlier"), ("delivery_time_minutes", "is_delivery_outlier")]:
        lo, hi = _iqr_bounds(df[col])
        df[flag] = ((df[col] < lo) | (df[col] > hi)).astype(int)
        rep["outliers"][col] = {"lower_bound": round(lo, 2), "upper_bound": round(hi, 2),
                                "count": int(df[flag].sum()),
                                "percent": round(100 * df[flag].mean(), 2),
                                "min": float(df[col].min()), "max": float(df[col].max())}
    rep["outlier_method"] = ("IQR rule (Q1-1.5*IQR, Q3+1.5*IQR). Outliers are flagged in the columns "
                             "is_amount_outlier / is_delivery_outlier and retained, because they are "
                             "valid business values rather than data-entry errors.")
    rep["outliers_total_flagged"] = int(((df["is_amount_outlier"] == 1) | (df["is_delivery_outlier"] == 1)).sum())

    # 8. Final data types
    df["order_id"] = df["order_id"].astype("int64")
    df["customer_id"] = df["customer_id"].astype("int64")
    df["customer_orders"] = df["customer_orders"].fillna(0).astype("int64")
    df["delivery_time_minutes"] = df["delivery_time_minutes"].astype("int64")
    df["order_amount"] = df["order_amount"].round(2)

    # 9. Feature engineering
    df["order_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["weekday"] = df["order_date"].dt.day_name()
    df["delivery_category"] = pd.cut(df["delivery_time_minutes"],
                                     bins=[0, config.FAST_MAX_MIN, config.STANDARD_MAX_MIN, np.inf],
                                     labels=["Fast", "Standard", "Slow"]).astype(str)

    # 10. Encoding of categorical variables (label encoding on sorted categories => reproducible)
    rep["encoding"] = {}
    for col, code in [("cuisine_type", "cuisine_code"), ("city", "city_code"), ("restaurant_name", "restaurant_code")]:
        cats = pd.Categorical(df[col], categories=sorted(df[col].unique()))
        df[code] = cats.codes.astype("int64")
        rep["encoding"][code] = {str(i): c for i, c in enumerate(cats.categories)}

    df = df.sort_values("order_id").reset_index(drop=True)

    # 11. Validation
    problems = []
    if df["order_id"].duplicated().any():
        problems.append("duplicate order_id")
    if df[essential].isna().any().any():
        problems.append("missing essential values")
    if not df["restaurant_rating"].dropna().between(1, 5).all():
        problems.append("rating outside 1-5")
    if (df["delivery_time_minutes"] <= 0).any() or (df["order_amount"] <= 0).any():
        problems.append("non-positive delivery time or amount")
    rep["validation_passed"] = not problems
    rep["validation_problems"] = problems
    if problems:
        raise ValueError(f"Validation failed: {problems}")

    rep["final_records"] = int(len(df))
    rep["records_removed"] = rep["original_records"] - rep["final_records"]
    rep["records_cleaned"] = int(rep["missing_ratings_kept_as_null"] + rep["outliers_total_flagged"]
                                 + sum(rep["standardised_values"].values()))
    rep["final_columns"] = list(df.columns)
    rep["date_range"] = [df["order_date"].min().strftime("%Y-%m-%d"), df["order_date"].max().strftime("%Y-%m-%d")]

    if save:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out = df.copy()
        out["order_date"] = out["order_date"].dt.strftime("%Y-%m-%d")
        out.to_csv(out_path, index=False)   # original CSV untouched
        rep["cleaned_file"] = out_path.name
    return df, rep


if __name__ == "__main__":
    from preprocessing.cleaning_report import print_report, save_report
    cleaned, report = clean_dataset()
    save_report(report)
    print_report(report)
