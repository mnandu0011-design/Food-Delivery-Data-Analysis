"""Cleans data/food_order.csv -> data/cleaned_food_order.csv and writes the cleaning report.

The original CSV is only ever READ. The cleaned copy and the report are generated files.
"""
import os
import re
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cleaning_report import build_report, save_report  # noqa: E402

RAW = os.path.join(ROOT, "data", "food_order.csv")
CLEAN = os.path.join(ROOT, "data", "cleaned_food_order.csv")
REPORT = os.path.join(ROOT, "data", "cleaning_report.json")
REPORT_TXT = os.path.join(ROOT, "data", "cleaning_report.txt")

# Names damaged by character-encoding problems in the source file (mojibake).
ENCODING_FIXES = {"CafÌ© China": "Café China", "DespaÌ±a": "Despaña"}


def fix_name(name):
    """Remove promo text, status notes and junk characters from a restaurant name."""
    name = str(name).strip()
    if name in ENCODING_FIXES:
        return ENCODING_FIXES[name]
    name = re.sub(r"\s*\$[\d.]+\s*Delivery$", "", name)                    # '$1.99 Delivery'
    name = re.sub(r"\s*\((closed|archived)\)\s*$", "", name, flags=re.I)   # '(closed)'
    name = re.sub(r"[^\x20-\x7E]+.*$", "", name)                            # garbage after the name
    name = re.sub(r"\s*_[^A-Za-z]*$", "", name)                             # leftover '_'
    return re.sub(r"\s+", " ", name).strip()


