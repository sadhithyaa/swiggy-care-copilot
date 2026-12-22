"""Unscaled order features. Delivery outcomes require a completed order."""
import pandas as pd

CATEGORICAL = ["city_tier", "cuisine_category", "payment_mode", "weather"]
LEVELS = {"Basic": 0, "Silver": 1, "Gold": 2}


def build_features(df):
    out = df.copy()
    date = pd.to_datetime(out.order_date, format="%Y-%m-%d")
    if (out.items_count <= 0).any() or (out.promised_eta_min <= 0).any():
        raise ValueError("Expected positive items and promised ETA")
    if out[CATEGORICAL].isna().any().any():
        raise ValueError("Missing categorical values")
    out["order_month"] = date.dt.month
    out["order_dayofweek"] = date.dt.day_of_week
    out["is_weekend"] = (date.dt.day_of_week >= 5).astype("int8")
    out["delay_min"] = out.actual_delivery_min - out.promised_eta_min
    out["delay_ratio"] = out.delay_min / out.promised_eta_min
    out["value_per_item"] = out.order_value_inr / out.items_count
    out["distance_band"] = pd.cut(
        out.delivery_distance_km, [0, 3, 6, 10, float("inf")],
        labels=["0-3", "3-6", "6-10", "10+"], include_lowest=True
    )
    out["membership_level_code"] = out.pop("membership_level").map(LEVELS)
    if out.isna().any().any():
        raise ValueError("Check missing inputs, negative distance or unknown membership")
    return pd.get_dummies(out, columns=CATEGORICAL, dtype="int8")
