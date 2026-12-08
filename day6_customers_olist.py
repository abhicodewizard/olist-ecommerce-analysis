"""
Day 6: Customer analysis. Who comes back, and who never does?

Reads olist.db (created by the Day 4 script) and saves the results as CSV files
in the "day6_outputs" folder.

Definitions used here:
- A customer is one customer_unique_id (customer_id changes with every order,
  so it cannot be used to find repeat buyers)
- Only orders with status "delivered" are counted, the same as Day 5
- Repeat customer = 2 or more delivered orders
- Revenue = sum of item price (freight is NOT included), the same as Day 5
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")
DB_PATH = DATA_DIR / "olist.db"
OUT_DIR = DATA_DIR / "day6_outputs"

if not DB_PATH.exists():
    raise SystemExit(f"olist.db not found at {DB_PATH}. Run the Day 4 script first.")

OUT_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH)
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

# One row per delivered order. Item revenue is summed per order first,
# so no rows are repeated when joining.
orders = pd.read_sql_query(
    """
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp AS purchase_ts,
        COALESCE(r.revenue, 0)     AS revenue
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    LEFT JOIN (
        SELECT order_id, SUM(price) AS revenue
        FROM order_items
        GROUP BY order_id
    ) r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
    """,
    conn,
)
conn.close()

orders["purchase_ts"] = pd.to_datetime(orders["purchase_ts"])
total_revenue = orders["revenue"].sum()

# ----------------------------------------------------------------------
# One row per customer
# ----------------------------------------------------------------------
customers = (
    orders.groupby("customer_unique_id")
    .agg(orders=("order_id", "nunique"), revenue=("revenue", "sum"))
    .reset_index()
)
customers["type"] = customers["orders"].apply(lambda n: "repeat" if n >= 2 else "one-time")

n_customers = len(customers)
n_orders = len(orders)

print("=" * 70)
print("0. OVERALL (delivered orders only)")
print(f"Delivered orders: {n_orders:,}")
print(f"Unique customers with at least one delivered order: {n_customers:,}")

# ----------------------------------------------------------------------
# 1. Repeat vs one-time customers
# ----------------------------------------------------------------------
summary = (
    customers.groupby("type")
    .agg(customers=("customer_unique_id", "count"), orders=("orders", "sum"), revenue=("revenue", "sum"))
    .reset_index()
)
summary["share_of_customers_pct"] = (summary["customers"] / n_customers * 100).round(1)
summary["share_of_revenue_pct"] = (summary["revenue"] / total_revenue * 100).round(1)
summary["avg_orders_per_customer"] = (summary["orders"] / summary["customers"]).round(2)
summary["revenue_per_customer"] = (summary["revenue"] / summary["customers"]).round(2)
summary["avg_order_value"] = (summary["revenue"] / summary["orders"]).round(2)
summary["revenue"] = summary["revenue"].round(2)

print("=" * 70)
print("1. REPEAT VS ONE-TIME CUSTOMERS")
print(summary.to_string(index=False))
summary.to_csv(OUT_DIR / "repeat_vs_onetime.csv", index=False)

# ----------------------------------------------------------------------
# 2. How many orders per customer?
# ----------------------------------------------------------------------
dist = customers["orders"].clip(upper=5).value_counts().sort_index().rename_axis("orders_per_customer").reset_index(name="customers")
dist["orders_per_customer"] = dist["orders_per_customer"].astype(str)
dist.loc[dist["orders_per_customer"] == "5", "orders_per_customer"] = "5 or more"
dist["share_pct"] = (dist["customers"] / n_customers * 100).round(2)

print("=" * 70)
print("2. ORDERS PER CUSTOMER")
print(dist.to_string(index=False))
print(f"Most orders by a single customer: {customers['orders'].max()}")
dist.to_csv(OUT_DIR / "orders_per_customer.csv", index=False)

# ----------------------------------------------------------------------
# 3. Days between the first and the second order (repeat customers only)
# ----------------------------------------------------------------------
sorted_orders = orders.sort_values(["customer_unique_id", "purchase_ts"]).copy()
sorted_orders["n"] = sorted_orders.groupby("customer_unique_id").cumcount()
first = sorted_orders[sorted_orders["n"] == 0][["customer_unique_id", "purchase_ts"]].rename(columns={"purchase_ts": "first_ts"})
second = sorted_orders[sorted_orders["n"] == 1][["customer_unique_id", "purchase_ts"]].rename(columns={"purchase_ts": "second_ts"})
gap = first.merge(second, on="customer_unique_id")
gap["days_to_second_order"] = (gap["second_ts"] - gap["first_ts"]).dt.total_seconds() / 86400

print("=" * 70)
print("3. DAYS BETWEEN FIRST AND SECOND ORDER (repeat customers)")
if gap.empty:
    print("No repeat customers found.")
else:
    print(gap["days_to_second_order"].describe().round(1).to_string())
    same_day = (gap["days_to_second_order"] < 1).mean() * 100
    within_30 = (gap["days_to_second_order"] <= 30).mean() * 100
    within_90 = (gap["days_to_second_order"] <= 90).mean() * 100
    print(f"\nSecond order within 1 day of the first:  {same_day:.1f}% of repeat customers")
    print(f"Second order within 30 days of the first: {within_30:.1f}% of repeat customers")
    print(f"Second order within 90 days of the first: {within_90:.1f}% of repeat customers")
    gap[["customer_unique_id", "days_to_second_order"]].round(2).to_csv(OUT_DIR / "days_to_second_order.csv", index=False)

# ----------------------------------------------------------------------
# 4. Sanity check
# ----------------------------------------------------------------------
print("=" * 70)
print("4. SANITY CHECK")
print(f"Revenue of one-time + repeat customers: {summary['revenue'].sum():,.2f}")
print(f"Total revenue from delivered orders:     {total_revenue:,.2f}")
print("(Day 5 showed 13,221,498.11. All three should match.)")
print(f"Orders counted: {summary['orders'].sum():,} (Day 5 showed 96,478 delivered orders)")

print("=" * 70)
print(f"Done. CSV files saved in: {OUT_DIR.resolve()}")