def clean(raw):
    """Return (cleaned_df, log). `raw` is not modified."""
    df = raw.copy()
    log, decisions = {}, []

    # 1. Missing values: 'Not given' is MISSING, never zero.
    n_ng = int((df["rating"].astype(str).str.strip().str.lower() == "not given").sum())
    df["rating"] = pd.to_numeric(df["rating"].replace(r"(?i)^\s*not given\s*$", pd.NA, regex=True), errors="coerce")
    decisions.append(f"{n_ng} 'Not given' ratings were converted to missing values (NaN / NULL), not 0, so they never lower the average rating. The rows were kept because cost, times and cuisine are still valid.")
    other_missing = int(raw.drop(columns="rating").isna().sum().sum())
    decisions.append(f"All other columns were checked for empty values: {other_missing} found, so no imputation was needed.")

    # 2. Duplicates
    n0 = len(df)
    df = df.drop_duplicates().drop_duplicates(subset="order_id", keep="first")
    log["duplicates_removed"] = n0 - len(df)
    decisions.append(f"Checked full-row duplicates and repeated order_id values: {n0 - len(df)} records removed (order_id must be unique).")

    # 3. Inconsistent text
    for c in ["restaurant_name", "cuisine_type", "day_of_the_week"]:
        log.setdefault("_orig_" + c, df[c].astype(str).copy())
        df[c] = df[c].astype(str)
    orig_names = df["restaurant_name"].copy()
    stripped = orig_names.str.strip()
    ws = orig_names[orig_names != stripped]
    log["whitespace_fixes"] = (pd.DataFrame({"before": ws.map(repr).str.strip("'\""), "after": stripped[ws.index]})
                               .groupby(["before", "after"]).size().reset_index(name="rows").to_dict("records"))
    for c in ["restaurant_name", "cuisine_type", "day_of_the_week"]:
        df[c] = df[c].str.strip()
    before_c, before_d = df["cuisine_type"].copy(), df["day_of_the_week"].copy()
    df["cuisine_type"] = df["cuisine_type"].str.title()
    df["day_of_the_week"] = df["day_of_the_week"].str.title()
    log["text_standardisation"] = {
        "cuisine_type_changed": int((before_c != df["cuisine_type"]).sum()),
        "day_of_the_week_changed": int((before_d != df["day_of_the_week"]).sum()),
        "rule": "Leading/trailing spaces trimmed; cuisine and day converted to Title Case",
    }

    name_after_strip = df["restaurant_name"].copy()
    df["restaurant_name"] = df["restaurant_name"].map(fix_name)
    counts = df["restaurant_name"].value_counts()
    canon = {}
    for nm in counts.index:                       # most frequent spelling wins
        canon.setdefault(nm.casefold(), nm)
    df["restaurant_name"] = df["restaurant_name"].map(lambda x: canon[x.casefold()])
    changed = df["restaurant_name"] != name_after_strip
    log["name_fixes"] = (pd.DataFrame({"before": name_after_strip[changed], "after": df.loc[changed, "restaurant_name"]})
                         .groupby(["before", "after"]).size().reset_index(name="rows").to_dict("records"))
    n_rows_fixed = int(sum(x["rows"] for x in log["name_fixes"]))
    decisions.append(f"Fixed {len(log['name_fixes'])} inconsistent restaurant name variants ({n_rows_fixed} rows): corrupted characters, promo text such as '$1.99 Delivery', '(closed)' / '(archived)' notes and a case-only difference.")
    n_ws = int(sum(x["rows"] for x in log["whitespace_fixes"]))
    decisions.append(f"Trimmed stray leading/trailing spaces in {len(log['whitespace_fixes'])} restaurant name(s) ({n_ws} rows).")

    # 4. Data types
    for c in ["order_id", "customer_id", "food_preparation_time", "delivery_time"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("int64")
    df["cost_of_the_order"] = pd.to_numeric(df["cost_of_the_order"], errors="coerce").round(2)
    df["rating"] = df["rating"].astype("Int64")
    decisions.append("Data types: rating text -> nullable integer (Int64); cost -> float (2 decimals); ids and times -> int64; text columns -> string.")

    # 5. Outliers (IQR). Detection happens in the report; records are kept if flagged.
    decisions.append("Outliers were detected with the Tukey 1.5 x IQR rule on cost, preparation time and delivery time. Any flagged value would be kept (real orders can be expensive or slow) - see the Outlier Analysis table for the actual counts.")

    # 6. Encoding + derived columns
    df["is_weekend"] = (df["day_of_the_week"] == "Weekend").astype(int)
    cats = sorted(df["cuisine_type"].unique())
    code = {c: i for i, c in enumerate(cats)}
    df["cuisine_code"] = df["cuisine_type"].map(code).astype(int)
    df["rating_available"] = df["rating"].notna().astype(int)
    df["total_time"] = df["food_preparation_time"] + df["delivery_time"]
    df["delivery_speed"] = pd.cut(df["delivery_time"], [0, 24, 30, 999], labels=["Fast", "Standard", "Slow"]).astype(str)
    log["cuisine_code_map"] = code
    log["encoding"] = [
        {"column": "is_weekend", "rule": "Binary encoding: Weekend = 1, Weekday = 0"},
        {"column": "cuisine_code", "rule": f"Label encoding of {len(cats)} cuisines in alphabetical order (0..{len(cats) - 1})"},
        {"column": "rating_available", "rule": "Binary flag: 1 if the customer gave a rating, 0 if 'Not given'"},
    ]
    log["derived_columns"] = [
        {"column": "total_time", "rule": "food_preparation_time + delivery_time (minutes)"},
        {"column": "delivery_speed", "rule": "Fast (<= 24 min), Standard (25-30 min), Slow (> 30 min) from delivery_time"},
    ]
    decisions.append("Categorical encoding added: is_weekend, cuisine_code, rating_available. Derived: total_time, delivery_speed.")
    log["decisions"] = decisions

    for k in [k for k in log if k.startswith("_orig_")]:
        del log[k]
    return df.reset_index(drop=True), log


def main():
    raw = pd.read_csv(RAW, encoding="utf-8")
    df, log = clean(raw)
    df.to_csv(CLEAN, index=False)
    save_report(build_report(raw, df, log), REPORT, REPORT_TXT)
    print(f"Cleaned {len(raw)} -> {len(df)} rows. Saved {CLEAN}")


if __name__ == "__main__":
    main()
