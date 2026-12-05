"""Phase 6: build the feature table (one row per order, known at purchase time).

Run from project root (venv active):  python src/build_features.py
Needs data/processed/orders_clean.csv (python src/clean_data.py) and the raw CSVs.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"

# Columns allowed in the model (audit in docs/ml_design.md).
FEATURES = [
    "customer_state", "seller_state", "same_state", "multi_seller_state",
    "n_items", "n_sellers", "items_price", "items_freight", "order_weight_g",
    "main_category", "purchase_weekday", "purchase_hour",
]
EXTRA = ["estimated_days"]  # tested separately: timing of estimate unverified
KEEP_FOR_SPLIT = ["order_id", "order_purchase_timestamp", "is_late"]
FORBIDDEN = {  # must never reach the model
    "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date",
    "delivery_days", "delay_days", "approval_to_carrier_days", "carrier_to_customer_days",
    "flag_carrier_before_approval", "flag_delivered_before_carrier",
    "review_score", "review_creation_date", "review_answer_timestamp", "n_reviews",
    "is_late_timestamp_rule", "in_delivery_population", "shipping_limit_date",
    "payment_total", "n_payments",
}


def main():
    orders = pd.read_csv(PROC / "orders_clean.csv",
                         parse_dates=["order_purchase_timestamp"],
                         dtype={"is_late": "boolean", "in_delivery_population": "boolean"})
    cust = pd.read_csv(RAW / "olist_customers_dataset.csv", usecols=["customer_id", "customer_state"])
    orders = orders.merge(cust, on="customer_id", how="left", validate="many_to_one")

    # Population and window (Phase 2 / 3 rules).
    month = orders["order_purchase_timestamp"].dt.to_period("M")
    pop = orders[orders["in_delivery_population"].astype(bool)
                 & month.between(pd.Period("2017-01"), pd.Period("2018-08"))].copy()
    assert len(pop) == 96203 and int(pop["is_late"].sum()) == 6531

    # Items -> order level (never join items to orders directly).
    items = pd.read_csv(PROC / "order_items_clean.csv")
    sellers = pd.read_csv(RAW / "olist_sellers_dataset.csv", usecols=["seller_id", "seller_state"])
    items = items.merge(sellers, on="seller_id", how="left", validate="many_to_one")
    per_order = items.groupby("order_id").agg(
        n_seller_states=("seller_state", "nunique"),
        seller_state=("seller_state", "first"),
        # weight is NaN if any item lacks one, so a partial sum cannot mislead
        order_weight_g=("product_weight_g_clean", lambda s: s.sum(min_count=len(s))),
    ).reset_index()

    # Main category = category of the item with the highest price in the order.
    top = (items.sort_values(["order_id", "price"], ascending=[True, False])
                .drop_duplicates("order_id")[["order_id", "category_english"]]
                .rename(columns={"category_english": "main_category"}))

    n = len(pop)
    df = (pop.merge(per_order, on="order_id", how="left", validate="one_to_one")
             .merge(top, on="order_id", how="left", validate="one_to_one"))
    assert len(df) == n, "join changed row count"

    df["multi_seller_state"] = df["n_seller_states"] > 1
    df.loc[df["multi_seller_state"], "seller_state"] = pd.NA   # ambiguous origin
    df["same_state"] = (df["seller_state"] == df["customer_state"]).astype("float")
    df.loc[df["seller_state"].isna(), "same_state"] = pd.NA
    df["purchase_weekday"] = df["order_purchase_timestamp"].dt.day_of_week
    df["purchase_hour"] = df["order_purchase_timestamp"].dt.hour
    df["is_late"] = df["is_late"].astype(int)

    out = df[KEEP_FOR_SPLIT + FEATURES + EXTRA]
    leaked = FORBIDDEN & set(out.columns)
    assert not leaked, f"forbidden columns in feature table: {leaked}"

    out.to_csv(PROC / "features.csv", index=False)
    print("features.csv:", out.shape)
    print("late rate:", round(out["is_late"].mean(), 4))
    print("\nmissing values:\n", out.isna().sum()[lambda s: s > 0].to_string())
    print("\ncolumns:", list(out.columns))


if __name__ == "__main__":
    main()