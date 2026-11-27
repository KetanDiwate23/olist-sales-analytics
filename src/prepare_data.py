"""Prepare the Olist raw CSVs for analysis and Power BI.

Reads  : data/raw/*.csv           (download from Kaggle, see README)
Writes : data/processed/*.csv     (a clean star schema)

    dim_date         one row per calendar day
    dim_customer     one row per customer_id (an order-level id)
    dim_product      one row per product, with English category names
    dim_seller       one row per seller
    fact_orders      one row per order (status, dates, delivery, review, payment)
    fact_order_items one row per item sold (price, freight)

Run:  python src/prepare_data.py
"""
import os
import sys

import pandas as pd

RAW = "data/raw"
OUT = "data/processed"

REQUIRED = [
    "olist_orders_dataset.csv", "olist_customers_dataset.csv",
    "olist_order_items_dataset.csv", "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv", "olist_products_dataset.csv",
    "olist_sellers_dataset.csv", "product_category_name_translation.csv",
]


def load(name: str) -> pd.DataFrame:
    """Read a raw CSV and lower-case the column names (some copies use 'Order_id')."""
    df = pd.read_csv(os.path.join(RAW, name))
    df.columns = df.columns.str.strip().str.lower()
    return df


def parse_ts(s: pd.Series) -> pd.Series:
    """Parse timestamps. Kaggle's original files use 2017-10-02 10:56:33, but some
    copies were re-saved as 02-10-2017 10:56. Try both and keep the better one."""
    best = None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M"):
        parsed = pd.to_datetime(s, format=fmt, errors="coerce")
        if best is None or parsed.isna().sum() < best.isna().sum():
            best = parsed
    if best.isna().sum() > s.isna().sum():
        sys.exit(f"Could not parse some values in column '{s.name}'. Check the date format.")
    return best


