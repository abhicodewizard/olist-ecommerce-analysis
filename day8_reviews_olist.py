"""
Day 8: Reviews analysis. Do late deliveries lead to bad reviews?

Reads olist.db (created by the Day 4 script) and saves the results as CSV files
in the "day8_outputs" folder.

Definitions used here:
- Only orders with status "delivered" that have a customer delivery date and a review
- Some orders have more than one review (see Day 4), so only the most recent
  review of each order is used. That way every order counts once.
- Late = delivered after the estimated delivery date
- A 1-star review is a "bad" review, a 4 or 5 star review is a "good" review
- States with fewer than MIN_ORDERS reviewed orders are left out of the state ranking
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")
DB_PATH = DATA_DIR / "olist.db"
OUT_DIR = DATA_DIR / "day8_outputs"
MIN_ORDERS = 100

if not DB_PATH.exists():
    raise SystemExit(f"olist.db not found at {DB_PATH}. Run the Day 4 script first.")

OUT_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH)
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

orders = pd.read_sql_query(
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
reviews = pd.read_sql_query(
    "SELECT review_id, order_id, review_score, review_answer_timestamp FROM order_reviews",
    conn,
)
conn.close()

for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    orders[col] = pd.to_datetime(orders[col], errors="coerce")
reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")

orders = orders.dropna(subset=["order_delivered_customer_date"]).copy()
n_delivered = len(orders)

# One review per order: keep the most recent one
reviews_total = len(reviews)
reviews = reviews.sort_values(["order_id", "review_answer_timestamp", "review_id"])
reviews_one = reviews.drop_duplicates(subset="order_id", keep="last")

df = orders.merge(reviews_one[["order_id", "review_score"]], on="order_id", how="inner")
n = len(df)

df["delivery_days"] = (df["order_delivered_customer_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
df["days_late"] = (df["order_delivered_customer_date"] - df["order_estimated_delivery_date"]).dt.total_seconds() / 86400
df["is_late"] = df["days_late"] > 0
df["bad"] = df["review_score"] == 1
df["good"] = df["review_score"] >= 4


def summarise(frame, by):
    out = (
        frame.groupby(by, observed=True)
        .agg(
            orders=("order_id", "count"),
            avg_score=("review_score", "mean"),
            one_star_pct=("bad", lambda s: s.mean() * 100),
            four_five_star_pct=("good", lambda s: s.mean() * 100),
        )
        .reset_index()
    )
    out[["avg_score", "one_star_pct", "four_five_star_pct"]] = out[
        ["avg_score", "one_star_pct", "four_five_star_pct"]
    ].round(2)
    return out


# ----------------------------------------------------------------------
# 0. Overall
# ----------------------------------------------------------------------
print("=" * 70)
print("0. OVERALL")
print(f"Delivered orders with a delivery date: {n_delivered:,} (Day 7 showed 96,470)")
print(f"Reviews in the table: {reviews_total:,}")
print(f"Orders analysed (delivered, with a review, latest review only): {n:,}")
print(f"Average review score: {df['review_score'].mean():.2f}")
print(f"1-star reviews: {df['bad'].mean() * 100:.1f}%")
print(f"4 or 5 star reviews: {df['good'].mean() * 100:.1f}%")

# ----------------------------------------------------------------------
# 1. Score distribution
# ----------------------------------------------------------------------
dist = df["review_score"].value_counts().sort_index().rename_axis("review_score").reset_index(name="orders")
dist["share_pct"] = (dist["orders"] / n * 100).round(1)
print("=" * 70)
print("1. REVIEW SCORES")
print(dist.to_string(index=False))
dist.to_csv(OUT_DIR / "score_distribution.csv", index=False)

# ----------------------------------------------------------------------
# 2. Late vs on time
# ----------------------------------------------------------------------
df["delivery_status"] = df["is_late"].map({True: "late", False: "on time or early"})
late_vs = summarise(df, "delivery_status")
print("=" * 70)
print("2. LATE VS ON TIME")
print(late_vs.to_string(index=False))
late_vs.to_csv(OUT_DIR / "late_vs_on_time.csv", index=False)

# ----------------------------------------------------------------------
# 3. How late?
# ----------------------------------------------------------------------
late_bins = [float("-inf"), 0, 3, 7, 14, float("inf")]
late_labels = ["on time or early", "1 to 3 days late", "4 to 7 days late", "8 to 14 days late", "more than 14 days late"]
df["lateness"] = pd.cut(df["days_late"], bins=late_bins, labels=late_labels)
by_lateness = summarise(df, "lateness")
print("=" * 70)
print("3. REVIEW SCORE BY HOW LATE THE ORDER WAS")
print(by_lateness.to_string(index=False))
by_lateness.to_csv(OUT_DIR / "score_by_lateness.csv", index=False)

# ----------------------------------------------------------------------
# 4. Delivery time
# ----------------------------------------------------------------------
time_bins = [0, 7, 14, 21, 30, float("inf")]
time_labels = ["up to 7 days", "8 to 14 days", "15 to 21 days", "22 to 30 days", "more than 30 days"]
df["delivery_time"] = pd.cut(df["delivery_days"], bins=time_bins, labels=time_labels, include_lowest=True)
by_time = summarise(df, "delivery_time")
print("=" * 70)
print("4. REVIEW SCORE BY DELIVERY TIME")
print(by_time.to_string(index=False))
by_time.to_csv(OUT_DIR / "score_by_delivery_time.csv", index=False)

# ----------------------------------------------------------------------
# 5. By state
# ----------------------------------------------------------------------
state = summarise(df, "state")
state_ranked = state[state["orders"] >= MIN_ORDERS].sort_values("avg_score")
print("=" * 70)
print(f"5. REVIEW SCORE BY STATE (states with at least {MIN_ORDERS} reviewed orders: {len(state_ranked)} of {len(state)})")
print("Lowest 5 average scores:")
print(state_ranked.head(5).to_string(index=False))
print("\nHighest 5 average scores:")
print(state_ranked.tail(5).sort_values("avg_score", ascending=False).to_string(index=False))
state_ranked.to_csv(OUT_DIR / "score_by_state.csv", index=False)

print("=" * 70)
print(f"Done. CSV files saved in: {OUT_DIR.resolve()}")
