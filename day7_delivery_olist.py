"""
Day 7: Delivery analysis. How long do orders take, and which ones arrive late?

Reads olist.db (created by the Day 4 script) and saves the results as CSV files
in the "day7_outputs" folder.

Definitions used here:
- Only orders with status "delivered" that have a customer delivery date
- Delivery time = customer delivery date minus purchase date, in days
- Late = delivered after the estimated delivery date
- State = the customer's state
- States with fewer than MIN_ORDERS orders are left out of the state ranking
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")
DB_PATH = DATA_DIR / "olist.db"
OUT_DIR = DATA_DIR / "day7_outputs"
MIN_ORDERS = 100

if not DB_PATH.exists():
    raise SystemExit(f"olist.db not found at {DB_PATH}. Run the Day 4 script first.")

OUT_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH)
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

df = pd.read_sql_query(
    """
    SELECT
        o.order_id,
        c.customer_state AS state,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    """,
    conn,
)
conn.close()

for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    df[col] = pd.to_datetime(df[col], errors="coerce")

total_delivered = len(df)
df = df.dropna(subset=["order_delivered_customer_date"]).copy()
n = len(df)

df["delivery_days"] = (df["order_delivered_customer_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
df["estimated_days"] = (df["order_estimated_delivery_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
df["is_late"] = df["order_delivered_customer_date"] > df["order_estimated_delivery_date"]
df["days_late"] = (df["order_delivered_customer_date"] - df["order_estimated_delivery_date"]).dt.total_seconds() / 86400

# ----------------------------------------------------------------------
# 0. Overall
# ----------------------------------------------------------------------
late = df[df["is_late"]]
overall = pd.DataFrame(
    {
        "delivered_orders": [total_delivered],
        "with_delivery_date": [n],
        "median_delivery_days": [round(df["delivery_days"].median(), 1)],
        "avg_delivery_days": [round(df["delivery_days"].mean(), 1)],
        "median_estimated_days": [round(df["estimated_days"].median(), 1)],
        "late_orders": [len(late)],
        "late_pct": [round(df["is_late"].mean() * 100, 1)],
        "median_days_late": [round(late["days_late"].median(), 1) if len(late) else None],
        "avg_days_late": [round(late["days_late"].mean(), 1) if len(late) else None],
    }
)
print("=" * 70)
print("0. OVERALL (delivered orders)")
for key, value in overall.to_dict("records")[0].items():
    print(f"{key}: {value:,}" if isinstance(value, (int, float)) else f"{key}: {value}")
print("(Day 3 showed 8.1% late and a median delivery time of 10.2 days.)")
overall.to_csv(OUT_DIR / "overall_delivery.csv", index=False)

# ----------------------------------------------------------------------
# 1. How long do orders take?
# ----------------------------------------------------------------------
bins = [0, 7, 14, 21, 30, float("inf")]
labels = ["up to 7 days", "8 to 14 days", "15 to 21 days", "22 to 30 days", "more than 30 days"]
df["delivery_bucket"] = pd.cut(df["delivery_days"], bins=bins, labels=labels, include_lowest=True)
buckets = df["delivery_bucket"].value_counts().reindex(labels).rename_axis("delivery_time").reset_index(name="orders")
buckets["share_pct"] = (buckets["orders"] / n * 100).round(1)

print("=" * 70)
print("1. DELIVERY TIME")
print(buckets.to_string(index=False))
buckets.to_csv(OUT_DIR / "delivery_time_buckets.csv", index=False)

# ----------------------------------------------------------------------
# 2. By state
# ----------------------------------------------------------------------
state = (
    df.groupby("state")
    .agg(
        orders=("order_id", "count"),
        median_delivery_days=("delivery_days", "median"),
        avg_delivery_days=("delivery_days", "mean"),
        late_pct=("is_late", lambda s: s.mean() * 100),
    )
    .reset_index()
)
state[["median_delivery_days", "avg_delivery_days", "late_pct"]] = state[
    ["median_delivery_days", "avg_delivery_days", "late_pct"]
].round(1)
state_ranked = state[state["orders"] >= MIN_ORDERS].sort_values("median_delivery_days", ascending=False)

print("=" * 70)
print(f"2. DELIVERY BY STATE (states with at least {MIN_ORDERS} orders: {len(state_ranked)} of {len(state)})")
print("Slowest 5 states by median delivery time:")
print(state_ranked.head(5).to_string(index=False))
print("\nFastest 5 states by median delivery time:")
print(state_ranked.tail(5).sort_values("median_delivery_days").to_string(index=False))
print("\nHighest late-delivery share (top 5):")
print(state_ranked.sort_values("late_pct", ascending=False).head(5).to_string(index=False))
state_ranked.to_csv(OUT_DIR / "delivery_by_state.csv", index=False)

# ----------------------------------------------------------------------
# 3. Late share by purchase month
# ----------------------------------------------------------------------
df["month"] = df["order_purchase_timestamp"].dt.strftime("%Y-%m")
monthly = (
    df.groupby("month")
    .agg(orders=("order_id", "count"), median_delivery_days=("delivery_days", "median"), late_pct=("is_late", lambda s: s.mean() * 100))
    .reset_index()
)
monthly[["median_delivery_days", "late_pct"]] = monthly[["median_delivery_days", "late_pct"]].round(1)

print("=" * 70)
print("3. LATE SHARE BY PURCHASE MONTH")
print(monthly.to_string(index=False))
worst = monthly[monthly["orders"] >= MIN_ORDERS].sort_values("late_pct", ascending=False).head(3)
print(f"\nMonths with the highest late share (at least {MIN_ORDERS} orders):")
print(worst.to_string(index=False))
monthly.to_csv(OUT_DIR / "delivery_by_month.csv", index=False)

print("=" * 70)
print(f"Done. CSV files saved in: {OUT_DIR.resolve()}")