def main() -> None:
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(RAW, f))]
    if missing:
        sys.exit(f"Missing files in {RAW}/: {missing}\nSee the README for the download step.")
    os.makedirs(OUT, exist_ok=True)

    orders = load("olist_orders_dataset.csv")
    customers = load("olist_customers_dataset.csv")
    items = load("olist_order_items_dataset.csv")
    payments = load("olist_order_payments_dataset.csv")
    reviews = load("olist_order_reviews_dataset.csv")
    products = load("olist_products_dataset.csv")
    sellers = load("olist_sellers_dataset.csv")
    translation = load("product_category_name_translation.csv")

    # ── 1. Dates ─────────────────────────────────────────────
    for col in ["order_purchase_timestamp", "order_approved_at",
                "order_delivered_carrier_date", "order_delivered_customer_date",
                "order_estimated_delivery_date"]:
        orders[col] = parse_ts(orders[col])

    # ── 2. Order-level review score and payment info ─────────
    # An order can have several reviews or payments, so collapse to one row per order.
    review_score = reviews.groupby("order_id")["review_score"].mean().rename("review_score")

    pay_total = payments.groupby("order_id")["payment_value"].sum().rename("payment_total")
    main_idx = payments.groupby("order_id")["payment_value"].idxmax()
    main_type = payments.loc[main_idx].set_index("order_id")["payment_type"].rename("payment_type")

    item_count = items.groupby("order_id").size().rename("item_count")

    # ── 3. fact_orders ───────────────────────────────────────
    f = orders.rename(columns={
        "order_purchase_timestamp": "purchase_ts",
        "order_approved_at": "approved_ts",
        "order_delivered_carrier_date": "carrier_ts",
        "order_delivered_customer_date": "delivered_ts",
        "order_estimated_delivery_date": "estimated_ts",
    })
    f["purchase_date"] = f["purchase_ts"].dt.normalize()
    f["is_delivered"] = f["delivered_ts"].notna().astype(int)          # 1 / 0

    # Delivery time and delay are only defined for delivered orders.
    f["delivery_days"] = ((f["delivered_ts"] - f["purchase_ts"]).dt.total_seconds() / 86400).round(1)
    f["delay_days"] = (f["delivered_ts"].dt.normalize() - f["estimated_ts"].dt.normalize()).dt.days
    # Late = delivered on a later calendar day than the estimated delivery date.
    # Undelivered orders have no delay, so is_late stays empty (NA) for them.
    f["is_late"] = (f["delay_days"] > 0).astype("Int64").mask(f["is_delivered"] == 0)   # 1 / 0 / empty

    # Flag used for all revenue and order counts (1 = counts as a sale)
    f["is_valid_sale"] = (~f["order_status"].isin(["canceled", "unavailable"])).astype(int)
    f = f.merge(customers[["customer_id", "customer_unique_id"]], on="customer_id", how="left")

    f = (f.join(review_score, on="order_id")
           .join(pay_total, on="order_id")
           .join(main_type, on="order_id")
           .join(item_count, on="order_id"))
    f["item_count"] = f["item_count"].fillna(0).astype(int)

    fact_orders = f[["order_id", "customer_id", "order_status", "purchase_date", "purchase_ts",
                     "approved_ts", "carrier_ts", "delivered_ts", "estimated_ts",
                     "is_delivered", "delivery_days", "delay_days", "is_late", "is_valid_sale", "customer_unique_id",
                     "review_score", "payment_type", "payment_total", "item_count"]]

    # ── 4. Dimensions ────────────────────────────────────────
    dim_customer = customers.rename(columns={
        "customer_zip_code_prefix": "zip_prefix",
        "customer_city": "city", "customer_state": "state"})

    products = products.merge(translation, on="product_category_name", how="left")
    products["category"] = (products["product_category_name_english"]
                            .fillna(products["product_category_name"])
                            .fillna("unknown"))
    dim_product = products[["product_id", "category", "product_weight_g", "product_photos_qty"]]

    dim_seller = sellers.rename(columns={
        "seller_zip_code_prefix": "zip_prefix", "seller_city": "city", "seller_state": "state"})

    days = pd.date_range(fact_orders["purchase_date"].min(), fact_orders["purchase_date"].max(), freq="D")
    dim_date = pd.DataFrame({"date": days})
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["quarter"] = dim_date["date"].dt.quarter
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["month_name"] = dim_date["date"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["date"].dt.strftime("%Y-%m")
    dim_date["day_of_week"] = dim_date["date"].dt.day_name()
    dim_date["is_weekend"] = dim_date["date"].dt.dayofweek >= 5

    fact_items = items[["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"]]

    # ── 5. Data quality checks ───────────────────────────────
    print("DATA QUALITY CHECKS")
    print("-" * 60)
    checks = {
        "orders without any item": int((fact_orders["item_count"] == 0).sum()),
        "items whose order is missing": int((~fact_items["order_id"].isin(fact_orders["order_id"])).sum()),
        "delivered orders with no delivery date": int(((fact_orders["order_status"] == "delivered")
                                                       & (fact_orders["is_delivered"] == 0)).sum()),
        "orders delivered before purchase": int((fact_orders["delivery_days"] < 0).sum()),
        "orders without a review": int(fact_orders["review_score"].isna().sum()),
        "products with unknown category": int((dim_product["category"] == "unknown").sum()),
    }
    for k, v in checks.items():
        print(f"  {k:<42}{v:>8,}")
    print("\nORDER STATUS")
    print(fact_orders["order_status"].value_counts().to_string())

    # ── 6. Save ──────────────────────────────────────────────
    tables = {"fact_orders": fact_orders, "fact_order_items": fact_items,
              "dim_customer": dim_customer, "dim_product": dim_product,
              "dim_seller": dim_seller, "dim_date": dim_date}
    print("\nSAVED TO data/processed/")
    for name, df in tables.items():
        df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False, date_format="%Y-%m-%d")
        print(f"  {name + '.csv':<24}{len(df):>9,} rows")


if __name__ == "__main__":
    main()
