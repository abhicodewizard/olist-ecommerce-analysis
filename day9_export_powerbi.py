"""
Day 9: Export clean tables from olist.db for the Power BI model.

Reads olist.db (created by the Day 4 script) and saves three CSV files in the
"powerbi_data" folder:
- orders.csv:      one row per order (customer, state, dates, delivery, review, revenue)
- order_items.csv: one row per item sold (price, freight, product category)
- dim_date.csv:    a calendar table, one row per day

Definitions used here:
- Review score = the most recent review of each order (some orders have several)
- Revenue = sum of item price (freight is NOT included), the same as Day 5
- is_late = 1 if delivered after the estimated date, 0 if not, empty if there is no delivery date
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")
DB_PATH = DATA_DIR / "olist.db"
OUT_DIR = DATA_DIR / "powerbi_data"

if not DB_PATH.exists():
    raise SystemExit(f"olist.db not found at {DB_PATH}. Run the Day 4 script first.")

OUT_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH)

# ----------------------------------------------------------------------
# orders.csv
# ----------------------------------------------------------------------
orders = pd.read_sql_query(
    """
    SELECT
        o.order_id,
        c.customer_unique_id,
        c.customer_state AS state,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        COALESCE(r.revenue, 0) AS revenue,
        COALESCE(r.freight, 0) AS freight
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    LEFT JOIN (
        SELECT order_id, SUM(price) AS revenue, SUM(freight_value) AS freight
        FROM order_items
        GROUP BY order_id
    ) r ON o.order_id = r.order_id
    """,
    conn,
)

reviews = pd.read_sql_query(
    "SELECT review_id, order_id, review_score, review_answer_timestamp FROM order_reviews",
    conn,
)
reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")
reviews = reviews.sort_values(["order_id", "review_answer_timestamp", "review_id"]).drop_duplicates("order_id", keep="last")

for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    orders[col] = pd.to_datetime(orders[col], errors="coerce")

orders = orders.merge(reviews[["order_id", "review_score"]], on="order_id", how="left")

orders["purchase_date"] = orders["order_purchase_timestamp"].dt.normalize()
orders["delivered_date"] = orders["order_delivered_customer_date"].dt.normalize()
orders["estimated_date"] = orders["order_estimated_delivery_date"].dt.normalize()
orders["delivery_days"] = (
    (orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400
).round(2)
orders["days_late"] = (
    (orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400
).round(2)
orders["is_late"] = (orders["days_late"] > 0).astype("Int64")
orders.loc[orders["order_delivered_customer_date"].isna(), "is_late"] = pd.NA
orders["review_score"] = orders["review_score"].astype("Int64")
orders["revenue"] = orders["revenue"].round(2)
orders["freight"] = orders["freight"].round(2)

orders_out = orders[
    [
        "order_id",
        "customer_unique_id",
        "state",
        "order_status",
        "purchase_date",
        "delivered_date",
        "estimated_date",
        "delivery_days",
        "days_late",
        "is_late",
        "review_score",
        "revenue",
        "freight",
    ]
].copy()
for col in ["purchase_date", "delivered_date", "estimated_date"]:
    orders_out[col] = orders_out[col].dt.strftime("%Y-%m-%d")
orders_out.to_csv(OUT_DIR / "orders.csv", index=False)

# ----------------------------------------------------------------------
# order_items.csv
# ----------------------------------------------------------------------
items = pd.read_sql_query(
    """
    SELECT
        i.order_id,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        i.price,
        i.freight_value,
        COALESCE(p.product_category_name_english, 'unknown') AS category
    FROM order_items i
    LEFT JOIN products p ON i.product_id = p.product_id
    """,
    conn,
)
conn.close()
items.to_csv(OUT_DIR / "order_items.csv", index=False)

# ----------------------------------------------------------------------
# dim_date.csv
# ----------------------------------------------------------------------
start = orders["purchase_date"].min()
end = orders["purchase_date"].max()
dates = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
dates["year"] = dates["date"].dt.year
dates["month_number"] = dates["date"].dt.month
dates["month_name"] = dates["date"].dt.strftime("%b")
dates["year_month"] = dates["date"].dt.strftime("%Y-%m")
dates["date"] = dates["date"].dt.strftime("%Y-%m-%d")
dates.to_csv(OUT_DIR / "dim_date.csv", index=False)

# ----------------------------------------------------------------------
# Checks to compare with Power BI later
# ----------------------------------------------------------------------
delivered = orders_out[orders_out["order_status"] == "delivered"]
print("=" * 70)
print("FILES SAVED IN:", OUT_DIR.resolve())
print(f"orders.csv:      {len(orders_out):,} rows")
print(f"order_items.csv: {len(items):,} rows")
print(f"dim_date.csv:    {len(dates):,} rows ({dates['date'].min()} to {dates['date'].max()})")
print("=" * 70)
print("NUMBERS TO CHECK IN POWER BI (delivered orders only)")
print(f"Delivered orders: {len(delivered):,}")
print(f"Revenue (sum of item price): {delivered['revenue'].sum():,.2f}")
print("(Day 5 showed 96,478 delivered orders and revenue of 13,221,498.11.)")
print(f"Unique customers: {orders_out['customer_unique_id'].nunique():,} (Day 4 showed 96,096)")
print(f"Orders with a review score: {orders_out['review_score'].notna().sum():,}")
