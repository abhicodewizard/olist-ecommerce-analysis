"""
Day 4: Load the Olist data into a SQLite database and check how the tables connect.

How to use:
1. Put this file in the same folder as the original Olist CSV files.
   The "cleaned" folder from Day 3 must be in the same folder too.
2. Run:  py day4_sql_olist.py
3. It creates olist.db (SQLite, no install needed) and prints the checks.
4. Send me the printed output and I'll write the Day 4 post from it.
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")  # folder with the Olist CSV files
CLEAN_DIR = DATA_DIR / "cleaned"  # folder created by the Day 3 script
DB_PATH = DATA_DIR / "olist.db"

# table name -> file to load (cleaned version where Day 3 made one)
SOURCES = {
    "customers": DATA_DIR / "olist_customers_dataset.csv",
    "orders": CLEAN_DIR / "orders_clean.csv",
    "order_items": DATA_DIR / "olist_order_items_dataset.csv",
    "order_payments": DATA_DIR / "olist_order_payments_dataset.csv",
    "order_reviews": CLEAN_DIR / "reviews_clean.csv",
    "products": CLEAN_DIR / "products_clean.csv",
    "sellers": DATA_DIR / "olist_sellers_dataset.csv",
    "geolocation": CLEAN_DIR / "geolocation_clean.csv",
    "category_translation": DATA_DIR / "product_category_name_translation.csv",
}

missing_files = [str(p) for p in SOURCES.values() if not p.exists()]
if missing_files:
    raise SystemExit("These files were not found:\n  " + "\n  ".join(missing_files))

# Start from a fresh database every time
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)

print("=" * 70)
print("1. LOADING TABLES INTO olist.db")
for table, path in SOURCES.items():
    df = pd.read_csv(path)
    df.to_sql(table, conn, index=False, chunksize=50_000)
    print(f"{table}: {len(df):,} rows, {df.shape[1]} columns")

# Indexes make the joins fast
INDEXES = [
    "CREATE INDEX idx_orders_order_id ON orders(order_id)",
    "CREATE INDEX idx_orders_customer_id ON orders(customer_id)",
    "CREATE INDEX idx_customers_customer_id ON customers(customer_id)",
    "CREATE INDEX idx_items_order_id ON order_items(order_id)",
    "CREATE INDEX idx_items_product_id ON order_items(product_id)",
    "CREATE INDEX idx_items_seller_id ON order_items(seller_id)",
    "CREATE INDEX idx_payments_order_id ON order_payments(order_id)",
    "CREATE INDEX idx_reviews_order_id ON order_reviews(order_id)",
    "CREATE INDEX idx_products_product_id ON products(product_id)",
    "CREATE INDEX idx_sellers_seller_id ON sellers(seller_id)",
]
for statement in INDEXES:
    conn.execute(statement)
conn.commit()


def count(sql):
    return conn.execute(sql).fetchone()[0]


print("=" * 70)
print("2. RELATIONSHIP CHECKS (orphan rows = rows with no match in the parent table)")

CHECKS = [
    ("Orders with no matching customer",
     "SELECT COUNT(*) FROM orders o LEFT JOIN customers c ON o.customer_id = c.customer_id "
     "WHERE c.customer_id IS NULL"),
    ("Order items with no matching order",
     "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o ON i.order_id = o.order_id "
     "WHERE o.order_id IS NULL"),
    ("Order items with no matching product",
     "SELECT COUNT(*) FROM order_items i LEFT JOIN products p ON i.product_id = p.product_id "
     "WHERE p.product_id IS NULL"),
    ("Order items with no matching seller",
     "SELECT COUNT(*) FROM order_items i LEFT JOIN sellers s ON i.seller_id = s.seller_id "
     "WHERE s.seller_id IS NULL"),
    ("Payments with no matching order",
     "SELECT COUNT(*) FROM order_payments p LEFT JOIN orders o ON p.order_id = o.order_id "
     "WHERE o.order_id IS NULL"),
    ("Reviews with no matching order",
     "SELECT COUNT(*) FROM order_reviews r LEFT JOIN orders o ON r.order_id = o.order_id "
     "WHERE o.order_id IS NULL"),
]
for label, sql in CHECKS:
    print(f"{label}: {count(sql):,}")

print("=" * 70)
print("3. ORDERS THAT ARE MISSING CHILD RECORDS")
orders_no_items = count(
    "SELECT COUNT(*) FROM orders o LEFT JOIN order_items i ON o.order_id = i.order_id "
    "WHERE i.order_id IS NULL"
)
orders_no_payment = count(
    "SELECT COUNT(*) FROM orders o LEFT JOIN order_payments p ON o.order_id = p.order_id "
    "WHERE p.order_id IS NULL"
)
orders_no_review = count(
    "SELECT COUNT(*) FROM orders o LEFT JOIN order_reviews r ON o.order_id = r.order_id "
    "WHERE r.order_id IS NULL"
)
print(f"Orders with no items: {orders_no_items:,}")
print(f"Orders with no payment record: {orders_no_payment:,}")
print(f"Orders with no review: {orders_no_review:,}")

print("\nOrders with no items, by order status:")
rows = conn.execute(
    "SELECT o.order_status, COUNT(*) FROM orders o "
    "LEFT JOIN order_items i ON o.order_id = i.order_id "
    "WHERE i.order_id IS NULL GROUP BY o.order_status ORDER BY COUNT(*) DESC"
).fetchall()
for status, n in rows:
    print(f"  {status}: {n:,}")

print("=" * 70)
print("4. KEYS AND UNIQUENESS")
print(f"Distinct customer_id in customers: {count('SELECT COUNT(DISTINCT customer_id) FROM customers'):,}")
print(f"Distinct customer_unique_id in customers: {count('SELECT COUNT(DISTINCT customer_unique_id) FROM customers'):,}")
print(f"Distinct order_id in orders: {count('SELECT COUNT(DISTINCT order_id) FROM orders'):,}")
print(f"Distinct order_id in order_items: {count('SELECT COUNT(DISTINCT order_id) FROM order_items'):,}")
print(f"Distinct products sold: {count('SELECT COUNT(DISTINCT product_id) FROM order_items'):,}")
print(f"Distinct sellers with sales: {count('SELECT COUNT(DISTINCT seller_id) FROM order_items'):,}")
print(f"Orders that have more than one review: "
      f"{count('SELECT COUNT(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1)'):,}")
print(f"Orders with more than one payment row: "
      f"{count('SELECT COUNT(*) FROM (SELECT order_id FROM order_payments GROUP BY order_id HAVING COUNT(*) > 1)'):,}")

conn.close()
print("=" * 70)
print(f"Done. Database saved as: {DB_PATH.resolve()}")
