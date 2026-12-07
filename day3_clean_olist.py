"""
Day 3: Clean the Olist e-commerce dataset with Pandas.


"""

from pathlib import Path
import pandas as pd

DATA_DIR = Path(r"C:\Users\009ab\OneDrive\Documents\projects\olist-project")          # folder with the Olist CSV files
OUT_DIR = DATA_DIR / "cleaned"
OUT_DIR.mkdir(exist_ok=True)


def read(name):
    return pd.read_csv(DATA_DIR / name)


# ----------------------------------------------------------------------
# 1. Geolocation: remove exact duplicate rows
# ----------------------------------------------------------------------
geo = read("olist_geolocation_dataset.csv")
geo_before = len(geo)
geo = geo.drop_duplicates()
geo_after = len(geo)
geo.to_csv(OUT_DIR / "geolocation_clean.csv", index=False)

print("=" * 70)
print("1. GEOLOCATION")
print(f"Rows before: {geo_before:,}")
print(f"Rows after removing exact duplicates: {geo_after:,}")
print(f"Rows removed: {geo_before - geo_after:,} ({(geo_before - geo_after) / geo_before:.1%})")

# ----------------------------------------------------------------------
# 2. Orders: convert date columns and check the missing delivery dates
# ----------------------------------------------------------------------
orders = read("olist_orders_dataset.csv")
date_cols = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
for col in date_cols:
    orders[col] = pd.to_datetime(orders[col], errors="coerce")

missing_delivery = orders["order_delivered_customer_date"].isna()
delivered = orders["order_status"] == "delivered"

print("=" * 70)
print("2. ORDERS")
print("Date columns converted to datetime:", ", ".join(date_cols))
print(f"Orders with missing customer delivery date: {missing_delivery.sum():,}")
print(f"  ...of which status is 'delivered': {(missing_delivery & delivered).sum():,}")
print(f"  ...of which status is NOT 'delivered': {(missing_delivery & ~delivered).sum():,}")
print("Missing delivery date by order status:")
print(orders[missing_delivery]["order_status"].value_counts().to_string())

# Delivery time in days (only where the order was actually delivered)
orders["delivery_days"] = (
    orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
).dt.total_seconds() / 86400
orders["delivered_late"] = (
    orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]
).astype("boolean")
orders.loc[missing_delivery, "delivered_late"] = pd.NA

print("\nDelivery time (days) for orders that have a delivery date:")
print(orders["delivery_days"].describe().round(1).to_string())
late_share = orders.loc[~missing_delivery, "delivered_late"].astype(bool).mean()
print(f"Share of delivered orders that arrived after the estimated date: {late_share:.1%}")

orders.to_csv(OUT_DIR / "orders_clean.csv", index=False)

# ----------------------------------------------------------------------
# 3. Products: add English category names, label missing categories
# ----------------------------------------------------------------------
products = read("olist_products_dataset.csv")
translation = read("product_category_name_translation.csv")

missing_cat_before = products["product_category_name"].isna().sum()
products = products.merge(translation, on="product_category_name", how="left")
products["product_category_name"] = products["product_category_name"].fillna("unknown")
products["product_category_name_english"] = products["product_category_name_english"].fillna("unknown")

untranslated = (
    (products["product_category_name"] != "unknown")
    & (products["product_category_name_english"] == "unknown")
).sum()

print("=" * 70)
print("3. PRODUCTS")
print(f"Products with no category before cleaning: {missing_cat_before:,} (labelled 'unknown')")
print(f"Products whose category has no English translation: {untranslated:,}")
print(f"Number of distinct English categories: {products['product_category_name_english'].nunique():,}")

products.to_csv(OUT_DIR / "products_clean.csv", index=False)

# ----------------------------------------------------------------------
# 4. Reviews: keep as is, but look at the scores
# ----------------------------------------------------------------------
reviews = read("olist_order_reviews_dataset.csv")
print("=" * 70)
print("4. REVIEWS")
print("Review score counts:")
print(reviews["review_score"].value_counts().sort_index().to_string())
print(f"Average review score: {reviews['review_score'].mean():.2f}")
reviews.to_csv(OUT_DIR / "reviews_clean.csv", index=False)

print("=" * 70)
print(f"Done. Cleaned files saved in: {OUT_DIR.resolve()}")
