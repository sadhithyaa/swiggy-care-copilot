"""Shared risk feature contract and training split."""
import pandas as pd
from sklearn.model_selection import train_test_split

from .data import PROCESSED, RAW, read_orders
from .features import build_features

TARGET = "refund_requested"
SEED = 42
EXCLUDE = ["order_id", "customer_id", "city", "order_date", "is_high_value_order"]


def matrix(orders):
    if TARGET in orders:
        raise ValueError("Remove refund_requested before prediction")
    features = build_features(orders).drop(columns=EXCLUDE)
    return pd.get_dummies(features, columns=["distance_band"], dtype="int8")


def split():
    orders = read_orders(PROCESSED / "orders_clean.csv")
    y = orders.pop(TARGET)
    train, test = train_test_split(orders.index, test_size=.2, stratify=y, random_state=SEED)
    # Learn dummy schema on training orders only. Restore pre-imputation nulls
    # so each CV fold learns its own medians, independent of Part A summaries.
    raw = read_orders(RAW / "orders.csv").drop_duplicates().set_index("order_id")
    def inputs(index):
        subset = orders.loc[index]
        frame = matrix(subset)
        for col in ["restaurant_rating", "customer_age"]:
            frame[col] = subset.order_id.map(raw[col])
        return frame
    x = inputs(train)
    xt = inputs(test)
    if set(xt) - set(x):
        raise ValueError("Unseen holdout category")
    return orders, x, xt.reindex(columns=x.columns, fill_value=0), y.loc[train], y.loc[test]
