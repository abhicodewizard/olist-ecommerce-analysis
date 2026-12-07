"""
Day 2: Explore the Olist e-commerce dataset with Pandas.


"""

from pathlib import Path
import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")  # folder that contains the Olist CSV files

csv_files = sorted(DATA_DIR.glob("*.csv"))
if not csv_files:
    raise SystemExit("No CSV files found. Put this script next to the Olist CSVs.")

summary_rows = []

for path in csv_files:
    if path.name == "day2_summary.csv":
        continue

    df = pd.read_csv(path)
    rows, cols = df.shape
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())

    summary_rows.append(
        {
            "file": path.name,
            "rows": rows,
            "columns": cols,
            "missing_cells": missing_cells,
            "duplicate_rows": duplicate_rows,
        }
    )

    print("=" * 70)
    print(f"{path.name}: {rows:,} rows, {cols} columns")
    print(f"Duplicate rows: {duplicate_rows:,}")

    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if missing.empty:
        print("Missing values: none")
    else:
        print("Columns with missing values:")
        for col, count in missing.items():
            print(f"  - {col}: {count:,} ({count / rows:.1%})")

    print("Column types:")
    print(df.dtypes.to_string())

summary = pd.DataFrame(summary_rows)
summary.to_csv("day2_summary.csv", index=False)

print("=" * 70)
print("SUMMARY OF ALL FILES")
print(summary.to_string(index=False))
print("\nSaved: day2_summary.csv")

# A few quick checks on the main orders table, if it is present
orders_path = DATA_DIR / "olist_orders_dataset.csv"
if orders_path.exists():
    orders = pd.read_csv(orders_path)
    print("=" * 70)
    print("ORDERS TABLE QUICK CHECKS")
    print("Order status counts:")
    print(orders["order_status"].value_counts().to_string())
    ts = pd.to_datetime(orders["order_purchase_timestamp"])
    print(f"\nFirst order date: {ts.min()}")
    print(f"Last order date:  {ts.max()}")
