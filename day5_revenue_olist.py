"""
Day 5: Revenue analysis with SQL on olist.db.


Revenue definition used here:
- Only orders with status "delivered"
- Revenue = sum of item price (freight is NOT included)
- Payments and reviews are NOT joined, so rows are never repeated
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")
DB_PATH = DATA_DIR / "olist.db"
OUT_DIR = DATA_DIR / "day5_outputs"

if not DB_PATH.exists():
    raise SystemExit(f"olist.db not found at {DB_PATH}. Run the Day 4 script first.")

OUT_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH)
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)


def run(sql):
    return pd.read_sql_query(sql, conn)


# ----------------------------------------------------------------------
# 0. Overall numbers
# ----------------------------------------------------------------------
overall = run("""
    SELECT
        COUNT(DISTINCT o.order_id)            AS delivered_orders,
        ROUND(SUM(i.price), 2)                AS revenue,
        ROUND(SUM(i.freight_value), 2)        AS freight,
        ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
""")
total_revenue = float(overall.loc[0, "revenue"])

print("=" * 70)
print("0. OVERALL (delivered orders only)")
print(overall.to_string(index=False))
overall.to_csv(OUT_DIR / "overall.csv", index=False)

# ----------------------------------------------------------------------
# 1. Revenue by month
# ----------------------------------------------------------------------
monthly = run("""
    SELECT
        SUBSTR(o.order_purchase_timestamp, 1, 7) AS month,
        COUNT(DISTINCT o.order_id)               AS orders,
        ROUND(SUM(i.price), 2)                   AS revenue,
        ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY month
    ORDER BY month
""")
print("=" * 70)
print("1. REVENUE BY MONTH")
print(monthly.to_string(index=False))
best_month = monthly.loc[monthly["revenue"].idxmax()]
print(f"\nBest month by revenue: {best_month['month']} "
      f"({best_month['revenue']:,.2f}, {int(best_month['orders']):,} orders)")
monthly.to_csv(OUT_DIR / "revenue_by_month.csv", index=False)

# ----------------------------------------------------------------------
# 2. Revenue by product category
# ----------------------------------------------------------------------
category = run("""
    SELECT
        p.product_category_name_english          AS category,
        COUNT(DISTINCT o.order_id)               AS orders,
        COUNT(*)                                 AS items_sold,
        ROUND(SUM(i.price), 2)                   AS revenue
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    JOIN products p    ON i.product_id = p.product_id
    WHERE o.order_status = 'delivered'
    GROUP BY category
    ORDER BY revenue DESC
""")
category["share_of_revenue_pct"] = (category["revenue"] / total_revenue * 100).round(1)
print("=" * 70)
print("2. TOP 10 CATEGORIES BY REVENUE")
print(category.head(10).to_string(index=False))
top5_share = category.head(5)["share_of_revenue_pct"].sum()
print(f"\nTop 5 categories together: {top5_share:.1f}% of revenue")
print(f"Number of categories with sales: {len(category)}")
category.to_csv(OUT_DIR / "revenue_by_category.csv", index=False)

# ----------------------------------------------------------------------
# 3. Revenue by customer state
# ----------------------------------------------------------------------
state = run("""
    SELECT
        c.customer_state                         AS state,
        COUNT(DISTINCT o.order_id)               AS orders,
        ROUND(SUM(i.price), 2)                   AS revenue
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    JOIN customers c   ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY state
    ORDER BY revenue DESC
""")
state["share_of_revenue_pct"] = (state["revenue"] / total_revenue * 100).round(1)
print("=" * 70)
print("3. TOP 10 STATES BY REVENUE")
print(state.head(10).to_string(index=False))
top3_share = state.head(3)["share_of_revenue_pct"].sum()
print(f"\nTop 3 states together: {top3_share:.1f}% of revenue")
print(f"Number of states with sales: {len(state)}")
state.to_csv(OUT_DIR / "revenue_by_state.csv", index=False)

# ----------------------------------------------------------------------
# 4. Sanity check: every breakdown should add up to the same total
# ----------------------------------------------------------------------
print("=" * 70)
print("4. SANITY CHECK (all four numbers should match)")
print(f"Overall revenue:        {total_revenue:,.2f}")
print(f"Sum of monthly revenue: {monthly['revenue'].sum():,.2f}")
print(f"Sum of category revenue:{category['revenue'].sum():,.2f}")
print(f"Sum of state revenue:   {state['revenue'].sum():,.2f}")

conn.close()
print("=" * 70)
print(f"Done. CSV files saved in: {OUT_DIR.resolve()}")
