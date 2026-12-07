"""Builds the data-cleaning report (JSON + human-readable text).

Every number in the report is calculated from the real raw and cleaned DataFrames
at execution time. Nothing here is typed in by hand.
"""
import json
import pandas as pd

NUM_COLS = ["cost_of_the_order", "food_preparation_time", "delivery_time"]


def iqr_bounds(s):
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)


def count_missing(df, treat_not_given=True):
    """Missing values per column. 'Not given' text in rating counts as missing."""
    out = {}
    for c in df.columns:
        n = int(df[c].isna().sum())
        if treat_not_given and c == "rating":
            n += int((df[c].astype(str).str.strip().str.lower() == "not given").sum())
        out[c] = n
    return out


def build_report(raw, clean, log):
    """raw / clean: DataFrames. log: dict of measurements collected while cleaning."""
    n_raw, n_clean = len(raw), len(clean)
    before, after = count_missing(raw), count_missing(clean, treat_not_given=False)
    r = {
        "shape_before": {"rows": int(raw.shape[0]), "columns": int(raw.shape[1])},
        "shape_after": {"rows": int(n_clean), "columns": int(clean.shape[1])},
        "rows_removed": int(n_raw - n_clean),
        "missing_values": [
            {"column": c, "before": before[c], "after": after.get(c, 0),
             "percent_before": round(before[c] / n_raw * 100, 2)}
            for c in raw.columns
        ],
        "rating_missing": int(clean["rating"].isna().sum()),
        "rating_available": int(clean["rating"].notna().sum()),
        "rating_not_given_as_zero": int((clean["rating"] == 0).sum()),
    }
    r["duplicates"] = {
        "full_row_duplicates": int(raw.duplicated().sum()),
        "duplicate_order_ids": int(raw["order_id"].duplicated().sum()),
        "duplicates_ignoring_order_id": int(raw.drop(columns="order_id").duplicated().sum()),
        "removed": int(log["duplicates_removed"]),
    }
    out = []
    for c in NUM_COLS:
        lo, hi = iqr_bounds(clean[c])
        mask = (clean[c] < lo) | (clean[c] > hi)
        out.append({
            "column": c, "min": float(clean[c].min()), "q1": float(clean[c].quantile(.25)),
            "median": float(clean[c].median()), "q3": float(clean[c].quantile(.75)),
            "max": float(clean[c].max()), "lower_bound": round(lo, 2), "upper_bound": round(hi, 2),
            "outliers": int(mask.sum()),
            "action": "none needed" if mask.sum() == 0 else "flagged and kept",
        })
    r["outlier_method"] = "Tukey IQR rule: a value is an outlier if it is below Q1 - 1.5*IQR or above Q3 + 1.5*IQR"
    r["outliers"] = out
    r["outliers_total"] = int(sum(o["outliers"] for o in out))

    r["restaurant_name_fixes"] = log["name_fixes"]
    r["whitespace_fixes"] = log["whitespace_fixes"]
    r["text_standardisation"] = log["text_standardisation"]
    r["unique_restaurants_before"] = int(raw["restaurant_name"].nunique())
    r["unique_restaurants_after"] = int(clean["restaurant_name"].nunique())
    r["dtypes_before"] = {c: str(t) for c, t in raw.dtypes.items()}
    r["dtypes_after"] = {c: str(t) for c, t in clean.dtypes.items()}
    r["encoding"] = log["encoding"]
    r["cuisine_code_map"] = log["cuisine_code_map"]
    r["derived_columns"] = log["derived_columns"]
    r["decisions"] = log["decisions"]
    return r


def to_text(r):
    """Plain-text version of the report for download."""
    L = ["FOOD DELIVERY DATA ANALYSIS - DATA CLEANING REPORT", "=" * 52, ""]
    L += [f"Original rows : {r['shape_before']['rows']}  ({r['shape_before']['columns']} columns)",
          f"Cleaned rows  : {r['shape_after']['rows']}  ({r['shape_after']['columns']} columns, incl. derived)",
          f"Rows removed  : {r['rows_removed']}", "", "MISSING VALUES (before -> after)"]
    L += [f"  {m['column']:<24}{m['before']:>5} -> {m['after']:<5}" for m in r["missing_values"]]
    d = r["duplicates"]
    L += ["", "DUPLICATES", f"  full-row duplicates      : {d['full_row_duplicates']}",
          f"  repeated order_id        : {d['duplicate_order_ids']}",
          f"  duplicates ignoring id   : {d['duplicates_ignoring_order_id']}",
          f"  records removed          : {d['removed']}", "", "OUTLIERS - " + r["outlier_method"]]
    L += [f"  {o['column']:<24}fences [{o['lower_bound']}, {o['upper_bound']}]  outliers={o['outliers']}  ({o['action']})" for o in r["outliers"]]
    L += ["", "INCONSISTENT VALUES CORRECTED"]
    L += [f"  name: '{x['before']}' -> '{x['after']}' ({x['rows']} rows)" for x in r["restaurant_name_fixes"]]
    L += [f"  whitespace trimmed: '{x['before']}' -> '{x['after']}' ({x['rows']} rows)" for x in r["whitespace_fixes"]]
    L += ["", "ENCODING"] + [f"  {e['column']}: {e['rule']}" for e in r["encoding"]]
    L += ["", "DERIVED COLUMNS"] + [f"  {e['column']}: {e['rule']}" for e in r["derived_columns"]]
    L += ["", "DECISIONS"] + [f"  {i}. {t}" for i, t in enumerate(r["decisions"], 1)]
    return "\n".join(L) + "\n"


def save_report(report, json_path, txt_path):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(to_text(report))
