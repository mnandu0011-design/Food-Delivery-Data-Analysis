"""Builds the data cleaning report (JSON for the website, TXT for the project file)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402


def format_report(rep: dict) -> str:
    L = []
    add = L.append
    add("=" * 64)
    add("FOOD DELIVERY DATA ANALYSIS - DATA CLEANING REPORT")
    add("=" * 64)
    add(f"Dataset            : {rep['dataset_file']}")
    add(f"Note               : {rep['dataset_note']}")
    add(f"Date range         : {rep['date_range'][0]} to {rep['date_range'][1]}")
    add("")
    add(f"Original records   : {rep['original_records']}")
    add("Missing values (original data):")
    for c, n in rep["missing_values_original"].items():
        if n:
            add(f"   - {c}: {n}")
    if rep["missing_values_total"] == 0:
        add("   - none")
    add(f"Duplicates removed : {rep['duplicates_removed']} "
        f"(order_id: {rep['duplicate_order_id']}, business key: {rep['duplicate_business_key']})")
    add(f"Unusable rows      : {rep['removed_missing_essential'] + rep['removed_impossible_values']}")
    add(f"Text standardised  : {sum(rep['standardised_values'].values())} values changed")
    add(f"Missing ratings    : {rep['missing_ratings_kept_as_null']} kept as NULL (not imputed)")
    add("Outliers detected (IQR):")
    for c, o in rep["outliers"].items():
        add(f"   - {c}: {o['count']} ({o['percent']}%)  valid range {o['lower_bound']} .. {o['upper_bound']}")
    add("   Handling: flagged and retained (valid business values)")
    add(f"Records cleaned    : {rep['records_cleaned']} value-level fixes/flags")
    add(f"Records removed    : {rep['records_removed']}")
    add(f"Final records      : {rep['final_records']}")
    add(f"Validation passed  : {rep['validation_passed']}")
    add("=" * 64)
    return "\n".join(L)


def save_report(rep: dict, directory=None):
    directory = Path(directory or config.REPORT_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "cleaning_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    (directory / "cleaning_report.txt").write_text(format_report(rep), encoding="utf-8")


def load_report(directory=None):
    p = Path(directory or config.REPORT_DIR) / "cleaning_report.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def print_report(rep: dict):
    print(format_report(rep))
